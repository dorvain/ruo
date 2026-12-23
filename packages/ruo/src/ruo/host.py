"""The contract between the reconciler and a native backend."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

if TYPE_CHECKING:
    from ruo.layout import Frame, Size
    from ruo.style import Style

__all__ = ["HostConfig", "LayoutHostConfig"]


class HostConfig(Protocol):
    """Operations a backend must implement.

    ``appendChild`` must also be able to move an existing child to the end,
    which is how the reconciler reorders children.
    """

    def createRoot(self) -> Any:
        """Create the root container node for a window."""

    def createInstance(self, kind: str, props: Mapping[str, Any]) -> Any:
        """Create a native node for a host component."""

    def updateInstance(
        self, node: Any, props: Mapping[str, Any], previous: Mapping[str, Any]
    ) -> None:
        """Apply new props to an existing native node."""

    def appendChild(self, parent: Any, child: Any) -> None:
        """Append a child, or move it to the end if it already has a parent."""

    def removeChild(self, parent: Any, child: Any) -> None:
        """Remove a child from its parent."""

    def createText(self, text: str) -> Any:
        """Create a native text node."""

    def updateText(self, node: Any, text: str) -> None:
        """Update the content of a native text node."""


@runtime_checkable
class LayoutHostConfig(HostConfig, Protocol):
    """Optional backend capabilities needed to run the shared layout engine."""

    def measureText(self, text: str, style: Style, maxWidth: float) -> Size:
        """Measure *text* under *style*, wrapping at *maxWidth* when positive."""

    def setFrame(self, node: Any, frame: Frame) -> None:
        """Move and resize *node* to *frame*."""
