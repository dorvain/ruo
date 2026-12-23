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

## 0.1.0 - 2026-12-09

Initial scaffold:

- uv workspace with `ruo`, `ruo-lang`, `ruo-ui`, `ruo-router`, `ruo-toga`
  and `ruo-test`
- `ruo` CLI entry point in the core package
- Toga backend stub and headless test backend
- CI (lint, typecheck, tests on Linux/macOS/Windows, package build)
- PyPI release workflow with trusted publishing and a curl prerequisite
  installer
