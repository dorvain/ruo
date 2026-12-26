"""File-based route discovery and matching."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from urllib.parse import parse_qs, unquote, urlsplit

__all__ = ["Match", "Route", "RouteTable", "matchRoute", "parsePath", "scanRoutes"]


@dataclass(frozen=True)
class Route:
    """A file-backed route pattern such as ``/users/[id]``."""

    pattern: str
    segments: tuple[str, ...]
    file: Path
    layouts: tuple[Path, ...] = ()


@dataclass(frozen=True)
class Match:
    """A matched route plus its decoded parameters."""

    route: Route
    params: Mapping[str, str]
    pathname: str


@dataclass(frozen=True)
class RouteTable:
    """The routes discovered in an app directory."""

    routes: tuple[Route, ...] = ()
    not_found: Path | None = None
    not_foundLayouts: tuple[Path, ...] = ()

    def match(self, path: str) -> Match | None:
        """Match *path* (which may include a query string) against the table."""
        return matchRoute(self.routes, path)


def parsePath(path: str) -> tuple[str, tuple[str, ...], dict[str, str]]:
    """Split *path* into a normalized pathname, decoded segments and query params."""
    parts = urlsplit(path)
    stripped = parts.path.strip("/")
    segments = tuple(unquote(segment) for segment in stripped.split("/")) if stripped else ()
    pathname = "/" + "/".join(segments) if segments else "/"
    query = {
        name: values[-1] for name, values in parse_qs(parts.query, keep_blank_values=True).items()
    }
    return pathname, segments, query


def _is_dynamic(segment: str) -> bool:
    return segment.startswith("[") and segment.endswith("]") and not segment.startswith("[...")


def _is_catch_all(segment: str) -> bool:
    return segment.startswith("[...") and segment.endswith("]")


def _score(segments: tuple[str, ...]) -> tuple[int, ...]:
    catch_all = any(_is_catch_all(segment) for segment in segments)
    specificity = tuple(
        0 if _is_catch_all(segment) else 1 if _is_dynamic(segment) else 2 for segment in segments
    )
    return (0 if catch_all else 1, *specificity)


def _matchSegments(pattern: tuple[str, ...], actual: tuple[str, ...]) -> dict[str, str] | None:
    params: dict[str, str] = {}
    for index, segment in enumerate(pattern):
        if _is_catch_all(segment):
            params[segment[4:-1]] = "/".join(actual[index:])
            return params
        if index >= len(actual):
            return None
        if _is_dynamic(segment):
            params[segment[1:-1]] = actual[index]
        elif segment != actual[index]:
            return None
    if len(pattern) != len(actual):
        return None
    return params


def matchRoute(routes: Sequence[Route], path: str) -> Match | None:
    """Return the best route matching *path*, or ``None``."""
    pathname, segments, query = parsePath(path)
    best: tuple[tuple[int, ...], Route, dict[str, str]] | None = None
    for route in routes:
        params = _matchSegments(route.segments, segments)
        if params is None:
            continue
        score = _score(route.segments)
        if best is None or score > best[0]:
            best = (score, route, params)
    if best is None:
        return None
    _, route, params = best
    return Match(route, MappingProxyType({**params, **query}), pathname)


def _is_group(name: str) -> bool:
    return name.startswith("(") and name.endswith(")")


def _segmentsFor(relative: Path) -> tuple[str, ...]:
    parts: list[str] = []
    for directory in relative.parts[:-1]:
        if _is_group(directory):
            continue
        parts.append(directory)
    if relative.stem != "index":
        parts.append(relative.stem)
    return tuple(parts)


def _layoutsFor(root: Path, directory: Path) -> tuple[Path, ...]:
    layouts: list[Path] = []
    root_layout = root / "_layout.py"
    if root_layout.is_file():
        layouts.append(root_layout)
    relative = directory.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        candidate = current / "_layout.py"
        if candidate.is_file() and candidate not in layouts:
            layouts.append(candidate)
    return tuple(layouts)


def scanRoutes(directory: str | Path) -> RouteTable:
    """Discover routes under *directory* following file-based conventions."""
    root = Path(directory)
    if not root.is_dir():
        return RouteTable()
    routes: list[Route] = []
    not_found: Path | None = None
    not_found_layouts: tuple[Path, ...] = ()
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root)
        name = path.name
        if any(part.startswith((".", "_", "+")) for part in relative.parts[:-1]):
            continue
        if name in ("__init__.py", "_layout.py") or name.startswith((".", "_")):
            continue
        if name == "+not-found.py":
            not_found = path
            not_found_layouts = _layoutsFor(root, path.parent)
            continue
        if name.startswith("+"):
            continue
        segments = _segmentsFor(relative)
        pattern = "/" + "/".join(segments) if segments else "/"
        routes.append(Route(pattern, segments, path, _layoutsFor(root, path.parent)))
    routes.sort(key=lambda route: route.pattern)
    return RouteTable(tuple(routes), not_found, not_found_layouts)
