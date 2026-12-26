from collections.abc import Sequence
from typing import Any

from ruo import Element, component
from ruo_ui import Screen, ThemeProvider, lightTheme


@component
def RootLayout(children: Sequence[Any] = ()) -> Element:
    return (
        <ThemeProvider theme={lightTheme}>
            <Screen testID="screen">{children}</Screen>
        </ThemeProvider>
    )


default = RootLayout
