from collections.abc import Sequence
from typing import Any

from ruo import Element, View, component
from ruo_router import Link, usePathname
from ruo_ui import Card, lightTheme

_ACCENT = lightTheme.colors["accent"]
_MUTED = lightTheme.colors["on-surface-muted"]


def _tabStyle(active: bool) -> dict[str, Any]:
    return {
        "color": _ACCENT if active else _MUTED,
        "fontWeight": 700 if active else 500,
        "fontSize": 15,
        "padding": 8,
    }


@component
def TabsLayout(children: Sequence[Any] = ()) -> Element:
    pathname = usePathname()
    return (
        <View style={{"gap": 12}}>
            <Card style={{"flexDirection": "row", "gap": 8, "padding": 8}}>
                <Link href="/" testID="tab-home" style={_tabStyle(pathname == "/")}>
                    Home
                </Link>
                <Link
                    href="/products"
                    testID="tab-products"
                    style={_tabStyle(pathname == "/products")}
                >
                    Products
                </Link>
            </Card>
            {children}
        </View>
    )


default = TabsLayout
