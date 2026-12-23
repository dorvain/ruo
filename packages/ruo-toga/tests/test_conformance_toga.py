"""Run the shared backend conformance kit against the Toga backend."""

from __future__ import annotations

from typing import Any

import pytest

from ruo_test import CONFORMANCE_CASES, ConformanceCase
from ruo_toga import TogaBackend

toga: Any = pytest.importorskip("toga")

pytestmark = pytest.mark.toga


@pytest.mark.parametrize("case", CONFORMANCE_CASES, ids=[case.name for case in CONFORMANCE_CASES])
def test_toga_backend_conforms(case: ConformanceCase) -> None:
    case.check(TogaBackend())
