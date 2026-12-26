"""Reconciler, instances, hooks and the root scheduler."""

from __future__ import annotations

import functools
import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, cast

from ruo.element import Component, Element, component, normalizeChildren
from ruo.host import HostConfig, LayoutHostConfig
from ruo.layout import Box, Size, layout
from ruo.style import (
    DEFAULT_THEME,
    Style,
    StyleSheet,
    Theme,
    mergeStyles,
    normalizeStyle,
    resolveStyle,
)
from ruo.utilities import resolveClassName

__all__ = [
    "Context",
    "ErrorBoundary",
    "Ref",
    "Root",
    "createContext",
    "useCallback",
    "useContext",
    "useEffect",
    "useMemo",
    "useReducer",
    "useRef",
    "useState",
]

_MAX_PASSES = 50


class _ErrorBoundary(Component):
    """Marker component handled specially by the reconciler."""

    def __init__(self) -> None:
        super().__init__(self._render)

    def _render(self, children: Sequence[Any] = ()) -> Sequence[Any]:
        return children


ErrorBoundary: Component = _ErrorBoundary()


# -- context ----------------------------------------------------------------


class Context[T]:
    """A value shared with descendant components through ``Context.Provider``."""

    def __init__(self, defaultValue: T) -> None:
        self.defaultValue = defaultValue
        self.Provider: Component = component(self._provide)

    def _provide(self, value: T, children: Sequence[Any] = ()) -> Sequence[Any]:
        instance = _requireComponent()
        instance.context[self] = value
        return children


def createContext[T](defaultValue: T) -> Context[T]:
    """Create a context whose value defaults to *defaultValue*."""
    return Context(defaultValue)


def useContext[T](context: Context[T]) -> T:
    """Return the nearest provider value for *context*, or its default."""
    instance = _requireComponent()
    return cast(T, instance.context.get(context, context.defaultValue))


# -- hook storage -----------------------------------------------------------


@dataclass
class _StateHook:
    value: Any
    setter: Callable[[Any], None] | None = None


@dataclass
class _ReducerHook:
    reducer: Callable[[Any, Any], Any]
    value: Any
    dispatch: Callable[[Any], None] | None = None


@dataclass
class _EffectHook:
    deps: tuple[Any, ...] | None
    effect: Callable[[], Callable[[], None] | None]
    cleanup: Callable[[], None] | None = None
    queued: bool = False


class Ref[T]:
    """A mutable box whose identity is stable across renders."""

    __slots__ = ("current",)

    def __init__(self, current: T) -> None:
        self.current = current


@dataclass
class _RefHook:
    ref: Ref[Any]


@dataclass
class _MemoHook:
    deps: tuple[Any, ...]
    value: Any


_Hook = _StateHook | _ReducerHook | _EffectHook | _RefHook | _MemoHook


# -- instances --------------------------------------------------------------


@dataclass
class ComponentInstance:
    """State of a mounted component function."""

    component: Component
    props: Mapping[str, Any]
    children: tuple[Element | str, ...]
    root: Root
    hostParent: Any
    hostParentKind: str | None
    key: str | int | None
    hooks: list[_Hook] = field(default_factory=list)
    hookIndex: int = 0
    hookCount: int = -1
    context: dict[object, Any] = field(default_factory=dict)
    errorBoundary: ComponentInstance | None = None
    error: Exception | None = None
    showingFallback: bool = False
    renderingFallback: bool = False
    resetKeys: tuple[Any, ...] | None = None
    resetKeysSet: bool = False
    mounted: list[Instance] = field(default_factory=list)
    unmounted: bool = False


@dataclass
class HostInstance:
    """State of a mounted host component."""

    kind: str
    node: Any
    props: Mapping[str, Any]
    parent: Any
    key: str | int | None
    mounted: list[Instance] = field(default_factory=list)
    unmounted: bool = False


@dataclass
class TextInstance:
    """State of a mounted text node."""

    node: Any
    text: str
    parent: Any
    unmounted: bool = False


Instance = HostInstance | ComponentInstance | TextInstance


# -- hooks ------------------------------------------------------------------

_currentComponent: ComponentInstance | None = None
_componentStack: list[ComponentInstance] = []


def _requireComponent() -> ComponentInstance:
    if _currentComponent is None:
        raise RuntimeError("hooks can only be called inside a component")
    return _currentComponent


def _nextHook(instance: ComponentInstance) -> int:
    index = instance.hookIndex
    if instance.hookCount >= 0 and index >= instance.hookCount:
        raise RuntimeError("rendered more hooks than expected: hook order changed")
    instance.hookIndex += 1
    return index


def _hookAt[T](instance: ComponentInstance, index: int, kind: type[T]) -> T:
    hook = instance.hooks[index]
    if not isinstance(hook, kind):
        raise RuntimeError("hook order changed between renders")
    return hook


def _sameValue(previous: Any, next: Any) -> bool:
    if previous is next:
        return True
    if type(previous) is not type(next):
        return False
    if isinstance(previous, float):
        if previous != previous and next != next:
            return True
        if previous == 0.0 and next == 0.0:
            return math.copysign(1.0, previous) == math.copysign(1.0, next)
        return bool(previous == next)
    if isinstance(previous, (str, int, bool, bytes)) or previous is None:
        return bool(previous == next)
    return False


def _depsChanged(previous: tuple[Any, ...], next: tuple[Any, ...]) -> bool:
    if len(previous) != len(next):
        return True
    return any(not _sameValue(a, b) for a, b in zip(previous, next, strict=True))


def useState[T](initial: T) -> tuple[T, Callable[[Any], None]]:
    """Return the current state and a setter that re-renders the tree.

    The setter accepts a value or a callable ``previous -> next`` and keeps
    the same identity across renders, so it is safe in effect dependencies.
    """
    instance = _requireComponent()
    index = _nextHook(instance)
    if index == len(instance.hooks):
        value = initial() if callable(initial) else initial
        hook = _StateHook(value)
        instance.hooks.append(hook)
    else:
        hook = _hookAt(instance, index, _StateHook)
    if hook.setter is None:
        hook.setter = functools.partial(_setState, instance, index)
    return hook.value, hook.setter


def _setState(instance: ComponentInstance, index: int, value: Any) -> None:
    if instance.unmounted:
        return
    hook = _hookAt(instance, index, _StateHook)
    nextValue = value(hook.value) if callable(value) else value
    if _sameValue(hook.value, nextValue):
        return
    hook.value = nextValue
    instance.root.scheduleUpdate()


def useReducer[S, A](
    reducer: Callable[[S, A], S],
    initialArg: S,
    init: Callable[[S], S] | None = None,
) -> tuple[S, Callable[[A], None]]:
    """Return the current state and a dispatch function for *reducer*."""
    instance = _requireComponent()
    index = _nextHook(instance)
    if index == len(instance.hooks):
        state = init(initialArg) if init is not None else initialArg
        hook = _ReducerHook(reducer, state)
        instance.hooks.append(hook)
    else:
        hook = _hookAt(instance, index, _ReducerHook)
        hook.reducer = reducer
    if hook.dispatch is None:
        hook.dispatch = functools.partial(_dispatch, instance, index)
    return hook.value, hook.dispatch


def _dispatch(instance: ComponentInstance, index: int, action: Any) -> None:
    if instance.unmounted:
        return
    hook = _hookAt(instance, index, _ReducerHook)
    nextValue = hook.reducer(hook.value, action)
    if _sameValue(hook.value, nextValue):
        return
    hook.value = nextValue
    instance.root.scheduleUpdate()


def useRef[T](initial: T) -> Ref[T]:
    """Return a mutable ref whose identity is stable across renders."""
    instance = _requireComponent()
    index = _nextHook(instance)
    if index == len(instance.hooks):
        hook = _RefHook(Ref(initial))
        instance.hooks.append(hook)
    else:
        hook = _hookAt(instance, index, _RefHook)
    return cast(Ref[T], hook.ref)


def useMemo[T](factory: Callable[[], T], deps: Sequence[Any]) -> T:
    """Recompute ``factory()`` only when *deps* change."""
    instance = _requireComponent()
    index = _nextHook(instance)
    newDeps = tuple(deps)
    if index == len(instance.hooks):
        value = factory()
        instance.hooks.append(_MemoHook(newDeps, value))
        return value
    hook = _hookAt(instance, index, _MemoHook)
    if _depsChanged(hook.deps, newDeps):
        hook.value = factory()
        hook.deps = newDeps
    return cast(T, hook.value)


def useCallback[T](callback: Callable[..., T], deps: Sequence[Any]) -> Callable[..., T]:
    """Return *callback* itself, recomputed only when *deps* change."""
    return useMemo(lambda: callback, deps)


def useEffect(
    effect: Callable[[], Callable[[], None] | None],
    deps: Sequence[Any] | None = None,
) -> None:
    """Run *effect* after commit; re-run it when *deps* change."""
    instance = _requireComponent()
    index = _nextHook(instance)
    newDeps = None if deps is None else tuple(deps)

    if index == len(instance.hooks):
        newHook = _EffectHook(newDeps, effect)
        instance.hooks.append(newHook)
        newHook.queued = True
        instance.root.pendingEffects.append((instance, newHook))
        return

    hook = _hookAt(instance, index, _EffectHook)
    hook.effect = effect
    changed = hook.deps is None or newDeps is None or _depsChanged(hook.deps, newDeps)
    hook.deps = newDeps
    if changed and not hook.queued:
        hook.queued = True
        instance.root.pendingEffects.append((instance, hook))


# -- root scheduler ---------------------------------------------------------


class Root:
    """Owns the mounted tree and drives re-renders."""

    def __init__(
        self,
        host: HostConfig,
        container: Any,
        *,
        theme: Theme = DEFAULT_THEME,
        styles: StyleSheet | None = None,
        viewport: Size | None = None,
    ) -> None:
        if viewport is not None and not isinstance(host, LayoutHostConfig):
            raise TypeError("host backend must implement measureText and setFrame to enable layout")
        self.host = host
        self.container = container
        self.theme = theme
        self.styles = styles
        self.viewport = viewport
        self.pendingEffects: list[tuple[ComponentInstance, _EffectHook]] = []
        self._element: Element | str | None = None
        self._instance: Instance | None = None
        self._rendering = False
        self._dirty = False
        self._batchDepth = 0

    def setViewport(self, viewport: Size | None) -> None:
        """Change the viewport and lay out the mounted tree again."""
        if viewport is not None and not isinstance(self.host, LayoutHostConfig):
            raise TypeError("host backend must implement measureText and setFrame to enable layout")
        self.viewport = viewport
        if viewport is not None and self._element is not None:
            self._layout()

    def _layout(self) -> None:
        if self.viewport is None or self._instance is None:
            return
        host = self.host
        if not isinstance(host, LayoutHostConfig):
            raise TypeError("host backend must implement measureText and setFrame to enable layout")
        pairs: list[tuple[HostInstance, Box]] = []
        children = _layoutBoxes(self._instance, pairs)
        rootBox = Box(
            Style(width=self.viewport.width, height=self.viewport.height),
            children=children,
        )
        layout(rootBox, self.viewport, host.measureText, self.theme)
        for instance, box in pairs:
            if box.frame is not None:
                host.setFrame(instance.node, box.frame)

    def render(self, element: Element | str | None) -> None:
        """Mount or update the root element, or unmount it with ``None``."""
        if element is None:
            if self._rendering:
                raise RuntimeError("cannot unmount the root while it is rendering")
            instance = self._instance
            self._instance = None
            self._element = None
            self._dirty = False
            self.pendingEffects.clear()
            if instance is not None:
                _unmount(instance, self)
            return
        self._element = element
        self._flush()

    def scheduleUpdate(self) -> None:
        """Request a new render pass."""
        self._dirty = True
        if not self._rendering and self._batchDepth == 0:
            self._flush()

    @contextmanager
    def batch(self) -> Iterator[None]:
        """Collapse every state update in the block into a single render."""
        self._batchDepth += 1
        try:
            yield
        finally:
            self._batchDepth -= 1
            if self._batchDepth == 0 and self._dirty and not self._rendering:
                self._flush()

    def _flush(self) -> None:
        if self._rendering or self._element is None:
            self._dirty = True
            return
        self._rendering = True
        try:
            for _ in range(_MAX_PASSES):
                self._dirty = False
                self._instance = _reconcile(
                    self.container, None, self._instance, self._element, self
                )
                if self._dirty:
                    continue
                self._runEffects()
                if not self._dirty:
                    self._layout()
                    return
            raise RuntimeError("too many re-renders: a component keeps updating state")
        finally:
            self._rendering = False

    def _orderedEffects(self) -> list[tuple[ComponentInstance, _EffectHook]]:
        pending = self.pendingEffects
        self.pendingEffects = []
        byInstance: dict[int, list[tuple[ComponentInstance, _EffectHook]]] = {}
        for instance, hook in pending:
            byInstance.setdefault(id(instance), []).append((instance, hook))
        ordered: list[tuple[ComponentInstance, _EffectHook]] = []

        def visit(instance: Instance) -> None:
            if isinstance(instance, (ComponentInstance, HostInstance)):
                for child in instance.mounted:
                    visit(child)
                if isinstance(instance, ComponentInstance):
                    ordered.extend(byInstance.pop(id(instance), ()))

        if self._instance is not None:
            visit(self._instance)
        for leftovers in byInstance.values():
            for _, hook in leftovers:
                hook.queued = False
        return ordered

    def _handleEffectError(self, instance: ComponentInstance, error: Exception) -> bool:
        boundary = instance.errorBoundary
        if boundary is None or boundary.unmounted:
            return False
        if boundary.error is None:
            boundary.error = error
            boundary.root.scheduleUpdate()
            onError = boundary.props.get("onError")
            if onError is not None:
                try:
                    onError(error)
                except Exception as handlerError:
                    if not self._handleEffectError(boundary, handlerError):
                        raise
        return True

    def _runEffects(self) -> None:
        ordered = self._orderedEffects()
        failed: set[int] = set()
        for instance, hook in ordered:
            hook.queued = False
            if instance.unmounted or hook.cleanup is None:
                continue
            cleanup = hook.cleanup
            hook.cleanup = None
            try:
                cleanup()
            except Exception as error:
                failed.add(id(hook))
                if not self._handleEffectError(instance, error):
                    raise
        for instance, hook in ordered:
            if instance.unmounted or id(hook) in failed:
                continue
            try:
                result = hook.effect()
                hook.cleanup = result if callable(result) else None
            except Exception as error:
                if not self._handleEffectError(instance, error):
                    raise


# -- reconciliation ---------------------------------------------------------


def _textMetrics(style: Style) -> Style:
    return Style(
        fontFamily=style.fontFamily,
        fontSize=style.fontSize,
        fontWeight=style.fontWeight,
        lineHeight=style.lineHeight,
        letterSpacing=style.letterSpacing,
        textAlign=style.textAlign,
    )


def _layoutBoxes(instance: Instance, pairs: list[tuple[HostInstance, Box]]) -> list[Box]:
    """Build layout boxes for the host nodes under *instance*, flattening components."""
    if isinstance(instance, TextInstance):
        return []
    if isinstance(instance, ComponentInstance):
        boxes: list[Box] = []
        for child in instance.mounted:
            boxes.extend(_layoutBoxes(child, pairs))
        return boxes
    style = instance.props.get("style")
    box = Box(style=style if isinstance(style, Style) else Style())
    pairs.append((instance, box))
    if instance.kind == "Text":
        segments: list[Box] = []
        pending: list[str] = []
        hasNested = False

        def flush() -> None:
            if pending:
                segments.append(Box(style=_textMetrics(box.style), text="".join(pending)))
                pending.clear()

        for child in instance.mounted:
            if isinstance(child, TextInstance):
                pending.append(child.text)
            else:
                hasNested = True
                flush()
                segments.extend(_layoutBoxes(child, pairs))
        if not hasNested:
            box.text = "".join(pending)
            return [box]
        flush()
        box.children = segments
        if box.style.flexDirection is None:
            box.style = mergeStyles(box.style, Style(flexDirection="row"))
        return [box]
    for child in instance.mounted:
        box.children.extend(_layoutBoxes(child, pairs))
    return [box]


def _hostProps(element: Element, root: Root) -> Mapping[str, Any]:
    props = element.props
    className = props.get("className")
    hasStyle = "style" in props
    if className is None and not hasStyle:
        if "key" not in props:
            return props
        return {name: value for name, value in props.items() if name != "key"}

    resolved = Style()
    if className is not None:
        resolved = resolveClassName(str(className), root.styles)
    inline = normalizeStyle(props.get("style"))
    style = resolveStyle(mergeStyles(resolved, inline), root.theme)

    nextProps = {name: value for name, value in props.items() if name not in ("key", "className")}
    nextProps["style"] = style
    return nextProps


def _instanceKey(instance: Instance) -> str | int | None:
    if isinstance(instance, (HostInstance, ComponentInstance)):
        return instance.key
    return None


def _nodes(instance: Instance) -> list[Any]:
    if isinstance(instance, (HostInstance, TextInstance)):
        return [instance.node]
    return [node for child in instance.mounted for node in _nodes(child)]


def _unmount(instance: Instance, root: Root) -> None:
    if instance.unmounted:
        return
    instance.unmounted = True
    errors: list[Exception] = []
    if isinstance(instance, ComponentInstance):
        for child in instance.mounted:
            try:
                _unmount(child, root)
            except Exception as error:
                errors.append(error)
        instance.mounted = []
        for hook in instance.hooks:
            if isinstance(hook, _EffectHook) and hook.cleanup is not None:
                cleanup = hook.cleanup
                hook.cleanup = None
                try:
                    cleanup()
                except Exception as error:
                    errors.append(error)
    else:
        if isinstance(instance, HostInstance):
            for child in instance.mounted:
                try:
                    _unmount(child, root)
                except Exception as error:
                    errors.append(error)
            instance.mounted = []
        try:
            root.host.removeChild(instance.parent, instance.node)
        except Exception as error:
            errors.append(error)
    if errors:
        raise errors[0]


def _unmountAll(instances: Sequence[Instance], root: Root) -> None:
    for instance in instances:
        try:
            _unmount(instance, root)
        except Exception:
            continue


def _reconcile(
    parentNode: Any,
    parentKind: str | None,
    instance: Instance | None,
    element: Element | str,
    root: Root,
) -> Instance:
    if isinstance(element, str):
        if parentKind != "Text":
            raise TypeError("text children must be inside <Text>")
        if isinstance(instance, TextInstance):
            if instance.text != element:
                root.host.updateText(instance.node, element)
                instance.text = element
            return instance
        if instance is not None:
            _unmount(instance, root)
        node = root.host.createText(element)
        root.host.appendChild(parentNode, node)
        return TextInstance(node, element, parentNode)

    key = element.key

    if isinstance(element.type, Component):
        if (
            isinstance(instance, ComponentInstance)
            and instance.component is element.type
            and instance.key == key
        ):
            instance.props = element.props
            instance.children = element.children
            _renderComponent(instance)
            return instance
        if instance is not None:
            _unmount(instance, root)
        return _mountComponent(parentNode, parentKind, element, root)

    if isinstance(instance, HostInstance) and instance.kind == element.type and instance.key == key:
        props = _hostProps(element, root)
        root.host.updateInstance(instance.node, props, instance.props)
        instance.props = props
        instance.mounted = _reconcileChildren(
            instance.node, instance.kind, instance.mounted, element.children, root
        )
        return instance

    if instance is not None:
        _unmount(instance, root)
    return _mountHost(parentNode, element, root)


def _mountHost(parentNode: Any, element: Element, root: Root) -> HostInstance:
    if not isinstance(element.type, str):
        raise TypeError("expected a host component")
    props = _hostProps(element, root)
    node = root.host.createInstance(element.type, props)
    root.host.appendChild(parentNode, node)
    instance = HostInstance(element.type, node, props, parentNode, element.key)
    try:
        instance.mounted = _reconcileChildren(node, element.type, [], element.children, root)
    except BaseException:
        _unmountAll([instance], root)
        raise
    return instance


def _mountComponent(
    parentNode: Any, parentKind: str | None, element: Element, root: Root
) -> ComponentInstance:
    if not isinstance(element.type, Component):
        raise TypeError("expected a component")
    instance = ComponentInstance(
        element.type,
        element.props,
        element.children,
        root,
        parentNode,
        parentKind,
        element.key,
    )
    try:
        _renderComponent(instance)
    except BaseException:
        instance.unmounted = True
        _unmountAll(instance.mounted, root)
        instance.mounted = []
        raise
    return instance


def _enclosingBoundary(parent: ComponentInstance | None) -> ComponentInstance | None:
    if parent is None:
        return None
    if isinstance(parent.component, _ErrorBoundary) and not parent.renderingFallback:
        return parent
    return parent.errorBoundary


def _unmountChildren(instance: ComponentInstance, root: Root) -> None:
    children = instance.mounted
    instance.mounted = []
    _unmountAll(children, root)


def _renderFallback(instance: ComponentInstance) -> None:
    fallback = instance.props.get("fallback")
    if callable(fallback):
        fallback = fallback(instance.error)
    children = normalizeChildren(fallback)
    instance.renderingFallback = True
    try:
        instance.mounted = _reconcileChildren(
            instance.hostParent,
            instance.hostParentKind,
            instance.mounted,
            children,
            instance.root,
        )
    finally:
        instance.renderingFallback = False


def _renderBoundary(instance: ComponentInstance) -> None:
    resetKeys = instance.props.get("resetKeys")
    newReset: tuple[Any, ...] | None = tuple(resetKeys) if resetKeys is not None else None
    if not instance.resetKeysSet:
        instance.resetKeys = newReset
        instance.resetKeysSet = True
    else:
        changed = newReset is not None and (
            instance.resetKeys is None or _depsChanged(instance.resetKeys, newReset)
        )
        instance.resetKeys = newReset
        if changed and instance.error is not None:
            instance.error = None

    if instance.error is not None:
        if not instance.showingFallback:
            _unmountChildren(instance, instance.root)
            instance.showingFallback = True
        _renderFallback(instance)
        return

    if instance.showingFallback:
        _unmountChildren(instance, instance.root)
        instance.showingFallback = False

    try:
        instance.mounted = _reconcileChildren(
            instance.hostParent,
            instance.hostParentKind,
            instance.mounted,
            instance.children,
            instance.root,
        )
    except Exception as error:
        _unmountChildren(instance, instance.root)
        instance.error = error
        instance.showingFallback = True
        onError = instance.props.get("onError")
        if onError is not None:
            onError(error)
        _renderFallback(instance)


def _renderComponent(instance: ComponentInstance) -> None:
    global _currentComponent
    instance.hookIndex = 0
    parent = _componentStack[-1] if _componentStack else None
    instance.context = dict(parent.context) if parent is not None else {}
    instance.errorBoundary = _enclosingBoundary(parent)
    previous = _currentComponent
    _currentComponent = instance
    _componentStack.append(instance)
    try:
        if isinstance(instance.component, _ErrorBoundary):
            _renderBoundary(instance)
            return
        props = {name: value for name, value in instance.props.items() if name != "key"}
        if instance.children:
            props["children"] = instance.children
        output = instance.component.fn(**props)
        if instance.hookCount >= 0 and instance.hookIndex < instance.hookCount:
            raise RuntimeError("rendered fewer hooks than expected: hook order changed")
        instance.hookCount = instance.hookIndex
        children = normalizeChildren(output)
        instance.mounted = _reconcileChildren(
            instance.hostParent,
            instance.hostParentKind,
            instance.mounted,
            children,
            instance.root,
        )
    finally:
        _componentStack.pop()
        _currentComponent = previous


def _reconcileChildren(
    parentNode: Any,
    parentKind: str | None,
    old: list[Instance],
    elements: tuple[Element | str, ...],
    root: Root,
) -> list[Instance]:
    keyed: dict[str | int, Instance] = {}
    unkeyed: list[Instance] = []
    oldIndex: dict[int, int] = {}
    seenKeys: set[str | int] = set()
    for element in elements:
        if isinstance(element, Element) and element.key is not None:
            if element.key in seenKeys:
                raise ValueError(f"duplicate key {element.key!r} among children")
            seenKeys.add(element.key)
    for index, instance in enumerate(old):
        oldIndex[id(instance)] = index
        key = _instanceKey(instance)
        if key is None:
            unkeyed.append(instance)
        else:
            keyed[key] = instance

    nextUnkeyed = 0
    result: list[Instance] = []
    try:
        for element in elements:
            key = element.key if isinstance(element, Element) else None
            match: Instance | None
            if key is not None:
                match = keyed.pop(key, None)
            elif nextUnkeyed < len(unkeyed):
                match = unkeyed[nextUnkeyed]
                nextUnkeyed += 1
            else:
                match = None
            result.append(_reconcile(parentNode, parentKind, match, element, root))
    except BaseException:
        _unmountAll(result, root)
        raise

    for leftover in keyed.values():
        _unmount(leftover, root)
    for leftover in unkeyed[nextUnkeyed:]:
        _unmount(leftover, root)

    _placeChildren(parentNode, oldIndex, result, root)
    return result


def _placeChildren(
    parentNode: Any,
    oldIndex: Mapping[int, int],
    instances: Sequence[Instance],
    root: Root,
) -> None:
    """Reorder children only when the new order is not a prefix-preserving one."""
    seenNew = False
    last = -1
    for instance in instances:
        index = oldIndex.get(id(instance))
        if index is None:
            seenNew = True
        elif seenNew or index < last:
            break
        else:
            last = index
    else:
        return

    for instance in instances:
        for node in _nodes(instance):
            root.host.appendChild(parentNode, node)
