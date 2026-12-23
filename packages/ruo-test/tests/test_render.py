"""Tests for the headless render helper and event helpers."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from ruo import Element, Text, TextInput, View, component, useState
from ruo.layout import Frame
from ruo.style import Style
from ruo_test import HeadlessBackend, Node, QueryError, nodeText, render


def test_render_mounts_and_lays_out_with_the_default_viewport() -> None:
    result = render(View(style=Style(height=40)))
    node = result.getByKind("View")
    assert node.frame == Frame(0, 0, 390, 40)


def test_render_can_skip_layout() -> None:
    result = render(View(style=Style(height=40)), viewport=None)
    assert result.getByKind("View").frame is None


def test_render_accepts_a_custom_backend() -> None:
    backend = HeadlessBackend()
    result = render(Text(children=["hi"]), backend=backend)
    assert result.backend is backend
    assert result.getByText("hi").kind == "Text"


def test_get_by_text_and_node_text() -> None:
    result = render(
        View(children=[Text(children=["Hello"]), Text(children=["World"])]),
    )
    assert nodeText(result.getByText("Hello")) == "Hello"
    assert result.queryByText("Nope") is None
    with pytest.raises(QueryError, match="Nope"):
        result.getByText("Nope")


def test_get_by_text_supports_substrings() -> None:
    result = render(View(children=[Text(children=["Hello World"])]))
    assert result.getByText("World", exact=False).kind == "Text"
    with pytest.raises(QueryError):
        result.getByText("World")


def test_get_by_test_id_and_all_queries() -> None:
    result = render(
        View(
            children=[
                View(testID="row", children=[Text(children=["a"])]),
                View(testID="row", children=[Text(children=["b"])]),
            ]
        )
    )
    assert len(result.getAllByTestID("row")) == 2
    with pytest.raises(QueryError, match="row"):
        result.getByTestID("row")
    assert result.queryByTestID("missing") is None


def test_get_by_test_id_returns_unique_match() -> None:
    result = render(
        View(children=[View(testID="card"), Text(testID="title", children=["t"])]),
    )
    assert result.getByTestID("card").kind == "View"
    assert result.getByTestID("title").kind == "Text"


def test_get_all_by_kind_and_find_all() -> None:
    result = render(
        View(
            children=[
                View(style=Style(width=10)),
                View(style=Style(width=20)),
                Text(children=["x"]),
            ]
        )
    )
    assert len(result.getAllByKind("View")) == 3
    wide = result.findAll(
        lambda node: isinstance(node.props.get("style"), Style) and node.props["style"].width == 20
    )
    assert len(wide) == 1
    assert wide[0].frame == Frame(0, 0, 20, 0)


def test_press_fires_on_press_and_rerenders() -> None:
    @component
    def Counter() -> Element:
        count, setCount = useState(0)
        return View(
            children=[
                Text(testID="value", children=[str(count)]),
                Text(testID="button", onPress=lambda: setCount(count + 1), children=["inc"]),
            ]
        )

    result = render(Counter())
    assert nodeText(result.getByTestID("value")) == "0"

    result.fireEvent(result.getByTestID("button"), "press")
    assert nodeText(result.getByTestID("value")) == "1"


def test_press_requires_a_fit_handler() -> None:
    result = render(Text(testID="plain", children=["no handler"]))
    with pytest.raises(QueryError, match="onPress"):
        result.fireEvent(result.getByTestID("plain"), "press")


def test_change_text_passes_the_value_to_on_change_text() -> None:
    @component
    def Field() -> Element:
        value, setValue = useState("")
        return TextInput(testID="input", value=value, onChangeText=setValue)

    result = render(Field())
    result.fireEvent(result.getByTestID("input"), "changeText", "hello")
    assert result.getByTestID("input").props["value"] == "hello"


def test_fire_event_batches_multiple_state_updates() -> None:
    renders = 0

    @component
    def App() -> Element:
        nonlocal renders
        renders += 1
        a, setA = useState(0)
        b, setB = useState(0)

        def bump() -> None:
            setA(a + 1)
            setB(b + 1)

        return View(
            children=[
                Text(testID="button", onPress=bump, children=[f"{a}:{b}"]),
            ]
        )

    result = render(App())
    assert renders == 1
    result.fireEvent(result.getByTestID("button"), "press")
    assert renders == 2
    assert nodeText(result.getByTestID("button")) == "1:1"


def test_act_batches_updates_and_returns_the_result() -> None:
    renders = 0
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        nonlocal renders
        renders += 1
        count, setCount = useState(0)
        setters.append(setCount)
        return Text(children=[str(count)])

    def update() -> str:
        setters[0](1)
        setters[0](2)
        return "done"

    result = render(App())
    assert result.act(update) == "done"
    assert renders == 2
    assert nodeText(result.getByText("2")) == "2"


def test_rerender_replaces_the_tree() -> None:
    result = render(Text(children=["first"]))
    result.rerender(Text(children=["second"]))
    assert result.queryByText("first") is None
    assert result.getByText("second").kind == "Text"


def test_unmount_clears_the_container() -> None:
    result = render(View(children=[Text(children=["hi"])]))
    assert isinstance(result.getByKind("View"), Node)
    result.unmount()
    assert result.container.children == []
    assert result.queryByTestID("anything") is None
