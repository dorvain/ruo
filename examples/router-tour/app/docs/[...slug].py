from ruo import Element, Text, View, component
from ruo_router import useLocalSearchParams, useSegments
from ruo_ui import Card, Heading, lightTheme

_MUTED = lightTheme.colors["on-surface-muted"]


@component
def Docs() -> Element:
    params = useLocalSearchParams()
    segments = useSegments()
    return (
        <View testID="docs" style={{"gap": 12}}>
            <Heading level={1}>Docs</Heading>
            <Card style={{"gap": 8}}>
                <Text testID="doc-slug">Page: {params["slug"]}</Text>
                <Text testID="doc-segments" style={{"color": _MUTED}}>
                    {(str(len(segments)) + " segments")}
                </Text>
            </Card>
        </View>
    )


default = Docs
