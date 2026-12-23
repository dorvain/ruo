"""Tests for layout integration between the reconciler and a host backend."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import pytest

from ruo import Element, Root, Text, View, component, useState
from ruo.layout import Frame, Size
from ruo.style import Style, defineStyles
from ruo_test import HeadlessBackend, Node, toDict


def makeRoot(width: float = 300, height: float = 200) -> tuple[Root, Node, HeadlessBackend]:
    backend = HeadlessBackend()
    container = backend.createRoot()
    root = Root(backend, container, viewport=Size(width, height))
    return root, container, backend


def child(node: Node, index: int = 0) -> Node:
    result = node.children[index]
    assert isinstance(result, Node)
    return result


def test_mount_lays_out_a_sized_view() -> None:
    root, container, _ = makeRoot()
    root.render(View(style=Style(width=120, height=40)))
    assert child(container).frame == Frame(0, 0, 120, 40)


def test_unstyled_top_level_view_stretches_to_the_viewport() -> None:
    root, container, _ = makeRoot(320, 480)
    root.render(View(style=Style(height=30)))
    outer = container.children[0]
    assert isinstance(outer, Node)
    assert outer.frame == Frame(0, 0, 320, 30)


def test_percentage_width_resolves_against_the_viewport() -> None:
    root, container, _ = makeRoot(320, 480)
    root.render(View(style=Style(width="50%", height=10)))
    outer = container.children[0]
    assert isinstance(outer, Node)
    assert outer.frame == Frame(0, 0, 160, 10)


def test_padding_and_gap_position_children() -> None:
    root, container, _ = makeRoot()
    root.render(
        View(
            style=Style(
                width=200,
                height=100,
                padding=10,
                flexDirection="row",
                gap=10,
                alignItems="flex-start",
            ),
            children=[
                View(style=Style(width=50, height=20)),
                View(style=Style(width=50, height=20)),
            ],
        )
    )
    parent = container.children[0]
    assert isinstance(parent, Node)
    assert parent.frame == Frame(0, 0, 200, 100)
    assert child(parent, 0).frame == Frame(10, 10, 50, 20)
    assert child(parent, 1).frame == Frame(70, 10, 50, 20)


def test_class_name_styles_drive_layout() -> None:
    backend = HeadlessBackend()
    container = backend.createRoot()
    sheet = defineStyles({"box": Style(width=80, height=24), "pad": Style(padding=8)})
    root = Root(backend, container, styles=sheet, viewport=Size(200, 100))
    root.render(View(className="pad", children=[View(className="box")]))
    outer = container.children[0]
    assert isinstance(outer, Node)
    assert outer.frame == Frame(0, 0, 200, 40)
    assert child(outer, 0).frame == Frame(8, 8, 80, 24)


def test_text_is_measured_by_the_backend() -> None:
    root, container, backend = makeRoot()
    root.render(
        View(style=Style(alignItems="flex-start"), children=[Text(children=["Hello layout"])])
    )
    inner = container.children[0]
    assert isinstance(inner, Node)
    node = inner.children[0]
    assert isinstance(node, Node)
    expected = backend.measureText("Hello layout", Style(), 300)
    assert node.frame == Frame(0, 0, expected.width, expected.height)


def test_text_wraps_when_given_a_bounded_width() -> None:
    root, container, backend = makeRoot(60, 200)
    root.render(Text(style=Style(width=60), children=["a long sentence that wraps"]))
    expected = backend.measureText("a long sentence that wraps", Style(width=60), 60)
    node = container.children[0]
    assert isinstance(node, Node)
    assert node.frame is not None
    assert node.frame.width == 60
    assert node.frame.height == pytest.approx(expected.height)


def test_component_output_is_flattened_into_the_parent_flow() -> None:
    @component
    def Card() -> Element:
        return View(style=Style(height=20), children=[View(style=Style(height=10))])

    root, container, _ = makeRoot()
    root.render(
        View(
            style=Style(width=100, height=100),
            children=[Card(), View(style=Style(height=30))],
        )
    )
    outer = container.children[0]
    assert isinstance(outer, Node)
    card = outer.children[0]
    assert isinstance(card, Node)
    assert card.frame == Frame(0, 0, 100, 20)
    assert child(card, 0).frame == Frame(0, 0, 100, 10)
    assert child(outer, 1).frame == Frame(0, 20, 100, 30)


def test_rerender_updates_frames_from_new_state() -> None:
    setters: list[Any] = []

    @component
    def App() -> Element:
        expanded, setExpanded = useState(False)
        setters.append(setExpanded)
        return View(
            style=Style(width=100, height=100),
            children=[
                View(style=Style(height=100 if expanded else 40)),
                View(style=Style(height=20)),
            ],
        )

    root, container, _ = makeRoot()
    root.render(App())
    outer = container.children[0]
    assert isinstance(outer, Node)
    assert child(outer, 1).frame == Frame(0, 40, 100, 20)

    setters[0](True)
    assert child(outer, 1).frame == Frame(0, 100, 100, 20)


def test_set_viewport_relayouts_without_a_rerender() -> None:
    root, container, _ = makeRoot(200, 100)
    root.render(View(style=Style(height=50)))
    outer = container.children[0]
    assert isinstance(outer, Node)
    assert outer.frame == Frame(0, 0, 200, 50)

    root.setViewport(Size(400, 300))
    assert outer.frame == Frame(0, 0, 400, 50)


def test_absolute_child_is_positioned_relative_to_the_parent() -> None:
    root, container, _ = makeRoot()
    root.render(
        View(
            style=Style(width=200, height=100),
            children=[
                View(style=Style(position="absolute", right=10, bottom=10, width=30, height=20))
            ],
        )
    )
    parent = container.children[0]
    assert isinstance(parent, Node)
    assert child(parent, 0).frame == Frame(160, 70, 30, 20)


def test_unmounted_children_lose_their_place_in_layout() -> None:
    setters: list[Any] = []

    @component
    def App() -> Element:
        show, setShow = useState(True)
        setters.append(setShow)
        return View(
            style=Style(width=100, height=100),
            children=[
                View(style=Style(height=40)) if show else None,
                View(style=Style(height=20)),
            ],
        )

    root, container, _ = makeRoot()
    root.render(App())
    outer = container.children[0]
    assert isinstance(outer, Node)
    assert child(outer, 1).frame == Frame(0, 40, 100, 20)

    setters[0](False)
    assert len(outer.children) == 1
    assert child(outer, 0).frame == Frame(0, 0, 100, 20)


def test_nested_text_content_is_preserved_in_measurement() -> None:
    root, container, backend = makeRoot()
    root.render(View(style=Style(alignItems="flex-start"), children=[Text(children=["ab", "cd"])]))
    outer = container.children[0]
    assert isinstance(outer, Node)
    node = outer.children[0]
    assert isinstance(node, Node)
    expected = backend.measureText("abcd", Style(), 300)
    assert node.frame == Frame(0, 0, expected.width, expected.height)


def test_mixed_text_and_nested_elements_preserve_all_content_in_measurement() -> None:
    root, container, backend = makeRoot()
    root.render(
        View(
            style=Style(alignItems="flex-start"),
            children=[Text(children=[Text(children=["A"]), "!"])],
        )
    )
    outer = container.children[0]
    assert isinstance(outer, Node)
    node = outer.children[0]
    assert isinstance(node, Node)
    expected = backend.measureText("A!", Style(), 300)
    assert node.frame == Frame(0, 0, expected.width, expected.height)
    nested = node.children[0]
    assert isinstance(nested, Node)
    assert nested.frame is not None
    assert nested.frame.width == backend.measureText("A", Style(), 300).width


@dataclass
class _BareNode:
    kind: str
    props: dict[str, Any] = field(default_factory=dict)
    children: list[Any] = field(default_factory=list)


class _BareBackend:
    name = "bare"

    def createRoot(self) -> _BareNode:
        return _BareNode("root")

    def createInstance(self, kind: str, props: Mapping[str, Any]) -> _BareNode:
        return _BareNode(kind, dict(props))

    def updateInstance(
        self, node: _BareNode, props: Mapping[str, Any], previous: Mapping[str, Any]
    ) -> None:
        node.props = dict(props)

    def appendChild(self, parent: _BareNode, child: Any) -> None:
        parent.children.append(child)

    def removeChild(self, parent: _BareNode, child: Any) -> None:
        parent.children.remove(child)

    def createText(self, text: str) -> str:
        return text

    def updateText(self, node: Any, text: str) -> None:
        pass


def test_root_with_viewport_requires_layout_capable_host() -> None:
    with pytest.raises(TypeError, match="layout"):
        Root(_BareBackend(), _BareNode("root"), viewport=Size(100, 100))


def test_root_without_viewport_does_not_require_layout_support() -> None:
    backend = _BareBackend()
    container = backend.createRoot()
    root = Root(backend, container)
    root.render(View(children=[Text(children=["hi"])]))
    assert len(container.children) == 1


def test_rendered_tree_keeps_positions_when_children_are_reordered() -> None:
    @component
    def App() -> Element:
        return View(
            style=Style(width=100, height=100),
            children=[
                View(key="b", style=Style(height=20)),
                View(key="a", style=Style(height=20)),
            ],
        )

    root, container, _ = makeRoot()
    root.render(App())
    outer = container.children[0]
    assert isinstance(outer, Node)
    assert [child.frame for child in outer.children if isinstance(child, Node)] == [
        Frame(0, 0, 100, 20),
        Frame(0, 20, 100, 20),
    ]
    assert toDict(container)["children"][0]["kind"] == "View"
