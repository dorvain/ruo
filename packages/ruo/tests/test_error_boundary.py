"""Tests for error boundaries."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from ruo import Element, ErrorBoundary, Text, View, component, useEffect, useState
from ruo_test import nodeText, render


@component
def Boom() -> Element:
    raise ValueError("boom")


def text(value: str) -> Element:
    return Text(children=[value])


def test_boundary_renders_fallback_when_child_raises() -> None:
    errors: list[BaseException] = []
    result = render(
        View(
            children=[
                text("before"),
                ErrorBoundary(
                    fallback=lambda error: text(f"caught: {error}"),
                    onError=errors.append,
                    children=[Boom()],
                ),
                text("after"),
            ]
        )
    )
    assert nodeText(result.getByText("caught: boom")) == "caught: boom"
    assert result.getByText("before")
    assert result.getByText("after")
    assert len(errors) == 1
    assert isinstance(errors[0], ValueError)
    assert str(errors[0]) == "boom"


def test_boundary_accepts_a_static_fallback_element() -> None:
    result = render(View(children=[ErrorBoundary(fallback=text("oops"), children=[Boom()])]))
    assert nodeText(result.getByText("oops")) == "oops"


def test_boundary_renders_children_and_skips_on_error_without_failures() -> None:
    errors: list[BaseException] = []
    result = render(
        ErrorBoundary(fallback=text("never"), onError=errors.append, children=[text("fine")])
    )
    assert nodeText(result.getByText("fine")) == "fine"
    assert result.queryByText("never") is None
    assert errors == []


def test_boundary_catches_text_outside_text() -> None:
    errors: list[BaseException] = []
    result = render(
        View(
            children=[
                ErrorBoundary(fallback=text("fallback"), onError=errors.append, children=["bare"])
            ]
        )
    )
    assert nodeText(result.getByText("fallback")) == "fallback"
    assert len(errors) == 1
    assert isinstance(errors[0], TypeError)


def test_boundary_catches_errors_that_appear_on_update() -> None:
    @component
    def Maybe(explode: bool) -> Element:
        if explode:
            raise RuntimeError("later")
        return text("healthy")

    @component
    def App() -> Element:
        explode, setExplode = useState(False)
        return View(
            children=[
                View(testID="toggle", onPress=lambda: setExplode(True)),
                ErrorBoundary(fallback=text("broken"), children=[Maybe(explode=explode)]),
            ]
        )

    result = render(App())
    assert nodeText(result.getByText("healthy")) == "healthy"
    result.fireEvent(result.getByTestID("toggle"), "press")
    assert nodeText(result.getByText("broken")) == "broken"
    assert result.queryByText("healthy") is None


def test_boundary_removes_partially_mounted_children_on_failure() -> None:
    errors: list[BaseException] = []
    result = render(
        View(
            children=[
                ErrorBoundary(
                    fallback=text("recovered"),
                    onError=errors.append,
                    children=[text("first"), Boom(), text("third")],
                )
            ]
        )
    )
    assert result.queryByText("first") is None
    assert result.queryByText("third") is None
    assert nodeText(result.getByText("recovered")) == "recovered"
    view = result.getByKind("View")
    assert len(view.children) == 1


def test_boundary_removes_old_children_and_partial_update_before_fallback() -> None:
    @component
    def Maybe(explode: bool) -> Element:
        if explode:
            raise ValueError("nope")
        return text("old")

    @component
    def App() -> Element:
        explode, setExplode = useState(False)
        return View(
            children=[
                View(testID="toggle", onPress=lambda: setExplode(True)),
                ErrorBoundary(
                    fallback=text("fallback"),
                    children=[Maybe(explode=explode)]
                    if not explode
                    else [text("new"), Maybe(explode=True)],
                ),
            ]
        )

    result = render(App())
    assert nodeText(result.getByText("old")) == "old"
    result.fireEvent(result.getByTestID("toggle"), "press")
    assert result.queryByText("old") is None
    assert result.queryByText("new") is None
    assert nodeText(result.getByText("fallback")) == "fallback"


def test_boundary_resets_when_reset_keys_change() -> None:
    @component
    def Maybe(broken: bool) -> Element:
        if broken:
            raise ValueError("broken")
        return text("ok")

    @component
    def App() -> Element:
        broken, setBroken = useState(True)
        return View(
            children=[
                View(testID="fix", onPress=lambda: setBroken(False)),
                ErrorBoundary(
                    fallback=text("fallback"),
                    resetKeys=(broken,),
                    children=[Maybe(broken=broken)],
                ),
            ]
        )

    result = render(App())
    assert nodeText(result.getByText("fallback")) == "fallback"
    result.fireEvent(result.getByTestID("fix"), "press")
    assert nodeText(result.getByText("ok")) == "ok"
    assert result.queryByText("fallback") is None


def test_boundary_keeps_fallback_on_unrelated_updates() -> None:
    @component
    def Maybe(good: bool) -> Element:
        if not good:
            raise ValueError("bad")
        return text("good")

    @component
    def App() -> Element:
        good, setGood = useState(False)
        count, setCount = useState(0)
        return View(
            children=[
                View(testID="rerender", onPress=lambda: setCount(count + 1)),
                ErrorBoundary(
                    fallback=lambda _error: text(f"fallback {count}"),
                    resetKeys=(),
                    children=[Maybe(good=good)],
                ),
                View(testID="fix", onPress=lambda: setGood(True)),
            ]
        )

    result = render(App())
    assert nodeText(result.getByText("fallback 0")) == "fallback 0"
    result.fireEvent(result.getByTestID("rerender"), "press")
    assert nodeText(result.getByText("fallback 1")) == "fallback 1"
    assert result.queryByText("good") is None


def test_errors_in_fallback_propagate_to_the_outer_boundary() -> None:
    errors: list[BaseException] = []

    def badFallback(error: BaseException) -> Element:
        raise RuntimeError(f"inner fallback failed for {error}")

    result = render(
        View(
            children=[
                ErrorBoundary(
                    fallback=lambda error: text(f"outer: {error}"),
                    onError=errors.append,
                    children=[
                        ErrorBoundary(fallback=badFallback, children=[Boom()]),
                    ],
                )
            ]
        )
    )
    assert nodeText(result.getByText("outer: inner fallback failed for boom")) == (
        "outer: inner fallback failed for boom"
    )
    messages = [str(error) for error in errors]
    assert messages == ["inner fallback failed for boom"]


def test_effect_errors_are_caught_by_the_nearest_boundary() -> None:
    errors: list[BaseException] = []
    ran: list[str] = []

    @component
    def EffectBoom() -> Element:
        def effect() -> None:
            ran.append("effect")
            raise ValueError("effect boom")

        useEffect(effect, [])
        return text("mounted")

    result = render(
        View(
            children=[
                ErrorBoundary(
                    fallback=lambda error: text(f"caught: {error}"),
                    onError=errors.append,
                    children=[EffectBoom()],
                )
            ]
        )
    )
    assert nodeText(result.getByText("caught: effect boom")) == "caught: effect boom"
    assert result.queryByText("mounted") is None
    assert ran == ["effect"]
    assert [str(error) for error in errors] == ["effect boom"]


def test_effect_cleanup_errors_are_caught_and_not_retried_on_unmount() -> None:
    calls: list[int] = []

    @component
    def Bad(value: int) -> Element:
        def effect() -> Callable[[], None]:
            def cleanup() -> None:
                calls.append(value)
                raise RuntimeError("cleanup failed")

            return cleanup

        useEffect(effect, [value])
        return text(f"v{value}")

    result = render(ErrorBoundary(fallback=text("fallback"), children=[Bad(value=1)]))
    assert nodeText(result.getByText("v1")) == "v1"

    result.rerender(ErrorBoundary(fallback=text("fallback"), children=[Bad(value=2)]))
    assert result.queryByText("v2") is None
    assert nodeText(result.getByText("fallback")) == "fallback"
    assert calls == [1]


def test_pending_effects_of_a_failed_render_never_run() -> None:
    ran: list[str] = []

    @component
    def PendingBoom() -> Element:
        def effect() -> None:
            ran.append("effect")

        useEffect(effect, [])
        raise ValueError("render failed")

    result = render(
        View(
            children=[
                ErrorBoundary(fallback=text("fallback"), children=[PendingBoom()]),
            ]
        )
    )
    assert nodeText(result.getByText("fallback")) == "fallback"
    assert ran == []


def test_unmounting_a_failed_subtree_runs_effect_cleanups() -> None:
    events: list[str] = []

    @component
    def Fragile(explode: bool) -> Element:
        def effect() -> Callable[[], None]:
            events.append("mount")

            def cleanup() -> None:
                events.append("cleanup")

            return cleanup

        useEffect(effect, [])
        if explode:
            raise ValueError("boom")
        return text("fine")

    @component
    def App() -> Element:
        explode, setExplode = useState(False)
        return View(
            children=[
                View(testID="toggle", onPress=lambda: setExplode(True)),
                ErrorBoundary(fallback=text("fallback"), children=[Fragile(explode=explode)]),
            ]
        )

    result = render(App())
    assert events == ["mount"]
    result.fireEvent(result.getByTestID("toggle"), "press")
    assert events == ["mount", "cleanup"]
    assert nodeText(result.getByText("fallback")) == "fallback"


def test_event_handler_errors_are_not_caught_by_boundaries() -> None:
    @component
    def PressBomb() -> Element:
        def onPress() -> None:
            raise ValueError("press")

        return View(testID="press", onPress=onPress)

    result = render(
        View(children=[ErrorBoundary(fallback=text("fallback"), children=[PressBomb()])])
    )
    with pytest.raises(ValueError, match="press"):
        result.fireEvent(result.getByTestID("press"), "press")
    assert result.getByTestID("press")
    assert result.queryByText("fallback") is None


def test_uncaught_errors_propagate_without_a_boundary() -> None:
    with pytest.raises(ValueError, match="boom"):
        render(View(children=[Boom()]))


def test_siblings_outside_the_boundary_keep_updating_after_an_error() -> None:
    @component
    def Counter() -> Element:
        count, setCount = useState(0)
        return View(
            testID="counter",
            onPress=lambda: setCount(count + 1),
            children=[text(f"count {count}")],
        )

    result = render(
        View(children=[Counter(), ErrorBoundary(fallback=text("fallback"), children=[Boom()])])
    )
    assert nodeText(result.getByText("fallback")) == "fallback"
    result.fireEvent(result.getByTestID("counter"), "press")
    assert nodeText(result.getByText("count 1")) == "count 1"


def test_boundary_still_shows_fallback_when_failed_children_cleanup_raises() -> None:
    events: list[str] = []

    @component
    def Fragile(explode: bool) -> Element:
        def effect() -> Callable[[], None]:
            events.append("mount fragile")

            def cleanup() -> None:
                events.append("cleanup fragile")
                raise RuntimeError("cleanup failed")

            return cleanup

        useEffect(effect, [])
        if explode:
            raise ValueError("render failed")
        return text("fragile")

    @component
    def Sibling() -> Element:
        def effect() -> Callable[[], None]:
            events.append("mount sibling")

            def cleanup() -> None:
                events.append("cleanup sibling")

            return cleanup

        useEffect(effect, [])
        return text("sibling")

    @component
    def App() -> Element:
        explode, setExplode = useState(False)
        return View(
            children=[
                View(testID="break", onPress=lambda: setExplode(True)),
                ErrorBoundary(
                    fallback=lambda error: text(f"fallback: {error}"),
                    children=[Fragile(explode=explode), Sibling()],
                ),
            ]
        )

    result = render(App())
    result.fireEvent(result.getByTestID("break"), "press")
    assert nodeText(result.getByText("fallback: render failed")) == "fallback: render failed"
    assert events == [
        "mount fragile",
        "mount sibling",
        "cleanup fragile",
        "cleanup sibling",
    ]


def test_partial_update_cleanup_errors_do_not_replace_the_render_error() -> None:
    events: list[str] = []

    @component
    def Updating() -> Element:
        def effect() -> Callable[[], None]:
            def cleanup() -> None:
                events.append("cleanup")
                raise RuntimeError("cleanup failed")

            return cleanup

        useEffect(effect, [])
        return text("updating")

    @component
    def Fragile(explode: bool) -> Element:
        if explode:
            raise ValueError("render failed")
        return text("fragile")

    @component
    def App() -> Element:
        explode, setExplode = useState(False)
        return View(
            children=[
                View(testID="break", onPress=lambda: setExplode(True)),
                ErrorBoundary(
                    fallback=lambda error: text(f"fallback: {error}"),
                    children=[Updating(), Fragile(explode=explode)],
                ),
            ]
        )

    result = render(App())
    result.fireEvent(result.getByTestID("break"), "press")
    assert nodeText(result.getByText("fallback: render failed")) == "fallback: render failed"
    assert events == ["cleanup"]


def test_effect_error_handler_failures_propagate_to_the_outer_boundary() -> None:
    errors: list[str] = []

    def badOnError(error: BaseException) -> None:
        errors.append(str(error))
        raise RuntimeError(f"handler failed: {error}")

    @component
    def EffectBoom() -> Element:
        def effect() -> None:
            raise ValueError("effect boom")

        useEffect(effect, [])
        return text("mounted")

    result = render(
        View(
            children=[
                ErrorBoundary(
                    fallback=lambda error: text(f"outer: {error}"),
                    onError=lambda error: errors.append(str(error)),
                    children=[
                        ErrorBoundary(
                            fallback=text("inner fallback"),
                            onError=badOnError,
                            children=[EffectBoom()],
                        )
                    ],
                )
            ]
        )
    )
    assert nodeText(result.getByText("outer: handler failed: effect boom")) == (
        "outer: handler failed: effect boom"
    )
    assert errors == ["effect boom", "handler failed: effect boom"]


def test_nested_boundaries_keep_the_inner_fallback_only() -> None:
    errors: list[BaseException] = []
    result = render(
        View(
            children=[
                ErrorBoundary(
                    fallback=text("outer"),
                    onError=errors.append,
                    children=[
                        ErrorBoundary(
                            fallback=text("inner"),
                            onError=errors.append,
                            children=[Boom()],
                        )
                    ],
                )
            ]
        )
    )
    assert nodeText(result.getByText("inner")) == "inner"
    assert result.queryByText("outer") is None
    assert [str(error) for error in errors] == ["boom"]
