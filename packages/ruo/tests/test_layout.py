"""Tests for the shared layout engine."""

from __future__ import annotations

import math

from ruo.layout import Box, Frame, Size, layout
from ruo.style import Style


def measure(text: str, style: Style, maxWidth: float) -> Size:
    width = len(text) * 10.0
    if maxWidth > 0:
        width = min(width, maxWidth)
        lines = max(1, math.ceil(len(text) * 10.0 / maxWidth))
    else:
        lines = 1
    return Size(width, lines * 20.0)


def run(root: Box, width: float = 200, height: float = 100) -> None:
    layout(root, Size(width, height), measure)


def frameOf(box: Box) -> Frame:
    assert box.frame is not None
    return box.frame


def test_column_stack_with_padding() -> None:
    root = Box(
        Style(width=200, height=100, padding=10),
        children=[Box(Style(height=30)), Box(Style(height=20))],
    )
    run(root)
    assert root.frame == Frame(0, 0, 200, 100)
    first, second = root.children
    assert first.frame == Frame(10, 10, 180, 30)
    assert second.frame == Frame(10, 40, 180, 20)


def test_row_with_gap() -> None:
    root = Box(
        Style(width=200, flexDirection="row", gap=10),
        children=[Box(Style(width=50, height=10)), Box(Style(width=50, height=10))],
    )
    run(root)
    first, second = root.children
    assert first.frame == Frame(0, 0, 50, 10)
    assert second.frame == Frame(60, 0, 50, 10)


def test_row_grow() -> None:
    root = Box(
        Style(width=200, flexDirection="row"),
        children=[Box(Style(width=50, flexGrow=1)), Box(Style(width=50, flexGrow=1))],
    )
    run(root)
    assert [frameOf(child).width for child in root.children] == [100, 100]


def test_space_between() -> None:
    root = Box(
        Style(width=200, flexDirection="row", justifyContent="space-between"),
        children=[Box(Style(width=50)), Box(Style(width=50))],
    )
    run(root)
    assert frameOf(root.children[0]).x == 0
    assert frameOf(root.children[1]).x == 150


def test_align_center_in_column() -> None:
    root = Box(Style(width=200, alignItems="center"), children=[Box(Style(width=50, height=10))])
    run(root)
    assert root.children[0].frame == Frame(75, 0, 50, 10)


def test_text_intrinsic_width() -> None:
    root = Box(Style(width=200, alignItems="flex-start"), children=[Box(text="Hello")])
    run(root)
    assert root.children[0].frame == Frame(0, 0, 50, 20)


def test_grid_columns() -> None:
    root = Box(
        Style(width=200, display="grid", gridTemplateColumns="1fr 1fr", gap=10),
        children=[Box(Style(height=20)), Box(Style(height=30)), Box(Style(height=10))],
    )
    run(root)
    first, second, third = root.children
    assert first.frame == Frame(0, 0, 95, 20)
    assert second.frame == Frame(105, 0, 95, 30)
    assert third.frame == Frame(0, 40, 95, 10)


def test_grid_fixed_tracks_and_fractions_share_space_with_gap() -> None:
    root = Box(
        Style(width=200, display="grid", gridTemplateColumns="50px 1fr", gap=10),
        children=[Box(Style(height=20)), Box(Style(height=20))],
    )
    run(root)
    first, second = root.children
    assert first.frame == Frame(0, 0, 50, 20)
    assert second.frame == Frame(60, 0, 140, 20)


def test_grid_percentage_tracks_work_with_fractions() -> None:
    root = Box(
        Style(width=200, display="grid", gridTemplateColumns="25% 1fr", gap=10),
        children=[Box(Style(height=20)), Box(Style(height=20))],
    )
    run(root)
    first, second = root.children
    assert first.frame == Frame(0, 0, 50, 20)
    assert second.frame == Frame(60, 0, 140, 20)


def test_grid_auto_column_sizes_to_content_and_margins() -> None:
    root = Box(
        Style(width=200, display="grid", gridTemplateColumns="auto 1fr"),
        children=[
            Box(Style(width=50, height=20, marginLeft=10, marginRight=5)),
            Box(Style(height=20)),
        ],
    )
    run(root)
    first, second = root.children
    assert first.frame == Frame(10, 0, 50, 20)
    assert second.frame == Frame(65, 0, 135, 20)


def test_grid_template_rows_sizes_explicit_rows() -> None:
    root = Box(
        Style(
            width=200,
            height=200,
            display="grid",
            gridTemplateColumns="1fr 1fr",
            gridTemplateRows="60px 1fr",
            gap=10,
        ),
        children=[Box(Style(height=10)) for _ in range(4)],
    )
    run(root)
    first, _, third, _ = root.children
    assert frameOf(first).y == 0
    assert frameOf(third).y == 70


def test_grid_template_rows_contributes_to_auto_height() -> None:
    root = Box(
        Style(
            width=200,
            display="grid",
            gridTemplateColumns="1fr",
            gridTemplateRows="30px 50px",
            gap=10,
        ),
        children=[Box(Style(height=10)), Box(Style(height=10))],
    )
    run(root)
    first, second = root.children
    assert frameOf(first).y == 0
    assert frameOf(second).y == 40
    assert frameOf(root).height == 90


def test_grid_item_margins_fit_inside_fixed_row_tracks() -> None:
    root = Box(
        Style(
            width=200,
            height=100,
            display="grid",
            gridTemplateColumns="1fr",
            gridTemplateRows="40px 30px",
            gap=10,
        ),
        children=[Box(Style(margin=10)), Box(Style(margin=5))],
    )
    run(root)
    first, second = root.children
    assert frameOf(first) == Frame(10, 10, 180, 20)
    assert frameOf(second) == Frame(5, 55, 190, 20)


def test_grid_blank_column_template_uses_available_width() -> None:
    root = Box(
        Style(width=200, display="grid", gridTemplateColumns="   "),
        children=[Box(Style(height=10))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 200, 10)


def test_grid_auto_flow_column_fills_columns_top_to_bottom() -> None:
    root = Box(
        Style(
            width=200,
            height=80,
            display="grid",
            gridTemplateColumns="1fr 1fr",
            gridTemplateRows="40px 40px",
            gridAutoFlow="column",
        ),
        children=[Box(Style(height=10)) for _ in range(3)],
    )
    run(root)
    first, second, third = root.children
    assert frameOf(first) == Frame(0, 0, 100, 10)
    assert frameOf(second) == Frame(0, 40, 100, 10)
    assert frameOf(third) == Frame(100, 0, 100, 10)


def test_grid_auto_flow_column_adds_implicit_columns() -> None:
    root = Box(
        Style(
            width=400,
            display="grid",
            gridTemplateColumns="100px 100px",
            gridAutoFlow="column",
        ),
        children=[Box(Style(height=10)) for _ in range(3)],
    )
    run(root)
    assert [frameOf(child).x for child in root.children] == [0, 100, 200]
    assert [frameOf(child).width for child in root.children] == [100, 100, 200]


def test_absolute_and_fixed() -> None:
    root = Box(
        Style(width=200, height=100),
        children=[
            Box(Style(position="absolute", right=10, bottom=10, width=30, height=20)),
            Box(Style(position="fixed", left=5, top=5, width=30, height=20)),
        ],
    )
    run(root)
    absolute, fixed = root.children
    assert absolute.frame == Frame(160, 70, 30, 20)
    assert fixed.frame == Frame(5, 5, 30, 20)


def test_absolute_auto_width_aligns_to_right() -> None:
    root = Box(
        Style(width=200, height=100),
        children=[Box(Style(position="absolute", right=10, height=10), text="Hi")],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(170, 0, 20, 10)


def test_absolute_auto_height_aligns_to_bottom() -> None:
    root = Box(
        Style(width=200, height=100),
        children=[Box(Style(position="absolute", bottom=10, width=30), text="Hi")],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 70, 30, 20)


def test_percentage_and_margin() -> None:
    root = Box(Style(width=200), children=[Box(Style(width="50%", height=10, margin=10))])
    run(root)
    assert root.children[0].frame == Frame(10, 10, 100, 10)


def test_percentage_height_in_auto_height_parent_uses_content_height() -> None:
    root = Box(Style(width=200), children=[Box(Style(height="50%"), text="Hello")])
    run(root)
    assert frameOf(root.children[0]).height == 20
    assert frameOf(root).height == 20


def test_percentage_height_in_auto_height_row_uses_content_height() -> None:
    root = Box(
        Style(width=200, flexDirection="row"),
        children=[Box(Style(height="50%"), text="Hello")],
    )
    run(root)
    assert frameOf(root.children[0]).height == 20
    assert frameOf(root).height == 20


def test_percentage_height_resolves_against_definite_parent() -> None:
    root = Box(
        Style(width=200, height=100),
        children=[Box(Style(height="50%"), text="Hello")],
    )
    run(root)
    assert frameOf(root.children[0]).height == 50


def test_display_none_is_skipped() -> None:
    root = Box(
        Style(width=100),
        children=[Box(Style(display="none", height=50)), Box(Style(height=10))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 0, 0)
    assert frameOf(root.children[1]).y == 0


def test_row_reverse_lays_out_from_the_right() -> None:
    root = Box(
        Style(width=200, flexDirection="row-reverse", gap=10),
        children=[Box(Style(width=50, height=10)), Box(Style(width=50, height=10))],
    )
    run(root)
    first, second = root.children
    assert frameOf(first) == Frame(150, 0, 50, 10)
    assert frameOf(second) == Frame(90, 0, 50, 10)


def test_row_reverse_with_space_between() -> None:
    root = Box(
        Style(width=200, flexDirection="row-reverse", justifyContent="space-between"),
        children=[Box(Style(width=50, height=10)), Box(Style(width=50, height=10))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(150, 0, 50, 10)
    assert frameOf(root.children[1]) == Frame(0, 0, 50, 10)


def test_column_reverse_lays_out_from_the_bottom() -> None:
    root = Box(
        Style(width=100, height=100, flexDirection="column-reverse", gap=5),
        children=[Box(Style(height=20)), Box(Style(height=30))],
    )
    run(root)
    first, second = root.children
    assert frameOf(first) == Frame(0, 80, 100, 20)
    assert frameOf(second) == Frame(0, 45, 100, 30)


def test_row_wrap_moves_overflowing_items_to_a_new_line() -> None:
    root = Box(
        Style(width=100, flexDirection="row", flexWrap="wrap", gap=10),
        children=[
            Box(Style(width=40, height=10)),
            Box(Style(width=40, height=10)),
            Box(Style(width=40, height=10)),
        ],
    )
    run(root)
    first, second, third = root.children
    assert frameOf(first) == Frame(0, 0, 40, 10)
    assert frameOf(second) == Frame(50, 0, 40, 10)
    assert frameOf(third) == Frame(0, 20, 40, 10)


def test_row_wrap_uses_tallest_item_as_line_height() -> None:
    root = Box(
        Style(width=90, flexDirection="row", flexWrap="wrap", alignItems="flex-start"),
        children=[
            Box(Style(width=50, height=10)),
            Box(Style(width=50, height=20)),
            Box(Style(width=40, height=30)),
        ],
    )
    run(root)
    first, second, third = root.children
    assert frameOf(first) == Frame(0, 0, 50, 10)
    assert frameOf(second) == Frame(0, 10, 50, 20)
    assert frameOf(third) == Frame(50, 10, 40, 30)


def test_row_wrap_stretches_auto_height_items_to_their_line_height() -> None:
    root = Box(
        Style(width=100, flexDirection="row", flexWrap="wrap"),
        children=[Box(Style(width=40)), Box(Style(width=40, height=30))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 40, 30)
    assert frameOf(root.children[1]) == Frame(40, 0, 40, 30)


def test_row_wrap_line_height_includes_vertical_margins() -> None:
    root = Box(
        Style(width=50, flexDirection="row", flexWrap="wrap"),
        children=[
            Box(Style(width=50, height=10, margin=5)),
            Box(Style(width=50, height=10, margin=5)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(5, 5, 50, 10)
    assert frameOf(root.children[1]) == Frame(5, 25, 50, 10)


def test_row_auto_height_stretches_auto_height_children_and_preserves_explicit_heights() -> None:
    root = Box(
        Style(width=200, flexDirection="row"),
        children=[
            Box(Style(width=40, height=10)),
            Box(Style(width=40, height=30)),
            Box(Style(width=40)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 40, 10)
    assert frameOf(root.children[1]) == Frame(40, 0, 40, 30)
    assert frameOf(root.children[2]) == Frame(80, 0, 40, 30)
    assert root.frame is not None
    assert root.frame.height == 30


def test_row_auto_height_includes_vertical_margins() -> None:
    root = Box(
        Style(width=100, flexDirection="row"),
        children=[Box(Style(width=40, height=10, margin=5))],
    )
    run(root)
    assert root.frame == Frame(0, 0, 100, 20)
    assert frameOf(root.children[0]) == Frame(5, 5, 40, 10)


def test_row_align_center_uses_definite_container_height() -> None:
    root = Box(
        Style(width=100, height=100, flexDirection="row", alignItems="center"),
        children=[Box(Style(width=40, height=10))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 45, 40, 10)


def test_row_align_flex_end_accounts_for_margins() -> None:
    root = Box(
        Style(width=100, height=100, flexDirection="row", alignItems="flex-end"),
        children=[Box(Style(width=40, height=10, margin=5))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(5, 85, 40, 10)


def test_relative_position_offsets_without_affecting_siblings() -> None:
    root = Box(
        Style(width=200),
        children=[
            Box(Style(position="relative", left=15, top=5, height=10)),
            Box(Style(height=10)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(15, 5, 200, 10)
    assert frameOf(root.children[1]) == Frame(0, 10, 200, 10)


def test_relative_right_and_bottom_shift_backwards() -> None:
    root = Box(
        Style(width=200, height=100),
        children=[Box(Style(position="relative", right=10, bottom=4, width=50, height=10))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(-10, -4, 50, 10)


def test_column_respects_flex_basis() -> None:
    root = Box(
        Style(width=100, height=100),
        children=[
            Box(Style(flexBasis=30, flexGrow=1)),
            Box(Style(height=10)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 100, 90)
    assert frameOf(root.children[1]) == Frame(0, 90, 100, 10)


def test_row_flex_basis_overrides_width() -> None:
    root = Box(
        Style(width=200, flexDirection="row"),
        children=[
            Box(Style(width=20, flexBasis=80)),
            Box(Style(width=100, flexBasis=20)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 80, 0)
    assert frameOf(root.children[1]) == Frame(80, 0, 20, 0)


def test_min_and_max_width_clamp_explicit_sizes() -> None:
    root = Box(
        Style(width=200),
        children=[
            Box(Style(width=300, maxWidth=100, height=10)),
            Box(Style(width=20, minWidth=50, height=10)),
        ],
    )
    run(root)
    assert [frameOf(child).width for child in root.children] == [100, 50]


def test_percentage_padding_resolves_against_available_width() -> None:
    root = Box(Style(width=200, height=100, padding="10%"), children=[Box(Style(height=10))])
    run(root)
    assert frameOf(root.children[0]) == Frame(20, 20, 160, 10)


def test_row_shrink_respects_zero_flex_shrink() -> None:
    root = Box(
        Style(width=100, flexDirection="row"),
        children=[
            Box(Style(width=80, height=10, flexShrink=0)),
            Box(Style(width=80, height=10, flexShrink=1)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 80, 10)
    assert frameOf(root.children[1]) == Frame(80, 0, 20, 10)


def test_column_shrink_respects_zero_flex_shrink() -> None:
    root = Box(
        Style(width=100, height=100),
        children=[
            Box(Style(height=80, flexShrink=0)),
            Box(Style(height=80, flexShrink=1)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 100, 80)
    assert frameOf(root.children[1]) == Frame(0, 80, 100, 20)


def test_intrinsic_width_uses_explicit_width_of_text_boxes() -> None:
    inner = Box(Style(flexDirection="row"), children=[Box(Style(width=80), text="hi")])
    root = Box(Style(width=200, alignItems="flex-start"), children=[inner])
    run(root)
    assert frameOf(inner) == Frame(0, 0, 80, 20)
    assert frameOf(inner.children[0]) == Frame(0, 0, 80, 20)


def test_intrinsic_width_includes_gaps_and_margins() -> None:
    row = Box(
        Style(flexDirection="row", gap=10),
        children=[Box(Style(width=40)), Box(Style(width=40))],
    )
    column = Box(
        Style(),
        children=[Box(Style(width=40, height=10, margin=5))],
    )
    root = Box(
        Style(width=200, alignItems="flex-start"),
        children=[row, column],
    )
    run(root)
    assert frameOf(row).width == 90
    assert frameOf(column).width == 50
    assert frameOf(column.children[0]) == Frame(5, 5, 40, 10)


def test_auto_width_text_with_padding_wraps_within_available_width() -> None:
    root = Box(
        Style(width=100, alignItems="flex-start"),
        children=[Box(Style(padding=10), text="1234567890")],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 100, 60)


def test_absolute_auto_width_text_with_padding_wraps_within_containing_block() -> None:
    root = Box(
        Style(width=100, height=100),
        children=[Box(Style(position="absolute", padding=10), text="1234567890")],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 100, 60)


def test_column_center_uses_clamped_width() -> None:
    root = Box(
        Style(width=200, height=100, alignItems="center"),
        children=[Box(Style(width=400, maxWidth=100, height=10))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(50, 0, 100, 10)


def test_column_flex_end_uses_clamped_min_width() -> None:
    root = Box(
        Style(width=200, height=100, alignItems="flex-end"),
        children=[Box(Style(width=10, minWidth=50, height=10))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(150, 0, 50, 10)


def test_row_positions_use_clamped_widths() -> None:
    root = Box(
        Style(width=200, flexDirection="row"),
        children=[
            Box(Style(width=300, maxWidth=100, height=10)),
            Box(Style(width=50, height=10)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 100, 10)
    assert frameOf(root.children[1]) == Frame(100, 0, 50, 10)


def test_row_flex_grow_redistributes_after_max_width_clamp() -> None:
    root = Box(
        Style(width=200, flexDirection="row"),
        children=[
            Box(Style(width=50, maxWidth=80, height=10, flexGrow=1)),
            Box(Style(width=50, height=10, flexGrow=1)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 80, 10)
    assert frameOf(root.children[1]) == Frame(80, 0, 120, 10)


def test_column_flex_grow_redistributes_after_max_height_clamp() -> None:
    root = Box(
        Style(width=100, height=100),
        children=[
            Box(Style(flexGrow=1, maxHeight=30)),
            Box(Style(height=20)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 100, 30)
    assert frameOf(root.children[1]) == Frame(0, 30, 100, 20)


def test_column_justify_uses_clamped_flex_sizes() -> None:
    root = Box(
        Style(width=100, height=100, justifyContent="center"),
        children=[
            Box(Style(flexGrow=1, maxHeight=30)),
            Box(Style(height=20)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 25, 100, 30)
    assert frameOf(root.children[1]) == Frame(0, 55, 100, 20)


def test_column_flex_shrink_redistributes_after_min_height_clamp() -> None:
    root = Box(
        Style(width=100, height=100),
        children=[
            Box(Style(height=80, minHeight=70, flexShrink=1)),
            Box(Style(height=80, flexShrink=1)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 100, 70)
    assert frameOf(root.children[1]) == Frame(0, 70, 100, 30)


def test_absolute_right_uses_clamped_width() -> None:
    root = Box(
        Style(width=200, height=100),
        children=[Box(Style(position="absolute", right=10, width=400, maxWidth=100, height=10))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(90, 0, 100, 10)


def test_non_positive_aspect_ratio_is_ignored() -> None:
    root = Box(
        Style(width=200, height=100),
        children=[
            Box(Style(width=40, aspectRatio=0)),
            Box(Style(width=40, aspectRatio=-2)),
        ],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 40, 0)
    assert frameOf(root.children[1]) == Frame(0, 0, 40, 0)


def test_negative_explicit_dimensions_clamp_to_zero() -> None:
    root = Box(
        Style(width=200, height=100),
        children=[Box(Style(width=-20, height=-5))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 0, 0)


def test_negative_padding_border_and_gap_are_clamped() -> None:
    root = Box(
        Style(
            width=200,
            height=100,
            padding=-10,
            borderWidth=-2,
            flexDirection="row",
            gap=-5,
        ),
        children=[Box(Style(width=50, height=10)), Box(Style(width=50, height=10))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 50, 10)
    assert frameOf(root.children[1]) == Frame(50, 0, 50, 10)


def test_negative_grid_tracks_and_gaps_are_clamped() -> None:
    root = Box(
        Style(width=200, display="grid", gridTemplateColumns="-50px 1fr", gap=-10),
        children=[Box(Style(height=10)), Box(Style(height=10))],
    )
    run(root)
    assert frameOf(root.children[0]) == Frame(0, 0, 0, 10)
    assert frameOf(root.children[1]) == Frame(0, 0, 200, 10)


def test_hidden_subtree_frames_are_all_zeroed() -> None:
    hidden_child = Box(Style(), text="hello")
    hidden = Box(Style(display="none"), children=[hidden_child])
    root = Box(Style(width=200, height=100), children=[hidden])
    run(root)
    assert frameOf(hidden) == Frame(0, 0, 0, 0)
    assert frameOf(hidden_child) == Frame(0, 0, 0, 0)
