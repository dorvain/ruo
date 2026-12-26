"""Deterministic property test for layout geometry invariants."""

from __future__ import annotations

import math
import random
from typing import Any

from ruo.layout import Box, Size, layout
from ruo.style import Style


def measure(text: str, style: Style, maxWidth: float) -> Size:
    fontSize = style.fontSize or 16.0
    width = len(text) * fontSize * 0.6
    lines = 1
    if maxWidth > 0 and width > maxWidth:
        lines = math.ceil(width / maxWidth)
        width = maxWidth
    return Size(width, lines * fontSize * 1.25)


def randomLength(rng: random.Random, allowPercent: bool = True) -> float | str:
    if allowPercent and rng.random() < 0.35:
        return f"{rng.choice([10, 25, 50, 75, 100, 120])}%"
    return rng.choice([0, 5, 10, 20, 40, 80, 120, -5])


def randomStyle(rng: random.Random) -> Style:
    values: dict[str, Any] = {}
    for fieldName, allowPercent in (
        ("width", True),
        ("height", True),
        ("minWidth", True),
        ("maxWidth", True),
        ("minHeight", True),
        ("maxHeight", True),
        ("padding", False),
        ("margin", False),
        ("gap", False),
        ("rowGap", False),
        ("columnGap", False),
        ("flexBasis", False),
        ("borderWidth", False),
    ):
        if rng.random() < (0.05 if "border" in fieldName else 0.12):
            values[fieldName] = randomLength(rng, allowPercent)
    if rng.random() < 0.35:
        values["flexDirection"] = rng.choice(["row", "column", "row-reverse", "column-reverse"])
    if rng.random() < 0.15:
        values["flexWrap"] = "wrap"
    if rng.random() < 0.3:
        values["justifyContent"] = rng.choice(
            ["flex-start", "flex-end", "center", "space-between", "space-around", "space-evenly"]
        )
    if rng.random() < 0.3:
        values["alignItems"] = rng.choice(["stretch", "flex-start", "flex-end", "center"])
    if rng.random() < 0.1:
        values["flexGrow"] = rng.choice([0, 1, 2])
    if rng.random() < 0.1:
        values["flexShrink"] = rng.choice([0, 1])
    if rng.random() < 0.05:
        values["aspectRatio"] = rng.choice([-1, 0, 0.5, 1, 2])
    if rng.random() < 0.08:
        values["display"] = rng.choice(["flex", "block", "grid", "none"])
    if rng.random() < 0.06:
        values["position"] = rng.choice(["relative", "absolute", "fixed"])
        for side in ("top", "right", "bottom", "left"):
            if rng.random() < 0.35:
                values[side] = randomLength(rng)
    if values.get("display") == "grid":
        values["gridTemplateColumns"] = rng.choice(
            ["1fr 1fr", "50px 1fr 2fr", "20% 1fr", "-20px 1fr", "auto 1fr"]
        )
        values["gridTemplateRows"] = rng.choice(
            ["30px 1fr", "40px 40px", "auto 1fr", "20% 50%", "-10px 1fr"]
        )
        values["gridAutoFlow"] = rng.choice(["row", "column"])
    return Style(**values)


def randomBox(rng: random.Random, depth: int = 0) -> Box:
    if depth >= 3 or rng.random() < 0.25:
        text = rng.choice(["a", "hello", "a longer text that wraps", ""])
        return Box(style=randomStyle(rng), text=text)
    children = [randomBox(rng, depth + 1) for _ in range(rng.randint(0, 4))]
    return Box(style=randomStyle(rng), children=children)


def test_random_trees_produce_finite_non_negative_frames() -> None:
    rng = random.Random(20261223)
    for _ in range(500):
        root = randomBox(rng)
        layout(root, Size(rng.choice([320, 390, 640]), rng.choice([200, 480, 844])), measure)

        def check(box: Box) -> None:
            assert box.frame is not None
            frame = box.frame
            assert all(
                math.isfinite(value) for value in (frame.x, frame.y, frame.width, frame.height)
            )
            assert frame.width >= 0
            assert frame.height >= 0
            for child in box.children:
                check(child)

        check(root)
