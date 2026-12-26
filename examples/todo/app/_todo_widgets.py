"""Presentational widgets for the todo example."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ruo import Element, Text, View, component
from ruo_ui import Button, useTheme


@component
def EmptyState(message: str) -> Element:
    theme = useTheme()
    return (
        <View testID="empty-state" style={{"alignItems": "center", "padding": 24, "gap": 8}}>
            <Text style={{"fontSize": 16, "fontWeight": 600, "color": theme.colors["on-surface"]}}>
                Nothing here
            </Text>
            <Text style={{"fontSize": 14, "color": theme.colors["on-surface-muted"]}}>
                {message}
            </Text>
        </View>
    )


@component
def TodoRow(
    todo: dict[str, Any],
    onToggle: Callable[[int], None],
    onRemove: Callable[[int], None],
) -> Element:
    theme = useTheme()
    todoId = int(todo["id"])
    completed = bool(todo["done"])

    def toggle() -> None:
        onToggle(todoId)

    def remove() -> None:
        onRemove(todoId)

    titleColor = theme.colors["on-surface-muted"] if completed else theme.colors["on-surface"]
    return (
        <View
            testID={f"todo-{todoId}"}
            style={{
                "flexDirection": "row",
                "alignItems": "center",
                "gap": 12,
                "padding": 10,
                "borderRadius": 10,
                "backgroundColor": theme.colors["surface-raised"],
            }}
        >
            <Text
                testID={f"toggle-{todoId}"}
                onPress={toggle}
                style={{"fontSize": 16, "fontWeight": 700, "color": theme.colors["accent"]}}
            >
                {"[x]" if completed else "[ ]"}
            </Text>
            <Text
                testID={f"title-{todoId}"}
                style={{"flexGrow": 1, "fontSize": 16, "color": titleColor}}
            >
                {str(todo["title"])}
            </Text>
            <Button title="Remove" variant="ghost" testID={f"remove-{todoId}"} onPress={remove} />
        </View>
    )
