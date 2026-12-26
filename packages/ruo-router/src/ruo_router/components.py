"""Ruo components and hooks for the file-based router."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from ruo import (
    Context,
    Element,
    Text,
    component,
    useContext,
    useEffect,
    useState,
)
from ruo_router.loader import RouterError, loadComponent
from ruo_router.router import Router, RouterState
from ruo_router.routes import Match, parsePath

__all__ = [
    "Link",
    "Redirect",
    "RouterOutlet",
    "RouterProvider",
    "renderMatch",
    "useLocalSearchParams",
    "usePathname",
    "useRouter",
    "useRouterState",
    "useSegments",
]

_RouterContext = Context[Router | None](None)
_StateContext = Context[RouterState | None](None)


def _requireState() -> tuple[Router, RouterState]:
    router = useContext(_RouterContext)
    state = useContext(_StateContext)
    if router is None or state is None:
        raise RouterError("router hooks must be used inside <RouterProvider>")
    return router, state


def _keyed(element: Element, key: str) -> Element:
    return Element(element.type, {**element.props, "key": key}, element.children)


def renderMatch(match: Match) -> Element:
    """Build the element tree for *match*, wrapping it in its layouts."""
    element = _keyed(loadComponent(match.route.file)(), match.pathname)
    for layout_path in reversed(match.route.layouts):
        element = loadComponent(layout_path)(children=[element])
    return element


def _renderNotFound(router: Router, pathname: str) -> Element:
    table = router.table
    if table.not_found is None:
        return _keyed(Text(children=["Not Found"]), f"not-found:{pathname}")
    element = _keyed(loadComponent(table.not_found)(), f"not-found:{pathname}")
    for layout_path in reversed(table.not_foundLayouts):
        element = loadComponent(layout_path)(children=[element])
    return element


@component
def RouterProvider(router: Router) -> Element:
    """Provide *router* state to the tree and render the current route."""
    state, setState = useState(router.current)
    if router.current is not state:
        setState(router.current)
        state = router.current

    def subscribe() -> Callable[[], None]:
        if router.current is not state:
            setState(router.current)
        return router.subscribe(lambda: setState(router.current))

    useEffect(subscribe, [router])
    return _RouterContext.Provider(
        value=router,
        children=[_StateContext.Provider(value=state, children=[RouterOutlet()])],
    )


@component
def RouterOutlet() -> Element:
    """Render the screen matching the current router state."""
    router, state = _requireState()
    if state.match is None:
        return _renderNotFound(router, state.pathname)
    return renderMatch(state.match)


def useRouter() -> Router:
    """Return the navigation handle from the nearest ``RouterProvider``."""
    router, _ = _requireState()
    return router


def useRouterState() -> RouterState:
    """Return the current router state snapshot."""
    _, state = _requireState()
    return state


def usePathname() -> str:
    """Return the normalized current path."""
    return useRouterState().pathname


def useSegments() -> list[str]:
    """Return the current path split into decoded segments."""
    _, segments, _ = parsePath(useRouterState().path)
    return list(segments)


def useLocalSearchParams() -> dict[str, str]:
    """Return the route parameters merged with query parameters."""
    return dict(useRouterState().params)


@component
def Redirect(href: str, replace: bool = True) -> None:
    """Navigate to *href* when mounted."""
    router = useRouter()

    def redirect() -> None:
        if replace:
            router.replace(href)
        else:
            router.push(href)

    useEffect(redirect, [href, replace, router])
    return None


@component
def Link(
    href: str,
    children: Sequence[Any] = (),
    replace: bool = False,
    **props: Any,
) -> Element:
    """A text link that navigates to *href* when pressed."""
    router = useRouter()

    def onPress() -> None:
        if replace:
            router.replace(href)
        else:
            router.push(href)

    return Text(**{"onPress": onPress, **props}, children=children)
