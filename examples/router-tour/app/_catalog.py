"""Shared catalog data for the router tour."""

from __future__ import annotations

from typing import Any

PRODUCTS: list[dict[str, Any]] = [
    {"id": "1", "name": "Aurora Desk Lamp", "price": 89, "blurb": "Warm, dimmable light."},
    {"id": "2", "name": "Nimbus Notebook", "price": 14, "blurb": "Dotted pages, lay-flat binding."},
    {"id": "3", "name": "Zephyr Headphones", "price": 199, "blurb": "Open-back, all-day comfort."},
]


def findProduct(productId: str) -> dict[str, Any] | None:
    for product in PRODUCTS:
        if product["id"] == productId:
            return product
    return None
