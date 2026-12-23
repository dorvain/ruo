"""Tests for the ruo-toga package surface."""

from __future__ import annotations

import sys

import pytest

from ruo_toga import TogaBackend


def test_backend_reports_the_toga_name() -> None:
    assert TogaBackend.name == "toga"


def test_backend_without_toga_explains_the_extra() -> None:
    if "toga" in sys.modules:
        pytest.skip("toga is already imported in this environment")
    with pytest.raises(ModuleNotFoundError, match=r"ruo-toga\[toga\]"):
        TogaBackend()
