from __future__ import annotations

from typing import Any

from ruo import Element, Text, View, component, useMemo, useReducer, useState
from ruo_ui import Button, Card, Heading, TextField, useTheme
from _todo_widgets import EmptyState, TodoRow


def todosReducer(state: list[dict[str, Any]], action: dict[str, Any]) -> list[dict[str, Any]]:
    kind = action["type"]
    if kind == "add":
        title = str(action["title"]).strip()
        if not title:
            return state
        nextId = max((int(todo["id"]) for todo in state), default=0) + 1
        return [*state, {"id": nextId, "title": title, "done": False}]
    if kind == "toggle":
        target = int(action["id"])
        return [
            {**todo, "done": not todo["done"]} if int(todo["id"]) == target else todo
            for todo in state
        ]
    if kind == "remove":
        target = int(action["id"])
        return [todo for todo in state if int(todo["id"]) != target]
    return state


_FILTERS = ("all", "active", "done")


@component
def Todos() -> Element:
    theme = useTheme()
    todos, dispatch = useReducer(todosReducer, [])
    draft, setDraft = useState("")
    filterName, setFilter = useState("all")

    visible = useMemo(
        lambda: [
            todo
            for todo in todos
            if filterName == "all"
            or (filterName == "active" and not todo["done"])
            or (filterName == "done" and todo["done"])
        ],
        [todos, filterName],
    )
    remaining = sum(1 for todo in todos if not todo["done"])
    summary = f"{remaining} {'task' if remaining == 1 else 'tasks'} left"

    def submit() -> None:
        if draft.strip():
            dispatch({"type": "add", "title": draft})
            setDraft("")

    def toggle(todoId: int) -> None:
        dispatch({"type": "toggle", "id": todoId})

    def remove(todoId: int) -> None:
        dispatch({"type": "remove", "id": todoId})

    def emptyMessage() -> str:
        if not todos:
            return "Add your first task above."
        return f"No {filterName} tasks."

    filterButtons = [
        <Button
            key={name}
            title={name.title()}
            variant={"primary" if filterName == name else "ghost"}
            testID={f"filter-{name}"}
            onPress={lambda selected=name: setFilter(selected)}
        />
        for name in _FILTERS
    ]

    return (
        <View testID="todo-screen" style={{"gap": 16}}>
            <Heading level={1}>Todos</Heading>
            <View style={{"flexDirection": "row", "alignItems": "flex-start", "gap": 8}}>
                <View style={{"flexGrow": 1}}>
                    <TextField
                        testID="new-todo"
                        placeholder="What needs doing?"
                        value={draft}
                        onChangeText={setDraft}
                    />
                </View>
                <Button title="Add" testID="add-todo" onPress={submit} />
            </View>
            <View style={{"flexDirection": "row", "gap": 8}}>{filterButtons}</View>
            <Card style={{"gap": 8}}>
                {[
                    <TodoRow key={todo["id"]} todo={todo} onToggle={toggle} onRemove={remove} />
                    for todo in visible
                ]}
                {None if visible else <EmptyState message={emptyMessage()} />}
            </Card>
            <Text testID="remaining" style={{"fontSize": 14, "color": theme.colors["on-surface-muted"]}}>
                {summary}
            </Text>
        </View>
    )


default = Todos
