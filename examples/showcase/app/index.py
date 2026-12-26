from __future__ import annotations

from ruo import (
    Element,
    ErrorBoundary,
    Text,
    View,
    component,
    createContext,
    useContext,
    useState,
)
from ruo_ui import (
    Button,
    Card,
    Divider,
    Heading,
    TextField,
    ThemeProvider,
    darkTheme,
    lightTheme,
    useTheme,
)
from _showcase_widgets import StatCard

GreetingContext = createContext("Hello from the default value")


@component
def Greeting() -> Element:
    message = useContext(GreetingContext)
    return (
        <Text testID="greeting" style={{"fontSize": 16, "fontWeight": 600}}>
            {message}
        </Text>
    )


@component
def Bomb(armed: bool) -> Element:
    if armed:
        raise RuntimeError("the bomb went off")
    return <Text testID="bomb-status">All calm.</Text>


@component
def Showcase() -> Element:
    theme = useTheme()
    name, setName = useState("")
    darkPreview, setDarkPreview = useState(False)
    armed, setArmed = useState(False)
    attempts, setAttempts = useState(0)
    resets, setResets = useState(0)
    previewTheme = darkTheme if darkPreview else lightTheme

    def togglePreview() -> None:
        setDarkPreview(lambda value: not value)

    def arm() -> None:
        setArmed(True)

    def recover() -> None:
        setArmed(False)
        setResets(lambda value: value + 1)

    def recordError(error: Exception) -> None:
        setAttempts(lambda value: value + 1)

    def renderFallback(error: Exception) -> Element:
        return (
            <Card testID="bomb-fallback" style={{"gap": 8}}>
                <Text style={{"color": theme.colors["danger"]}}>
                    Caught: {str(error)}
                </Text>
                <Button title="Recover" variant="secondary" testID="recover" onPress={recover} />
            </Card>
        )

    greeting = f"Hello, {name or 'stranger'}!"

    return (
        <View testID="showcase" style={{"gap": 16}}>
            <Heading level={1}>Ruo Showcase</Heading>
            <Text style={{"color": theme.colors["on-surface-muted"]}}>
                A tour of the core primitives, the UI kit and the layout engine.
            </Text>
            <Divider />

            <Heading level={2}>Layout</Heading>
            <View
                testID="stat-grid"
                className="grid gap-3"
                style={{"gridTemplateColumns": "1fr 1fr"}}
            >
                <StatCard label="Routes" value="6" />
                <StatCard label="Components" value="8" />
                <StatCard label="Themes" value="2" />
                <StatCard label="Backends" value="2" />
            </View>

            <Heading level={2}>Buttons</Heading>
            <View style={{"flexDirection": "row", "flexWrap": "wrap", "gap": 8}}>
                <Button title="Primary" testID="button-primary" />
                <Button title="Secondary" variant="secondary" testID="button-secondary" />
                <Button title="Danger" variant="danger" testID="button-danger" />
                <Button title="Ghost" variant="ghost" testID="button-ghost" />
                <Button title="Disabled" disabled testID="button-disabled" />
            </View>

            <Heading level={2}>Text field</Heading>
            <Card style={{"gap": 8}}>
                <TextField
                    label="Display name"
                    placeholder="Type a name"
                    value={name}
                    onChangeText={setName}
                    testID="name-input"
                />
                <Text testID="live-greeting" style={{"color": theme.colors["on-surface"]}}>
                    {greeting}
                </Text>
            </Card>

            <Heading level={2}>Context</Heading>
            <GreetingContext.Provider value="Provided through Context.Provider">
                <Greeting />
            </GreetingContext.Provider>

            <Heading level={2}>Theme</Heading>
            <ThemeProvider theme={previewTheme}>
                <Card testID="themed-card" style={{"gap": 8}}>
                    <Heading level={3} testID="themed-heading">
                        Nested ThemeProvider preview
                    </Heading>
                    <Button title="Themed button" variant="secondary" testID="themed-button" />
                </Card>
            </ThemeProvider>
            <Button
                title="Toggle preview theme"
                variant="ghost"
                testID="toggle-preview"
                onPress={togglePreview}
            />

            <Heading level={2}>Error boundary</Heading>
            <Card style={{"gap": 8}}>
                <ErrorBoundary fallback={renderFallback} resetKeys={[resets]} onError={recordError}>
                    <Bomb armed={armed} />
                </ErrorBoundary>
                <Button title="Arm the bomb" variant="danger" testID="arm" onPress={arm} />
                <Text testID="error-count" style={{"color": theme.colors["on-surface-muted"]}}>
                    {f"Errors caught: {attempts}"}
                </Text>
            </Card>
        </View>
    )


default = Showcase
