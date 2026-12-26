from collections.abc import Sequence
from typing import Any

from ruo import Element, Text, View, component, useState
from ruo_ui import Screen, ThemeProvider, darkTheme, lightTheme


@component
def RootLayout(children: Sequence[Any] = ()) -> Element:
    isDark, setIsDark = useState(True)
    theme = darkTheme if isDark else lightTheme

    def toggleTheme() -> None:
        setIsDark(lambda value: not value)

    return (
        <ThemeProvider theme={theme}>
            <Screen testID="screen" style={{"gap": 16}}>
                <View
                    style={{
                        "flexDirection": "row",
                        "justifyContent": "space-between",
                        "alignItems": "center",
                    }}
                >
                    <Text
                        style={{
                            "color": theme.colors["on-surface-muted"],
                            "fontSize": 13,
                            "fontWeight": 600,
                        }}
                    >
                        RUO TODOS
                    </Text>
                    <Text
                        testID="theme-toggle"
                        onPress={toggleTheme}
                        style={{"color": theme.colors["accent"], "fontSize": 14, "fontWeight": 600}}
                    >
                        {"Switch to light" if isDark else "Switch to dark"}
                    </Text>
                </View>
                {children}
            </Screen>
        </ThemeProvider>
    )


default = RootLayout
