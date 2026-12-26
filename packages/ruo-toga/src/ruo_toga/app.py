"""Run a Ruo element tree in a native Toga window."""

from __future__ import annotations

from typing import Any

from ruo import Element, Root
from ruo.style import DEFAULT_THEME, StyleSheet, Theme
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
        theme: Theme = DEFAULT_THEME,
        styles: StyleSheet | None = None,
    ) -> None:
        self.element = element
        self.backend = backend if backend is not None else TogaBackend()
        self.toga = self.backend.toga
        self.container: TogaNode | None = None
        self.root: Root | None = None
        self.size = size
        self.theme = theme
        self.styles = styles
        self.app: Any = self.toga.App(
            formal_name=title,
            app_id=appId,
            startup=self._startup,
        )

    def mount(self) -> TogaNode:
        """Render the element tree into Toga widgets, once."""
        if self.container is None or self.root is None:
            container = self.backend.createRoot()
            root = Root(self.backend, container, theme=self.theme, styles=self.styles)
            root.render(self.element)
            self.container = container
            self.root = root
        return self.container

    def _startup(self, app: Any) -> Any:
        # Widgets are built here, on the UI thread, because toga_winforms
        # deadlocks when attaching widgets created before the app loop starts.
        container = self.mount()
        try:
            window = app.main_window
        except (AttributeError, ValueError):
            window = None
        if window is not None:
            window.size = self.size
        return container.widget

    def run(self) -> None:
        """Start the Toga event loop."""
        self.app.main_loop()

    def exit(self) -> None:
        """Close the application."""
        self.app.exit()
