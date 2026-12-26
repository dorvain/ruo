"""Tests for the official Ruo UI components and themes."""

from __future__ import annotations

from typing import Any

import pytest

from ruo import Element, Text, View, component
from ruo.layout import Frame
from ruo.style import Percent, Style, Theme
from ruo_test import nodeText, render
from ruo_ui import (
    Button,
    Card,
    Divider,
    Heading,
    Screen,
    Spacer,
    TextField,
    ThemeProvider,
    darkTheme,
    lightTheme,
    useTheme,
)


def styleOf(result: Any, testID: str) -> Style:
    style = result.getByTestID(testID).props["style"]
    assert isinstance(style, Style)
    return style


def test_screen_fills_the_viewport_with_the_background_token() -> None:
    result = render(Screen(children=[Text(children=["hi"])]))
    node = result.getByKind("View")
    assert node.frame == Frame(0, 0, 390, 844)
    assert node.props["style"] == Style(
        width=Percent(100), height=Percent(100), backgroundColor="#0B0C10", padding=16.0
    )


def test_screen_style_overrides_defaults() -> None:
    result = render(Screen(style=Style(padding=4, backgroundColor="#123456")))
    node = result.getByKind("View")
    assert node.props["style"] == Style(
        width=Percent(100), height=Percent(100), backgroundColor="#123456", padding=4.0
    )


def test_heading_applies_level_typography() -> None:
    result = render(
        View(
            style=Style(alignItems="flex-start"),
            children=[Heading(level=1, children=["Title"])],
        )
    )
    title = result.getByText("Title")
    assert title.props["style"] == Style(
        fontSize=28.0, fontWeight=700, color="#F2F3F7", letterSpacing=-0.5
    )


def test_heading_level_and_style_override() -> None:
    result = render(
        View(
            style=Style(alignItems="flex-start"),
            children=[
                Heading(level=2, children=["Sub"]),
                Heading(level=3, style=Style(color="accent"), children=["Small"]),
            ],
        )
    )
    assert result.getByText("Sub").props["style"].fontSize == 22.0
    small = result.getByText("Small").props["style"]
    assert small.fontSize == 18.0
    assert small.color == "#7C5CFF"


def test_heading_rejects_unknown_level() -> None:
    with pytest.raises(ValueError, match="level"):
        render(Heading(level=7, children=["bad"]))


def test_button_primary_renders_tokens_and_handles_press() -> None:
    presses: list[int] = []
    result = render(
        Screen(
            children=[
                Button(title="Save", testID="save", onPress=lambda: presses.append(1)),
            ]
        )
    )
    button = result.getByTestID("save")
    style = styleOf(result, "save")
    assert style.backgroundColor == "#7C5CFF"
    assert style.borderRadius == 14.0
    assert style.flexDirection == "row"
    assert style.justifyContent == "center"
    assert style.alignItems == "center"

    label = result.getByText("Save")
    assert label.props["style"].color == "#FFFFFF"

    result.fireEvent(button, "press")
    assert presses == [1]


def test_button_disabled_has_no_handler_and_is_dimmed() -> None:
    presses: list[int] = []
    result = render(
        Button(title="Nope", testID="nope", disabled=True, onPress=lambda: presses.append(1))
    )
    button = result.getByTestID("nope")
    assert "onPress" not in button.props
    assert button.props.get("disabled") is True
    assert styleOf(result, "nope").opacity == 0.4

    with pytest.raises(AssertionError):
        result.fireEvent(button, "press")


def test_button_variants_use_theme_tokens() -> None:
    result = render(
        View(
            style=Style(flexDirection="row"),
            children=[
                Button(title="Secondary", variant="secondary", testID="secondary"),
                Button(title="Danger", variant="danger", testID="danger"),
                Button(title="Ghost", variant="ghost", testID="ghost"),
            ],
        )
    )
    assert styleOf(result, "secondary").backgroundColor == "#1C1F27"
    assert styleOf(result, "danger").backgroundColor == "#FF5C5C"
    assert styleOf(result, "ghost").backgroundColor is None


def test_button_style_overrides_defaults() -> None:
    result = render(Button(title="Custom", testID="custom", style={"borderRadius": 4}))
    assert styleOf(result, "custom").borderRadius == 4.0


def test_card_renders_a_surface_with_children() -> None:
    result = render(Card(testID="card", children=[Text(children=["body"])]))
    style = styleOf(result, "card")
    assert style.backgroundColor == "#14161C"
    assert style.borderRadius == 20.0
    assert style.padding == 16.0
    assert style.gap == 8.0
    assert result.getByText("body")


def test_divider_is_a_hairline() -> None:
    result = render(View(children=[Divider(testID="line")]))
    assert styleOf(result, "line") == Style(height=1.0, backgroundColor="#FFFFFF14")


def test_spacer_uses_the_spacing_scale() -> None:
    result = render(View(children=[Spacer(), Spacer(size="xl", testID="big")]))
    views = result.getAllByKind("View")
    assert views[1].props["style"] == Style(height=8.0)
    assert views[2].props["style"] == Style(height=24.0)


def test_text_field_wires_label_input_and_error() -> None:
    changes: list[str] = []
    result = render(
        TextField(
            label="Email",
            value="a@b.c",
            placeholder="you@example.com",
            error="Invalid address",
            testID="email",
            onChangeText=changes.append,
        )
    )
    assert result.getByText("Email")
    assert result.getByText("Invalid address")
    field = result.getByTestID("email")
    assert field.kind == "TextInput"
    assert field.props["value"] == "a@b.c"
    assert field.props["placeholder"] == "you@example.com"

    result.fireEvent(field, "changeText", "x@y.z")
    assert changes == ["x@y.z"]


def test_text_field_without_label_or_error_is_just_the_input() -> None:
    result = render(TextField(testID="plain", value=""))
    assert result.getAllByKind("TextInput") == [result.getByTestID("plain")]


def test_theme_provider_supplies_the_default_and_custom_themes() -> None:
    seen: list[Theme] = []

    @component
    def Probe() -> Element:
        seen.append(useTheme())
        return Text(children=["probe"])

    render(Probe())
    assert seen[-1] is darkTheme

    custom = Theme(spacing={"md": 20})
    render(ThemeProvider(theme=custom, children=[Probe()]))
    assert seen[-1] is custom


def test_light_theme_is_distinct_from_dark() -> None:
    assert darkTheme is not lightTheme
    assert darkTheme.colors["bg"] == "#0B0C10"
    assert lightTheme.colors["bg"] == "#F7F8FA"
    assert set(darkTheme.colors) == set(lightTheme.colors)


def test_light_theme_resolves_tokens_through_the_root() -> None:
    result = render(Screen(style=Style(padding=0)), theme=lightTheme)
    assert result.getByKind("View").props["style"].backgroundColor == "#F7F8FA"


def test_theme_provider_applies_tokens_to_descendant_ui_components() -> None:
    result = render(
        ThemeProvider(
            theme=lightTheme,
            children=[
                Screen(
                    testID="screen",
                    style=Style(padding=0),
                    children=[
                        Card(
                            testID="card",
                            children=[Heading(level=1, children=["Title"])],
                        )
                    ],
                )
            ],
        )
    )
    assert styleOf(result, "screen").backgroundColor == "#F7F8FA"
    assert styleOf(result, "card").backgroundColor == "#FFFFFF"
    assert result.getByText("Title").props["style"].color == "#111318"


def test_node_text_helper_works_with_ui_components() -> None:
    result = render(Button(title="Go", testID="go"))
    assert nodeText(result.getByTestID("go")) == "Go"
