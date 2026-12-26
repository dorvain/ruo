"""Tailwind-like utility classes resolved through the ``className`` prop.

Spacing utilities use a 4px unit (``p-2`` is 8px, ``gap-4`` is 16px) and
arbitrary lengths are accepted in brackets (``w-[120px]``). Supported groups:

- display: ``flex``, ``grid``, ``block``, ``hidden``
- flex: ``flex-row``, ``flex-col``, ``flex-wrap``, ``flex-1``, ``grow``,
  ``shrink``, ``items-*``, ``self-*``, ``justify-*``
- spacing: ``p-*``, ``px-*``, ``py-*``, ``pt/pr/pb/pl-*``, ``m-*``, ``mx-*``,
  ``my-*``, ``mt/mr/mb/ml-*`` (negative ``-m-2``), ``gap-*``, ``gap-x-*``,
  ``gap-y-*``
- sizing: ``w-*``, ``h-*``, ``min-*``, ``max-*``, ``w-full``, ``w-1/2``
- paint: ``bg-*``, ``text-*``, ``border``, ``border-*``, ``rounded*``,
  ``opacity-*``, ``overflow-*``, ``relative``/``absolute``, ``z-*``
- text: ``text-xs`` to ``text-4xl``, ``text-left/center/right/justify``,
  ``font-normal`` to ``font-extrabold``, ``font-{family}``
"""

from __future__ import annotations

from typing import Any

from ruo.style import (
    Align,
    Justify,
    LengthInput,
    Style,
    StyleSheet,
    TextAlign,
    mergeStyles,
)

__all__ = ["resolveClassName", "resolveUtilityClass"]

_UNIT = 4.0

_FONT_SIZES: dict[str, float] = {
    "xs": 12.0,
    "sm": 14.0,
    "base": 16.0,
    "lg": 18.0,
    "xl": 20.0,
    "2xl": 24.0,
    "3xl": 30.0,
    "4xl": 36.0,
}
_FONT_WEIGHTS: dict[str, int] = {
    "thin": 100,
    "light": 300,
    "normal": 400,
    "medium": 500,
    "semibold": 600,
    "bold": 700,
    "extrabold": 800,
}
_TEXT_ALIGNS: dict[str, TextAlign] = {
    "left": "left",
    "center": "center",
    "right": "right",
    "justify": "justify",
}
_RADII: dict[str, LengthInput] = {
    "none": 0.0,
    "sm": "sm",
    "md": "md",
    "lg": "lg",
    "xl": "xl",
    "full": "full",
}
_ALIGNS: dict[str, Align] = {
    "start": "flex-start",
    "end": "flex-end",
    "center": "center",
    "stretch": "stretch",
    "baseline": "baseline",
}
_JUSTIFIES: dict[str, Justify] = {
    "start": "flex-start",
    "end": "flex-end",
    "center": "center",
    "between": "space-between",
    "around": "space-around",
    "evenly": "space-evenly",
}
_STATIC: dict[str, Style] = {
    "flex": Style(display="flex"),
    "grid": Style(display="grid"),
    "block": Style(display="block"),
    "hidden": Style(display="none"),
    "flex-row": Style(flexDirection="row"),
    "flex-col": Style(flexDirection="column"),
    "flex-column": Style(flexDirection="column"),
    "flex-row-reverse": Style(flexDirection="row-reverse"),
    "flex-col-reverse": Style(flexDirection="column-reverse"),
    "flex-wrap": Style(flexWrap="wrap"),
    "flex-nowrap": Style(flexWrap="nowrap"),
    "grow": Style(flexGrow=1.0),
    "grow-0": Style(flexGrow=0.0),
    "shrink": Style(flexShrink=1.0),
    "shrink-0": Style(flexShrink=0.0),
    "relative": Style(position="relative"),
    "absolute": Style(position="absolute"),
    "fixed": Style(position="fixed"),
    "sticky": Style(position="sticky"),
    "static": Style(position="static"),
    "overflow-visible": Style(overflow="visible"),
    "overflow-hidden": Style(overflow="hidden"),
    "overflow-scroll": Style(overflow="scroll"),
}
_PADDING: dict[str, tuple[str, ...]] = {
    "p": ("padding",),
    "px": ("paddingLeft", "paddingRight"),
    "py": ("paddingTop", "paddingBottom"),
    "pt": ("paddingTop",),
    "pr": ("paddingRight",),
    "pb": ("paddingBottom",),
    "pl": ("paddingLeft",),
}
_MARGIN: dict[str, tuple[str, ...]] = {
    "m": ("margin",),
    "mx": ("marginLeft", "marginRight"),
    "my": ("marginTop", "marginBottom"),
    "mt": ("marginTop",),
    "mr": ("marginRight",),
    "mb": ("marginBottom",),
    "ml": ("marginLeft",),
}
_INSETS: dict[str, str] = {
    "top": "top",
    "right": "right",
    "bottom": "bottom",
    "left": "left",
}
_SIZES: dict[str, str] = {
    "min-w": "minWidth",
    "max-w": "maxWidth",
    "min-h": "minHeight",
    "max-h": "maxHeight",
    "w": "width",
    "h": "height",
}


def _number(raw: str) -> float | None:
    try:
        return float(raw)
    except ValueError:
        return None


def _bracket(raw: str) -> str | None:
    if raw.startswith("[") and raw.endswith("]") and len(raw) > 2:
        return raw[1:-1]
    return None


def _fields(names: tuple[str, ...], value: LengthInput) -> Style:
    values: dict[str, Any] = dict.fromkeys(names, value)
    return Style(**values)


def _lengthValue(raw: str, negative: bool = False) -> LengthInput:
    if not raw:
        return None
    inner = _bracket(raw)
    if inner is not None:
        return f"-{inner}" if negative else inner
    if raw == "auto":
        return None if negative else "auto"
    if raw == "px":
        number = 1.0
    else:
        parsed = _number(raw)
        if parsed is None:
            return None
        number = parsed * _UNIT
    return -number if negative else number


def _sizeValue(raw: str) -> LengthInput:
    if raw in ("full", "screen"):
        return "100%"
    if raw == "auto":
        return "auto"
    if "/" in raw:
        numerator, _, denominator = raw.partition("/")
        top = _number(numerator)
        bottom = _number(denominator)
        if top is None or bottom is None or bottom == 0:
            return None
        percent = f"{top / bottom * 100:.4f}".rstrip("0").rstrip(".")
        return f"{percent}%"
    return _lengthValue(raw)


def _colorValue(raw: str) -> str | None:
    if not raw:
        return None
    inner = _bracket(raw)
    return inner if inner is not None else raw


def _borderUtility(token: str) -> Style | None:
    if token == "border":
        return Style(borderWidth=1.0)
    raw = token[len("border-") :]
    if not raw:
        return None
    if raw == "none":
        return Style(borderWidth=0.0)
    inner = _bracket(raw)
    if inner is not None:
        if inner.startswith("#"):
            return Style(borderColor=inner)
        return Style(borderWidth=inner)
    number = _number(raw)
    if number is not None and number >= 0:
        return Style(borderWidth=number)
    return Style(borderColor=raw)


def _textUtility(raw: str) -> Style | None:
    if not raw:
        return None
    size = _FONT_SIZES.get(raw)
    if size is not None:
        return Style(fontSize=size)
    align = _TEXT_ALIGNS.get(raw)
    if align is not None:
        return Style(textAlign=align)
    color = _colorValue(raw)
    return None if color is None else Style(color=color)


def _fontUtility(raw: str) -> Style | None:
    if not raw:
        return None
    weight = _FONT_WEIGHTS.get(raw)
    if weight is not None:
        return Style(fontWeight=weight)
    return Style(fontFamily=raw)


def _boxUtility(token: str) -> Style | None:
    negative = token.startswith("-")
    body = token[1:] if negative else token

    if body.startswith("gap-"):
        if negative:
            return None
        raw = body[len("gap-") :]
        if raw.startswith("x-"):
            value = _lengthValue(raw[2:])
            return None if value is None else Style(columnGap=value)
        if raw.startswith("y-"):
            value = _lengthValue(raw[2:])
            return None if value is None else Style(rowGap=value)
        value = _lengthValue(raw)
        return None if value is None else Style(gap=value)

    for prefix, attr in _SIZES.items():
        if body.startswith(prefix + "-"):
            if negative:
                return None
            value = _sizeValue(body[len(prefix) + 1 :])
            return None if value is None else _fields((attr,), value)

    prefix, separator, raw = body.partition("-")
    if not separator or not raw:
        return None

    padding = _PADDING.get(prefix)
    if padding is not None:
        if negative:
            return None
        value = _lengthValue(raw)
        return None if value is None else _fields(padding, value)

    margin = _MARGIN.get(prefix)
    if margin is not None:
        value = _lengthValue(raw, negative=negative)
        return None if value is None else _fields(margin, value)

    inset = _INSETS.get(prefix)
    if inset is not None:
        value = _lengthValue(raw, negative=negative)
        return None if value is None else _fields((inset,), value)
    return None


def resolveUtilityClass(token: str) -> Style | None:
    """Return the style for one utility class, or ``None`` when it is unknown."""
    static = _STATIC.get(token)
    if static is not None:
        return static
    if token == "rounded":
        return Style(borderRadius="sm")
    if token.startswith("rounded-"):
        radius = _RADII.get(token[len("rounded-") :])
        return None if radius is None else Style(borderRadius=radius)
    if token == "border" or token.startswith("border-"):
        return _borderUtility(token)
    if token.startswith("bg-"):
        color = _colorValue(token[len("bg-") :])
        return None if color is None else Style(backgroundColor=color)
    if token.startswith("text-"):
        return _textUtility(token[len("text-") :])
    if token.startswith("font-"):
        return _fontUtility(token[len("font-") :])
    if token.startswith("items-"):
        align = _ALIGNS.get(token[len("items-") :])
        return None if align is None else Style(alignItems=align)
    if token.startswith("self-"):
        align = _ALIGNS.get(token[len("self-") :])
        return None if align is None else Style(alignSelf=align)
    if token.startswith("justify-"):
        justify = _JUSTIFIES.get(token[len("justify-") :])
        return None if justify is None else Style(justifyContent=justify)
    if token.startswith("opacity-"):
        number = _number(token[len("opacity-") :])
        if number is None or not 0.0 <= number <= 100.0:
            return None
        return Style(opacity=number / 100.0)
    if token.startswith("z-"):
        number = _number(token[len("z-") :])
        if number is None or not number.is_integer():
            return None
        return Style(zIndex=int(number))
    if token.startswith("flex-"):
        number = _number(token[len("flex-") :])
        if number is None or number < 0:
            return None
        return Style(flexGrow=number)
    if token.startswith("grow-"):
        number = _number(token[len("grow-") :])
        if number is None or number < 0:
            return None
        return Style(flexGrow=number)
    if token.startswith("shrink-"):
        number = _number(token[len("shrink-") :])
        if number is None or number < 0:
            return None
        return Style(flexShrink=number)
    return _boxUtility(token)


def resolveClassName(className: str, sheet: StyleSheet | None = None) -> Style:
    """Resolve a space-separated ``className`` against named classes and utilities.

    Named classes from *sheet* take precedence over utility classes with the
    same name; tokens merge left to right so later classes win.
    """
    merged = Style()
    for token in className.split():
        style: Style | None
        if sheet is not None and token in sheet.classes:
            style = sheet.classes[token]
        else:
            style = resolveUtilityClass(token)
            if style is None:
                if sheet is not None:
                    raise KeyError(f"unknown style class: {token}")
                raise RuntimeError(
                    f"className {className!r} used without a stylesheet on the root; "
                    f"{token!r} is not a utility class"
                )
        merged = mergeStyles(merged, style)
    return merged
