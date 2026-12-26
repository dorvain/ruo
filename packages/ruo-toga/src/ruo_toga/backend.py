"""Toga host backend for Ruo."""

from __future__ import annotations

import contextlib
import importlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ruo.style import Style

__all__ = ["TogaBackend", "TogaNode", "TogaText"]


@dataclass
class TogaNode:
    """A Ruo host node backed by a Toga widget."""

    kind: str
    widget: Any
    props: dict[str, Any] = field(default_factory=dict)
    children: list[TogaNode | TogaText] = field(default_factory=list)
    parent: TogaNode | None = None
    pressable: bool = False
    appliedStyle: dict[str, Any] = field(default_factory=dict)


@dataclass
class TogaText:
    """A text leaf attached to a Toga label or button."""

    text: str
    parent: TogaNode | None = None


_ALIGN = {"flex-start": "start", "flex-end": "end", "center": "center"}
_JUSTIFY = {"flex-start": "start", "flex-end": "end", "center": "center"}
_DIRECTION = {"row": "row", "column": "column", "row-reverse": "row", "column-reverse": "column"}


def _length(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return max(0, round(value))


def _signedLength(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return round(value)


def _weight(value: int | str) -> str:
    if isinstance(value, int):
        return "bold" if value >= 600 else "normal"
    text = str(value).strip().lower()
    if text.isdigit():
        return "bold" if int(text) >= 600 else "normal"
    return "bold" if text in ("bold", "bolder") else "normal"


def _togaStyle(style: Style) -> dict[str, Any]:
    values: dict[str, Any] = {}

    def put(attr: str, value: Any) -> None:
        if value is not None:
            values[attr] = value

    put("width", _length(style.width))
    put("height", _length(style.height))
    if style.flexDirection is not None:
        put("direction", _DIRECTION.get(style.flexDirection))
    if style.alignItems is not None:
        put("align_items", _ALIGN.get(style.alignItems))
    if style.justifyContent is not None:
        put("justify_content", _JUSTIFY.get(style.justifyContent))
    if style.flexGrow is not None:
        put("flex", max(0.0, float(style.flexGrow)))
    put("gap", _length(style.gap))
    put("margin", _signedLength(style.margin))
    put("margin_top", _signedLength(style.marginTop))
    put("margin_right", _signedLength(style.marginRight))
    put("margin_bottom", _signedLength(style.marginBottom))
    put("margin_left", _signedLength(style.marginLeft))
    if style.display is not None:
        put("display", "none" if style.display == "none" else "pack")
    put("background_color", style.backgroundColor)
    put("color", style.color)
    if style.fontSize is not None:
        put("font_size", max(1, round(style.fontSize)))
    if style.fontWeight is not None:
        put("font_weight", _weight(style.fontWeight))
    put("font_family", style.fontFamily)
    put("text_align", style.textAlign)
    return values


def _applyStyle(node: TogaNode, style: Style | None) -> None:
    mapping = _togaStyle(style) if style is not None else {}
    widgetStyle = node.widget.style
    for attr in list(node.appliedStyle):
        if attr not in mapping:
            with contextlib.suppress(AttributeError, ValueError):
                delattr(widgetStyle, attr)
            del node.appliedStyle[attr]
    for attr, value in mapping.items():
        if attr in node.appliedStyle and node.appliedStyle[attr] == value:
            continue
        try:
            setattr(widgetStyle, attr, value)
        except (AttributeError, TypeError, ValueError):
            continue
        node.appliedStyle[attr] = value


def _nodeText(node: TogaNode | TogaText) -> str:
    if isinstance(node, TogaText):
        return node.text
    return "".join(_nodeText(child) for child in node.children)


class TogaBackend:
    """Ruo host backend that renders a tree with Toga widgets."""

    name = "toga"

    def __init__(self, toga: Any | None = None) -> None:
        if toga is None:
            try:
                toga = importlib.import_module("toga")
            except ModuleNotFoundError as error:
                raise ModuleNotFoundError(
                    "Toga is not installed; install ruo-toga[toga] to use TogaBackend"
                ) from error
        self.toga = toga

    def createRoot(self) -> TogaNode:
        """Return a root node wrapping an empty Toga box."""
        return TogaNode("root", self.toga.Box())

    def createInstance(self, kind: str, props: Mapping[str, Any]) -> TogaNode:
        """Create a Toga widget node for a Ruo host component."""
        pressable = self._isPressable(kind, props)
        widget = self._createWidget(kind, props, pressable)
        node = TogaNode(kind, widget, {}, [], None, pressable)
        self._configure(node, props)
        return node

    def updateInstance(
        self, node: TogaNode, props: Mapping[str, Any], previous: Mapping[str, Any]
    ) -> None:
        """Apply new props, swapping the widget if pressability or testID changes."""
        pressable = self._isPressable(node.kind, props)
        if pressable != node.pressable or self._testId(node.props) != self._testId(props):
            self._replaceWidget(node, pressable, props)
        self._configure(node, props)

    def appendChild(self, parent: TogaNode, child: TogaNode | TogaText) -> None:
        """Append a child, moving it to the end when it is already attached."""
        if child.parent is not None:
            self.removeChild(child.parent, child)
        parent.children.append(child)
        child.parent = parent
        if not isinstance(child, TogaText) and parent.kind != "Text" and not parent.pressable:
            parent.widget.add(child.widget)
        self._syncChildOrder(parent)
        self._syncAncestors(parent)

    def removeChild(self, parent: TogaNode, child: TogaNode | TogaText) -> None:
        """Detach a child from its parent widget and text bookkeeping."""
        if child in parent.children:
            parent.children.remove(child)
        if child.parent is parent:
            child.parent = None
        if not isinstance(child, TogaText) and parent.kind != "Text" and not parent.pressable:
            with contextlib.suppress(ValueError):
                parent.widget.remove(child.widget)
        self._syncChildOrder(parent)
        self._syncAncestors(parent)

    def createText(self, text: str) -> TogaText:
        """Create a text leaf."""
        return TogaText(text)

    def updateText(self, node: TogaText, text: str) -> None:
        """Update a text leaf and refresh the owning label or button."""
        node.text = text
        if node.parent is not None:
            self._syncAncestors(node.parent)

    @staticmethod
    def _isPressable(kind: str, props: Mapping[str, Any]) -> bool:
        return kind in ("View", "Text") and callable(props.get("onPress"))

    @staticmethod
    def _testId(props: Mapping[str, Any]) -> str | None:
        value = props.get("testID")
        return None if value is None else str(value)

    def _createWidget(self, kind: str, props: Mapping[str, Any], pressable: bool) -> Any:
        toga = self.toga
        kwargs: dict[str, Any] = {}
        testID = props.get("testID")
        if testID is not None:
            kwargs["id"] = str(testID)
        if pressable:
            return toga.Button(text="", **kwargs)
        if kind == "View":
            return toga.Box(**kwargs)
        if kind == "Text":
            return toga.Label("", **kwargs)
        if kind == "TextInput":
            return toga.TextInput(**kwargs)
        if kind == "Image":
            return toga.ImageView(**kwargs)
        raise ValueError(f"unsupported host component for Toga: {kind!r}")

    def _replaceWidget(self, node: TogaNode, pressable: bool, props: Mapping[str, Any]) -> None:
        old = node.widget
        new = self._createWidget(node.kind, props, pressable)
        parent = node.parent
        if parent is not None and parent.kind != "Text" and not parent.pressable:
            container = parent.widget
            children = getattr(container, "children", None)
            index: int | None = None
            if children is not None and old in children:
                index = list(children).index(old)
            if index is not None:
                container.remove(old)
                container.insert(index, new)
            else:
                container.add(new)
        node.widget = new
        node.pressable = pressable
        node.appliedStyle = {}
        if not pressable and node.kind != "Text":
            for child in node.children:
                if not isinstance(child, TogaText):
                    new.add(child.widget)

    def _configure(self, node: TogaNode, props: Mapping[str, Any]) -> None:
        node.props = dict(props)
        widget = node.widget
        with contextlib.suppress(AttributeError, ValueError):
            widget.enabled = not bool(props.get("disabled", False))
        if node.kind == "TextInput":
            self._configureInput(node, props)
        if node.kind == "Image":
            self._configureImage(node, props)
        if node.pressable:
            self._configurePress(node)
        style = props.get("style")
        _applyStyle(node, style if isinstance(style, Style) else None)
        self._syncChildOrder(node)
        self._syncAncestors(node)

    def _configureInput(self, node: TogaNode, props: Mapping[str, Any]) -> None:
        widget = node.widget
        widget.on_change = None
        value = props.get("value")
        if value is not None and widget.value != str(value):
            widget.value = str(value)
        placeholder = props.get("placeholder")
        if placeholder is not None:
            widget.placeholder = str(placeholder)
        else:
            with contextlib.suppress(AttributeError, TypeError, ValueError):
                widget.placeholder = ""
        handler = props.get("onChangeText")
        if callable(handler):

            def handleChange(_widget: Any, **kwargs: Any) -> None:
                current = node.props.get("onChangeText")
                if callable(current):
                    current(str(widget.value))

            widget.on_change = handleChange

    def _configureImage(self, node: TogaNode, props: Mapping[str, Any]) -> None:
        src = props.get("src")
        if src is None:
            with contextlib.suppress(AttributeError, TypeError, ValueError):
                node.widget.image = None
            return
        with contextlib.suppress(AttributeError, FileNotFoundError, ValueError):
            node.widget.image = self.toga.Image(str(src))

    def _configurePress(self, node: TogaNode) -> None:
        def handlePress(_widget: Any, **kwargs: Any) -> None:
            current = node.props.get("onPress")
            if callable(current):
                current()

        node.widget.on_press = handlePress

    def _syncChildOrder(self, node: TogaNode) -> None:
        if node.kind == "Text" or node.pressable:
            return
        desired = [child.widget for child in node.children if not isinstance(child, TogaText)]
        style = node.props.get("style")
        if isinstance(style, Style) and style.flexDirection in ("row-reverse", "column-reverse"):
            desired.reverse()
        container = node.widget
        children = getattr(container, "children", None)
        if children is None or list(children) == desired:
            return
        for child in list(children):
            container.remove(child)
        for child in desired:
            container.add(child)

    def _syncText(self, node: TogaNode) -> None:
        if node.kind == "Text" or node.pressable:
            node.widget.text = _nodeText(node)

    def _syncAncestors(self, node: TogaNode) -> None:
        current: TogaNode | None = node
        while current is not None:
            self._syncText(current)
            current = current.parent
