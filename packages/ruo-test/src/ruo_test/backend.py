"""In-memory host backend used by tests and the render helpers."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ruo.layout import Frame, Size
from ruo.style import Style

__all__ = ["HeadlessBackend", "Node", "TextNode", "toDict"]


@dataclass
class TextNode:
    """A text node recorded by the headless backend."""

    text: str


@dataclass
class Node:
    """A host node recorded by the headless backend."""

    kind: str
    props: Mapping[str, Any] = field(default_factory=dict)
    children: list[Node | TextNode] = field(default_factory=list)
    frame: Frame | None = None


class HeadlessBackend:
    """Host backend that keeps the tree in memory for tests."""

    name = "headless"

    def createRoot(self) -> Node:
        return Node("root")

    def createInstance(self, kind: str, props: Mapping[str, Any]) -> Node:
        return Node(kind, dict(props))

    def updateInstance(
        self, node: Node, props: Mapping[str, Any], previous: Mapping[str, Any]
    ) -> None:
        node.props = dict(props)

    def appendChild(self, parent: Node, child: Node | TextNode) -> None:
        for index, existing in enumerate(parent.children):
            if existing is child:
                del parent.children[index]
                break
        parent.children.append(child)

    def removeChild(self, parent: Node, child: Node | TextNode) -> None:
        parent.children.remove(child)

    def createText(self, text: str) -> TextNode:
        return TextNode(text)

    def updateText(self, node: TextNode, text: str) -> None:
        node.text = text

    def measureText(self, text: str, style: Style, maxWidth: float) -> Size:
        fontSize = style.fontSize if style.fontSize is not None else 16.0
        width = len(text) * fontSize * 0.6
        lineHeight = fontSize * 1.25
        lines = 1
        if maxWidth > 0 and width > maxWidth:
            lines = math.ceil(width / maxWidth)
            width = maxWidth
        return Size(width, lines * lineHeight)

    def setFrame(self, node: Node, frame: Frame) -> None:
        node.frame = frame


def toDict(node: Node | TextNode) -> Any:
    """Serialize a headless node for assertions."""
    if isinstance(node, TextNode):
        return node.text
    data: dict[str, Any] = {
        "kind": node.kind,
        "props": dict(node.props),
        "children": [toDict(child) for child in node.children],
    }
    if node.frame is not None:
        data["frame"] = node.frame
    return data
