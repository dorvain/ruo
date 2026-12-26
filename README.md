# Ruo

Native cross-platform UI for Python, with JSX and an Expo-like developer experience.

Ruo is an early-stage, actively developed framework. It ships a minimal core,
a CSS-like style and layout engine, pluggable native backends, a file-based
router, a JSX transform and a headless test backend with a conformance kit.

## Principles

- **Minimal core**: `View`, `Text`, `TextInput`, `Image`. Layout is expressed
  through style properties (`display: flex | grid | block`), never through
  wrapper components like `Row` or `Grid`.
- **CSS-like styling**: camelCase properties, `className` support, typed
  `Style` objects in Python, and Tailwind-like utility classes (`flex`,
  `gap-4`, `p-2`, `bg-surface`, `rounded-md`, …).
- **Pluggable backends**: Toga is the first backend, not the architecture.
- **Community UI libraries**: the official `ruo-ui` is just one consumer of
  the core.

## Quick start

```bash
uvx ruo new my-app
cd my-app
uv sync
uv run ruo routes
uv run ruo run
```

`ruo new` (alias of `ruo create`) scaffolds a file-based router app with JSX
screens, a root layout, a `+not-found` route and a `ruoconfig.py`. That file
holds the app directory, window title and size, the theme and named
`className` classes; `[tool.ruo]` in `pyproject.toml` is read as a fallback.
`className` accepts both named classes and utility classes without a
stylesheet:

```python
<View className="flex flex-col gap-4 p-2 bg-surface rounded-md">
    <Text className="text-lg font-semibold">Hello</Text>
</View>
```

`ruo routes` prints the route table and `ruo run` opens the app in a native
Toga window using the configured title, size, theme and classes.

## Repository layout

| Path | Purpose |
| --- | --- |
| `packages/ruo` | Core: elements, reconciler, hooks, error boundaries, style, layout, host protocol, CLI |
| `packages/ruo-lang` | JSX transform and import hook |
| `packages/ruo-ui` | Official components and default theme |
| `packages/ruo-router` | File-based router |
| `packages/ruo-toga` | Toga backend and desktop app runner |
| `packages/ruo-test` | Headless backend and backend conformance kit |

## Install

Prerequisites with curl:

```bash
curl -LsSf https://raw.githubusercontent.com/ruolab/ruo/main/install.sh | sh
```

Platform toolchains are only detected when requested:

```bash
curl -LsSf https://raw.githubusercontent.com/ruolab/ruo/main/install.sh | sh -s -- --android
```

Then run the CLI without installing it:

```bash
uvx ruo --help
```

## Development

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy packages tests scripts
```

Toga backend tests run with the extra installed:

```bash
uv run --with toga pytest packages/ruo-toga
```

## License

MIT
