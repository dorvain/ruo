"""Navigation state container for the file-based router."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from ruo_router.routes import Match, RouteTable, parsePath, scanRoutes

__all__ = ["Router", "RouterState", "createRouter"]


@dataclass(frozen=True)
class RouterState:
    """An immutable snapshot of the current location."""

    path: str
    pathname: str
    params: Mapping[str, str]
    match: Match | None
    canGoBack: bool = False


class Router:
    """Holds the navigation history and notifies subscribers on change."""

    def __init__(self, table: RouteTable, initial: str = "/") -> None:
        self.table = table
        self._history: list[str] = [initial]
        self._listeners: list[Callable[[], None]] = []
        self._state = self._buildState(initial)

    @property
    def current(self) -> RouterState:
        return self._state

    @property
    def history(self) -> tuple[str, ...]:
        return tuple(self._history)

    @property
    def canGoBack(self) -> bool:
        return self._state.canGoBack

    def push(self, path: str) -> None:
        """Navigate to *path*, keeping the previous entry in history."""
        self._history.append(path)
        self._update()

    def replace(self, path: str) -> None:
        """Navigate to *path*, replacing the current history entry."""
        self._history[-1] = path
        self._update()

    def back(self) -> None:
        """Go back one entry; a no-op at the root."""
        if len(self._history) <= 1:
            return
        self._history.pop()
        self._update()

    def subscribe(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Register *listener* and return a function that unsubscribes it."""
        self._listeners.append(listener)

        def unsubscribe() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return unsubscribe

    def _buildState(self, path: str) -> RouterState:
        pathname, _segments, query = parsePath(path)
        match = self.table.match(path)
        params: Mapping[str, str] = match.params if match is not None else MappingProxyType(query)
        return RouterState(
            path=path,
            pathname=pathname,
            params=params,
            match=match,
            canGoBack=len(self._history) > 1,
        )

    def _update(self) -> None:
        self._state = self._buildState(self._history[-1])
        error: Exception | None = None
        for listener in tuple(self._listeners):
            try:
                listener()
            except Exception as caught:
                if error is None:
                    error = caught
        if error is not None:
            raise error


def createRouter(appDir: str | Path, initial: str = "/") -> Router:
    """Scan *appDir* and return a router positioned at *initial*."""
    return Router(scanRoutes(appDir), initial=initial)
