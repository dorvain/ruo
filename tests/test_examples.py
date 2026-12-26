"""End-to-end tests that run every app under examples/ on the headless backend."""

from __future__ import annotations

import math
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from ruo.cli import main
from ruo.style import Style
from ruo_lang import install, uninstall
from ruo_router import Router, RouterProvider, createRouter, scanRoutes
from ruo_test import RenderResult, nodeText, render

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
EXAMPLE_DIRS: list[Path] = sorted(path for path in EXAMPLES.iterdir() if (path / "app").is_dir())
EXAMPLE_IDS = [path.name for path in EXAMPLE_DIRS]


def removeExampleModules(appDir: Path) -> None:
    """Drop modules loaded from *appDir* so examples cannot leak into each other."""
    resolved = appDir.resolve()
    for name, module in list(sys.modules.items()):
        origin = getattr(module, "__file__", None)
        if not isinstance(origin, str):
            continue
        try:
            path = Path(origin).resolve()
        except OSError:
            continue
        if path.is_relative_to(resolved):
            sys.modules.pop(name, None)


@contextmanager
def exampleEnvironment(appDir: Path) -> Iterator[None]:
    """Make *appDir* importable with JSX support, like ``ruo run`` does."""
    resolved = appDir.resolve()
    finder = install([resolved])
    added = str(resolved) not in sys.path
    if added:
        sys.path.insert(0, str(resolved))
    try:
        yield
    finally:
        if added:
            sys.path.remove(str(resolved))
        uninstall(finder)
        removeExampleModules(resolved)


@contextmanager
def openExample(appDir: Path, initial: str = "/") -> Iterator[tuple[RenderResult, Router]]:
    """Render the router app at *appDir* starting at *initial*."""
    with exampleEnvironment(appDir):
        router = createRouter(appDir, initial=initial)
        result = render(RouterProvider(router=router))
        try:
            yield result, router
        finally:
            result.unmount()


def styleOf(result: RenderResult, testID: str) -> Style:
    style: Any = result.getByTestID(testID).props.get("style")
    assert isinstance(style, Style)
    return style


def concretePath(pattern: str) -> str:
    if pattern == "/":
        return "/"
    parts: list[str] = []
    for segment in pattern.strip("/").split("/"):
        if segment.startswith("[...") and segment.endswith("]"):
            parts.extend(["deep", "nested", "path"])
        elif segment.startswith("[") and segment.endswith("]"):
            parts.append("1" if "id" in segment else "sample")
        else:
            parts.append(segment)
    return "/" + "/".join(parts)


EXAMPLE_ROUTES: list[Any] = [
    pytest.param(example / "app", route.pattern, id=f"{example.name}:{route.pattern}")
    for example in EXAMPLE_DIRS
    for route in scanRoutes(example / "app").routes
]


@pytest.mark.parametrize("example", EXAMPLE_DIRS, ids=EXAMPLE_IDS)
def test_every_example_exposes_an_index_route(example: Path) -> None:
    table = scanRoutes(example / "app")
    assert "/" in {route.pattern for route in table.routes}, f"{example.name} has no index route"


@pytest.mark.parametrize("example", EXAMPLE_DIRS, ids=EXAMPLE_IDS)
def test_every_example_renders_not_found(example: Path) -> None:
    with openExample(example / "app", "/does-not-exist") as (result, router):
        assert router.current.match is None
        assert result.container.children


@pytest.mark.parametrize("example", EXAMPLE_DIRS, ids=EXAMPLE_IDS)
def test_cli_routes_lists_example_routes(example: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["routes", str(example / "app")])
    captured = capsys.readouterr()
    assert code == 0
    assert captured.err == ""
    for route in scanRoutes(example / "app").routes:
        assert route.pattern in captured.out


@pytest.mark.parametrize(("appDir", "pattern"), EXAMPLE_ROUTES)
def test_every_example_route_renders_with_finite_frames(appDir: Path, pattern: str) -> None:
    with openExample(appDir, concretePath(pattern)) as (result, router):
        assert router.current.match is not None
        assert result.container.children
        framed = 0
        for node in result.findAll(lambda node: True):
            frame = node.frame
            if frame is None:
                continue
            framed += 1
            values = (frame.x, frame.y, frame.width, frame.height)
            assert all(math.isfinite(value) for value in values)
            assert frame.width >= 0
            assert frame.height >= 0
        assert framed > 0


# -- counter -----------------------------------------------------------------


def test_counter_increments_decrements_and_resets() -> None:
    with openExample(EXAMPLES / "counter" / "app") as (result, router):
        assert router.current.pathname == "/"
        assert nodeText(result.getByTestID("count")) == "0"
        result.fireEvent(result.getByTestID("increment"), "press")
        result.fireEvent(result.getByTestID("increment"), "press")
        assert nodeText(result.getByTestID("count")) == "2"
        result.fireEvent(result.getByTestID("decrement"), "press")
        assert nodeText(result.getByTestID("count")) == "1"
        result.fireEvent(result.getByTestID("reset"), "press")
        assert nodeText(result.getByTestID("count")) == "0"


# -- todo --------------------------------------------------------------------


def test_todo_adds_filters_toggles_and_removes() -> None:
    with openExample(EXAMPLES / "todo" / "app") as (result, _router):
        assert result.getByTestID("empty-state")
        for title in ("Write examples", "Run the tests"):
            result.fireEvent(result.getByTestID("new-todo"), "changeText", title)
            result.fireEvent(result.getByTestID("add-todo"), "press")
        assert result.getByTestID("new-todo").props["value"] == ""
        assert nodeText(result.getByTestID("title-1")) == "Write examples"
        assert nodeText(result.getByTestID("title-2")) == "Run the tests"
        assert nodeText(result.getByTestID("remaining")) == "2 tasks left"

        result.fireEvent(result.getByTestID("toggle-1"), "press")
        assert nodeText(result.getByTestID("remaining")) == "1 task left"
        assert nodeText(result.getByTestID("toggle-1")) == "[x]"

        result.fireEvent(result.getByTestID("filter-done"), "press")
        assert result.queryByTestID("todo-2") is None
        assert nodeText(result.getByTestID("title-1")) == "Write examples"

        result.fireEvent(result.getByTestID("filter-active"), "press")
        assert result.queryByTestID("todo-1") is None
        assert nodeText(result.getByTestID("title-2")) == "Run the tests"

        result.fireEvent(result.getByTestID("filter-all"), "press")
        result.fireEvent(result.getByTestID("remove-2"), "press")
        assert result.queryByTestID("todo-2") is None
        assert result.queryByTestID("todo-1") is not None
        assert nodeText(result.getByTestID("remaining")) == "0 tasks left"


def test_todo_ignores_blank_input() -> None:
    with openExample(EXAMPLES / "todo" / "app") as (result, _router):
        result.fireEvent(result.getByTestID("new-todo"), "changeText", "   ")
        result.fireEvent(result.getByTestID("add-todo"), "press")
        assert result.getByTestID("empty-state")
        assert result.queryByTestID("todo-1") is None


def test_todo_theme_toggle_switches_tokens() -> None:
    with openExample(EXAMPLES / "todo" / "app") as (result, _router):
        assert styleOf(result, "screen").backgroundColor == "#0B0C10"
        assert nodeText(result.getByTestID("theme-toggle")) == "Switch to light"
        result.fireEvent(result.getByTestID("theme-toggle"), "press")
        assert styleOf(result, "screen").backgroundColor == "#F7F8FA"
        assert nodeText(result.getByTestID("theme-toggle")) == "Switch to dark"
        result.fireEvent(result.getByTestID("theme-toggle"), "press")
        assert styleOf(result, "screen").backgroundColor == "#0B0C10"


# -- router tour -------------------------------------------------------------


def test_router_tour_links_navigate_between_routes() -> None:
    with openExample(EXAMPLES / "router-tour" / "app") as (result, router):
        assert result.getByTestID("home")
        assert result.getByTestID("tab-home")
        result.fireEvent(result.getByTestID("link-products"), "press")
        assert router.current.pathname == "/products"
        assert result.getByTestID("products")
        assert result.getByTestID("tab-products")
        result.fireEvent(result.getByTestID("product-link-2"), "press")
        assert router.current.pathname == "/products/2"
        assert "Nimbus Notebook" in nodeText(result.getByTestID("product-detail"))
        assert nodeText(result.getByTestID("segments")) == "products/2"
        assert result.queryByTestID("tab-home") is None
        result.fireEvent(result.getByTestID("go-back"), "press")
        assert router.current.pathname == "/products"
        assert result.getByTestID("products")


def test_router_tour_catch_all_route_decodes_slug() -> None:
    with openExample(EXAMPLES / "router-tour" / "app", "/docs/getting-started/install") as (
        result,
        router,
    ):
        assert router.current.pathname == "/docs/getting-started/install"
        assert nodeText(result.getByTestID("doc-slug")) == "Page: getting-started/install"
        assert nodeText(result.getByTestID("doc-segments")) == "3 segments"


def test_router_tour_redirect_replaces_history() -> None:
    with openExample(EXAMPLES / "router-tour" / "app", "/old-about") as (result, router):
        assert router.current.pathname == "/about"
        assert router.history == ("/about",)
        assert result.getByTestID("about")
        assert result.queryByTestID("not-found") is None


def test_router_tour_about_reports_history() -> None:
    with openExample(EXAMPLES / "router-tour" / "app") as (result, router):
        result.fireEvent(result.getByTestID("nav-about"), "press")
        assert router.current.pathname == "/about"
        assert nodeText(result.getByText("You are on /about.")) == "You are on /about."
        assert nodeText(result.getByTestID("history-depth")) == "History depth: 2"
        assert nodeText(result.getByTestID("can-go-back")) == "Can go back: True"
        result.fireEvent(result.getByTestID("go-home"), "press")
        assert router.current.pathname == "/"
        assert result.getByTestID("home")


def test_router_tour_not_found_links_home() -> None:
    with openExample(EXAMPLES / "router-tour" / "app", "/missing/page") as (result, router):
        assert result.getByTestID("not-found")
        message = "No route matches /missing/page."
        assert nodeText(result.getByText(message)) == message
        result.fireEvent(result.getByTestID("link-home"), "press")
        assert router.current.pathname == "/"
        assert result.getByTestID("home")


def test_router_tour_unknown_product_message() -> None:
    with openExample(EXAMPLES / "router-tour" / "app", "/products/999") as (result, _router):
        assert result.getByTestID("product-missing")
        message = "No product has id 999."
        assert nodeText(result.getByText(message)) == message


# -- showcase ----------------------------------------------------------------


def test_showcase_grid_lays_out_stat_cards_in_two_columns() -> None:
    with openExample(EXAMPLES / "showcase" / "app") as (result, _router):
        routes = result.getByTestID("stat-routes").frame
        components = result.getByTestID("stat-components").frame
        themes = result.getByTestID("stat-themes").frame
        backends = result.getByTestID("stat-backends").frame
        assert routes is not None
        assert components is not None
        assert themes is not None
        assert backends is not None
        assert routes.x < components.x
        assert math.isclose(routes.x, themes.x, abs_tol=0.01)
        assert math.isclose(components.x, backends.x, abs_tol=0.01)
        assert math.isclose(routes.y, components.y, abs_tol=0.01)
        assert themes.y > routes.y
        assert math.isclose(themes.y, backends.y, abs_tol=0.01)
        assert math.isclose(routes.width, components.width, abs_tol=0.01)
        assert math.isclose(routes.width, themes.width, abs_tol=0.01)


def test_showcase_disabled_button_is_dimmed() -> None:
    with openExample(EXAMPLES / "showcase" / "app") as (result, _router):
        assert styleOf(result, "button-disabled").opacity == 0.4
        assert "onPress" not in result.getByTestID("button-disabled").props


def test_showcase_text_field_updates_live_greeting() -> None:
    with openExample(EXAMPLES / "showcase" / "app") as (result, _router):
        assert nodeText(result.getByTestID("live-greeting")) == "Hello, stranger!"
        result.fireEvent(result.getByTestID("name-input"), "changeText", "Ada")
        assert result.getByTestID("name-input").props["value"] == "Ada"
        assert nodeText(result.getByTestID("live-greeting")) == "Hello, Ada!"


def test_showcase_context_provider_reaches_descendants() -> None:
    with openExample(EXAMPLES / "showcase" / "app") as (result, _router):
        greeting = "Provided through Context.Provider"
        assert nodeText(result.getByTestID("greeting")) == greeting


def test_showcase_nested_theme_provider_switches_tokens() -> None:
    with openExample(EXAMPLES / "showcase" / "app") as (result, _router):
        assert styleOf(result, "themed-card").backgroundColor == "#FFFFFF"
        assert styleOf(result, "themed-heading").color == "#111318"
        assert styleOf(result, "themed-button").backgroundColor == "#EEF0F5"
        result.fireEvent(result.getByTestID("toggle-preview"), "press")
        assert styleOf(result, "themed-card").backgroundColor == "#14161C"
        assert styleOf(result, "themed-heading").color == "#F2F3F7"
        assert styleOf(result, "themed-button").backgroundColor == "#1C1F27"


def test_showcase_error_boundary_falls_back_and_recovers() -> None:
    with openExample(EXAMPLES / "showcase" / "app") as (result, _router):
        assert nodeText(result.getByTestID("bomb-status")) == "All calm."
        result.fireEvent(result.getByTestID("arm"), "press")
        assert result.getByText("Caught: the bomb went off")
        assert result.queryByTestID("bomb-status") is None
        assert nodeText(result.getByTestID("error-count")) == "Errors caught: 1"
        result.fireEvent(result.getByTestID("recover"), "press")
        assert nodeText(result.getByTestID("bomb-status")) == "All calm."
        assert result.queryByTestID("bomb-fallback") is None
        assert nodeText(result.getByTestID("error-count")) == "Errors caught: 1"
