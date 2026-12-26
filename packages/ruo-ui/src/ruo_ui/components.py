"""Official Ruo UI components built on the core primitives."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, Literal

from ruo import Element, Text, TextInput, View, component
from ruo.style import LengthInput, Style, Theme, mergeStyles, normalizeStyle, resolveStyle
from ruo_ui.theme import _useProvidedTheme

__all__ = ["Button", "Card", "Divider", "Heading", "Screen", "Spacer", "TextField"]

StyleInput = Style | Mapping[str, Any] | Sequence[Any] | None
ButtonVariant = Literal["primary", "secondary", "danger", "ghost"]


def _merge(base: Style, style: StyleInput) -> Style:
    return mergeStyles(base, normalizeStyle(style))


def _themed(base: Style, style: StyleInput, theme: Theme | None) -> Style:
    merged = _merge(base, style)
    return merged if theme is None else resolveStyle(merged, theme)


def _resolve(style: Style, theme: Theme | None) -> Style:
    return style if theme is None else resolveStyle(style, theme)


def _with(target: dict[str, Any], **items: Any) -> dict[str, Any]:
    target.update({name: value for name, value in items.items() if value is not None})
    return target


_SCREEN = Style(width="100%", height="100%", backgroundColor="bg", padding="lg")


@component
def Screen(
    children: Sequence[Any] = (),
    style: StyleInput = None,
    testID: str | None = None,
) -> Element:
    """A full-viewport container with the app background."""
    theme = _useProvidedTheme()
    props: dict[str, Any] = {"style": _themed(_SCREEN, style, theme), "children": list(children)}
    return View(**_with(props, testID=testID))


_HEADINGS: dict[int, Style] = {
    1: Style(fontSize=28, fontWeight=700, letterSpacing=-0.5),
    2: Style(fontSize=22, fontWeight=700, letterSpacing=-0.25),
    3: Style(fontSize=18, fontWeight=600),
}


@component
def Heading(
    level: int = 2,
    children: Sequence[Any] = (),
    style: StyleInput = None,
    testID: str | None = None,
) -> Element:
    """A text heading with typography for levels 1 to 3."""
    theme = _useProvidedTheme()
    if level not in _HEADINGS:
        raise ValueError(f"heading level must be 1, 2 or 3, got {level!r}")
    base = mergeStyles(Style(color="on-surface"), _HEADINGS[level])
    props: dict[str, Any] = {"style": _themed(base, style, theme), "children": list(children)}
    return Text(**_with(props, testID=testID))


_BUTTON_BASE = Style(
    flexDirection="row",
    justifyContent="center",
    alignItems="center",
    borderRadius="md",
    padding=12,
    gap=8,
)
_BUTTON_VARIANTS: dict[ButtonVariant, Style] = {
    "primary": Style(backgroundColor="accent"),
    "secondary": Style(backgroundColor="surface-raised"),
    "danger": Style(backgroundColor="danger"),
    "ghost": Style(),
}
_BUTTON_LABEL_COLORS: dict[ButtonVariant, str] = {
    "primary": "on-accent",
    "secondary": "on-surface",
    "danger": "on-accent",
    "ghost": "accent",
}


@component
def Button(
    title: str,
    onPress: Callable[[], None] | None = None,
    variant: ButtonVariant = "primary",
    disabled: bool = False,
    style: StyleInput = None,
    testID: str | None = None,
    **props: Any,
) -> Element:
    """A pressable button with variant colors and a disabled state."""
    theme = _useProvidedTheme()
    if variant not in _BUTTON_VARIANTS:
        raise ValueError(f"unknown button variant: {variant!r}")
    merged = _themed(mergeStyles(_BUTTON_BASE, _BUTTON_VARIANTS[variant]), style, theme)
    if disabled:
        merged = mergeStyles(merged, Style(opacity=0.4))
    label = Text(
        **{
            "style": _resolve(
                Style(
                    color=_BUTTON_LABEL_COLORS[variant],
                    fontSize=16,
                    fontWeight=600,
                    textAlign="center",
                ),
                theme,
            ),
            "children": [title],
        }
    )
    viewProps: dict[str, Any] = dict(props)
    viewProps["style"] = merged
    viewProps["children"] = [label]
    if testID is not None:
        viewProps["testID"] = testID
    if disabled:
        viewProps["disabled"] = True
    elif onPress is not None:
        viewProps["onPress"] = onPress
    return View(**viewProps)


_CARD = Style(backgroundColor="surface", borderRadius="lg", padding="lg", gap="sm")


@component
def Card(
    children: Sequence[Any] = (),
    style: StyleInput = None,
    testID: str | None = None,
    **props: Any,
) -> Element:
    """A surface container with padding, rounding and spacing."""
    theme = _useProvidedTheme()
    cardProps: dict[str, Any] = dict(props)
    cardProps["style"] = _themed(_CARD, style, theme)
    cardProps["children"] = list(children)
    return View(**_with(cardProps, testID=testID))


_DIVIDER = Style(height=1, backgroundColor="border")


@component
def Divider(style: StyleInput = None, testID: str | None = None) -> Element:
    """A one-pixel horizontal rule."""
    theme = _useProvidedTheme()
    props: dict[str, Any] = {"style": _themed(_DIVIDER, style, theme)}
    return View(**_with(props, testID=testID))


@component
def Spacer(size: LengthInput = "sm", testID: str | None = None) -> Element:
    """A fixed vertical gap sized by a spacing token or length."""
    theme = _useProvidedTheme()
    props: dict[str, Any] = {"style": _resolve(Style(height=size), theme)}
    return View(**_with(props, testID=testID))


_INPUT = Style(
    padding=12,
    borderRadius="sm",
    backgroundColor="surface",
    borderWidth=1,
    borderColor="border",
    color="on-surface",
    fontSize=16,
)
_FIELD_LABEL = Style(fontSize=14, fontWeight=600, color="on-surface")
_FIELD_ERROR = Style(fontSize=13, color="danger")
_FIELD = Style(gap="xs")


@component
def TextField(
    value: str = "",
    onChangeText: Callable[[str], None] | None = None,
    label: str | None = None,
    placeholder: str | None = None,
    error: str | None = None,
    style: StyleInput = None,
    testID: str | None = None,
    **props: Any,
) -> Element:
    """A labelled text input with optional error message."""
    theme = _useProvidedTheme()
    inputProps: dict[str, Any] = dict(props)
    inputProps["style"] = _themed(_INPUT, style, theme)
    inputProps["value"] = value
    if onChangeText is not None:
        inputProps["onChangeText"] = onChangeText
    if placeholder is not None:
        inputProps["placeholder"] = placeholder
    if testID is not None:
        inputProps["testID"] = testID
    field = TextInput(**inputProps)
    if label is None and error is None:
        return field
    children: list[Element] = []
    if label is not None:
        children.append(Text(**{"style": _resolve(_FIELD_LABEL, theme), "children": [label]}))
    children.append(field)
    if error is not None:
        children.append(Text(**{"style": _resolve(_FIELD_ERROR, theme), "children": [error]}))
    return View(style=_resolve(_FIELD, theme), children=children)
