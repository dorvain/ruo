"""Transform JSX embedded in Python source into plain Python.

The transform is syntax-directed: it scans Python source and, when it finds
``<`` in expression position followed by a capitalized tag name (or a
fragment ``<>``), it parses the JSX element and rewrites it as calls::

    <View className="screen">
        <Text>Hello {name}</Text>
    </View>

becomes::

    View(className="screen", children=[
        Text(children=["Hello ", name]),
    ])

Tags are rewritten in place, so line numbers are preserved and tracebacks
point at the original file. Text inside f-strings and string literals is left
untouched.
"""

from __future__ import annotations

import html
import keyword
import re

__all__ = ["JSXSyntaxError", "transform"]


class JSXSyntaxError(SyntaxError):
    """Raised when a JSX element cannot be parsed."""


_TAG_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*")

_EXPRESSION_START = frozenset(
    {
        "(",
        "[",
        "{",
        ",",
        ":",
        "=",
        ";",
        "+",
        "-",
        "*",
        "/",
        "%",
        "@",
        "&",
        "|",
        "^",
        "~",
        "<",
        ">",
        "return",
        "lambda",
        "and",
        "or",
        "not",
        "if",
        "elif",
        "else",
        "while",
        "with",
        "from",
        "in",
        "is",
        "yield",
        "await",
        "assert",
        "raise",
        "for",
        "->",
    }
)


def transform(source: str, filename: str = "<unknown>") -> str:
    """Rewrite every JSX element in *source* as Python calls."""
    return _Transformer(source, filename).run()


def _cleanText(text: str) -> str:
    """Apply the JSX whitespace rules.

    Ported from Babel's ``cleanJSXElementLiteralChild``: tabs become spaces,
    whitespace touching a newline is trimmed, non-empty lines are joined with
    a single space.
    """
    lines = re.split(r"\r\n|\n|\r", text)

    lastNonEmptyLine = 0
    for index, line in enumerate(lines):
        if line.strip(" \t"):
            lastNonEmptyLine = index

    parts: list[str] = []
    for index, line in enumerate(lines):
        isFirstLine = index == 0
        isLastLine = index == len(lines) - 1
        isLastNonEmptyLine = index == lastNonEmptyLine

        trimmed = line.replace("\t", " ")
        if not isFirstLine:
            trimmed = trimmed.lstrip(" ")
        if not isLastLine:
            trimmed = trimmed.rstrip(" ")

        if trimmed:
            if not isLastNonEmptyLine:
                trimmed += " "
            parts.append(trimmed)

    return "".join(parts)


class _Transformer:
    """Character-level scanner that rewrites JSX in place."""

    def __init__(self, source: str, filename: str) -> None:
        self.source = source
        self.filename = filename
        self.i = 0
        self.out: list[str] = []
        self.last = ""

    # -- entry point ------------------------------------------------------

    def run(self) -> str:
        self._python(stop_at_brace=False)
        return "".join(self.out)

    # -- low-level helpers -------------------------------------------------

    def _peek(self, offset: int = 0) -> str:
        index = self.i + offset
        return self.source[index] if index < len(self.source) else ""

    def _startswith(self, text: str) -> bool:
        return self.source.startswith(text, self.i)

    def _emit(self, text: str) -> None:
        self.out.append(text)

    def _advance(self, count: int = 1) -> None:
        self.i += count

    def _error(self, message: str) -> JSXSyntaxError:
        line = self.source.count("\n", 0, self.i) + 1
        column = self.i - self.source.rfind("\n", 0, self.i)
        return JSXSyntaxError(f"{self.filename}:{line}:{column}: {message}")

    def _skip_space(self) -> None:
        start = self.i
        while self.i < len(self.source) and self.source[self.i] in " \t\r\n":
            self._advance()
        self._emit("\n" * self.source[start : self.i].count("\n"))

    def _expect(self, text: str) -> None:
        if not self._startswith(text):
            raise self._error(f"expected {text!r}")
        self._advance(len(text))

    # -- Python scanning ---------------------------------------------------

    def _python(self, *, stop_at_brace: bool) -> None:
        depth = 0
        while self.i < len(self.source):
            ch = self.source[self.i]

            if stop_at_brace and ch == "}" and depth == 0:
                return

            if ch == "#":
                end = self.source.find("\n", self.i)
                end = len(self.source) if end == -1 else end
                self._emit(self.source[self.i : end])
                self._advance(end - self.i)
                continue

            if ch in "'\"":
                self._string()
                self.last = "str"
                continue

            if ch == "<" and self._is_jsx_start():
                self._element()
                continue

            if ch == "{":
                depth += 1
                self._emit(ch)
                self._advance()
                self.last = "{"
                continue

            if ch == "}":
                depth -= 1
                self._emit(ch)
                self._advance()
                self.last = "}"
                continue

            if ch.isalpha() or ch == "_":
                start = self.i
                while self.i < len(self.source) and (
                    self.source[self.i].isalnum() or self.source[self.i] == "_"
                ):
                    self._advance()
                word = self.source[start : self.i]
                self._emit(word)
                self.last = word
                continue

            if ch.isdigit():
                start = self.i
                while self.i < len(self.source) and (
                    self.source[self.i].isalnum() or self.source[self.i] in "._"
                ):
                    self._advance()
                self._emit(self.source[start : self.i])
                self.last = "number"
                continue

            self._emit(ch)
            if not ch.isspace():
                self.last = ch
            self._advance()

    def _string(self) -> None:
        quote = self.source[self.i]
        triple = self._startswith(quote * 3)
        terminator = quote * 3 if triple else quote
        self._emit(terminator)
        self._advance(len(terminator))
        while self.i < len(self.source):
            if self.source[self.i] == "\\":
                self._emit(self.source[self.i : self.i + 2])
                self._advance(2)
                continue
            if self._startswith(terminator):
                self._emit(terminator)
                self._advance(len(terminator))
                return
            self._emit(self.source[self.i])
            self._advance()

    def _is_jsx_start(self) -> bool:
        if self.last not in _EXPRESSION_START:
            return False
        nxt = self._peek(1)
        if nxt == ">":
            return True
        return nxt.isalpha() and nxt.isupper()

    # -- JSX parsing --------------------------------------------------------

    def _element(self) -> None:
        self._expect("<")

        if self._peek() == ">":
            self._advance()
            self._emit("[")
            self._children(closing=None)
            self._emit("]")
            self.last = "]"
            return

        name = self._tag_name()
        self._emit(name)
        self._emit("(")
        self.last = "("

        if self._attributes():
            self._emit(")")
            self.last = ")"
            return

        self._emit("children=[")
        self._children(closing=name)
        self._emit("])")
        self.last = ")"

    def _tag_name(self) -> str:
        match = _TAG_NAME_RE.match(self.source, self.i)
        if match is None:
            raise self._error("expected a JSX tag name")
        name = match.group(0)
        if not name[0].isupper():
            raise self._error("JSX tag names must be capitalized")
        self._advance(len(name))
        return name

    def _attributes(self) -> bool:
        """Parse attributes; return True when the tag is self-closing."""
        while True:
            self._skip_space()
            ch = self._peek()

            if not ch:
                raise self._error("unterminated JSX tag")
            if ch == "/" and self._peek(1) == ">":
                self._advance(2)
                return True
            if ch == ">":
                self._advance()
                return False

            if ch == "{":
                self._advance()
                if self._startswith("..."):
                    self._advance(3)
                elif self._startswith("**"):
                    self._advance(2)
                else:
                    raise self._error("expected a spread attribute")
                self._emit("**(")
                self.last = "("
                self._python(stop_at_brace=True)
                self._expect("}")
                self._emit("),")
                continue

            name = self._attribute_name()
            self._skip_space()

            if self._peek() != "=":
                self._emit_property(name, "True")
                continue

            self._advance()
            self._skip_space()
            value_start = self._peek()

            if value_start in "'\"":
                value = self._jsx_string()
                self._emit_property(name, repr(html.unescape(value)))
                self._emit("\n" * len(re.findall(r"\r\n|\r|\n", value)))
            elif value_start == "{":
                self._advance()
                start = len(self.out)
                self._emit("(")
                self.last = "("
                self._python(stop_at_brace=True)
                self._expect("}")
                self._emit(")")
                code = "".join(self.out[start:])
                del self.out[start:]
                self._emit_property(name, code)
            else:
                raise self._error(f"invalid value for attribute {name!r}")

    def _attribute_name(self) -> str:
        start = self.i
        if not (self._peek().isalpha() or self._peek() == "_"):
            raise self._error("expected an attribute name")
        self._advance()
        while self.i < len(self.source) and (
            self.source[self.i].isalnum() or self.source[self.i] in "_-"
        ):
            self._advance()
        return self.source[start : self.i]

    def _emit_property(self, name: str, code: str) -> None:
        if name.isidentifier() and not keyword.iskeyword(name):
            self._emit(f"{name}={code},")
        else:
            self._emit(f"**{{{name!r}: {code}}},")

    def _jsx_string(self) -> str:
        quote = self._peek()
        self._advance()
        start = self.i
        while self.i < len(self.source) and self.source[self.i] != quote:
            self._advance()
        if self.i >= len(self.source):
            raise self._error("unterminated JSX string")
        value = self.source[start : self.i]
        self._advance()
        return value

    def _children(self, *, closing: str | None) -> None:
        while True:
            if self.i >= len(self.source):
                raise self._error("unterminated JSX element")
            ch = self.source[self.i]

            if ch == "<" and self._peek(1) == "/":
                self._closing_tag(closing)
                return
            if ch == "<":
                self._element()
                self._emit(",")
                continue
            if ch == "{" and self._jsx_comment():
                continue
            if ch == "{":
                self._advance()
                self._emit("(")
                self.last = "("
                self._python(stop_at_brace=True)
                self._expect("}")
                self._emit("),")
                continue

            start = self.i
            while self.i < len(self.source) and self.source[self.i] not in "<{":
                self._advance()
            raw = self.source[start : self.i]
            cleaned = _cleanText(html.unescape(raw))
            if cleaned:
                self._emit(f"{cleaned!r},")
                self._emit("\n" * raw.count("\n"))
            else:
                self._emit(raw)

    def _jsx_comment(self) -> bool:
        if self._peek() != "{":
            return False
        index = self.i + 1
        while index < len(self.source) and self.source[index] in " \t\r\n":
            index += 1
        if not self.source.startswith("/*", index):
            return False
        end = self.source.find("*/", index + 2)
        if end == -1:
            raise self._error("unterminated JSX comment")
        index = end + 2
        while index < len(self.source) and self.source[index] in " \t\r\n":
            index += 1
        if index >= len(self.source) or self.source[index] != "}":
            raise self._error("expected '}' after JSX comment")
        comment = self.source[self.i : index + 1]
        self._emit("\n" * comment.count("\n"))
        self._advance(index + 1 - self.i)
        return True

    def _closing_tag(self, expected: str | None) -> None:
        self._expect("<")
        self._expect("/")
        if self._peek() == ">":
            self._advance()
            if expected is not None:
                raise self._error(f"expected </{expected}>")
            return
        name = self._tag_name()
        self._skip_space()
        self._expect(">")
        if expected is None:
            raise self._error("expected </> to close a fragment")
        if name != expected:
            raise self._error(f"expected </{expected}> but found </{name}>")
