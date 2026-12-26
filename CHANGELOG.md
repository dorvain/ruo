# Changelog

## Unreleased

- Error boundaries catching render, reconciliation and effect errors with
  fallback rendering, reset keys and `onError`.
- CLI `create`, `routes` and `run` commands, including a runnable JSX +
  router scaffold.
- Real Toga backend: widgets, style mapping, pressable views/text, text
  flattening, controlled text inputs, images and in-place widget swaps.
- `RuoApp` desktop runner and `TogaBackend` without a hard Toga import until
  construction.
- `ruo-test` backend conformance kit shared with the Toga tests.
- `ruo-ui` component and theme exports.
- Hardened effect and unmount handling: all pending cleanups run even when one
  raises, effects run in tree post-order, and failed `onError` handlers bubble
  to the outer boundary.
- Fixed percent sizing against indefinite heights, grid auto/row/column tracks
  and intrinsic widths, negative margins in the Toga backend, and child order
  under reversed flex directions.
- Fixed the JSX transform for spread props, `class`/`data-*` attributes,
  same-line whitespace between expressions and comments while preserving line
  numbers; the import hook now supports multiple roots and tolerant uninstall.
- `normalizeChildren` rejects mappings instead of silently flattening their
  keys into text children.
- `ruo run` transforms local JSX helper modules, and router params are
  immutable snapshots.
- `ruo-ui` components resolve theme tokens from the nearest `ThemeProvider`.
- `RuoApp` mounts its widget tree during Toga startup, fixing a native deadlock
  on Windows when the window attaches widgets created before the app loop.
- End-to-end example apps under `examples/` (`counter`, `todo`, `router-tour`,
  `showcase`) covered by `tests/test_examples.py`.
- `ruo new` as an alias of `ruo create`, and scaffolds now include a
  `ruoconfig.py` with app directory, title, size and named `className`
  classes.
- Project configuration loaded by `ruo run` and `ruo routes` from the nearest
  `ruoconfig.py` or `pyproject.toml`: `app`, `title`, `size`, `theme` and
  `styles` (plain Python in `ruoconfig.py` overrides `[tool.ruo]`).
- Tailwind-like utility classes resolved through `className` without a
  stylesheet (`flex`, `flex-col`, `gap-4`, `p-2`, `w-1/2`, `bg-surface`,
  `text-lg`, `font-semibold`, `rounded-md`, `border`, `opacity-50`, …),
  merged left to right, with named stylesheet classes taking precedence.
- `RuoApp` accepts `theme` and `styles` and forwards them to the root.

## 0.1.0 - 2026-12-09

Initial scaffold:

- uv workspace with `ruo`, `ruo-lang`, `ruo-ui`, `ruo-router`, `ruo-toga`
  and `ruo-test`
- `ruo` CLI entry point in the core package
- Toga backend stub and headless test backend
- CI (lint, typecheck, tests on Linux/macOS/Windows, package build)
- PyPI release workflow with trusted publishing and a curl prerequisite
  installer
