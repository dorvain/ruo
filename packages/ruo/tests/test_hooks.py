"""Tests for the core hooks and their React-like semantics."""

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
    useCallback,
    useEffect,
    useMemo,
    useReducer,
    useRef,
    useState,
)
from ruo_test import HeadlessBackend, Node, toDict


def makeRoot() -> tuple[Root, Node]:
    backend = HeadlessBackend()
    container = backend.createRoot()
    return Root(backend, container), container


def test_use_ref_keeps_identity_across_renders() -> None:
    refs: list[Any] = []
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        count, setCount = useState(0)
        ref = useRef(10)
        refs.append(ref)
        setters.append(setCount)
        return Text(children=[f"{count}:{ref.current}"])

    root, container = makeRoot()
    root.render(App())
    setters[0](1)
    assert refs[0] is refs[1]
    assert refs[0].current == 10
    assert toDict(container)["children"][0]["children"] == ["1:10"]


def test_use_ref_mutation_does_not_trigger_render() -> None:
    renders = 0
    holder: list[Any] = []

    @component
    def App() -> Element:
        nonlocal renders
        renders += 1
        ref = useRef(0)
        holder.append(ref)
        return Text(children=[str(ref.current)])

    root, _ = makeRoot()
    root.render(App())
    holder[0].current = 99
    assert renders == 1


def test_use_memo_recomputes_only_when_deps_change() -> None:
    computations: list[int] = []
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        value, setValue = useState(1)
        setters.append(setValue)

        def compute() -> int:
            computations.append(value)
            return value * 2

        doubled = useMemo(compute, [value])
        return Text(children=[str(doubled)])

    root, container = makeRoot()
    root.render(App())
    assert computations == [1]
    assert toDict(container)["children"][0]["children"] == ["2"]

    # An unrelated re-render with the same dep must reuse the memoized value.
    setters[0](lambda _: 1)
    assert computations == [1]

    setters[0](2)
    assert computations == [1, 2]
    assert toDict(container)["children"][0]["children"] == ["4"]


def test_use_callback_identity_follows_deps() -> None:
    callbacks: list[Callable[[], int]] = []
    setters: list[Callable[[Any], None]] = []
    ticks: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        value, setValue = useState(1)
        tick, setTick = useState(0)
        setters.append(setValue)
        ticks.append(setTick)
        cb = useCallback(lambda: value, [value])
        callbacks.append(cb)
        return Text(children=[str(tick)])

    root, _ = makeRoot()
    root.render(App())
    ticks[0](1)
    assert callbacks[0] is callbacks[1]

    setters[0](2)
    assert callbacks[1] is not callbacks[2]
    assert callbacks[2]() == 2


def test_use_reducer_dispatches_and_updates() -> None:
    dispatches: list[Callable[[str], None]] = []

    def reducer(state: int, action: str) -> int:
        return state + 1 if action == "inc" else state

    @component
    def App() -> Element:
        state, dispatch = useReducer(reducer, 0)
        dispatches.append(dispatch)
        return Text(children=[str(state)])

    root, container = makeRoot()
    root.render(App())
    dispatches[0]("inc")
    dispatches[0]("inc")
    assert toDict(container)["children"][0]["children"] == ["2"]


def test_use_reducer_lazy_init_runs_once() -> None:
    init_calls = 0

    def init(value: int) -> int:
        nonlocal init_calls
        init_calls += 1
        return value * 10

    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        state, dispatch = useReducer(lambda s, _a: s, 2, init)
        setters.append(dispatch)
        return Text(children=[str(state)])

    root, container = makeRoot()
    root.render(App())
    setters[0](None)
    assert init_calls == 1
    assert toDict(container)["children"][0]["children"] == ["20"]


def test_setter_identity_is_stable_across_renders() -> None:
    setters: list[Callable[[Any], None]] = []
    effect_runs = 0

    @component
    def App() -> Element:
        nonlocal effect_runs
        value, setValue = useState(0)
        setters.append(setValue)

        def effect() -> None:
            nonlocal effect_runs
            effect_runs += 1

        useEffect(effect, [setValue])
        return Text(children=[str(value)])

    root, _ = makeRoot()
    root.render(App())
    setters[0](1)
    assert len(setters) == 2
    assert setters[0] is setters[1]
    assert effect_runs == 1


def test_use_state_lazy_initializer_runs_once() -> None:
    calls = 0
    setters: list[Callable[[Any], None]] = []

    def init() -> int:
        nonlocal calls
        calls += 1
        return 42

    @component
    def App() -> Element:
        value, setValue = useState(init)
        setters.append(setValue)
        return Text(children=[str(value)])

    root, container = makeRoot()
    root.render(App())
    assert calls == 1
    assert toDict(container)["children"][0]["children"] == ["42"]

    setters[0](7)
    assert calls == 1
    assert toDict(container)["children"][0]["children"] == ["7"]


def test_functional_state_update() -> None:
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        count, setCount = useState(0)
        setters.append(setCount)
        return Text(children=[str(count)])

    root, container = makeRoot()
    root.render(App())
    setters[0](lambda previous: previous + 1)
    setters[0](lambda previous: previous + 1)
    assert toDict(container)["children"][0]["children"] == ["2"]


def test_batch_collapses_updates_into_one_render() -> None:
    renders = 0
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        nonlocal renders
        renders += 1
        a, setA = useState(0)
        b, setB = useState(0)
        setters.extend([setA, setB])
        return Text(children=[f"{a}-{b}"])

    root, container = makeRoot()
    root.render(App())
    assert renders == 1

    with root.batch():
        setters[0](1)
        setters[1](2)
        assert renders == 1

    assert renders == 2
    assert toDict(container)["children"][0]["children"] == ["1-2"]


def test_nested_batch_flushes_once_at_the_end() -> None:
    renders = 0
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        nonlocal renders
        renders += 1
        count, setCount = useState(0)
        setters.append(setCount)
        return Text(children=[str(count)])

    root, container = makeRoot()
    root.render(App())

    with root.batch():
        with root.batch():
            setters[0](1)
        assert renders == 1
        setters[0](2)

    assert renders == 2
    assert toDict(container)["children"][0]["children"] == ["2"]


def test_set_state_after_unmount_is_ignored() -> None:
    setters: list[Callable[[Any], None]] = []

    @component
    def Counter() -> Element:
        count, setCount = useState(0)
        setters.append(setCount)
        return Text(children=[str(count)])

    root, container = makeRoot()
    root.render(Counter())
    root.render(Text(children=["other"]))
    setters[0](5)
    assert toDict(container)["children"] == [{"kind": "Text", "props": {}, "children": ["other"]}]


def test_hook_count_mismatch_raises() -> None:
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        count, setCount = useState(0)
        setters.append(setCount)
        if count > 0:
            useRef(0)
        return Text(children=[str(count)])

    root, _ = makeRoot()
    root.render(App())
    with pytest.raises(RuntimeError, match="hook"):
        setters[0](1)


def test_fewer_hooks_than_expected_raises() -> None:
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        value, setValue = useState(0)
        setters.append(setValue)
        if value == 0:
            useRef(0)
        return Text(children=[str(value)])

    root, _ = makeRoot()
    root.render(App())
    with pytest.raises(RuntimeError, match="hook"):
        setters[0](1)


def test_render_none_unmounts_tree_and_runs_cleanup() -> None:
    cleaned: list[str] = []

    @component
    def App() -> Element:
        def effect() -> Callable[[], None]:
            return lambda: cleaned.append("cleanup")

        useEffect(effect, [])
        return View(children=[Text(children=["hi"])])

    root, container = makeRoot()
    root.render(App())
    assert toDict(container)["children"] != []

    root.render(None)
    assert toDict(container)["children"] == []
    assert cleaned == ["cleanup"]


def test_unmount_continues_after_a_cleanup_error() -> None:
    cleaned: list[str] = []

    @component
    def Bad() -> Element:
        def effect() -> Callable[[], None]:
            def cleanup() -> None:
                raise RuntimeError("cleanup boom")

            return cleanup

        useEffect(effect, [])
        return View(children=[Text(children=["bad"])])

    @component
    def Good() -> Element:
        def effect() -> Callable[[], None]:
            return lambda: cleaned.append("good")

        useEffect(effect, [])
        return View(children=[Text(children=["good"])])

    root, container = makeRoot()
    root.render(View(children=[Bad(), Good()]))
    with pytest.raises(RuntimeError, match="cleanup boom"):
        root.render(None)
    assert cleaned == ["good"]
    assert toDict(container)["children"] == []

    root.render(View(children=[Text(children=["fresh"])]))
    assert toDict(container)["children"][0]["children"][0]["children"] == ["fresh"]


def test_duplicate_keys_raise() -> None:
    root, _ = makeRoot()
    with pytest.raises(ValueError, match="duplicate key"):
        root.render(View(children=[Text(children=["a"], key="x"), Text(children=["b"], key="x")]))


def test_component_returning_none_renders_nothing() -> None:
    @component
    def Empty() -> None:
        return None

    root, container = makeRoot()
    root.render(View(children=[Empty()]))
    assert toDict(container)["children"][0]["children"] == []


def test_too_many_rerenders_raises() -> None:

    @component
    def Loop() -> Element:
        value, setValue = useState(0)
        if value < 1000:
            setValue(value + 1)
        return Text(children=[str(value)])

    root, _ = makeRoot()
    with pytest.raises(RuntimeError, match="too many re-renders"):
        root.render(Loop())


def test_new_equal_object_dependency_reruns_the_effect() -> None:
    runs: list[dict[str, int]] = []
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        tick, setTick = useState(0)
        setters.append(setTick)
        payload = {"value": 1}

        def effect() -> None:
            runs.append(payload)

        useEffect(effect, [payload])
        return Text(children=[f"{tick}:{payload['value']}"])

    root, _ = makeRoot()
    root.render(App())
    assert len(runs) == 1

    setters[0](1)
    assert len(runs) == 2


def test_nan_dependency_is_considered_unchanged() -> None:
    runs = 0
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        tick, setTick = useState(0)
        setters.append(setTick)

        def effect() -> None:
            nonlocal runs
            runs += 1

        useEffect(effect, [float("nan")])
        return Text(children=[str(tick)])

    root, _ = makeRoot()
    root.render(App())
    setters[0](1)
    assert runs == 1


def test_bool_and_int_dependencies_are_different() -> None:
    runs = 0
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        value, setValue = useState(True)
        setters.append(setValue)

        def effect() -> None:
            nonlocal runs
            runs += 1

        useEffect(effect, [value])
        return Text(children=[str(value)])

    root, _ = makeRoot()
    root.render(App())
    setters[0](1)
    assert runs == 2


def test_negative_zero_dependency_reruns_the_effect() -> None:
    runs = 0
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        value, setValue = useState(0.0)
        setters.append(setValue)

        def effect() -> None:
            nonlocal runs
            runs += 1

        useEffect(effect, [value])
        return Text(children=[str(value)])

    root, _ = makeRoot()
    root.render(App())
    setters[0](-0.0)
    assert runs == 2


def test_setting_the_same_state_value_skips_a_render() -> None:
    renders = 0
    setters: list[Callable[[Any], None]] = []

    @component
    def App() -> Element:
        nonlocal renders
        renders += 1
        count, setCount = useState(0)
        setters.append(setCount)
        return Text(children=[str(count)])

    root, _ = makeRoot()
    root.render(App())
    assert renders == 1

    setters[0](0)
    setters[0](lambda previous: previous)
    assert renders == 1


def test_dispatch_returning_the_same_state_skips_a_render() -> None:
    renders = 0
    dispatches: list[Callable[[str], None]] = []

    @component
    def App() -> Element:
        nonlocal renders
        renders += 1
        state, dispatch = useReducer(lambda current, action: current, 0)
        dispatches.append(dispatch)
        return Text(children=[str(state)])

    root, _ = makeRoot()
    root.render(App())
    dispatches[0]("noop")
    assert renders == 1


def test_render_phase_update_runs_an_effect_once_with_the_final_deps() -> None:
    runs: list[int] = []

    @component
    def App() -> Element:
        count, setCount = useState(0)
        if count == 0:
            setCount(1)

        def effect() -> None:
            runs.append(count)

        useEffect(effect, [count])
        return Text(children=[str(count)])

    root, container = makeRoot()
    root.render(App())
    assert toDict(container)["children"][0]["children"] == ["1"]
    assert runs == [1]


def test_mount_effects_run_in_tree_post_order() -> None:
    order: list[str] = []

    @component
    def Parent() -> Element:
        def effect() -> None:
            order.append("parent")

        useEffect(effect, [])
        return View(children=[Child(name="first"), Branch()])

    @component
    def Branch() -> Element:
        def effect() -> None:
            order.append("branch")

        useEffect(effect, [])
        return View(children=[Child(name="nested")])

    @component
    def Child(name: str) -> Element:
        def effect() -> None:
            order.append(name)

        useEffect(effect, [])
        return Text(children=[name])

    root, _ = makeRoot()
    root.render(Parent())
    assert order == ["first", "nested", "branch", "parent"]


def test_update_effects_run_all_cleanups_before_new_setups() -> None:
    order: list[str] = []
    setters: list[Callable[[Any], None]] = []

    def effect(name: str, value: int) -> Callable[[], None]:
        order.append(f"{name}:{value}")

        def cleanup() -> None:
            order.append(f"cleanup-{name}:{value}")

        return cleanup

    @component
    def Parent(value: int) -> Element:
        useEffect(lambda: effect("parent", value), [value])
        return View(children=[Child(value=value)])

    @component
    def Child(value: int) -> Element:
        useEffect(lambda: effect("child", value), [value])
        return Text(children=[str(value)])

    @component
    def App() -> Element:
        value, setValue = useState(1)
        setters.append(setValue)
        return Parent(value=value)

    root, _ = makeRoot()
    root.render(App())
    assert order == ["child:1", "parent:1"]

    order.clear()
    setters[0](2)
    assert order == ["cleanup-child:1", "cleanup-parent:1", "child:2", "parent:2"]
