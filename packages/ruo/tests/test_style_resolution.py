"""Tests for style normalization, token resolution and runtime integration."""

from __future__ import annotations

import pytest

from ruo import Element, Root, Text, View, component
from ruo.style import (
    AUTO,
    DEFAULT_THEME,
    Percent,
    Style,
    StyleSheet,
    Theme,
    defineStyles,
    mergeStyles,
    normalizeStyle,
    resolveStyle,
)
from ruo_test import HeadlessBackend, Node, toDict


def makeRoot(
    *, theme: Theme = DEFAULT_THEME, styles: StyleSheet | None = None
) -> tuple[Root, Node]:
    backend = HeadlessBackend()
    container = backend.createRoot()
    return Root(backend, container, theme=theme, styles=styles), container


# -- normalizeStyle ---------------------------------------------------------


def test_normalize_style_accepts_none_and_style() -> None:
    assert normalizeStyle(None) == Style()
    style = Style(padding=8)
    assert normalizeStyle(style) is style


def test_normalize_style_accepts_mapping() -> None:
    assert normalizeStyle({"padding": 8, "color": "accent"}) == Style(padding=8, color="accent")


def test_normalize_style_merges_sequences_left_to_right() -> None:
    merged = normalizeStyle([Style(padding=8), None, {"padding": 16, "color": "red"}])
    assert merged == Style(padding=16, color="red")


def test_normalize_style_rejects_unknown_property() -> None:
    with pytest.raises(TypeError, match="notAStyleProperty"):
        normalizeStyle({"notAStyleProperty": 1})


def test_normalize_style_rejects_invalid_value() -> None:
    with pytest.raises(TypeError, match="invalid style"):
        normalizeStyle(42)


# -- resolveStyle -----------------------------------------------------------


def test_resolve_style_resolves_length_tokens_and_percentages() -> None:
    resolved = resolveStyle(Style(padding="lg", width="50%", height="auto", gap=12), DEFAULT_THEME)
    assert resolved.padding == 16.0
    assert resolved.width == Percent(50)
    assert resolved.height is AUTO
    assert resolved.gap == 12.0


def test_resolve_style_resolves_colors_and_fonts() -> None:
    resolved = resolveStyle(
        Style(backgroundColor="accent/50", color="on-accent", borderColor="#fff", fontFamily="mono")
    )
    assert resolved.backgroundColor == "#7C5CFF/50"
    assert resolved.color == "#FFFFFF"
    assert resolved.borderColor == "#fff"
    assert resolved.fontFamily == "JetBrains Mono"


def test_resolve_style_leaves_unset_fields_unset() -> None:
    assert resolveStyle(Style(padding="sm"), DEFAULT_THEME) == Style(padding=8.0)


def test_resolve_style_uses_custom_theme() -> None:
    theme = Theme(spacing={"huge": 64}, colors={"brand": "#123456"})
    resolved = resolveStyle(Style(padding="huge", color="brand"), theme)
    assert resolved.padding == 64.0
    assert resolved.color == "#123456"


def test_resolve_style_rejects_unknown_token() -> None:
    with pytest.raises(KeyError, match="missing-token"):
        resolveStyle(Style(padding="missing-token"), DEFAULT_THEME)


def test_radius_tokens_win_over_colliding_spacing_tokens() -> None:
    resolved = resolveStyle(Style(borderRadius="md", padding="md"))
    assert resolved.borderRadius == 14.0
    assert resolved.padding == 12.0


# -- runtime integration ----------------------------------------------------


def test_class_name_is_resolved_against_the_stylesheet() -> None:
    sheet = defineStyles({"card": Style(padding="lg", backgroundColor="surface")})
    root, container = makeRoot(styles=sheet)
    root.render(View(className="card", children=[Text(children=["hi"])]))

    node = toDict(container)["children"][0]
    assert node["props"] == {"style": Style(padding=16.0, backgroundColor="#14161C")}
    assert "className" not in node["props"]


def test_utility_class_name_resolves_without_a_stylesheet() -> None:
    root, container = makeRoot()
    root.render(
        View(
            className="flex flex-col gap-4 p-2 bg-surface",
            children=[Text(children=["hi"])],
        )
    )

    props = toDict(container)["children"][0]["props"]
    assert props["style"] == Style(
        display="flex",
        flexDirection="column",
        gap=16.0,
        padding=8.0,
        backgroundColor="#14161C",
    )


def test_utility_class_names_resolve_in_the_root_theme() -> None:
    theme = Theme(
        spacing={"huge": 64},
        radii={"full": 9999},
        colors={"brand": "#00AAFF"},
    )
    root, container = makeRoot(theme=theme)
    root.render(View(className="bg-brand w-1/2 rounded-full", children=[]))

    props = toDict(container)["children"][0]["props"]
    assert props["style"] == Style(
        backgroundColor="#00AAFF", width=Percent(50), borderRadius=9999.0
    )


def test_named_class_utility_and_inline_style_merge_in_order() -> None:
    sheet = defineStyles({"card": Style(padding="lg", backgroundColor="surface")})
    root, container = makeRoot(styles=sheet)
    root.render(
        View(
            className="card gap-4 p-2",
            style={"padding": 2},
            children=[Text(children=["hi"])],
        )
    )

    props = toDict(container)["children"][0]["props"]
    assert props["style"] == Style(padding=2.0, backgroundColor="#14161C", gap=16.0)


def test_inline_style_overrides_class_name() -> None:
    sheet = defineStyles({"card": Style(padding="lg", borderRadius="md")})
    root, container = makeRoot(styles=sheet)
    root.render(View(className="card", style=Style(padding=4), children=[Text(children=["hi"])]))

    props = toDict(container)["children"][0]["props"]
    assert props["style"] == Style(padding=4.0, borderRadius=14.0)


def test_style_accepts_mapping_and_sequence() -> None:
    sheet = defineStyles({"base": Style(padding=8)})
    root, container = makeRoot(styles=sheet)
    root.render(
        View(
            className="base",
            style=[{"padding": 12}, Style(gap="sm"), None],
            children=[Text(children=["hi"])],
        )
    )

    props = toDict(container)["children"][0]["props"]
    assert props["style"] == Style(padding=12.0, gap=8.0)


def test_style_tokens_are_resolved_before_reaching_the_backend() -> None:
    root, container = makeRoot()
    root.render(
        View(
            style=Style(width="50%", padding="md", color="accent/80"),
            children=[Text(children=["hi"])],
        )
    )

    props = toDict(container)["children"][0]["props"]
    assert props["style"] == Style(width=Percent(50), padding=12.0, color="#7C5CFF/80")


def test_custom_theme_tokens_flow_into_host_props() -> None:
    theme = Theme(spacing={"hero": 72}, colors={"brand": "#00AAFF"})
    root, container = makeRoot(theme=theme)
    root.render(View(style=Style(padding="hero", backgroundColor="brand"), children=[]))

    props = toDict(container)["children"][0]["props"]
    assert props["style"] == Style(padding=72.0, backgroundColor="#00AAFF")


def test_style_props_update_and_clear_on_rerender() -> None:
    sheet = defineStyles({"a": Style(padding=8), "b": Style(padding=16)})
    root, container = makeRoot(styles=sheet)
    root.render(View(className="a"))
    root.render(View(className="b"))
    assert toDict(container)["children"][0]["props"]["style"] == Style(padding=16.0)

    root.render(View())
    assert toDict(container)["children"][0]["props"] == {}


def test_style_props_resolve_inside_components() -> None:
    @component
    def Card() -> Element:
        return View(style={"padding": "sm"}, children=[Text(children=["body"])])

    root, container = makeRoot()
    root.render(Card())
    node = toDict(container)["children"][0]
    assert node["props"] == {"style": Style(padding=8.0)}


def test_unknown_class_name_raises_key_error() -> None:
    root, _ = makeRoot(styles=defineStyles({}))
    with pytest.raises(KeyError, match="nope"):
        root.render(View(className="nope"))


def test_class_name_without_stylesheet_raises() -> None:
    root, _ = makeRoot()
    with pytest.raises(RuntimeError, match="stylesheet"):
        root.render(View(className="card"))


def test_invalid_style_property_raises_type_error() -> None:
    root, _ = makeRoot()
    with pytest.raises(TypeError, match="bogus"):
        root.render(View(style={"bogus": 1}))


def test_merge_styles_still_works_with_normalized_styles() -> None:
    merged = mergeStyles(normalizeStyle({"padding": 4}), normalizeStyle(Style(padding=8)))
    assert merged == Style(padding=8)


def test_empty_stylesheet_resolves_empty_class() -> None:
    sheet = StyleSheet({})
    assert sheet.resolve(None) == Style()
    with pytest.raises(KeyError):
        sheet.resolve("missing")
