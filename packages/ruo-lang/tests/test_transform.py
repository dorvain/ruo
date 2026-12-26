"""Tests for the JSX transform."""

from __future__ import annotations

import pytest

from ruo_lang import JSXSyntaxError, transform

SINGLE_LINE_CASES = [
    ("x = <View />", "x = View()"),
    (
        'x = <View title="hi" count={n + 1} disabled />',
        "x = View(title='hi',count=(n + 1),disabled=True,)",
    ),
    ("x = <Text>Hello</Text>", "x = Text(children=['Hello',])"),
    ("x = <Text>Hello {name}</Text>", "x = Text(children=['Hello ',(name),])"),
    ("x = <><A /><B /></>", "x = [A(),B(),]"),
    ('s = "<View />"', 's = "<View />"'),
    ("# <View />", "# <View />"),
    ("x = a < b", "x = a < b"),
    ("x = a < B", "x = a < B"),
    ("x = (a) < B", "x = (a) < B"),
    ("x = <View {**props} />", "x = View(**(props),)"),
    ("x = <View {...props} />", "x = View(**(props),)"),
    ('x = <View class="card" />', "x = View(**{'class': 'card'},)"),
    ("x = <View class={cls} />", "x = View(**{'class': (cls)},)"),
    ("x = <View data-ready />", "x = View(**{'data-ready': True},)"),
    ("x = prefix + <View />", "x = prefix + View()"),
    (
        'x = <View aria-label="close" />',
        "x = View(**{'aria-label': 'close'},)",
    ),
    (
        "x = <View>{cond and <Text>hi</Text>}</View>",
        "x = View(children=[(cond and Text(children=['hi',])),])",
    ),
    ('d = {"a": <View />}', 'd = {"a": View()}'),
    ("x = <Text>it's fine</Text>", 'x = Text(children=["it\'s fine",])'),
    ("x = <Text>a &amp; b</Text>", "x = Text(children=['a & b',])"),
    ('x = <View title="a &amp; b" />', "x = View(title='a & b',)"),
    ("x = <Text>  spaced  </Text>", "x = Text(children=['  spaced  ',])"),
    ("x = <Text>\ta\t</Text>", "x = Text(children=[' a ',])"),
    ("x = <Text>{a}{b}</Text>", "x = Text(children=[(a),(b),])"),
    ("x = <Text>{a} {b}</Text>", "x = Text(children=[(a),' ',(b),])"),
    ("x = <Text> {a}</Text>", "x = Text(children=[' ',(a),])"),
    (
        "x = <View>{/* note */}<Text>hi</Text></View>",
        "x = View(children=[Text(children=['hi',]),])",
    ),
    (
        "x = <View><Text>hi</Text>{<Icon />}</View>",
        "x = View(children=[Text(children=['hi',]),(Icon()),])",
    ),
    ("x = <Comp first={a} icon={<Icon />} />", "x = Comp(first=(a),icon=(Icon()),)"),
    ("def f():\n    return <View />", "def f():\n    return View()"),
]


@pytest.mark.parametrize(("source", "expected"), SINGLE_LINE_CASES)
def test_transform(source: str, expected: str) -> None:
    result = transform(source)
    assert result == expected
    compile(result, "<test>", "exec")


MULTILINE_SOURCE = """\
def App():
    return <View>
        <Text>Hi</Text>
    </View>
"""

MULTILINE_EXPECTED = """\
def App():
    return View(children=[
        Text(children=['Hi',]),
    ])
"""


def test_multiline_keeps_line_numbers() -> None:
    result = transform(MULTILINE_SOURCE)
    assert result == MULTILINE_EXPECTED
    assert result.count("\n") == MULTILINE_SOURCE.count("\n")
    compile(result, "<test>", "exec")


def test_multiline_text_is_cleaned() -> None:
    source = "x = <Text>\n  Hello\n  World\n</Text>"
    result = transform(source)
    assert "Hello World" in result
    assert result.count("\n") == source.count("\n")
    compile(result, "<test>", "exec")


def test_multiline_jsx_comment_preserves_line_numbers() -> None:
    source = "x = <View>\n  {/* note\n  continues */}\n  <Text>hi</Text>\n</View>"
    result = transform(source)
    assert result.count("\n") == source.count("\n")
    compile(result, "<test>", "exec")


def test_multiline_opening_tag_preserves_line_numbers() -> None:
    source = 'x = <View\n  title="hi"\n  count={1}\n/>'
    result = transform(source)
    assert result.count("\n") == source.count("\n")
    compile(result, "<test>", "exec")


def test_multiline_attribute_string_preserves_line_numbers() -> None:
    source = 'x = <View title="first\nsecond" />'
    result = transform(source)
    assert result.count("\n") == source.count("\n")
    compile(result, "<test>", "exec")


def test_multiline_expression_whitespace_does_not_add_spaces() -> None:
    source = "x = <Text>\n  {a}\n  {b}\n</Text>"
    result = transform(source)
    assert result == "x = Text(children=[\n  (a),\n  (b),\n])"
    assert result.count("\n") == source.count("\n")
    compile(result, "<test>", "exec")


def test_lowercase_tag_is_not_transformed() -> None:
    assert transform("x = <view />") == "x = <view />"


@pytest.mark.parametrize(
    "source",
    [
        "x = <View>",
        "x = <View></Text>",
        "x = <>",
        "x = <View title={unclosed />",
        "x = <View title=unquoted />",
        "x = <View {props} />",
        "x = <View>{/* comment */</View>",
    ],
)
def test_errors(source: str) -> None:
    with pytest.raises(JSXSyntaxError):
        transform(source, "example.py")


def test_error_reports_location() -> None:
    with pytest.raises(JSXSyntaxError, match=r"example\.py:1:\d+"):
        transform("x = <View>", "example.py")
