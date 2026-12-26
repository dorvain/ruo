from _catalog import PRODUCTS
from ruo import Element, Text, View, component
from ruo_router import Link
from ruo_ui import Card, Heading, lightTheme

_MUTED = lightTheme.colors["on-surface-muted"]


@component
def Products() -> Element:
    return (
        <View testID="products" style={{"gap": 12}}>
            <Heading level={1}>Products</Heading>
            {[
                <Card key={product["id"]} style={{"gap": 4}}>
                    <Link
                        href={f"/products/{product['id']}"}
                        testID={f"product-link-{product['id']}"}
                    >
                        {product["name"]}
                    </Link>
                    <Text style={{"color": _MUTED}}>${product["price"]}</Text>
                </Card>
                for product in PRODUCTS
            ]}
        </View>
    )


default = Products
