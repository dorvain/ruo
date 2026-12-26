# Ruo examples

Small, runnable apps that exercise the framework end to end. Each example is a
router app whose routes live in `app/`, so it can be listed and launched with
the CLI from the repository root:

```bash
uv run --with toga ruo routes examples/todo/app
uv run --with toga ruo run examples/todo/app
```

| Example | What it shows |
| --- | --- |
| `counter/` | JSX, `useState` and the `ruo-ui` buttons and cards |
| `todo/` | `useReducer`, a controlled `TextField`, keyed lists, filters, a local JSX helper module and theme switching |
| `router-tour/` | File-based routing: nested layouts, route groups, dynamic, catch-all and not-found routes, `Link`, `Redirect` and history |
| `showcase/` | Grid layout, the `ruo-ui` kit, context, a nested `ThemeProvider` and error boundaries |

Local helper modules are prefixed with `_` so the router ignores them. The
JSX import hook still compiles their JSX when a route imports them.

The automated suite renders every example on the headless backend and drives
their interactions:

```bash
uv run pytest tests/test_examples.py
```

Projects can also keep their settings in `ruoconfig.py` (or `[tool.ruo]` in
`pyproject.toml`); `examples/showcase/ruoconfig.py` sets the app directory,
window title and size used by `ruo run` and `ruo routes` when run from that
directory:

```bash
cd examples/showcase
uv run --with toga ruo run
```
