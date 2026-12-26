from ruo import Element, Text, View, component
from ruo_router import Link
from ruo_ui import Card, Heading, lightTheme

_MUTED = lightTheme.colors["on-surface-muted"]


@component
def Home() -> Element:
    return (
        <View testID="home" style={{"gap": 12}}>
            <Heading level={1}>Home</Heading>
            <Text style={{"color": _MUTED}}>
                Pick a destination to see the file-based router at work.
            </Text>
            <Card style={{"gap": 10}}>
                <Link href="/products" testID="link-products">
                    Browse products
                </Link>
                <Link href="/docs/getting-started/install" testID="link-docs">
                    Read the docs
                </Link>
                <Link href="/old-about" testID="link-old-about">
                    Old about page
                </Link>
                <Link href="/missing/page" testID="link-missing">
                    A missing page
                </Link>
            </Card>
        </View>
    )


default = Home
