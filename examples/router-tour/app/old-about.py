from ruo import Element, component
from ruo_router import Redirect


@component
def OldAbout() -> Element:
    return <Redirect href="/about" />


default = OldAbout
