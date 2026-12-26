"""Reusable widgets for the showcase example."""

from __future__ import annotations

from ruo import Element, Text, component
from ruo_ui import Card, useTheme


@component
def StatCard(label: str, value: str) -> Element:
    theme = useTheme()
    return (
        <Card testID={f"stat-{label.lower()}"} style={{"gap": 4}}>
            <Text style={{"fontSize": 13, "color": theme.colors["on-surface-muted"]}}>
                {label}
            </Text>
            <Text style={{"fontSize": 24, "fontWeight": 700, "color": theme.colors["on-surface"]}}>
                {value}
            </Text>
        </Card>
    )
