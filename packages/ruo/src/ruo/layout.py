"""Flexbox, grid and block layout in pure Python.

The engine is shared by every backend, so an app lays out identically on all
platforms. Text is measured through a callback provided by the host.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from ruo.style import DEFAULT_THEME, LengthInput, Percent, Style, Theme

__all__ = ["Box", "Frame", "MeasureText", "Size", "layout"]


@dataclass(frozen=True)
class Size:
    """A width and a height."""

    width: float
    height: float


@dataclass(frozen=True)
class Frame:
    """A positioned rectangle."""

    x: float
    y: float
    width: float
    height: float


MeasureText = Callable[[str, Style, float], Size]


@dataclass
class Box:
    """A layout node: style, optional text and children."""

    style: Style = field(default_factory=Style)
    text: str | None = None
    children: list[Box] = field(default_factory=list)
    frame: Frame | None = None


def layout(root: Box, available: Size, measure: MeasureText, theme: Theme = DEFAULT_THEME) -> None:
    """Lay out *root* and fill every ``frame``."""
    _Engine(measure, theme).run(root, available)


class _Engine:
    def __init__(self, measure: MeasureText, theme: Theme) -> None:
        self.measure = measure
        self.theme = theme
        self.rootFrame = Frame(0, 0, 0, 0)

    def run(self, root: Box, available: Size) -> None:
        self.rootFrame = Frame(0, 0, available.width, available.height)
        self._box(root, 0, 0, None, None, available.width, available.height, True)

    # -- helpers -----------------------------------------------------------

    def _len(self, value: LengthInput, base: float | None) -> float | None:
        resolved = self.theme.resolveLength(value)
        if isinstance(resolved, Percent):
            if base is None:
                return None
            return base * resolved.value / 100
        if isinstance(resolved, float):
            return resolved
        return None

    def _edges(self, style: Style, prefix: str, base: float) -> tuple[float, float, float, float]:
        shorthand = getattr(style, prefix)
        out: list[float] = []
        for side in ("Top", "Right", "Bottom", "Left"):
            specific = getattr(style, prefix + side)
            out.append(self._len(specific if specific is not None else shorthand, base) or 0.0)
        return (out[0], out[1], out[2], out[3])

    def _padding(self, style: Style, base: float) -> tuple[float, float, float, float]:
        top, right, bottom, left = self._edges(style, "padding", base)
        return (max(top, 0.0), max(right, 0.0), max(bottom, 0.0), max(left, 0.0))

    def _border(self, style: Style, base: float) -> float:
        return max(self._len(style.borderWidth, base) or 0.0, 0.0)

    def _gap(self, value: LengthInput, base: float) -> float:
        return max(self._len(value, base) or 0.0, 0.0)

    def _clamp(self, value: float, style: Style, base: float | None, axis: str) -> float:
        if axis == "w":
            low, high = self._len(style.minWidth, base), self._len(style.maxWidth, base)
        else:
            low, high = self._len(style.minHeight, base), self._len(style.maxHeight, base)
        if low is not None:
            value = max(value, low)
        if high is not None:
            value = min(value, high)
        return max(value, 0.0)

    def _bounds(self, style: Style, base: float, axis: str) -> tuple[float, float]:
        if axis == "w":
            low, high = self._len(style.minWidth, base), self._len(style.maxWidth, base)
        else:
            low, high = self._len(style.minHeight, base), self._len(style.maxHeight, base)
        lower = low if low is not None else 0.0
        upper = high if high is not None else float("inf")
        return lower, max(lower, upper)

    def _distribute(
        self,
        bases: list[float],
        weights: list[float],
        free: float,
        bounds: list[tuple[float, float]],
    ) -> list[float]:
        sizes = list(bases)
        remaining = free
        active = {index for index, weight in enumerate(weights) if weight > 0}
        while active and abs(remaining) > 1e-9:
            total = sum(weights[index] for index in active)
            if total <= 0:
                break
            proposals = {
                index: sizes[index] + remaining * weights[index] / total for index in active
            }
            clamped = {
                index: min(max(proposals[index], bounds[index][0]), bounds[index][1])
                for index in active
            }
            frozen = [index for index in active if clamped[index] != proposals[index]]
            if not frozen:
                for index in active:
                    sizes[index] = clamped[index]
                break
            for index in frozen:
                remaining -= clamped[index] - sizes[index]
                sizes[index] = clamped[index]
                active.remove(index)
        return sizes

    def _justify(self, mode: str, free: float, count: int) -> tuple[float, float]:
        if free <= 0 or count == 0:
            return 0.0, 0.0
        if mode == "center":
            return free / 2, 0.0
        if mode == "flex-end":
            return free, 0.0
        if mode == "space-between" and count > 1:
            return 0.0, free / (count - 1)
        if mode == "space-around":
            return free / count / 2, free / count
        if mode == "space-evenly":
            return free / (count + 1), free / (count + 1)
        return 0.0, 0.0

    def _justifyMode(self, mode: str, reverse: bool) -> str:
        if not reverse:
            return mode
        if mode == "flex-start":
            return "flex-end"
        if mode == "flex-end":
            return "flex-start"
        return mode

    def _hide(self, box: Box) -> None:
        box.frame = Frame(0, 0, 0, 0)
        for child in box.children:
            self._hide(child)

    # -- main --------------------------------------------------------------

    def _box(
        self,
        box: Box,
        x: float,
        y: float,
        forcedW: float | None,
        forcedH: float | None,
        availW: float,
        availH: float | None,
        stretch: bool = False,
    ) -> Size:
        style = box.style
        if style.display == "none":
            self._hide(box)
            return Size(0, 0)

        if style.position == "relative":
            left = self._len(style.left, availW)
            right = self._len(style.right, availW)
            top = self._len(style.top, availH)
            bottom = self._len(style.bottom, availH)
            if left is not None:
                x += left
            elif right is not None:
                x -= right
            if top is not None:
                y += top
            elif bottom is not None:
                y -= bottom

        padT, padR, padB, padL = self._padding(style, availW)
        border = self._border(style, availW)
        extraW = padL + padR + 2 * border
        extraH = padT + padB + 2 * border

        width = forcedW if forcedW is not None else self._len(style.width, availW)
        if width is None and stretch:
            width = availW
        height = forcedH if forcedH is not None else self._len(style.height, availH)

        if style.aspectRatio is not None and style.aspectRatio > 0:
            if width is not None and height is None:
                height = width / style.aspectRatio
            elif height is not None and width is None:
                width = height * style.aspectRatio

        if width is not None:
            width = self._clamp(width, style, availW, "w")
        if height is not None:
            height = self._clamp(height, style, availH, "h")

        contentW = max((width - extraW) if width is not None else availW - extraW, 0.0)
        contentH = max(height - extraH, 0.0) if height is not None else None

        if box.text is not None and not box.children:
            measured = self.measure(box.text, style, contentW)
            if width is None:
                width = self._clamp(measured.width + extraW, style, availW, "w")
            if height is None:
                height = self._clamp(measured.height + extraH, style, availH, "h")
            box.frame = Frame(x, y, width, height)
            return Size(width, height)

        innerX = x + padL + border
        innerY = y + padT + border
        for child in box.children:
            if child.style.display == "none":
                self._hide(child)
        if style.display == "grid":
            usedW, usedH = self._grid(box, innerX, innerY, contentW, contentH)
        else:
            usedW, usedH = self._flow(box, innerX, innerY, contentW, contentH)

        if width is None:
            width = self._clamp(usedW + extraW, style, availW, "w")
        if height is None:
            height = self._clamp(usedH + extraH, style, availH, "h")

        frame = Frame(x, y, width, height)
        box.frame = frame
        self._outOfFlow(box, frame, border)
        return Size(width, height)

    # -- flow --------------------------------------------------------------

    def _flow(
        self, box: Box, x: float, y: float, contentW: float, contentH: float | None
    ) -> tuple[float, float]:
        style = box.style
        direction = style.flexDirection or "column"
        if style.display == "block":
            direction = "column"
        items = [
            child
            for child in box.children
            if child.style.display != "none" and child.style.position not in ("absolute", "fixed")
        ]
        rowGap = self._gap(style.rowGap if style.rowGap is not None else style.gap, contentW)
        colGap = self._gap(style.columnGap if style.columnGap is not None else style.gap, contentW)
        reverse = direction.endswith("-reverse")
        if reverse:
            items = list(reversed(items))
        if direction.startswith("row"):
            return self._row(box, items, x, y, contentW, contentH, colGap, rowGap, reverse)
        return self._column(box, items, x, y, contentW, contentH, rowGap, colGap, reverse)

    def _column(
        self,
        box: Box,
        items: list[Box],
        x: float,
        y: float,
        contentW: float,
        contentH: float | None,
        mainGap: float,
        crossGap: float,
        reverse: bool = False,
    ) -> tuple[float, float]:
        align = "stretch" if box.style.display == "block" else (box.style.alignItems or "stretch")
        margins = [self._edges(child.style, "margin", contentW) for child in items]
        widths: list[float] = []
        aligns: list[str] = []
        for index, child in enumerate(items):
            _, marginR, _, marginL = margins[index]
            childAlign = child.style.alignSelf or align
            aligns.append(childAlign)
            width = self._len(child.style.width, contentW)
            if width is None and childAlign == "stretch":
                width = max(contentW - marginL - marginR, 0.0)
            if width is None:
                width = self._intrinsicWidth(child, contentW)
            widths.append(self._clamp(width, child.style, contentW, "w"))

        bases = [self._len(child.style.flexBasis, contentH) for child in items]
        heights = [
            self._box(child, 0, 0, widths[index], bases[index], contentW, contentH).height
            for index, child in enumerate(items)
        ]
        total = (
            sum(heights)
            + sum(margin[0] + margin[2] for margin in margins)
            + mainGap * max(len(items) - 1, 0)
        )
        grow = [child.style.flexGrow or 0.0 for child in items]
        shrink = [child.style.flexShrink or 0.0 for child in items]
        finals = list(heights)
        if contentH is not None:
            free = contentH - total
            if free > 0 and any(grow):
                bounds = [self._bounds(child.style, contentH, "h") for child in items]
                finals = self._distribute(heights, grow, free, bounds)
            elif free < 0 and any(shrink):
                weights = [value * factor for value, factor in zip(heights, shrink, strict=False)]
                bounds = [self._bounds(child.style, contentH, "h") for child in items]
                finals = self._distribute(heights, weights, free, bounds)
            total = (
                sum(finals)
                + sum(margin[0] + margin[2] for margin in margins)
                + mainGap * max(len(items) - 1, 0)
            )
        offset, extra = self._justify(
            self._justifyMode(box.style.justifyContent or "flex-start", reverse),
            (contentH or total) - total,
            len(items),
        )
        cursor = y + offset
        maxRight = 0.0
        for index, child in enumerate(items):
            marginT, marginR, marginB, marginL = margins[index]
            if aligns[index] == "center":
                childX = x + marginL + (contentW - widths[index] - marginL - marginR) / 2
            elif aligns[index] == "flex-end":
                childX = x + contentW - widths[index] - marginR
            else:
                childX = x + marginL
            size = self._box(
                child,
                childX,
                cursor + marginT,
                widths[index],
                finals[index],
                contentW,
                contentH,
            )
            cursor += marginT + size.height + marginB + mainGap + extra
            maxRight = max(maxRight, marginL + size.width + marginR)
        return maxRight, contentH if contentH is not None else total

    def _rowBase(self, child: Box, contentW: float) -> float:
        base = self._len(child.style.flexBasis, contentW)
        if base is None:
            base = self._len(child.style.width, contentW)
        if base is None:
            base = self._intrinsicWidth(child, contentW)
        return self._clamp(max(base, 0.0), child.style, contentW, "w")

    def _wrapLines(self, items: list[Box], contentW: float, mainGap: float) -> list[list[Box]]:
        lines: list[list[Box]] = []
        current: list[Box] = []
        used = 0.0
        for child in items:
            _, marginR, _, marginL = self._edges(child.style, "margin", contentW)
            outer = self._rowBase(child, contentW) + marginL + marginR
            projected = outer if not current else used + mainGap + outer
            if current and projected > contentW:
                lines.append(current)
                current = [child]
                used = outer
            else:
                current.append(child)
                used = projected
        if current:
            lines.append(current)
        return lines

    def _row(
        self,
        box: Box,
        items: list[Box],
        x: float,
        y: float,
        contentW: float,
        contentH: float | None,
        mainGap: float,
        crossGap: float,
        reverse: bool = False,
    ) -> tuple[float, float]:
        if not items:
            return contentW, contentH if contentH is not None else 0.0
        if box.style.flexWrap == "wrap":
            lines = self._wrapLines(items, contentW, mainGap)
            cursorY = y
            totalH = 0.0
            for line in lines:
                lineH = self._rowLine(box, line, x, cursorY, contentW, None, mainGap, reverse)
                self._rowLine(box, line, x, cursorY, contentW, lineH, mainGap, reverse)
                cursorY += lineH + crossGap
                totalH += lineH
            totalH += crossGap * max(len(lines) - 1, 0)
            return contentW, contentH if contentH is not None else totalH
        maxH = self._rowLine(box, items, x, y, contentW, contentH, mainGap, reverse)
        return contentW, contentH if contentH is not None else maxH

    def _rowLine(
        self,
        box: Box,
        items: list[Box],
        x: float,
        y: float,
        contentW: float,
        contentH: float | None,
        mainGap: float,
        reverse: bool = False,
    ) -> float:
        align = box.style.alignItems or "stretch"
        margins = [self._edges(child.style, "margin", contentW) for child in items]
        bases = [self._rowBase(child, contentW) for child in items]

        total = (
            sum(bases)
            + sum(margin[1] + margin[3] for margin in margins)
            + mainGap * max(len(items) - 1, 0)
        )
        grow = [child.style.flexGrow or 0.0 for child in items]
        shrink = [child.style.flexShrink or 0.0 for child in items]
        widths = list(bases)
        free = contentW - total
        if free > 0 and any(grow):
            bounds = [self._bounds(child.style, contentW, "w") for child in items]
            widths = self._distribute(bases, grow, free, bounds)
        elif free < 0 and any(shrink):
            weights = [value * factor for value, factor in zip(bases, shrink, strict=False)]
            bounds = [self._bounds(child.style, contentW, "w") for child in items]
            widths = self._distribute(bases, weights, free, bounds)
        total = (
            sum(widths)
            + sum(margin[1] + margin[3] for margin in margins)
            + mainGap * max(len(items) - 1, 0)
        )
        offset, extra = self._justify(
            self._justifyMode(box.style.justifyContent or "flex-start", reverse),
            contentW - total,
            len(items),
        )
        cursor = x + offset
        placed: list[tuple[Box, float, float, float, float]] = []
        heights: list[float] = []
        for index, child in enumerate(items):
            marginT, marginR, marginB, marginL = margins[index]
            size = self._box(
                child, cursor + marginL, y + marginT, widths[index], None, contentW, contentH
            )
            heights.append(size.height)
            placed.append((child, cursor + marginL, widths[index], marginT, marginB))
            cursor += marginL + widths[index] + marginR + mainGap + extra

        maxH = max(
            (
                height + marginT + marginB
                for (_, _, _, marginT, marginB), height in zip(placed, heights, strict=False)
            ),
            default=0.0,
        )
        lineH = contentH if contentH is not None else maxH
        for (child, childX, childW, marginT, marginB), height in zip(placed, heights, strict=False):
            childAlign = child.style.alignSelf or align
            if childAlign == "stretch" and child.style.height is None:
                finalH = max(lineH - marginT - marginB, 0.0)
                self._box(child, childX, y + marginT, childW, finalH, contentW, lineH)
            elif childAlign == "center":
                outerH = height + marginT + marginB
                self._box(
                    child,
                    childX,
                    y + (lineH - outerH) / 2 + marginT,
                    childW,
                    height,
                    contentW,
                    lineH,
                )
            elif childAlign == "flex-end":
                self._box(
                    child,
                    childX,
                    y + lineH - marginB - height,
                    childW,
                    height,
                    contentW,
                    lineH,
                )
        return maxH

    # -- grid --------------------------------------------------------------

    def _trackSpecs(self, template: str) -> list[tuple[str, float]]:
        specs: list[tuple[str, float]] = []
        for entry in template.split():
            if entry.endswith("fr"):
                specs.append(("fr", max(float(entry[:-2]), 0.0)))
            elif entry == "auto":
                specs.append(("auto", 1.0))
            elif entry.endswith("%"):
                specs.append(("percent", max(float(entry[:-1]), 0.0)))
            else:
                specs.append(("px", max(float(entry[:-2] if entry.endswith("px") else entry), 0.0)))
        return specs

    def _tracks(
        self,
        template: str | None,
        available: float,
        gap: float = 0.0,
        autoSizes: Sequence[float] | None = None,
    ) -> list[float]:
        if not template:
            return [available]
        specs = self._trackSpecs(template)
        if not specs:
            return [available]
        fixed = 0.0
        fractions = 0.0
        autoIndex = 0
        for kind, value in specs:
            if kind == "px":
                fixed += value
            elif kind == "percent":
                fixed += available * value / 100.0
            elif kind == "auto":
                if autoSizes is not None and autoIndex < len(autoSizes):
                    fixed += autoSizes[autoIndex]
                else:
                    fractions += value
                autoIndex += 1
            else:
                fractions += value
        remaining = max(available - fixed - gap * max(len(specs) - 1, 0), 0.0)
        autoCount = sum(1 for kind, _ in specs if kind == "auto")
        autoExtra = (
            remaining / autoCount if autoSizes is not None and fractions <= 0 and autoCount else 0.0
        )
        sizes: list[float] = []
        autoIndex = 0
        for kind, value in specs:
            if kind == "px":
                sizes.append(value)
            elif kind == "percent":
                sizes.append(available * value / 100.0)
            elif kind == "auto" and autoSizes is not None and autoIndex < len(autoSizes):
                sizes.append(autoSizes[autoIndex] + autoExtra)
            else:
                sizes.append(remaining * value / fractions if fractions else 0.0)
            if kind == "auto":
                autoIndex += 1
        return sizes

    def _rowTracks(
        self, template: str | None, available: float | None, gap: float, count: int
    ) -> list[float | None]:
        if not template:
            return [None] * count
        specs = self._trackSpecs(template)
        while len(specs) < count:
            specs.append(("implicit", 0.0))
        specs = specs[:count]
        if available is None:
            return [value if kind == "px" else None for kind, value in specs]
        fixed = 0.0
        fractions = 0.0
        for kind, value in specs:
            if kind == "px":
                fixed += value
            elif kind == "percent":
                fixed += available * value / 100.0
            elif kind == "fr":
                fractions += value
        remaining = max(available - fixed - gap * max(count - 1, 0), 0.0)
        sizes: list[float | None] = []
        for kind, value in specs:
            if kind == "px":
                sizes.append(value)
            elif kind == "percent":
                sizes.append(available * value / 100.0)
            elif kind == "fr":
                sizes.append(remaining * value / fractions if fractions else 0.0)
            else:
                sizes.append(None)
        return sizes

    def _grid(
        self, box: Box, x: float, y: float, contentW: float, contentH: float | None
    ) -> tuple[float, float]:
        items = [
            child
            for child in box.children
            if child.style.display != "none" and child.style.position not in ("absolute", "fixed")
        ]
        colGap = self._gap(
            box.style.columnGap if box.style.columnGap is not None else box.style.gap, contentW
        )
        rowGap = self._gap(
            box.style.rowGap if box.style.rowGap is not None else box.style.gap, contentW
        )
        explicitRows = self._trackSpecs(box.style.gridTemplateRows or "")
        autoFlow = box.style.gridAutoFlow or "row"
        template = box.style.gridTemplateColumns
        rowsPerColumn = 0
        if autoFlow == "column":
            rowsPerColumn = len(explicitRows) if explicitRows else 1
            neededColumns = (len(items) + rowsPerColumn - 1) // rowsPerColumn if items else 0
            existing = (template or "").split()
            if neededColumns > len(existing):
                if existing:
                    template = " ".join([*existing, *(["auto"] * (neededColumns - len(existing)))])
                else:
                    template = " ".join(["1fr"] * neededColumns)
        columnSpecs = self._trackSpecs(template) if template else []
        columns = len(columnSpecs) if columnSpecs else 1
        autoSizes: list[float] = []
        autoIndexes: list[int] = []
        for kind, _ in columnSpecs:
            autoIndexes.append(len(autoSizes) if kind == "auto" else -1)
            if kind == "auto":
                autoSizes.append(0.0)
        if autoSizes:
            for index, child in enumerate(items):
                columnIndex = index // rowsPerColumn if autoFlow == "column" else index % columns
                if columnIndex < len(autoIndexes) and autoIndexes[columnIndex] >= 0:
                    marginL = self._edges(child.style, "margin", contentW)[3]
                    marginR = self._edges(child.style, "margin", contentW)[1]
                    width = self._intrinsicWidth(child, contentW) + marginL + marginR
                    slot = autoIndexes[columnIndex]
                    autoSizes[slot] = max(autoSizes[slot], width)
        tracks = self._tracks(template, contentW, colGap, autoSizes or None)
        if autoFlow == "column":
            rowCount = max(rowsPerColumn if items else 0, len(explicitRows))
        else:
            rowsNeeded = (len(items) + columns - 1) // columns if items else 0
            rowCount = max(rowsNeeded, len(explicitRows))
        rowTracks = self._rowTracks(box.style.gridTemplateRows, contentH, rowGap, rowCount)
        cells: list[list[tuple[int, Box]]] = [[] for _ in range(rowCount)]
        for index, child in enumerate(items):
            if autoFlow == "column":
                rowIndex = index % rowsPerColumn
                columnIndex = index // rowsPerColumn
            else:
                rowIndex = index // columns
                columnIndex = index % columns
            if rowIndex < rowCount:
                cells[rowIndex].append((columnIndex, child))
        columnX: list[float] = []
        nextX = x
        for cellW in tracks:
            columnX.append(nextX)
            nextX += cellW + colGap
        cursorY = y
        totalH = 0.0
        for rowIndex in range(rowCount):
            trackH = rowTracks[rowIndex]
            rowH = trackH if trackH is not None else 0.0
            for columnIndex, child in cells[rowIndex]:
                cellW = tracks[columnIndex]
                marginT, marginR, marginB, marginL = self._edges(child.style, "margin", cellW)
                forcedH = (
                    max(trackH - marginT - marginB, 0.0)
                    if trackH is not None and child.style.height is None
                    else None
                )
                size = self._box(
                    child,
                    columnX[columnIndex] + marginL,
                    cursorY + marginT,
                    max(cellW - marginL - marginR, 0.0),
                    forcedH,
                    cellW,
                    trackH if trackH is not None else contentH,
                )
                if trackH is None:
                    rowH = max(rowH, size.height + marginT + marginB)
            cursorY += rowH + rowGap
            totalH += rowH + rowGap
        usedH = contentH if contentH is not None else max(totalH - rowGap, 0.0)
        return contentW, usedH

    # -- out of flow -------------------------------------------------------

    def _outOfFlow(self, box: Box, frame: Frame, border: float) -> None:
        for child in box.children:
            position = child.style.position
            if position not in ("absolute", "fixed") or child.style.display == "none":
                continue
            if position == "fixed":
                containing = self.rootFrame
            else:
                containing = Frame(
                    frame.x + border,
                    frame.y + border,
                    frame.width - 2 * border,
                    frame.height - 2 * border,
                )
            left = self._len(child.style.left, containing.width)
            right = self._len(child.style.right, containing.width)
            top = self._len(child.style.top, containing.height)
            bottom = self._len(child.style.bottom, containing.height)
            width = self._len(child.style.width, containing.width)
            height = self._len(child.style.height, containing.height)
            if width is None and left is not None and right is not None:
                width = max(containing.width - left - right, 0.0)
            if height is None and top is not None and bottom is not None:
                height = max(containing.height - top - bottom, 0.0)
            if width is not None:
                width = self._clamp(width, child.style, containing.width, "w")
            if height is not None:
                height = self._clamp(height, child.style, containing.height, "h")
            marginT, marginR, marginB, marginL = self._edges(
                child.style, "margin", containing.width
            )
            childX = containing.x + (left if left is not None else 0.0) + marginL
            childY = containing.y + (top if top is not None else 0.0) + marginT
            size = self._box(
                child, childX, childY, width, height, containing.width, containing.height
            )
            finalX = childX
            if left is None and right is not None:
                finalX = containing.x + containing.width - right - size.width - marginR
            finalY = childY
            if top is None and bottom is not None:
                finalY = containing.y + containing.height - bottom - size.height - marginB
            if finalX != childX or finalY != childY:
                self._box(child, finalX, finalY, width, height, containing.width, containing.height)

    # -- intrinsic ---------------------------------------------------------

    def _intrinsicWidth(self, box: Box, available: float) -> float:
        padL = self._padding(box.style, available)[3]
        padR = self._padding(box.style, available)[1]
        border = self._border(box.style, available)
        padW = padL + padR + 2 * border
        explicit = self._len(box.style.width, available)
        if explicit is not None:
            return self._clamp(explicit, box.style, available, "w")
        if box.text is not None and not box.children:
            measured = self.measure(box.text, box.style, max(available - padW, 0.0)).width + padW
            return self._clamp(measured, box.style, available, "w")
        children = [
            child
            for child in box.children
            if child.style.display != "none" and child.style.position not in ("absolute", "fixed")
        ]
        if not children:
            return padW
        direction = box.style.flexDirection or "column"
        if direction in ("row", "row-reverse"):
            gap = self._gap(
                box.style.columnGap if box.style.columnGap is not None else box.style.gap,
                available,
            )
            inner = gap * max(len(children) - 1, 0)
            for child in children:
                marginL = self._edges(child.style, "margin", available)[3]
                marginR = self._edges(child.style, "margin", available)[1]
                inner += self._intrinsicWidth(child, available) + marginL + marginR
        else:
            inner = 0.0
            for child in children:
                marginL = self._edges(child.style, "margin", available)[3]
                marginR = self._edges(child.style, "margin", available)[1]
                inner = max(inner, self._intrinsicWidth(child, available) + marginL + marginR)
        return inner + padW
