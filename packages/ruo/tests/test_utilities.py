"""Tests for Tailwind-like utility classes resolved through className."""

from __future__ import annotations

import pytest

from ruo.style import (
    AUTO,
    DEFAULT_THEME,
    Percent,
    Style,
    defineStyles,
    resolveStyle,
)
from ruo.utilities import resolveClassName, resolveUtilityClass


@pytest.mark.parametrize(
    ("token", "expected"),
    [
        ("flex", Style(display="flex")),
        ("grid", Style(display="grid")),
        ("block", Style(display="block")),
        ("hidden", Style(display="none")),
        ("flex-row", Style(flexDirection="row")),
        ("flex-col", Style(flexDirection="column")),
        ("flex-row-reverse", Style(flexDirection="row-reverse")),
        ("flex-wrap", Style(flexWrap="wrap")),
        ("flex-nowrap", Style(flexWrap="nowrap")),
        ("grow", Style(flexGrow=1.0)),
        ("grow-0", Style(flexGrow=0.0)),
        ("grow-2", Style(flexGrow=2.0)),
        ("shrink", Style(flexShrink=1.0)),
        ("shrink-0", Style(flexShrink=0.0)),
        ("flex-1", Style(flexGrow=1.0)),
        ("flex-3", Style(flexGrow=3.0)),
        ("items-center", Style(alignItems="center")),
        ("items-start", Style(alignItems="flex-start")),
        ("items-end", Style(alignItems="flex-end")),
        ("items-stretch", Style(alignItems="stretch")),
        ("items-baseline", Style(alignItems="baseline")),
        ("self-center", Style(alignSelf="center")),
        ("justify-between", Style(justifyContent="space-between")),
        ("justify-center", Style(justifyContent="center")),
        ("justify-evenly", Style(justifyContent="space-evenly")),
        ("relative", Style(position="relative")),
        ("absolute", Style(position="absolute")),
        ("fixed", Style(position="fixed")),
        ("sticky", Style(position="sticky")),
        ("static", Style(position="static")),
        ("overflow-hidden", Style(overflow="hidden")),
        ("overflow-scroll", Style(overflow="scroll")),
        ("overflow-visible", Style(overflow="visible")),
        ("p-0", Style(padding=0.0)),
        ("p-1", Style(padding=4.0)),
        ("p-2", Style(padding=8.0)),
        ("p-3", Style(padding=12.0)),
        ("p-0.5", Style(padding=2.0)),
        ("px-2", Style(paddingLeft=8.0, paddingRight=8.0)),
        ("py-4", Style(paddingTop=16.0, paddingBottom=16.0)),
        ("pt-1", Style(paddingTop=4.0)),
        ("pr-2", Style(paddingRight=8.0)),
        ("pb-3", Style(paddingBottom=12.0)),
        ("pl-4", Style(paddingLeft=16.0)),
        ("p-px", Style(padding=1.0)),
        ("p-[10px]", Style(padding="10px")),
        ("m-2", Style(margin=8.0)),
        ("mx-auto", Style(marginLeft="auto", marginRight="auto")),
        ("my-2", Style(marginTop=8.0, marginBottom=8.0)),
        ("mt-1", Style(marginTop=4.0)),
        ("mr-2", Style(marginRight=8.0)),
        ("mb-3", Style(marginBottom=12.0)),
        ("ml-4", Style(marginLeft=16.0)),
        ("-m-2", Style(margin=-8.0)),
        ("-mt-1", Style(marginTop=-4.0)),
        ("-mx-2", Style(marginLeft=-8.0, marginRight=-8.0)),
        ("gap-4", Style(gap=16.0)),
        ("gap-x-2", Style(columnGap=8.0)),
        ("gap-y-3", Style(rowGap=12.0)),
        ("top-0", Style(top=0.0)),
        ("right-2", Style(right=8.0)),
        ("bottom-1", Style(bottom=4.0)),
        ("left-3", Style(left=12.0)),
        ("-top-2", Style(top=-8.0)),
        ("w-8", Style(width=32.0)),
        ("h-4", Style(height=16.0)),
        ("w-full", Style(width="100%")),
        ("h-screen", Style(height="100%")),
        ("w-1/2", Style(width="50%")),
        ("w-1/3", Style(width="33.3333%")),
        ("h-2/5", Style(height="40%")),
        ("w-auto", Style(width="auto")),
        ("w-[120px]", Style(width="120px")),
        ("max-w-[300px]", Style(maxWidth="300px")),
        ("min-h-10", Style(minHeight=40.0)),
        ("min-w-4", Style(minWidth=16.0)),
        ("max-h-20", Style(maxHeight=80.0)),
        ("bg-accent", Style(backgroundColor="accent")),
        ("bg-[#112233]", Style(backgroundColor="#112233")),
        ("bg-accent/50", Style(backgroundColor="accent/50")),
        ("text-xs", Style(fontSize=12.0)),
        ("text-sm", Style(fontSize=14.0)),
        ("text-base", Style(fontSize=16.0)),
        ("text-lg", Style(fontSize=18.0)),
        ("text-xl", Style(fontSize=20.0)),
        ("text-2xl", Style(fontSize=24.0)),
        ("text-3xl", Style(fontSize=30.0)),
        ("text-4xl", Style(fontSize=36.0)),
        ("text-left", Style(textAlign="left")),
        ("text-center", Style(textAlign="center")),
        ("text-right", Style(textAlign="right")),
        ("text-justify", Style(textAlign="justify")),
        ("text-on-surface", Style(color="on-surface")),
        ("font-bold", Style(fontWeight=700)),
        ("font-normal", Style(fontWeight=400)),
        ("font-medium", Style(fontWeight=500)),
        ("font-semibold", Style(fontWeight=600)),
        ("font-extrabold", Style(fontWeight=800)),
        ("font-thin", Style(fontWeight=100)),
        ("font-light", Style(fontWeight=300)),
        ("font-mono", Style(fontFamily="mono")),
        ("rounded", Style(borderRadius="sm")),
        ("rounded-none", Style(borderRadius=0.0)),
        ("rounded-md", Style(borderRadius="md")),
        ("rounded-full", Style(borderRadius="full")),
        ("border", Style(borderWidth=1.0)),
        ("border-2", Style(borderWidth=2.0)),
        ("border-none", Style(borderWidth=0.0)),
        ("border-accent", Style(borderColor="accent")),
        ("border-[#fff]", Style(borderColor="#fff")),
        ("border-[2px]", Style(borderWidth="2px")),
        ("opacity-0", Style(opacity=0.0)),
        ("opacity-50", Style(opacity=0.5)),
        ("opacity-100", Style(opacity=1.0)),
        ("z-0", Style(zIndex=0)),
        ("z-10", Style(zIndex=10)),
    ],
)
def test_resolve_utility_class(token: str, expected: Style) -> None:
    assert resolveUtilityClass(token) == expected


@pytest.mark.parametrize(
    "token",
    [
        "",
        "unknown",
        "p",
        "p-",
        "p-unknown",
        "p-[",
        "m-nope",
        "w-nope",
        "w-1/0",
        "h-1/x",
        "rounded-huge",
        "bg-",
        "text-",
        "font-",
        "items-nope",
        "self-nope",
        "justify-nope",
        "opacity-101",
        "opacity-nope",
        "z-1.5",
        "flex--1",
        "grow-nope",
        "border-",
        "-p-2",
        "-w-2",
        "gap-nope",
    ],
)
def test_unknown_utility_returns_none(token: str) -> None:
    assert resolveUtilityClass(token) is None


def test_utilities_resolve_against_the_theme() -> None:
    style = resolveStyle(
        resolveClassName("flex gap-4 p-2 w-1/2 bg-surface rounded-full text-accent"),
        DEFAULT_THEME,
    )
    assert style.display == "flex"
    assert style.gap == 16.0
    assert style.padding == 8.0
    assert style.width == Percent(50.0)
    assert style.backgroundColor == "#14161C"
    assert style.borderRadius == 9999.0
    assert style.color == "#7C5CFF"


def test_box_sizing_tokens_resolve_to_auto_and_percent() -> None:
    style = resolveStyle(resolveClassName("w-auto mx-auto h-full"), DEFAULT_THEME)
    assert style.width is AUTO
    assert style.marginLeft is AUTO
    assert style.marginRight is AUTO
    assert style.height == Percent(100.0)


def test_resolve_class_name_merges_tokens_left_to_right() -> None:
    assert resolveClassName("p-2 p-4") == Style(padding=16.0)
    assert resolveClassName("flex flex-col gap-2 gap-4") == Style(
        display="flex", flexDirection="column", gap=16.0
    )


def test_resolve_class_name_returns_empty_style_for_blank_input() -> None:
    assert resolveClassName("") == Style()
    assert resolveClassName("   ") == Style()


def test_named_classes_take_precedence_over_utilities_with_the_same_name() -> None:
    sheet = defineStyles({"p-2": Style(padding=99.0), "card": Style(padding="lg")})
    assert resolveClassName("p-2", sheet) == Style(padding=99.0)
    assert resolveClassName("card gap-4", sheet) == Style(padding="lg", gap=16.0)


def test_resolve_class_name_raises_for_unknown_class_with_sheet() -> None:
    sheet = defineStyles({"card": Style(padding=8)})
    with pytest.raises(KeyError, match="nope"):
        resolveClassName("card nope", sheet)


def test_resolve_class_name_requires_a_sheet_for_non_utilities() -> None:
    with pytest.raises(RuntimeError, match="stylesheet"):
        resolveClassName("card")


def test_resolve_class_name_accepts_utilities_without_a_sheet() -> None:
    assert resolveClassName("flex gap-2") == Style(display="flex", gap=8.0)
