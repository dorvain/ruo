"""Integration tests for router rendering with the Ruo runtime."""

from __future__ import annotations

from pathlib import Path

import pytest

from ruo import Element, View, component
from ruo_router import (
    Router,
    RouterError,
    RouterProvider,
    scanRoutes,
    useRouter,
)
from ruo_test import nodeText, render

ROOT_LAYOUT = """
from ruo import Element, Text, View, component, useState

@component
def RootLayout(children=()):
    count, setCount = useState(0)
    return View(
        testID="root-layout",
        children=[
            Text(testID="layout-count", children=[str(count)]),
            Text(testID="layout-inc", onPress=lambda: setCount(count + 1), children=["inc"]),
            *children,
        ],
    )

default = RootLayout
"""

HOME = """
from ruo import Element, Text, View, component
from ruo_router import Link

@component
def Home():
    return View(
        testID="home",
        children=[
            Text(children=["Home"]),
            Link(href="/about", testID="go-about", children=["About"]),
        ],
    )

default = Home
"""

ABOUT = """
from ruo import Element, Text, View, component
from ruo_router import usePathname, useSegments

@component
def About():
    pathname = usePathname()
    segments = useSegments()
    return View(
        testID="about",
        children=[
            Text(children=["About"]),
            Text(testID="pathname", children=[pathname]),
            Text(testID="segments", children=["/".join(segments)]),
        ],
    )

default = About
"""

USER = """
from ruo import Element, Text, View, component
from ruo_router import useLocalSearchParams

@component
def User():
    params = useLocalSearchParams()
    return View(testID="user", children=[Text(children=[f"user:{params.get('id')}"])])

default = User
"""

NOT_FOUND = """
from ruo import Element, Text, component
from ruo_router import usePathname

@component
def Missing():
    return Text(testID="not-found", children=[f"missing:{usePathname()}"])

default = Missing
"""

REDIRECT = """
from ruo import Element, component
from ruo_router import Redirect

@component
def Old():
    return Redirect(href="/about")

default = Old
"""


def write(base: Path, relative: str, body: str = "default = None\n") -> Path:
    path = base / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


def makeApp(tmp_path: Path, *, not_found: bool = True) -> Router:
    write(tmp_path, "_layout.py", ROOT_LAYOUT)
    write(tmp_path, "index.py", HOME)
    write(tmp_path, "about.py", ABOUT)
    write(tmp_path, "users/[id].py", USER)
    write(tmp_path, "old.py", REDIRECT)
    if not_found:
        write(tmp_path, "+not-found.py", NOT_FOUND)
    return Router(scanRoutes(tmp_path))


def test_provider_renders_the_initial_route_inside_layouts(tmp_path: Path) -> None:
    router = makeApp(tmp_path)
    result = render(RouterProvider(router=router))
    assert result.getByTestID("root-layout")
    assert result.getByTestID("home")
    assert result.getByText("Home")


def test_link_press_navigates_and_updates_pathname(tmp_path: Path) -> None:
    router = makeApp(tmp_path)
    result = render(RouterProvider(router=router))
    result.fireEvent(result.getByTestID("go-about"), "press")
    assert router.current.pathname == "/about"
    assert result.queryByTestID("home") is None
    assert result.getByTestID("about")
    assert nodeText(result.getByTestID("pathname")) == "/about"
    assert nodeText(result.getByTestID("segments")) == "about"
    assert router.history == ("/", "/about")


def test_layout_is_reused_across_navigation(tmp_path: Path) -> None:
    router = makeApp(tmp_path)
    result = render(RouterProvider(router=router))
    result.fireEvent(result.getByTestID("layout-inc"), "press")
    assert nodeText(result.getByTestID("layout-count")) == "1"

    result.fireEvent(result.getByTestID("go-about"), "press")
    assert result.getByTestID("about")
    assert nodeText(result.getByTestID("layout-count")) == "1"


def test_dynamic_params_flow_into_the_screen(tmp_path: Path) -> None:
    router = makeApp(tmp_path, not_found=False)
    router.push("/users/42?ref=mail")
    result = render(RouterProvider(router=router))
    assert nodeText(result.getByText("user:42")) == "user:42"


def test_direct_router_push_updates_the_rendered_tree(tmp_path: Path) -> None:
    router = makeApp(tmp_path)
    result = render(RouterProvider(router=router))
    router.push("/about")
    assert result.getByTestID("about")


def test_swapping_the_router_prop_does_not_render_stale_state(tmp_path: Path) -> None:
    def guarded_route(label: str) -> str:
        return f"""
from ruo import Element, Text, component
from ruo_router import useRouter, useRouterState

@component
def Screen():
    router = useRouter()
    state = useRouterState()
    if router.current.pathname != state.pathname:
        raise RuntimeError(f"stale state: {{router.current.pathname}} vs {{state.pathname}}")
    return Text(children=[{label!r}])

default = Screen
"""

    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"
    write(first_dir, "index.py", guarded_route("first"))
    write(second_dir, "about.py", guarded_route("second"))
    first = Router(scanRoutes(first_dir))
    second = Router(scanRoutes(second_dir), initial="/about")

    result = render(RouterProvider(router=first))
    assert result.getByText("first")
    result.rerender(RouterProvider(router=second))
    assert result.getByText("second")
    assert result.queryByText("first") is None

    first.push("/stale")
    assert result.getByText("second")
    second.push("/elsewhere")
    assert result.queryByText("second") is None


def test_changing_params_remounts_the_screen(tmp_path: Path) -> None:
    counter_route = """
from ruo import Element, Text, View, component, useState

@component
def Item():
    hits, setHits = useState(0)
    return View(
        children=[
            Text(testID="hits", children=[str(hits)]),
            Text(testID="bump", onPress=lambda: setHits(hits + 1), children=["bump"]),
        ],
    )

default = Item
"""
    write(tmp_path, "items/[id].py", counter_route)
    router = Router(scanRoutes(tmp_path))
    result = render(RouterProvider(router=router))
    router.push("/items/1")
    result.fireEvent(result.getByTestID("bump"), "press")
    assert nodeText(result.getByTestID("hits")) == "1"

    router.push("/items/2")
    assert nodeText(result.getByTestID("hits")) == "0"


def test_custom_not_found_route_is_rendered(tmp_path: Path) -> None:
    router = makeApp(tmp_path)
    router.push("/nope")
    result = render(RouterProvider(router=router))
    assert nodeText(result.getByTestID("not-found")) == "missing:/nope"
    assert nodeText(result.getByTestID("layout-count")) == "0"


def test_default_not_found_when_no_not_found_file(tmp_path: Path) -> None:
    router = makeApp(tmp_path, not_found=False)
    router.push("/nope")
    result = render(RouterProvider(router=router))
    assert result.getByText("Not Found")


def test_redirect_replaces_the_current_route_on_mount(tmp_path: Path) -> None:
    router = makeApp(tmp_path)
    router.push("/old")
    result = render(RouterProvider(router=router))
    assert router.current.pathname == "/about"
    assert router.history == ("/", "/about")
    assert result.getByTestID("about")


def test_router_hooks_require_a_provider() -> None:
    @component
    def Lonely() -> Element:
        useRouter()
        return View()

    with pytest.raises(RouterError, match="RouterProvider"):
        render(Lonely())


REPLACE = """
from ruo import Element, component
from ruo_router import Link

@component
def Replace():
    return Link(href="/about", replace=True, testID="link", children=["go"])

default = Replace
"""


def test_link_honours_replace(tmp_path: Path) -> None:
    router = makeApp(tmp_path)
    write(tmp_path, "replace.py", REPLACE)
    router = Router(scanRoutes(tmp_path))
    router.push("/replace")
    result = render(RouterProvider(router=router))
    result.fireEvent(result.getByTestID("link"), "press")
    assert router.current.pathname == "/about"
    assert router.history == ("/", "/about")


def test_back_returns_to_the_previous_screen(tmp_path: Path) -> None:
    router = makeApp(tmp_path)
    result = render(RouterProvider(router=router))
    result.fireEvent(result.getByTestID("go-about"), "press")
    assert result.getByTestID("about")
    router.back()
    assert result.getByTestID("home")
    assert router.current.pathname == "/"


def test_router_state_is_provided_to_nested_components(tmp_path: Path) -> None:
    nested = """
from ruo import Element, Text, View, component
from ruo_router import useLocalSearchParams

@component
def Inner():
    return Text(testID="inner", children=[useLocalSearchParams().get("id", "")])

@component
def Page():
    return View(testID="page", children=[Inner()])

default = Page
"""
    write(tmp_path, "nested/[id].py", nested)
    router = Router(scanRoutes(tmp_path))
    router.push("/nested/77")
    result = render(RouterProvider(router=router))
    assert nodeText(result.getByTestID("inner")) == "77"


def test_use_segments_preserves_encoded_slashes(tmp_path: Path) -> None:
    page = """
from ruo import Element, Text, component
from ruo_router import useSegments

@component
def Page():
    return Text(testID="segments", children=["|".join(useSegments())])

default = Page
"""
    write(tmp_path, "encoded/[value].py", page)
    router = Router(scanRoutes(tmp_path))
    router.push("/encoded/a%2Fb?ref=mail")
    result = render(RouterProvider(router=router))
    assert nodeText(result.getByTestID("segments")) == "encoded|a/b"
