"""Reusable checks for backends implementing :class:`ruo.HostConfig`.

Backends are inspected through the conventional ``children``, ``kind``,
``props`` and ``text`` attributes exposed by their host nodes.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from ruo import HostConfig
from ruo.style import Style

__all__ = ["CONFORMANCE_CASES", "ConformanceCase", "ConformanceError", "runConformance"]


class ConformanceError(AssertionError):
    """Raised when a backend fails a conformance check."""


@dataclass(frozen=True)
class ConformanceCase:
    """A single named backend contract check."""

    name: str
    check: Callable[[HostConfig], None]


def _children(node: Any) -> list[Any]:
    children = getattr(node, "children", None)
    if not isinstance(children, list):
        raise AssertionError("backend node does not expose a children list")
    return children


def _props(node: Any) -> Mapping[str, Any]:
    props = getattr(node, "props", None)
    if not isinstance(props, Mapping):
        raise AssertionError("backend node does not expose a props mapping")
    return props


def _text(node: Any) -> str:
    text = getattr(node, "text", None)
    if not isinstance(text, str):
        raise AssertionError("backend text node does not expose a text string")
    return text


def _checkRoot(backend: HostConfig) -> None:
    root = backend.createRoot()
    assert root is not None
    assert _children(root) == []


def _checkKinds(backend: HostConfig) -> None:
    root = backend.createRoot()
    for kind in ("View", "Text", "TextInput", "Image"):
        original = f"conformance-{kind.lower()}"
        updated = f"updated-{kind.lower()}"
        node = backend.createInstance(kind, {"testID": original})
        assert node is not None
        backend.appendChild(root, node)
        backend.updateInstance(node, {"testID": updated, "disabled": True}, {"testID": original})
        assert _props(node).get("testID") == updated
    assert len(_children(root)) == 4
    for child in list(_children(root)):
        backend.removeChild(root, child)
    assert _children(root) == []


def _checkText(backend: HostConfig) -> None:
    root = backend.createRoot()
    node = backend.createText("hello")
    assert _text(node) == "hello"
    backend.updateText(node, "updated")
    assert _text(node) == "updated"
    backend.appendChild(root, node)
    assert _children(root) == [node]
    backend.removeChild(root, node)
    assert _children(root) == []


def _checkOrder(backend: HostConfig) -> None:
    root = backend.createRoot()
    children = [backend.createInstance("View", {"testID": name}) for name in ("a", "b", "c")]
    for child in children:
        backend.appendChild(root, child)
    assert _children(root) == children


def _checkMove(backend: HostConfig) -> None:
    root = backend.createRoot()
    a = backend.createInstance("View", {"testID": "a"})
    b = backend.createInstance("View", {"testID": "b"})
    c = backend.createInstance("View", {"testID": "c"})
    for child in (a, b, c):
        backend.appendChild(root, child)
    backend.appendChild(root, a)
    assert _children(root) == [b, c, a]


def _checkRemove(backend: HostConfig) -> None:
    root = backend.createRoot()
    a = backend.createInstance("View", {"testID": "a"})
    b = backend.createInstance("View", {"testID": "b"})
    c = backend.createInstance("View", {"testID": "c"})
    for child in (a, b, c):
        backend.appendChild(root, child)
    backend.removeChild(root, b)
    assert _children(root) == [a, c]
    backend.removeChild(root, a)
    assert _children(root) == [c]
    backend.removeChild(root, c)
    assert _children(root) == []


def _checkNested(backend: HostConfig) -> None:
    root = backend.createRoot()
    parent = backend.createInstance("View", {"testID": "parent"})
    child = backend.createText("nested")
    backend.appendChild(root, parent)
    backend.appendChild(parent, child)
    assert _children(parent) == [child]
    backend.removeChild(parent, child)
    assert _children(parent) == []
    assert _children(root) == [parent]


def _checkUpdate(backend: HostConfig) -> None:
    node = backend.createInstance("View", {"testID": "before", "style": Style(width=10)})
    original = node
    backend.updateInstance(
        node,
        {"testID": "after", "style": Style(width=20, height=10)},
        {"testID": "before", "style": Style(width=10)},
    )
    assert node is original
    props = _props(node)
    assert props.get("testID") == "after"
    style = props.get("style")
    assert isinstance(style, Style)
    assert style.width == 20
    assert style.height == 10


CONFORMANCE_CASES: tuple[ConformanceCase, ...] = (
    ConformanceCase("root_is_created_empty", _checkRoot),
    ConformanceCase("supported_kinds_are_created_updated_and_removed", _checkKinds),
    ConformanceCase("text_is_created_updated_and_attached", _checkText),
    ConformanceCase("appendChild_preserves_child_order", _checkOrder),
    ConformanceCase("appendChild_moves_existing_child_to_end", _checkMove),
    ConformanceCase("removeChild_removes_children", _checkRemove),
    ConformanceCase("nested_children_can_be_detached", _checkNested),
    ConformanceCase("updateInstance_replaces_props_in_place", _checkUpdate),
)


def runConformance(backend: HostConfig) -> None:
    """Run every conformance case against *backend*."""
    for case in CONFORMANCE_CASES:
        try:
            case.check(backend)
        except Exception as error:
            raise ConformanceError(f"{case.name}: {error}") from error
