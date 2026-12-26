"""Typed styles, design tokens and className resolution."""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

__all__ = [
    "AUTO",
    "DEFAULT_THEME",
    "Length",
    "Percent",
    "Style",
    "StyleSheet",
    "Theme",
    "defineStyles",
    "mergeStyles",
    "normalizeStyle",
    "resolveStyle",
]


@dataclass(frozen=True)
class Percent:
    """A length relative to the containing block."""

    value: float


class _Auto:
    def __repr__(self) -> str:
        return "auto"


AUTO = _Auto()

Length = float | Percent | _Auto
LengthInput = Length | str | int | None

Display = Literal["flex", "block", "grid", "none"]
Position = Literal["relative", "static", "absolute", "fixed", "sticky"]
FlexDirection = Literal["row", "column", "row-reverse", "column-reverse"]
Justify = Literal[
    "flex-start", "flex-end", "center", "space-between", "space-around", "space-evenly"
]
Align = Literal["stretch", "flex-start", "flex-end", "center", "baseline"]
CornerShape = Literal["round", "squircle"]
Overflow = Literal["visible", "hidden", "scroll"]
TextAlign = Literal["left", "center", "right", "justify"]


@dataclass(frozen=True)
class Style:
    """A set of style properties. ``None`` means "not set"."""

    # layout
    display: Display | None = None
    position: Position | None = None
    top: LengthInput = None
    right: LengthInput = None
    bottom: LengthInput = None
    left: LengthInput = None
    width: LengthInput = None
    height: LengthInput = None
    minWidth: LengthInput = None
    maxWidth: LengthInput = None
    minHeight: LengthInput = None
    maxHeight: LengthInput = None
    aspectRatio: float | None = None
    margin: LengthInput = None
    marginTop: LengthInput = None
    marginRight: LengthInput = None
    marginBottom: LengthInput = None
    marginLeft: LengthInput = None
    padding: LengthInput = None
    paddingTop: LengthInput = None
    paddingRight: LengthInput = None
    paddingBottom: LengthInput = None
    paddingLeft: LengthInput = None
    gap: LengthInput = None
    rowGap: LengthInput = None
    columnGap: LengthInput = None
    flexDirection: FlexDirection | None = None
    flexWrap: Literal["nowrap", "wrap"] | None = None
    justifyContent: Justify | None = None
    alignItems: Align | None = None
    alignSelf: Align | None = None
    flexGrow: float | None = None
    flexShrink: float | None = None
    flexBasis: LengthInput = None
    gridTemplateColumns: str | None = None
    gridTemplateRows: str | None = None
    gridAutoFlow: Literal["row", "column"] | None = None

    # paint and text (forwarded to the backend)
    backgroundColor: str | None = None
    color: str | None = None
    borderRadius: LengthInput = None
    cornerShape: CornerShape | None = None
    borderWidth: LengthInput = None
    borderColor: str | None = None
    opacity: float | None = None
    backdropBlur: float | None = None
    boxShadow: str | None = None
    overflow: Overflow | None = None
    zIndex: int | None = None
    fontFamily: str | None = None
    fontSize: float | None = None
    fontWeight: int | str | None = None
    lineHeight: float | None = None
    textAlign: TextAlign | None = None
    letterSpacing: float | None = None


_LENGTH_FIELDS = frozenset(
    {
        "top",
        "right",
        "bottom",
        "left",
        "width",
        "height",
        "minWidth",
        "maxWidth",
        "minHeight",
        "maxHeight",
        "margin",
        "marginTop",
        "marginRight",
        "marginBottom",
        "marginLeft",
        "padding",
        "paddingTop",
        "paddingRight",
        "paddingBottom",
        "paddingLeft",
        "gap",
        "rowGap",
        "columnGap",
        "flexBasis",
        "borderRadius",
        "borderWidth",
    }
)
_COLOR_FIELDS = frozenset({"backgroundColor", "color", "borderColor"})
_STYLE_FIELDS = frozenset(item.name for item in dataclasses.fields(Style))


def mergeStyles(*styles: Style) -> Style:
    """Merge styles left to right; unset properties do not override."""
    values: dict[str, Any] = {}
    for style in styles:
        for item in dataclasses.fields(style):
            value = getattr(style, item.name)
            if value is not None:
                values[item.name] = value
    return Style(**values)


def normalizeStyle(value: Any) -> Style:
    """Coerce a ``style`` prop (Style, mapping, sequence or None) into a Style."""
    if value is None:
        return Style()
    if isinstance(value, Style):
        return value
    if isinstance(value, Mapping):
        unknown = set(value) - _STYLE_FIELDS
        if unknown:
            names = ", ".join(sorted(str(name) for name in unknown))
            raise TypeError(f"unknown style properties: {names}")
        return Style(**value)
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        merged = Style()
        for item in value:
            merged = mergeStyles(merged, normalizeStyle(item))
        return merged
    raise TypeError(f"invalid style: {value!r}")


def resolveStyle(style: Style, theme: Theme | None = None) -> Style:
    """Resolve length, color and font tokens of *style* against *theme*."""
    if theme is None:
        theme = DEFAULT_THEME
    values: dict[str, Any] = {}
    for item in dataclasses.fields(style):
        value = getattr(style, item.name)
        if value is None:
            continue
        if item.name in _LENGTH_FIELDS:
            if item.name == "borderRadius":
                values[item.name] = theme.resolveRadius(value)
            else:
                values[item.name] = theme.resolveLength(value)
        elif item.name in _COLOR_FIELDS:
            values[item.name] = theme.resolveColor(value)
        elif item.name == "fontFamily":
            values[item.name] = theme.fonts.get(value, value)
        else:
            values[item.name] = value
    return Style(**values)


@dataclass(frozen=True)
class Theme:
    """Design tokens."""

    spacing: Mapping[str, float] = field(default_factory=dict)
    radii: Mapping[str, float] = field(default_factory=dict)
    colors: Mapping[str, str] = field(default_factory=dict)
    fonts: Mapping[str, str] = field(default_factory=dict)

    def resolveLength(self, value: LengthInput) -> Length | None:
        """Resolve a token or CSS-like string to a length."""
        return self._resolveLength(value, (self.spacing, self.radii))

    def resolveRadius(self, value: LengthInput) -> Length | None:
        """Resolve a border radius, preferring the radii tokens."""
        return self._resolveLength(value, (self.radii, self.spacing))

    def _resolveLength(
        self, value: LengthInput, groups: Sequence[Mapping[str, float]]
    ) -> Length | None:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, (Percent, _Auto)):
            return value
        if value == "auto":
            return AUTO
        if value.endswith("%"):
            return Percent(float(value[:-1]))
        if value.endswith("px"):
            try:
                return float(value[:-2])
            except ValueError:
                pass
        for group in groups:
            if value in group:
                return group[value]
        raise KeyError(f"unknown length token: {value!r}")

    def resolveColor(self, value: str | None) -> str | None:
        """Resolve a color token, keeping raw colors and alpha suffixes."""
        if value is None:
            return None
        name, _, alpha = value.partition("/")
        color = self.colors.get(name, name)
        if not alpha:
            return color
        return f"{color}/{alpha}"


DEFAULT_THEME = Theme(
    spacing={"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24, "2xl": 32},
    radii={"sm": 8, "md": 14, "lg": 20, "xl": 28, "full": 9999},
    colors={
        "bg": "#0B0C10",
        "surface": "#14161C",
        "surface-raised": "#1C1F27",
        "on-surface": "#F2F3F7",
        "on-surface-muted": "#A0A4B0",
        "accent": "#7C5CFF",
        "on-accent": "#FFFFFF",
        "border": "#FFFFFF14",
        "danger": "#FF5C5C",
        "success": "#3DDC97",
        "warning": "#FFC857",
    },
    fonts={"body": "Inter Variable", "title": "Inter Variable", "mono": "JetBrains Mono"},
)


@dataclass(frozen=True)
class StyleSheet:
    """Named styles usable through ``className``."""

    classes: Mapping[str, Style]

    def resolve(self, className: str | None) -> Style:
        """Merge the classes of *className* in order."""
        if not className:
            return Style()
        merged = Style()
        for name in className.split():
            if name not in self.classes:
                raise KeyError(f"unknown style class: {name}")
            merged = mergeStyles(merged, self.classes[name])
        return merged


def defineStyles(classes: Mapping[str, Style]) -> StyleSheet:
    """Create a stylesheet from named styles."""
    return StyleSheet(dict(classes))
