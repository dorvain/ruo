from ruo import Element, Text, View, component
from ruo_router import Link, usePathname, useRouter, useRouterState
from ruo_ui import Button, Card, Heading


@component
def About() -> Element:
    router = useRouter()
    pathname = usePathname()
    state = useRouterState()

    def goHome() -> None:
        router.push("/")

    return (
        <View testID="about" style={{"gap": 12}}>
            <Heading level={1}>About</Heading>
            <Text>You are on {pathname}.</Text>
            <Card style={{"gap": 4}}>
                <Text testID="history-depth">{"History depth: " + str(len(router.history))}</Text>
                <Text testID="can-go-back">{"Can go back: " + str(state.canGoBack)}</Text>
            </Card>
            <Button title="Go home" testID="go-home" onPress={goHome} />
            <Link href="/products/1" testID="link-first-product">
                First product
            </Link>
        </View>
    )


default = About
