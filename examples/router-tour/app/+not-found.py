from ruo import Element, Text, View, component
from ruo_router import Link, usePathname
from ruo_ui import Card, Heading


@component
def NotFound() -> Element:
    pathname = usePathname()
    return (
        <View testID="not-found" style={{"gap": 12}}>
            <Heading level={1}>404</Heading>
            <Card style={{"gap": 8}}>
                <Text>No route matches {pathname}.</Text>
                <Link href="/" testID="link-home">
                    Back to home
                </Link>
            </Card>
        </View>
    )


default = NotFound
