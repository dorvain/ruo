from _catalog import findProduct
from ruo import Element, Text, View, component
from ruo_router import Link, useLocalSearchParams, useRouter, useSegments
from ruo_ui import Button, Card, Heading, lightTheme

_MUTED = lightTheme.colors["on-surface-muted"]


@component
def ProductDetail() -> Element:
    params = useLocalSearchParams()
    router = useRouter()
    segments = useSegments()
    product = findProduct(params["id"])

    def goBack() -> None:
        router.back()

    if product is None:
        return (
            <View testID="product-missing" style={{"gap": 12}}>
                <Heading level={1}>Unknown product</Heading>
                <Text>No product has id {params["id"]}.</Text>
                <Link href="/products" testID="back-to-products">
                    Back to products
                </Link>
            </View>
        )

    return (
        <View testID="product-detail" style={{"gap": 12}}>
            <Heading level={1}>{product["name"]}</Heading>
            <Card style={{"gap": 8}}>
                <Text>{product["blurb"]}</Text>
                <Text style={{"fontWeight": 700}}>${product["price"]}</Text>
                <Text testID="segments" style={{"color": _MUTED}}>
                    {"/".join(segments)}
                </Text>
            </Card>
            <Button title="Back" variant="secondary" testID="go-back" onPress={goBack} />
            <Link href="/products" testID="back-to-products">
                All products
            </Link>
        </View>
    )


default = ProductDetail
