"""Headless backend and render helpers for testing Ruo apps."""

from ruo_test.backend import HeadlessBackend, Node, TextNode, toDict
from ruo_test.conformance import (
    CONFORMANCE_CASES,
    ConformanceCase,
    ConformanceError,
    runConformance,
)
from ruo_test.render import (
    DEFAULT_VIEWPORT,
    QueryError,
    RenderResult,
    nodeText,
    render,
)

__all__ = [
    "CONFORMANCE_CASES",
    "DEFAULT_VIEWPORT",
    "ConformanceCase",
    "ConformanceError",
    "HeadlessBackend",
    "Node",
    "QueryError",
    "RenderResult",
    "TextNode",
    "nodeText",
    "render",
    "runConformance",
    "toDict",
]
