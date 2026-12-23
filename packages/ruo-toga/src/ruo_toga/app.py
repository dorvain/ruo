"""Run a Ruo element tree in a native Toga window."""

from __future__ import annotations

from typing import Any

from ruo import Element, Root
from ruo_toga.backend import TogaBackend, TogaNode

__all__ = ["RuoApp"]


class RuoApp:
    """A Ruo application hosted in a Toga main window."""

    def __init__(
        self,
        element: Element,
        *,
        backend: TogaBackend | None = None,
        title: str = "Ruo",
        appId: str = "org.ruo.app",
        size: tuple[int, int] = (640, 480),
    ) -> None:
        self.backend = backend if backend is not None else TogaBackend()
        self.toga = self.backend.toga
        self.container: TogaNode = self.backend.createRoot()
        self.root = Root(self.backend, self.container)
        self.size = size
        self.root.render(element)
        self.app: Any = self.toga.App(
            formal_name=title,
            app_id=appId,
            startup=self._startup,
        )

    def _startup(self, app: Any) -> Any:
        try:
            window = app.main_window
        except (AttributeError, ValueError):
            window = None
        if window is not None:
            window.size = self.size
        return self.container.widget

    def run(self) -> None:
        """Start the Toga event loop."""
        self.app.main_loop()

    def exit(self) -> None:
        """Close the application."""
        self.app.exit()
