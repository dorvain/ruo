"""Tests for loading route modules."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from ruo_router import RouterError, loadComponent


def writeRoute(base: Path, name: str, body: str) -> Path:
    path = base / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


def leakedRouteModules(before: set[str]) -> set[str]:
    return {name for name in sys.modules if name.startswith("_ruo_route_") and name not in before}


def test_syntax_error_does_not_leak_the_route_module(tmp_path: Path) -> None:
    path = writeRoute(tmp_path, "broken.py", "def broken(:\n")
    before = set(sys.modules)
    with pytest.raises(SyntaxError):
        loadComponent(path)
    assert leakedRouteModules(before) == set()


def test_invalid_default_does_not_leak_the_route_module(tmp_path: Path) -> None:
    path = writeRoute(tmp_path, "empty.py", "default = None\n")
    before = set(sys.modules)
    with pytest.raises(RouterError, match="default component"):
        loadComponent(path)
    assert leakedRouteModules(before) == set()
