"""Headless rendering helpers: queries, events and batched updates."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

from ruo import Element, Root
from ruo.layout import Size
from ruo.style import DEFAULT_THEME, StyleSheet, Theme
from ruo_test.backend import HeadlessBackend, Node, TextNode, toDict

__all__ = ["DEFAULT_VIEWPORT", "QueryError", "RenderResult", "nodeText", "render"]

DEFAULT_VIEWPORT = Size(390, 844)


class QueryError(AssertionError):
    """Raised when a query finds no matching node or several of them."""


def nodeText(node: Node) -> str:
    """Return the concatenated text content under *node*."""
    parts: list[str] = []
    for child in node.children:
        if isinstance(child, TextNode):
            parts.append(child.text)
        else:
            parts.append(nodeText(child))
    return "".join(parts)


def _walk(node: Node) -> Iterator[Node]:
    yield node
    for child in node.children:
        if isinstance(child, Node):
            yield from _walk(child)


def _only[T](nodes: list[T], description: str) -> T:
    if not nodes:
        raise QueryError(f"no node matching {description}")
    if len(nodes) > 1:
        raise QueryError(f"found {len(nodes)} nodes matching {description}")
    return nodes[0]


class RenderResult:
    """A mounted tree plus query and event helpers."""

    def __init__(self, root: Root, container: Node, backend: HeadlessBackend) -> None:
        self.root = root
        self.container = container
        self.backend = backend

    def rerender(self, element: Element | str) -> None:
        """Render a new element at the root."""
        self.root.render(element)

    def unmount(self) -> None:
        """Unmount the tree and run effect cleanups."""
        self.root.render(None)

    def act[T](self, fn: Callable[[], T]) -> T:
        """Run *fn* with updates batched into a single render."""
        with self.root.batch():
            return fn()

    def toDict(self) -> Any:
        """Serialize the recorded node tree."""
        return toDict(self.container)

    def findAll(self, predicate: Callable[[Node], bool]) -> list[Node]:
        return [node for node in _walk(self.container) if predicate(node)]

    def getAllByKind(self, kind: str) -> list[Node]:
        return self.findAll(lambda node: node.kind == kind)

    def getByKind(self, kind: str) -> Node:
        return _only(self.getAllByKind(kind), f"kind {kind!r}")

    def getAllByTestID(self, testID: str) -> list[Node]:
        return self.findAll(lambda node: node.props.get("testID") == testID)

    def queryByTestID(self, testID: str) -> Node | None:
        nodes = self.getAllByTestID(testID)
        if len(nodes) > 1:
            raise QueryError(f"found {len(nodes)} nodes matching testID {testID!r}")
        return nodes[0] if nodes else None

    def getByTestID(self, testID: str) -> Node:
        return _only(self.getAllByTestID(testID), f"testID {testID!r}")

    def getAllByText(self, text: str, *, exact: bool = True) -> list[Node]:
        def matches(node: Node) -> bool:
            if node.kind != "Text":
                return False
            content = nodeText(node)
            return content == text if exact else text in content

        return self.findAll(matches)

    def queryByText(self, text: str, *, exact: bool = True) -> Node | None:
        nodes = self.getAllByText(text, exact=exact)
        if len(nodes) > 1:
            raise QueryError(f"found {len(nodes)} nodes matching text {text!r}")
        return nodes[0] if nodes else None

    def getByText(self, text: str, *, exact: bool = True) -> Node:
        return _only(self.getAllByText(text, exact=exact), f"text {text!r}")

    def fireEvent(self, node: Node, event: str, *args: Any) -> Any:
        """Call the ``on<Event>`` prop of *node* inside a batched update."""
        name = "on" + event[0].upper() + event[1:]
        handler = node.props.get(name)
        if not callable(handler):
            raise QueryError(f"no {name} handler on <{node.kind}>")
        with self.root.batch():
            return handler(*args)


def render(
    element: Element | str,
    *,
    viewport: Size | None = DEFAULT_VIEWPORT,
    styles: StyleSheet | None = None,
    theme: Theme = DEFAULT_THEME,
    backend: HeadlessBackend | None = None,
) -> RenderResult:
    """Mount *element* on a headless backend and return query/event helpers."""
    host = backend if backend is not None else HeadlessBackend()
    container = host.createRoot()
    root = Root(host, container, theme=theme, styles=styles, viewport=viewport)
    root.render(element)
    return RenderResult(root, container, host)
