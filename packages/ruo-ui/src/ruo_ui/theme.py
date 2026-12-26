"""Themes and theme context for Ruo UI components."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ruo import Context, Element, component, useContext
from ruo.style import DEFAULT_THEME, Theme

__all__ = ["ThemeProvider", "darkTheme", "lightTheme", "useTheme"]

darkTheme = DEFAULT_THEME

lightTheme = Theme(
    spacing=dict(darkTheme.spacing),
    radii=dict(darkTheme.radii),
    colors={
        "bg": "#F7F8FA",
        "surface": "#FFFFFF",
        "surface-raised": "#EEF0F5",
        "on-surface": "#111318",
        "on-surface-muted": "#5B6170",
        "accent": "#5B45E0",
        "on-accent": "#FFFFFF",
        "border": "#0000001A",
        "danger": "#D92D2D",
        "success": "#178A5B",
        "warning": "#B7791F",
    },
    fonts=dict(darkTheme.fonts),
)

_ThemeContext = Context[Theme | None](None)


@component
def ThemeProvider(theme: Theme, children: Sequence[Any] = ()) -> Element:
    """Provide *theme* to descendants that call :func:`useTheme`."""
    return _ThemeContext.Provider(value=theme, children=children)


def _useProvidedTheme() -> Theme | None:
    return useContext(_ThemeContext)


def useTheme() -> Theme:
    """Return the nearest provided theme, or :data:`darkTheme`."""
    provided = _useProvidedTheme()
    return provided if provided is not None else darkTheme
