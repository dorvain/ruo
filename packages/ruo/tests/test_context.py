"""Tests for the context API."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from ruo import (
    Element,
    Root,
    Text,
    View,
    component,
    createContext,
    useContext,
    useState,
)
from ruo_test import HeadlessBackend, Node, toDict


def makeRoot() -> tuple[Root, Node]:
    backend = HeadlessBackend()
    container = backend.createRoot()
    return Root(backend, container), container


def renderText(container: Node) -> list[str]:
    result: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, str):
            result.append(node)
            return
        for child in node["children"]:
            walk(child)

    walk(toDict(container))
    return result


def test_use_context_returns_the_default_without_a_provider() -> None:
    Theme = createContext("dark")

    @component
    def Leaf() -> Element:
        return Text(children=[useContext(Theme)])

    root, container = makeRoot()
    root.render(Leaf())
    assert renderText(container) == ["dark"]


def test_provider_supplies_a_value_to_descendants() -> None:
    Theme = createContext("dark")

    @component
    def Leaf() -> Element:
        return Text(children=[useContext(Theme)])

    root, container = makeRoot()
    root.render(Theme.Provider(value="light", children=[View(children=[Leaf()])]))
    assert renderText(container) == ["light"]


def test_nested_providers_override_and_restore() -> None:
    Theme = createContext("dark")

    @component
    def Leaf() -> Element:
        return Text(children=[useContext(Theme)])

    root, container = makeRoot()
    root.render(
        Theme.Provider(
            value="outer",
            children=[
                Leaf(),
                Theme.Provider(value="inner", children=[Leaf()]),
                Leaf(),
            ],
        )
    )
    assert renderText(container) == ["outer", "inner", "outer"]


def test_provider_value_change_rerenders_consumers() -> None:
    Theme = createContext("dark")
    renders = 0

    @component
    def Leaf() -> Element:
        nonlocal renders
        renders += 1
        return Text(children=[useContext(Theme)])

    @component
    def App() -> Element:
        value, setValue = useState("dark")
        return View(
            children=[
                Theme.Provider(value=value, children=[Leaf()]),
                Text(testID="toggle", onPress=lambda: setValue("light"), children=["toggle"]),
            ]
        )

    root, container = makeRoot()
    root.render(App())
    assert renderText(container) == ["dark", "toggle"]
    renders = 0

    with root.batch():
        toggle = container.children[0]
        assert isinstance(toggle, Node)
        handler = toggle.children[1]
        assert isinstance(handler, Node)
        onPress = handler.props["onPress"]
        assert callable(onPress)
        onPress()

    assert renderText(container) == ["light", "toggle"]
    assert renders == 1


def test_multiple_contexts_are_independent() -> None:
    Theme = createContext("dark")
    Locale = createContext("en")

    @component
    def Leaf() -> Element:
        return Text(children=[f"{useContext(Theme)}:{useContext(Locale)}"])

    root, container = makeRoot()
    root.render(
        Theme.Provider(
            value="light",
            children=[Locale.Provider(value="fr", children=[Leaf()])],
        )
    )
    assert renderText(container) == ["light:fr"]


def test_provider_without_children_is_allowed() -> None:
    Theme = createContext("dark")
    root, container = makeRoot()
    root.render(Theme.Provider(value="light", children=[]))
    assert toDict(container)["children"] == []


def test_context_is_reachable_through_component_boundaries() -> None:
    Theme = createContext("dark")

    @component
    def Middle() -> Element:
        return View(children=[Leaf()])

    @component
    def Leaf() -> Element:
        return Text(children=[useContext(Theme)])

    root, container = makeRoot()
    root.render(Theme.Provider(value="light", children=[Middle()]))
    assert renderText(container) == ["light"]


def test_use_context_outside_a_component_raises() -> None:
    Theme = createContext("dark")
    with pytest.raises(RuntimeError, match="hooks"):
        useContext(Theme)


def test_context_survives_consumer_state_updates() -> None:
    Theme = createContext("dark")
    setters: list[Callable[[Any], None]] = []

    @component
    def Counter() -> Element:
        count, setCount = useState(0)
        setters.append(setCount)
        return Text(children=[f"{useContext(Theme)}:{count}"])

    root, container = makeRoot()
    root.render(Theme.Provider(value="light", children=[Counter()]))
    setters[0](1)
    assert renderText(container) == ["light:1"]
