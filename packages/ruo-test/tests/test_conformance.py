"""Tests for the backend conformance kit."""

from __future__ import annotations

from typing import Any

import pytest

from ruo import HostConfig
from ruo_test import HeadlessBackend
from ruo_test.conformance import (
    CONFORMANCE_CASES,
    ConformanceCase,
    ConformanceError,
    runConformance,
)


@pytest.mark.parametrize("case", CONFORMANCE_CASES, ids=[case.name for case in CONFORMANCE_CASES])
def test_headless_backend_conforms(case: ConformanceCase) -> None:
    case.check(HeadlessBackend())


def test_conformance_suite_covers_the_host_contract() -> None:
    names = [case.name for case in CONFORMANCE_CASES]
    assert len(names) == len(set(names))
    assert len(names) >= 7


def test_run_conformance_passes_for_a_valid_backend() -> None:
    backend: HostConfig = HeadlessBackend()
    runConformance(backend)


def test_run_conformance_names_the_failing_case() -> None:
    class Broken(HeadlessBackend):
        def appendChild(self, parent: Any, child: Any) -> None:
            parent.children.append(child)

    with pytest.raises(ConformanceError, match="appendChild_moves_existing_child_to_end"):
        runConformance(Broken())
