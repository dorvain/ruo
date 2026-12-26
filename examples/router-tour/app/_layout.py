from collections.abc import Sequence
from typing import Any

from ruo import Element, Text, View, component
from ruo_router import Link
from ruo_ui import Divider, Heading, Screen, ThemeProvider, lightTheme

_ACCENT = lightTheme.colors["accent"]


@component
def RootLayout(children: Sequence[Any] = ()) -> Element:
    return (
        <ThemeProvider theme={lightTheme}>
            <Screen testID="screen" style={{"gap": 12}}>
                <View
                    style={{
                        "flexDirection": "row",
                        "justifyContent": "space-between",
                        "alignItems": "center",
                    }}
                >
                    <Heading level={2}>Router Tour</Heading>
                    <Link
                        href="/about"
                        testID="nav-about"
                        style={{"color": _ACCENT, "fontWeight": 600, "fontSize": 15}}
                    >
                        About
                    </Link>
                </View>
                <Divider />
                {children}
            </Screen>
        </ThemeProvider>
    )


default = RootLayout
