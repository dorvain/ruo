from ruo import Element, Text, View, component, useState
from ruo_ui import Button, Card, Heading


@component
def Counter() -> Element:
    count, setCount = useState(0)

    def increment() -> None:
        setCount(lambda value: value + 1)

    def decrement() -> None:
        setCount(lambda value: value - 1)

    def reset() -> None:
        setCount(0)

    return (
        <View style={{"gap": 16}}>
            <Heading level={1}>Counter</Heading>
            <Card style={{"alignItems": "center", "gap": 16}}>
                <Text
                    testID="count"
                    style={{"fontSize": 56, "fontWeight": 700, "color": "accent"}}
                >
                    {count}
                </Text>
                <View style={{"flexDirection": "row", "gap": 8}}>
                    <Button
                        title="Decrement"
                        variant="secondary"
                        testID="decrement"
                        onPress={decrement}
                    />
                    <Button title="Increment" testID="increment" onPress={increment} />
                    <Button title="Reset" variant="ghost" testID="reset" onPress={reset} />
                </View>
            </Card>
        </View>
    )


default = Counter
