"""Element tree primitives."""

from __future__ import annotations

import functools
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

__all__ = ["Component", "Element", "HostComponent", "component", "normalizeChildren"]

Props = Mapping[str, Any]


@dataclass(frozen=True, eq=False)
class Element:
    """A declaration of a host component or of a component function."""

    type: str | Component
    props: Props
    children: tuple[Element | str, ...]

    @property
    def key(self) -> str | int | None:
        value = self.props.get("key")
        return value if isinstance(value, (str, int)) else None


class Component:
    """A callable component.

    Calling it returns an :class:`Element` without executing the function:
    the reconciler runs it, which is what makes hooks work.
    """

    def __init__(self, fn: Callable[..., Any]) -> None:
        self.fn = fn
        functools.update_wrapper(self, fn)

    def __call__(self, **props: Any) -> Element:
        children = normalizeChildren(props.pop("children", ()))
        return Element(self, props, children)


class HostComponent:
    """A primitive component provided by a backend (``View``, ``Text``...)."""

    def __init__(self, kind: str) -> None:
        self.kind = kind

    def __call__(self, **props: Any) -> Element:
        children = normalizeChildren(props.pop("children", ()))
        return Element(self.kind, props, children)


def component(fn: Callable[..., Any]) -> Component:
    """Decorate a function as a component."""
    return Component(fn)


def normalizeChildren(value: Any) -> tuple[Element | str, ...]:
    """Flatten children, dropping ``None`` and booleans like JSX does."""
    result: list[Element | str] = []

    def walk(item: Any) -> None:
        if item is None or isinstance(item, bool):
            return
        if isinstance(item, (int, float)):
            result.append(str(item))
        elif isinstance(item, (str, Element)):
            result.append(item)
        elif isinstance(item, Mapping):
            raise TypeError(f"invalid child: {item!r}")
        elif isinstance(item, Iterable):
            for sub in item:
                walk(sub)
        else:
            raise TypeError(f"invalid child: {item!r}")

    walk(value)
    return tuple(result)
