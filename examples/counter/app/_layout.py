from collections.abc import Sequence
from typing import Any

from ruo import Element, component
from ruo_ui import Screen


@component
def RootLayout(children: Sequence[Any] = ()) -> Element:
    return <Screen testID="screen">{children}</Screen>


default = RootLayout
