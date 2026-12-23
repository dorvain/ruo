"""File-based router for Ruo applications."""

from ruo_router.components import (
    Link,
    Redirect,
    RouterOutlet,
    RouterProvider,
    renderMatch,
    useLocalSearchParams,
    usePathname,
    useRouter,
    useRouterState,
    useSegments,
)
from ruo_router.loader import RouterError, loadComponent
from ruo_router.router import Router, RouterState, createRouter
from ruo_router.routes import Match, Route, RouteTable, matchRoute, parsePath, scanRoutes

__all__ = [
    "Link",
    "Match",
    "Redirect",
    "Route",
    "RouteTable",
    "Router",
    "RouterError",
    "RouterOutlet",
    "RouterProvider",
    "RouterState",
    "createRouter",
    "loadComponent",
    "matchRoute",
    "parsePath",
    "renderMatch",
    "scanRoutes",
    "useLocalSearchParams",
    "usePathname",
    "useRouter",
    "useRouterState",
    "useSegments",
]
