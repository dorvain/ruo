"""Tests for the Toga application runner using an injected fake Toga."""

from __future__ import annotations

from typing import Any

import pytest

from ruo import Element, Text, View, component, useState
from ruo_toga import RuoApp, TogaBackend


class FakeStyle:
    def __init__(self) -> None:
        object.__setattr__(self, "values", {})

    def __setattr__(self, name: str, value: Any) -> None:
        self.values[name] = value

    def __getattr__(self, name: str) -> Any:
        try:
            return self.values[name]
        except KeyError:
            raise AttributeError(name) from None

    def __delattr__(self, name: str) -> None:
        self.values.pop(name, None)


class FakeWidget:
    def __init__(self, **kwargs: Any) -> None:
        self.style = FakeStyle()
        self.children: list[Any] = []
        self.id = kwargs.get("id")
        self.text = kwargs.get("text", "")
        self.value = kwargs.get("value")
        self.placeholder = kwargs.get("placeholder")
        self.enabled = True
        self._on_change: Any = None
        self._on_press: Any = None
        self.image: Any = None

    @property
    def on_change(self) -> Any:
        return self._on_change

    @on_change.setter
    def on_change(self, handler: Any) -> None:
        if handler is None:
            self._on_change = None
            return

        def bound(widget: FakeWidget, **kwargs: Any) -> None:
            handler(widget, **kwargs)

        self._on_change = lambda **kwargs: bound(self, **kwargs)

    @property
    def on_press(self) -> Any:
        return self._on_press

    @on_press.setter
    def on_press(self, handler: Any) -> None:
        if handler is None:
            self._on_press = None
            return
        self._on_press = lambda: handler(self)

    def add(self, child: Any) -> None:
        self.children.append(child)

    def remove(self, child: Any) -> None:
        self.children.remove(child)

    def insert(self, index: int, child: Any) -> None:
        self.children.insert(index, child)


class Box(FakeWidget):
    pass


class Label(FakeWidget):
    def __init__(self, text: str = "", **kwargs: Any) -> None:
        super().__init__(text=text, **kwargs)


class Button(FakeWidget):
    def __init__(self, text: str | None = None, **kwargs: Any) -> None:
        super().__init__(text=text, **kwargs)


class TextInput(FakeWidget):
    pass


class ImageView(FakeWidget):
    pass


class Image:
    def __init__(self, path: str) -> None:
        self.path = path


class FakeWindow:
    def __init__(self) -> None:
        self.size = (640, 480)


class FakeTogaApp:
    def __init__(
        self,
        *,
        formal_name: str | None = None,
        app_id: str | None = None,
        startup: Any = None,
    ) -> None:
        self.formal_name = formal_name
        self.app_id = app_id
        self.startup = startup
        self.main_window = FakeWindow()
        self.loops = 0
        self.exits = 0

    def main_loop(self) -> None:
        self.loops += 1

    def exit(self) -> None:
        self.exits += 1


class FakeToga:
    App = FakeTogaApp
    Box = Box
    Label = Label
    Button = Button
    TextInput = TextInput
    ImageView = ImageView
    Image = Image


def test_app_mounts_the_element_and_returns_root_content_on_startup() -> None:
    backend = TogaBackend(FakeToga())
    app = RuoApp(
        View(testID="screen", children=[Text(children=["Hello"])]),
        backend=backend,
        title="Demo",
        appId="org.example.demo",
        size=(390, 844),
    )
    assert app.app.formal_name == "Demo"
    assert app.app.app_id == "org.example.demo"
    assert app.container is None
    assert app.app.startup is not None

    content = app.app.startup(app.app)
    assert app.container is not None
    assert isinstance(app.container.widget, Box)
    assert content is app.container.widget
    assert app.app.main_window.size == (390, 844)
    view = content.children[0]
    assert isinstance(view, Box)
    assert view.id == "screen"
    label = view.children[0]
    assert isinstance(label, Label)
    assert label.text == "Hello"
    assert app.mount() is app.container
    assert app.app.startup(app.app) is content


def test_app_renders_state_changes_into_the_toga_tree() -> None:
    @component
    def Counter() -> Element:
        count, setCount = useState(0)

        def increment() -> None:
            setCount(count + 1)

        return View(
            testID="increment",
            onPress=increment,
            children=[Text(children=[f"Count: {count}"])],
        )

    backend = TogaBackend(FakeToga())
    app = RuoApp(Counter(), backend=backend)
    content = app.app.startup(app.app)
    button = content.children[0]
    assert isinstance(button, Button)
    assert button.text == "Count: 0"

    button.on_press()
    assert button.text == "Count: 1"


def test_run_and_exit_delegate_to_the_toga_app() -> None:
    app = RuoApp(View(), backend=TogaBackend(FakeToga()))
    app.run()
    assert app.app.loops == 1
    app.exit()
    assert app.app.exits == 1


def test_app_passes_theme_and_styles_to_the_root() -> None:
    from ruo.style import Style, Theme, defineStyles

    theme = Theme(spacing={"huge": 64}, colors={"brand": "#00AAFF"})
    sheet = defineStyles({"card": Style(padding="huge")})
    backend = TogaBackend(FakeToga())
    app = RuoApp(
        View(className="card gap-2 bg-brand"),
        backend=backend,
        theme=theme,
        styles=sheet,
    )
    assert app.root is None
    content = app.app.startup(app.app)
    assert app.root is not None
    assert app.root.theme is theme
    assert app.root.styles is sheet
    view = content.children[0]
    assert isinstance(view, Box)
    assert view.style.values["gap"] == 8.0
    assert view.style.values["background_color"] == "#00AAFF"


def test_app_without_toga_raises_the_install_hint() -> None:
    import sys

    if "toga" in sys.modules:
        pytest.skip("toga is already imported in this environment")
    with pytest.raises(ModuleNotFoundError, match=r"ruo-toga\[toga\]"):
        RuoApp(View())
