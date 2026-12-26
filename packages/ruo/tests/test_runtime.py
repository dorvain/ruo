"""Tests for the reconciler, hooks and root scheduler."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from ruo import Element, Root, Text, View, component, useEffect, useState
from ruo_test import HeadlessBackend, Node, toDict


def makeRoot() -> tuple[Root, Node]:
    backend = HeadlessBackend()
    container = backend.createRoot()
    return Root(backend, container), container


def test_mount_update_and_unmount() -> None:
    root, container = makeRoot()
    root.render(View(children=[Text(children=["Hello"])]))
    assert toDict(container) == {
        "kind": "root",
        "props": {},
        "children": [
            {
                "kind": "View",
                "props": {},
                "children": [{"kind": "Text", "props": {}, "children": ["Hello"]}],
            }
        ],
    }

    root.render(View(children=[Text(children=["World"])]))
    assert toDict(container)["children"][0]["children"][0]["children"] == ["World"]

    root.render(Text(children=["done"]))
    assert toDict(container) == {
        "kind": "root",
        "props": {},
        "children": [{"kind": "Text", "props": {}, "children": ["done"]}],
    }


def test_append_and_remove_children() -> None:
    root, container = makeRoot()
    root.render(View(children=[Text(children=["a"])]))
    root.render(View(children=[Text(children=["a"]), Text(children=["b"])]))
    assert toDict(container)["children"][0]["children"] == [
        {"kind": "Text", "props": {}, "children": ["a"]},
        {"kind": "Text", "props": {}, "children": ["b"]},
    ]

    root.render(View(children=[Text(children=["b"])]))
    assert toDict(container)["children"][0]["children"] == [
        {"kind": "Text", "props": {}, "children": ["b"]},
    ]


def test_keyed_reorder() -> None:
    root, container = makeRoot()
    root.render(View(children=[Text(children=["a"], key="a"), Text(children=["b"], key="b")]))
    root.render(View(children=[Text(children=["b"], key="b"), Text(children=["a"], key="a")]))
    texts = [child["children"][0] for child in toDict(container)["children"][0]["children"]]
    assert texts == ["b", "a"]


def test_key_is_not_forwarded_to_the_backend() -> None:
    root, container = makeRoot()
    root.render(View(children=[Text(children=["a"], key="a")]))
    assert toDict(container)["children"][0]["children"][0]["props"] == {}


def test_state_re_renders() -> None:
    setter: list[Callable[[int], None]] = []

    @component
    def Counter() -> Element:
        count, setCount = useState(0)
        setter.append(setCount)
        return Text(children=[f"count: {count}"])

    root, container = makeRoot()
    root.render(Counter())
    assert toDict(container)["children"][0]["children"] == ["count: 0"]

    setter[0](1)
    assert toDict(container)["children"][0]["children"] == ["count: 1"]


def test_effect_runs_after_commit_and_cleans_up() -> None:
    events: list[tuple[str, int]] = []
    setter: list[Callable[[int], None]] = []

    @component
    def App() -> Element:
        count, setCount = useState(0)
        setter.append(setCount)

        def effect() -> Callable[[], None]:
            events.append(("effect", count))

            def cleanup() -> None:
                events.append(("cleanup", count))

            return cleanup

        useEffect(effect, [count])
        return Text(children=[str(count)])

    root, _ = makeRoot()
    root.render(App())
    assert events == [("effect", 0)]

    setter[0](1)
    assert events == [("effect", 0), ("cleanup", 0), ("effect", 1)]

    root.render(Text(children=["other"]))
    assert events[-1] == ("cleanup", 1)


def test_text_must_be_inside_text() -> None:
    root, _ = makeRoot()
    with pytest.raises(TypeError, match="inside <Text>"):
        root.render(View(children=["oops"]))


def test_dict_children_are_rejected_instead_of_flattened() -> None:
    with pytest.raises(TypeError, match="invalid child"):
        View(children=[{"id": 1}])


def test_hooks_require_a_component() -> None:
    with pytest.raises(RuntimeError, match="inside a component"):
        useState(0)
