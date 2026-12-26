"""Toga backend tests that run when Toga is installed."""

from __future__ import annotations

from typing import Any

import pytest

from ruo import (
    Element,
    HostConfig,
    Image,
    LayoutHostConfig,
    Root,
    Text,
    TextInput,
    View,
    component,
    useState,
)
from ruo.style import Style
from ruo_toga import TogaBackend, TogaNode

toga: Any = pytest.importorskip("toga")

pytestmark = pytest.mark.toga


def mount(element: Any) -> tuple[TogaBackend, TogaNode, Root, TogaNode]:
    backend = TogaBackend()
    container = backend.createRoot()
    root = Root(backend, container)
    root.render(element)
    node = container.children[0]
    assert isinstance(node, TogaNode)
    return backend, container, root, node


def color(value: str) -> Any:
    box = toga.Box()
    box.style.background_color = value
    return box.style.background_color


def test_backend_satisfies_host_config() -> None:
    backend: HostConfig = TogaBackend()
    assert TogaBackend.name == "toga"
    for method in (
        "createRoot",
        "createInstance",
        "updateInstance",
        "appendChild",
        "removeChild",
        "createText",
        "updateText",
    ):
        assert callable(getattr(backend, method))
    assert not isinstance(backend, LayoutHostConfig)


def test_create_root_returns_a_box_node() -> None:
    backend = TogaBackend()
    root = backend.createRoot()
    assert isinstance(root, TogaNode)
    assert root.kind == "root"
    assert isinstance(root.widget, toga.Box)
    assert root.children == []


def test_view_props_and_supported_styles_map_to_pack() -> None:
    _, _, _, node = mount(
        View(
            testID="card",
            style=Style(
                backgroundColor="#112233",
                width=120,
                height=40,
                flexDirection="column",
                alignItems="center",
                justifyContent="flex-end",
                gap=8,
                flexGrow=1,
                marginTop=10,
                marginLeft=4,
                padding=4,
                borderRadius=8,
                opacity=0.5,
            ),
        )
    )
    widget = node.widget
    assert isinstance(widget, toga.Box)
    assert widget.id == "card"
    assert widget.style.background_color == color("#112233")
    assert widget.style.width == 120
    assert widget.style.height == 40
    assert widget.style.direction == "column"
    assert widget.style.align_items == "center"
    assert widget.style.justify_content == "end"
    assert widget.style.gap == 8
    assert widget.style.flex == 1.0
    assert widget.style.margin_top == 10
    assert widget.style.margin_left == 4


def test_removed_styles_reset_to_toga_defaults() -> None:
    _, _, root, node = mount(
        View(style=Style(width=100, backgroundColor="#112233", alignItems="center"))
    )
    widget = node.widget
    assert widget.style.width == 100
    root.render(View(style=Style(height=20)))
    assert node.widget is widget
    assert widget.style.width == "none"
    assert widget.style.height == 20
    assert widget.style.background_color is None
    assert widget.style.align_items is None


def test_font_family_maps_to_pack_and_resets() -> None:
    _, _, root, node = mount(View(style=Style(fontFamily="Arial")))
    widget = node.widget
    assert widget.style.font_family == ["Arial"]

    root.render(View())
    assert node.widget is widget
    assert widget.style.font_family == ["system"]


def test_negative_margins_are_forwarded_to_toga() -> None:
    _, _, root, node = mount(View(style=Style(margin=-2, marginTop=-5)))
    widget = node.widget
    assert tuple(widget.style.margin) == (-5, -2, -2, -2)

    root.render(View(style=Style(margin=4, marginTop=1)))
    assert tuple(widget.style.margin) == (1, 4, 4, 4)


def test_style_tokens_resolve_through_the_root_theme() -> None:
    _, _, _, node = mount(View(style=Style(backgroundColor="accent", gap="sm")))
    assert node.widget.style.background_color == color("#7C5CFF")
    assert node.widget.style.gap == 8


def test_text_is_mounted_and_updated_in_place() -> None:
    _, _, root, node = mount(View(children=[Text(children=["Hello"])]))
    textNode = node.children[0]
    assert isinstance(textNode, TogaNode)
    assert textNode.kind == "Text"
    assert isinstance(textNode.widget, toga.Label)
    assert textNode.widget.text == "Hello"

    root.render(View(children=[Text(children=["Hello", " ", "world"])]))
    assert node.children[0] is textNode
    assert textNode.widget.text == "Hello world"

    root.render(View())
    assert node.children == []
    assert node.widget.children == []


def test_nested_text_flattens_into_the_outer_label_and_button() -> None:
    events: list[str] = []

    @component
    def Nested() -> Element:
        label, setLabel = useState("A")

        def change() -> None:
            events.append("press")
            setLabel("Z")

        return View(
            testID="change",
            onPress=change,
            children=[Text(children=[Text(children=[label]), "!"])],
        )

    _, _, _, node = mount(Nested())
    button = node.widget
    assert isinstance(button, toga.Button)
    assert button.text == "A!"

    button.on_press()
    assert events == ["press"]
    assert button.text == "Z!"


def test_text_with_on_press_becomes_a_pressable_button() -> None:
    presses: list[int] = []

    def onPress() -> None:
        presses.append(1)

    _, _, _, node = mount(Text(testID="link", onPress=onPress, children=["About"]))
    assert isinstance(node.widget, toga.Button)
    assert node.widget.text == "About"
    assert node.widget.id == "link"
    node.widget.on_press()
    assert presses == [1]


def test_toggling_on_press_swaps_the_widget_and_keeps_children_order() -> None:
    presses: list[int] = []

    def onPress() -> None:
        presses.append(1)

    element = View(
        testID="row",
        children=[
            Text(children=["A"]),
            View(testID="target", style=Style(width=10)),
            Text(children=["C"]),
        ],
    )
    _, _container, root, row = mount(element)
    box = row.widget
    assert isinstance(box, toga.Box)
    target = row.children[1]
    assert isinstance(target, TogaNode)
    assert isinstance(target.widget, toga.Box)
    assert len(box.children) == 3
    assert box.children[0].text == "A"
    assert box.children[1] is target.widget
    assert box.children[2].text == "C"

    root.render(
        View(
            testID="row",
            children=[
                Text(children=["A"]),
                View(
                    testID="target",
                    style=Style(width=10),
                    onPress=onPress,
                    children=[Text(children=["Go"])],
                ),
                Text(children=["C"]),
            ],
        )
    )
    assert row.widget is box
    assert isinstance(target.widget, toga.Button)
    assert [child.text for child in box.children if isinstance(child, toga.Button)] == ["Go"]
    assert box.children.index(target.widget) == 1
    target.widget.on_press()
    assert presses == [1]

    root.render(
        View(
            testID="row",
            children=[
                Text(children=["A"]),
                View(testID="target", style=Style(width=10), disabled=True),
                Text(children=["C"]),
            ],
        )
    )
    assert isinstance(target.widget, toga.Box)
    assert row.widget.children.index(target.widget) == 1


def test_reverse_flex_directions_reverse_widget_child_order() -> None:
    _, _, root, node = mount(
        View(
            style=Style(flexDirection="row-reverse"),
            children=[Text(children=["A"]), View(style=Style(width=10)), Text(children=["C"])],
        )
    )
    assert node.widget.style.direction == "row"
    assert node.widget.children[0].text == "C"
    assert node.widget.children[2].text == "A"

    root.render(
        View(
            style=Style(flexDirection="column-reverse"),
            children=[Text(children=["A"]), View(style=Style(width=10)), Text(children=["C"])],
        )
    )
    assert node.widget.style.direction == "column"
    assert node.widget.children[0].text == "C"
    assert node.widget.children[2].text == "A"

    root.render(
        View(
            style=Style(flexDirection="row"),
            children=[Text(children=["A"]), View(style=Style(width=10)), Text(children=["C"])],
        )
    )
    assert node.widget.children[0].text == "A"
    assert node.widget.children[2].text == "C"


def test_reverse_direction_keeps_order_when_children_change() -> None:
    _, _, root, node = mount(
        View(
            style=Style(flexDirection="row-reverse"),
            children=[Text(children=["A"])],
        )
    )
    root.render(
        View(
            style=Style(flexDirection="row-reverse"),
            children=[Text(children=["A"]), Text(children=["C"])],
        )
    )
    assert [child.text for child in node.widget.children] == ["C", "A"]

    root.render(
        View(
            style=Style(flexDirection="row-reverse"),
            children=[Text(children=["A"])],
        )
    )
    assert [child.text for child in node.widget.children] == ["A"]


def test_swapping_pressable_back_to_box_restores_child_widgets() -> None:
    element = View(
        testID="row",
        children=[
            View(
                testID="target",
                onPress=lambda: None,
                children=[Text(children=["inside"])],
            )
        ],
    )
    _, _container, root, row = mount(element)
    target = row.children[0]
    assert isinstance(target, TogaNode)
    assert isinstance(target.widget, toga.Button)
    child = target.children[0]
    assert isinstance(child, TogaNode)

    root.render(
        View(
            testID="row",
            children=[
                View(
                    testID="target",
                    children=[Text(children=["inside"])],
                )
            ],
        )
    )
    assert isinstance(target.widget, toga.Box)
    assert target.widget.children == [child.widget]
    assert child.widget.text == "inside"


def test_disabled_maps_to_widget_enabled() -> None:
    _, _, _, node = mount(Text(testID="label", disabled=True, children=["nope"]))
    assert node.widget.enabled is False


def test_changing_test_id_rebuilds_the_widget_and_keeps_children() -> None:
    _, _, root, node = mount(View(testID="before", children=[Text(children=["inside"])]))
    old = node.widget
    assert old.id == "before"

    root.render(View(testID="after", children=[Text(children=["inside"])]))
    assert node.widget is not old
    assert node.widget.id == "after"
    assert node.widget.children[0].text == "inside"
    after = node.widget

    root.render(View(children=[Text(children=["inside"])]))
    assert node.widget is not after
    assert node.widget.id != "after"
    assert node.widget.children[0].text == "inside"


def test_text_input_maps_value_placeholder_and_change_events() -> None:
    seen: list[str] = []

    def handle(text: str) -> None:
        seen.append(text)

    _, _, root, node = mount(
        View(
            children=[
                TextInput(
                    testID="email",
                    value="a",
                    placeholder="type here",
                    onChangeText=handle,
                )
            ]
        )
    )
    field = node.children[0]
    assert isinstance(field, TogaNode)
    widget = field.widget
    assert isinstance(widget, toga.TextInput)
    assert widget.id == "email"
    assert widget.value == "a"
    assert widget.placeholder == "type here"
    assert seen == []

    widget.value = "b"
    assert seen == ["b"]

    root.render(
        View(
            children=[
                TextInput(
                    testID="email",
                    value="reset",
                    placeholder="new",
                    onChangeText=handle,
                )
            ]
        )
    )
    assert widget.value == "reset"
    assert widget.placeholder == "new"
    assert seen == ["b"]


def test_controlled_text_input_updates_through_state() -> None:
    @component
    def Form() -> Element:
        value, setValue = useState("")
        return View(
            children=[
                TextInput(testID="email", value=value, onChangeText=setValue),
                Text(children=[f"value:{value}"]),
            ]
        )

    _, _, _, node = mount(Form())
    field = node.children[0]
    label = node.children[1]
    assert isinstance(field, TogaNode)
    assert isinstance(label, TogaNode)
    assert field.widget.value == ""
    assert label.widget.text == "value:"

    field.widget.value = "hi"
    assert field.widget.value == "hi"
    assert label.widget.text == "value:hi"


def test_text_input_clears_removed_placeholder_and_change_handler() -> None:
    seen: list[str] = []
    _, _, root, node = mount(
        View(children=[TextInput(placeholder="type", onChangeText=seen.append)])
    )
    field = node.children[0]
    assert isinstance(field, TogaNode)
    widget = field.widget
    assert widget.placeholder == "type"

    widget.value = "a"
    assert seen == ["a"]

    root.render(View(children=[TextInput()]))
    assert node.children[0] is field
    assert widget.placeholder == ""

    widget.value = "b"
    assert seen == ["a"]


def test_reordering_keyed_children_reorders_widgets() -> None:
    def tree(order: list[str]) -> Element:
        return View(
            children=[View(key=name, children=[Text(children=[name.upper()])]) for name in order]
        )

    _, _, root, node = mount(tree(["a", "b", "c"]))
    assert [child.children[0].text for child in node.widget.children] == ["A", "B", "C"]
    root.render(tree(["c", "a", "b"]))
    assert [child.children[0].text for child in node.widget.children] == ["C", "A", "B"]


def test_image_creates_an_image_view() -> None:
    _, _, _, node = mount(Image(testID="pic", style=Style(width=32, height=32)))
    assert node.kind == "Image"
    assert isinstance(node.widget, toga.ImageView)
    assert node.widget.id == "pic"
    assert node.widget.style.width == 32
    assert node.widget.style.height == 32


def test_unmount_clears_the_host_tree() -> None:
    _, container, root, _ = mount(
        View(children=[Text(children=["bye"]), TextInput(testID="field")])
    )
    assert len(container.widget.children) == 1
    root.render(None)
    assert container.children == []
    assert container.widget.children == []


def test_unknown_kind_is_rejected() -> None:
    backend = TogaBackend()
    with pytest.raises(ValueError, match="unsupported"):
        backend.createInstance("Canvas", {})


def test_ruo_app_builds_a_toga_app_from_an_element() -> None:
    from ruo_toga import RuoApp

    app = RuoApp(View(children=[Text(children=["Hello"])]), title="Demo")
    assert isinstance(app.app, toga.App)
    assert app.app.formal_name == "Demo"
    container = app.mount()
    assert isinstance(container.widget, toga.Box)
    view = container.widget.children[0]
    assert isinstance(view, toga.Box)
    label = view.children[0]
    assert isinstance(label, toga.Label)
    assert label.text == "Hello"
