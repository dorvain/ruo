"""Tests for file-based route discovery and matching."""

from __future__ import annotations

from pathlib import Path

from ruo_router import RouteTable, matchRoute, parsePath, scanRoutes


def write(base: Path, relative: str) -> Path:
    path = base / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("default = None\n", encoding="utf-8")
    return path


def makeApp(tmp_path: Path) -> Path:
    write(tmp_path, "_layout.py")
    write(tmp_path, "index.py")
    write(tmp_path, "about.py")
    write(tmp_path, "users/_layout.py")
    write(tmp_path, "users/index.py")
    write(tmp_path, "users/[id].py")
    write(tmp_path, "users/[id]/settings.py")
    write(tmp_path, "(admin)/dashboard.py")
    write(tmp_path, "files/[...path].py")
    write(tmp_path, "+not-found.py")
    write(tmp_path, "_private.py")
    write(tmp_path, "__init__.py")
    return tmp_path


def test_scan_discovers_routes(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    assert isinstance(table, RouteTable)
    patterns = {route.pattern for route in table.routes}
    assert patterns == {
        "/",
        "/about",
        "/users",
        "/users/[id]",
        "/users/[id]/settings",
        "/dashboard",
        "/files/[...path]",
    }


def test_scan_ignores_underscore_files_and_not_found(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    files = {route.file.name for route in table.routes if route.file is not None}
    assert "_private.py" not in files
    assert "+not-found.py" not in files
    assert "_layout.py" not in files
    assert "__init__.py" not in files
    assert table.not_found == tmp_path / "+not-found.py"


def test_scan_ignores_dot_prefixed_files(tmp_path: Path) -> None:
    write(tmp_path, "index.py")
    write(tmp_path, ".hidden.py")
    write(tmp_path, ".drafts/preview.py")
    table = scanRoutes(tmp_path)
    assert {route.pattern for route in table.routes} == {"/"}


def test_route_layouts_are_collected_from_root_to_leaf(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    by_pattern = {route.pattern: route for route in table.routes}
    assert by_pattern["/about"].layouts == (tmp_path / "_layout.py",)
    assert by_pattern["/users"].layouts == (
        tmp_path / "_layout.py",
        tmp_path / "users/_layout.py",
    )
    assert by_pattern["/users/[id]"].layouts == (
        tmp_path / "_layout.py",
        tmp_path / "users/_layout.py",
    )
    assert by_pattern["/dashboard"].layouts == (tmp_path / "_layout.py",)


def test_scan_missing_directory_returns_empty_table(tmp_path: Path) -> None:
    table = scanRoutes(tmp_path / "missing")
    assert table.routes == ()
    assert table.not_found is None
    assert table.match("/anything") is None


def test_match_static_route(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    match = table.match("/about")
    assert match is not None
    assert match.route.pattern == "/about"
    assert match.params == {}
    assert match.pathname == "/about"


def test_match_root_index(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    match = table.match("/")
    assert match is not None
    assert match.route.pattern == "/"


def test_trailing_slash_and_empty_path_normalize_to_root(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    assert table.match("").route.pattern == "/"  # type: ignore[union-attr]
    assert table.match("/about/").route.pattern == "/about"  # type: ignore[union-attr]
    assert table.match("///").route.pattern == "/"  # type: ignore[union-attr]


def test_match_dynamic_params(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    match = table.match("/users/42")
    assert match is not None
    assert match.route.pattern == "/users/[id]"
    assert match.params == {"id": "42"}


def test_match_nested_dynamic_route(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    match = table.match("/users/ada/settings")
    assert match is not None
    assert match.route.pattern == "/users/[id]/settings"
    assert match.params == {"id": "ada"}


def test_static_route_wins_over_dynamic(tmp_path: Path) -> None:
    write(tmp_path, "posts/new.py")
    write(tmp_path, "posts/[id].py")
    table = scanRoutes(tmp_path)
    assert table.match("/posts/new").route.pattern == "/posts/new"  # type: ignore[union-attr]
    match = table.match("/posts/old")
    assert match is not None
    assert match.route.pattern == "/posts/[id]"
    assert match.params == {"id": "old"}


def test_dynamic_route_wins_over_catch_all(tmp_path: Path) -> None:
    write(tmp_path, "docs/[slug].py")
    write(tmp_path, "docs/[...rest].py")
    table = scanRoutes(tmp_path)
    match = table.match("/docs/intro")
    assert match is not None
    assert match.route.pattern == "/docs/[slug]"


def test_earlier_static_segments_win_route_ties(tmp_path: Path) -> None:
    write(tmp_path, "a/[x]/c.py")
    write(tmp_path, "a/b/[y].py")
    table = scanRoutes(tmp_path)
    match = table.match("/a/b/c")
    assert match is not None
    assert match.route.pattern == "/a/b/[y]"
    assert match.params == {"y": "c"}


def test_catch_all_captures_remaining_segments(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    match = table.match("/files/a/b/c.txt")
    assert match is not None
    assert match.route.pattern == "/files/[...path]"
    assert match.params == {"path": "a/b/c.txt"}


def test_catch_all_matches_zero_remaining_segments(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    match = table.match("/files")
    assert match is not None
    assert match.route.pattern == "/files/[...path]"
    assert match.params == {"path": ""}


def test_match_returns_none_for_unknown_path(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    assert table.match("/nope") is None
    assert table.match("/users/1/unknown") is None


def test_groups_do_not_appear_in_the_url(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    match = table.match("/dashboard")
    assert match is not None
    assert match.route.pattern == "/dashboard"


def test_query_parameters_are_parsed_into_params(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    match = table.match("/users/7?tab=posts&tag=a&tag=b")
    assert match is not None
    assert match.params == {"id": "7", "tab": "posts", "tag": "b"}
    assert match.pathname == "/users/7"


def test_parse_path_handles_percent_encoding() -> None:
    pathname, segments, query = parsePath("/users/ada%20lovelace?q=hello%20world")
    assert pathname == "/users/ada lovelace"
    assert segments == ("users", "ada lovelace")
    assert query == {"q": "hello world"}


def test_match_route_function_with_explicit_routes(tmp_path: Path) -> None:
    table = scanRoutes(makeApp(tmp_path))
    match = matchRoute(table.routes, "/about")
    assert match is not None
    assert match.route.pattern == "/about"


def test_routes_are_sorted_deterministically(tmp_path: Path) -> None:
    first = scanRoutes(makeApp(tmp_path)).routes
    second = scanRoutes(makeApp(tmp_path)).routes
    assert [route.pattern for route in first] == [route.pattern for route in second]
