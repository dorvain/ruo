"""Tests for router navigation state."""

from __future__ import annotations

from pathlib import Path

import pytest

from ruo_router import Router, RouterState, scanRoutes


def write(base: Path, relative: str, body: str = "default = None\n") -> Path:
    path = base / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


def makeRouter(tmp_path: Path, initial: str = "/") -> Router:
    write(tmp_path, "_layout.py")
    write(tmp_path, "index.py")
    write(tmp_path, "about.py")
    write(tmp_path, "users/[id].py")
    return Router(scanRoutes(tmp_path), initial=initial)


def test_router_starts_on_the_initial_route(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    state = router.current
    assert isinstance(state, RouterState)
    assert state.pathname == "/"
    assert state.match is not None
    assert state.match.route.pattern == "/"
    assert not state.canGoBack
    assert router.canGoBack is False


def test_router_supports_deep_linking_on_start(tmp_path: Path) -> None:
    router = makeRouter(tmp_path, initial="/users/9?tab=info")
    state = router.current
    assert state.pathname == "/users/9"
    assert state.params == {"id": "9", "tab": "info"}
    assert state.match is not None
    assert state.match.route.pattern == "/users/[id]"
    assert router.history == ("/users/9?tab=info",)


def test_push_appends_history_and_updates_state(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    router.push("/about")
    assert router.current.pathname == "/about"
    assert router.current.canGoBack
    assert router.history == ("/", "/about")

    router.push("/users/1")
    assert router.current.params == {"id": "1"}
    assert list(router.history) == ["/", "/about", "/users/1"]


def test_replace_keeps_history_length(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    router.push("/about")
    router.replace("/users/2")
    assert router.current.pathname == "/users/2"
    assert router.history == ("/", "/users/2")


def test_back_pops_history(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    router.push("/about")
    router.push("/users/3")
    router.back()
    assert router.current.pathname == "/about"
    assert router.history == ("/", "/about")
    router.back()
    assert router.current.pathname == "/"
    assert not router.canGoBack


def test_back_on_root_is_a_no_op(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    router.back()
    assert router.history == ("/",)
    assert router.current.pathname == "/"


def test_unknown_path_sets_match_to_none(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    router.push("/missing?x=1")
    state = router.current
    assert state.match is None
    assert state.pathname == "/missing"
    assert state.params == {"x": "1"}


def test_subscribers_are_notified_on_navigation(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    calls: list[str] = []

    def listener() -> None:
        calls.append(router.current.pathname)

    unsubscribe = router.subscribe(listener)
    router.push("/about")
    router.replace("/users/5")
    router.back()
    assert calls == ["/about", "/users/5", "/"]
    unsubscribe()
    router.push("/about")
    assert calls == ["/about", "/users/5", "/"]


def test_unsubscribe_is_idempotent(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    calls: list[int] = []
    unsubscribe = router.subscribe(lambda: calls.append(1))
    unsubscribe()
    unsubscribe()
    router.push("/about")
    assert calls == []


def test_push_to_same_path_still_appends(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    router.push("/about")
    router.push("/about")
    assert router.history == ("/", "/about", "/about")


def test_state_snapshot_is_immutable(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    before = router.current
    router.push("/about")
    assert before.pathname == "/"
    assert router.current is not before


def test_state_params_are_immutable(tmp_path: Path) -> None:
    router = makeRouter(tmp_path, initial="/users/9")
    with pytest.raises(TypeError):
        router.current.params["id"] = "tampered"  # type: ignore[index]
    assert router.current.params == {"id": "9"}


def test_a_failing_listener_does_not_block_the_others(tmp_path: Path) -> None:
    router = makeRouter(tmp_path)
    calls: list[str] = []

    def broken() -> None:
        calls.append("broken")
        raise RuntimeError("listener failed")

    router.subscribe(broken)
    router.subscribe(lambda: calls.append("after"))

    with pytest.raises(RuntimeError, match="listener failed"):
        router.push("/about")
    assert router.current.pathname == "/about"
    assert calls == ["broken", "after"]
