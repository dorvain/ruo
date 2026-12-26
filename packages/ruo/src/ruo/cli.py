"""Command line interface for Ruo."""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable, Sequence
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from ruo.config import ConfigError, ProjectConfig, loadConfig

__all__ = ["CLIError", "main"]


class CLIError(RuntimeError):
    """Raised for user-facing command failures."""


def _version() -> str:
    try:
        return version("ruo")
    except PackageNotFoundError:
        return "0.0.0"


def _app_name(path: Path) -> str:
    name = re.sub(r"[^a-z0-9._-]+", "-", path.resolve().name.lower()).strip("-._")
    return name or "ruo-app"


_LAYOUT = """\
from collections.abc import Sequence
from typing import Any

from ruo import Element, component
from ruo_ui import Screen


@component
def RootLayout(children: Sequence[Any] = ()) -> Element:
    return <Screen testID="screen">{children}</Screen>


default = RootLayout
"""

_INDEX = """\
from ruo import Element, Text, View, component, useState
from ruo_router import Link
from ruo_ui import Button, Card, Heading


@component
def Home() -> Element:
    count, setCount = useState(0)

    def increment() -> None:
        setCount(lambda value: value + 1)

    return (
        <View className="flex flex-col gap-4">
            <Heading level={1}>Welcome to Ruo</Heading>
            <Card>
                <Text>Count: {count}</Text>
                <Button title="Increment" testID="increment" onPress={increment} />
            </Card>
            <Link href="/about">About</Link>
            <Link href="/users/42">Profile</Link>
        </View>
    )


default = Home
"""

_ABOUT = """\
from ruo import Element, Text, View, component
from ruo_router import Link
from ruo_ui import Heading


@component
def About() -> Element:
    return (
        <View style={{"gap": 12}}>
            <Heading level={1}>About</Heading>
            <Text>This app was scaffolded by the Ruo CLI.</Text>
            <Link href="/">Back home</Link>
        </View>
    )


default = About
"""

_USER = """\
from ruo import Element, Text, View, component
from ruo_router import useLocalSearchParams
from ruo_ui import Heading


@component
def User() -> Element:
    params = useLocalSearchParams()
    return (
        <View style={{"gap": 12}}>
            <Heading level={1}>User</Heading>
            <Text>Profile for {params["id"]}</Text>
        </View>
    )


default = User
"""

_NOT_FOUND = """\
from ruo import Element, Text, View, component
from ruo_router import usePathname
from ruo_ui import Heading


@component
def NotFound() -> Element:
    pathname = usePathname()
    return (
        <View style={{"gap": 12}}>
            <Heading level={1}>Not Found</Heading>
            <Text>No route matches {pathname}</Text>
        </View>
    )


default = NotFound
"""

_PYPROJECT = """\
[project]
name = "__APP_NAME__"
version = "0.1.0"
description = "A Ruo app"
requires-python = ">=3.12"
dependencies = [
    "ruo>=0.1.0",
    "ruo-lang>=0.1.0",
    "ruo-router>=0.1.0",
    "ruo-toga[toga]>=0.1.0",
    "ruo-ui>=0.1.0",
]

[tool.uv]
package = false

[tool.ruo]
app = "app"
"""

_CONFIG = """\
\"\"\"Project configuration for __APP_NAME__.

`ruo run` and `ruo routes` read this file from the project directory.
\"\"\"

from ruo.style import Style, defineStyles

# Directory of the file-based routes, relative to this file.
app = "app"

# Window title and size used by `ruo run`.
title = "__APP_NAME__"
size = (390, 844)

# Named classes for `className="..."`; utility classes such as `flex`,
# `gap-4` or `p-2` work without being declared here.
styles = defineStyles(
    {
        "card": Style(padding="lg", borderRadius="md", backgroundColor="surface"),
    }
)

# Theme used to resolve style tokens, for example:
# from ruo_ui import lightTheme
# theme = lightTheme
"""

_README = """\
# __APP_NAME__

A cross-platform app scaffolded with the Ruo CLI.

## Getting started

```bash
uv sync
ruo routes
ruo run
```

`ruoconfig.py` holds the project settings: the `app` directory, the window
`title` and `size`, the `theme` resolved by styles, and named `className`
classes (`styles`). `className` also accepts utility classes such as `flex`,
`flex-col`, `gap-4`, `p-2` or `bg-surface`.

Routes live in `app/`:

- `app/index.py` renders `/`
- `app/about.py` renders `/about`
- `app/users/[id].py` renders dynamic profiles
- `app/+not-found.py` renders unknown paths
"""

_GITIGNORE = """\
.venv/
__pycache__/
*.pyc
dist/
build/
"""


def _scaffold(target: Path, name: str) -> dict[Path, str]:
    files: dict[Path, str] = {
        target / "pyproject.toml": _PYPROJECT.replace("__APP_NAME__", name),
        target / "ruoconfig.py": _CONFIG.replace("__APP_NAME__", name),
        target / "README.md": _README.replace("__APP_NAME__", name),
        target / ".gitignore": _GITIGNORE,
        target / "app" / "_layout.py": _LAYOUT,
        target / "app" / "index.py": _INDEX,
        target / "app" / "about.py": _ABOUT,
        target / "app" / "users" / "[id].py": _USER,
        target / "app" / "+not-found.py": _NOT_FOUND,
    }
    return files


def _create(args: argparse.Namespace) -> int:
    target = Path(str(args.path)).expanduser()
    if target.exists():
        if not target.is_dir():
            raise CLIError(f"{target} exists and is not a directory")
        if any(target.iterdir()):
            raise CLIError(f"target directory is not empty: {target}")
    else:
        target.mkdir(parents=True)

    name = _app_name(target)
    files = _scaffold(target, name)
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    print(f"Created app at {target}")
    for path in sorted(files):
        print(f"  {name}/{path.relative_to(target).as_posix()}")
    print("Next steps:")
    print(f"  cd {target}")
    print("  uv sync")
    print("  ruo routes")
    print("  ruo run")
    return 0


def _display(directory: Path, path: Path) -> str:
    label = directory.name or "app"
    return (Path(label) / path.relative_to(directory)).as_posix()


def _resolveDirectory(args: argparse.Namespace) -> tuple[Path, ProjectConfig]:
    """Return the app directory and the project configuration that applies."""
    raw = getattr(args, "directory", None)
    start = Path.cwd() if raw is None else Path(str(raw))
    try:
        config = loadConfig(start)
    except ConfigError as error:
        raise CLIError(str(error)) from error
    if raw is not None:
        return Path(str(raw)).expanduser(), config
    app = Path(config.app).expanduser()
    return (app if app.is_absolute() else config.root / app), config


def _routes(args: argparse.Namespace) -> int:
    try:
        from ruo_router import scanRoutes
    except ImportError as error:
        raise CLIError("the routes command requires ruo-router") from error

    directory, _config = _resolveDirectory(args)
    if not directory.is_dir():
        raise CLIError(f"app directory not found: {directory}")
    table = scanRoutes(directory)
    if not table.routes:
        print(f"No routes found in {directory.as_posix()}.")
    else:
        width = max(len(route.pattern) for route in table.routes)
        print(f"Routes in {directory.name or directory.as_posix()}:")
        for route in table.routes:
            print(f"{route.pattern:<{width}}  {_display(directory, route.file)}")
    if table.not_found is not None:
        print(f"not-found  {_display(directory, table.not_found)}")
    return 0


def _run_title(directory: Path) -> str:
    resolved = directory.resolve()
    if resolved.name == "app":
        return resolved.parent.name or "Ruo"
    return resolved.name or "Ruo"


def _run(args: argparse.Namespace) -> int:
    try:
        from ruo_router import RouterProvider, createRouter
    except ImportError as error:
        raise CLIError("the run command requires ruo-router") from error

    directory, config = _resolveDirectory(args)
    if not directory.is_dir():
        raise CLIError(f"app directory not found: {directory}")
    try:
        from ruo_toga import RuoApp
    except ImportError as error:
        raise CLIError("the run command requires ruo-toga") from error

    title = config.title if config.title is not None else _run_title(directory)
    options: dict[str, Any] = {}
    if config.size is not None:
        options["size"] = config.size
    if config.theme is not None:
        options["theme"] = config.theme
    if config.styles is not None:
        options["styles"] = config.styles

    resolved = directory.resolve()
    finder: Any = None
    uninstallFinder: Callable[[Any], None] | None = None
    try:
        from ruo_lang import JsxFinder, install, uninstall
    except ImportError:
        pass
    else:
        alreadyInstalled = any(
            isinstance(item, JsxFinder) and item.roots == (resolved,) for item in sys.meta_path
        )
        if not alreadyInstalled:
            finder = install([resolved])
            uninstallFinder = uninstall
    addedPath = str(resolved) not in sys.path
    if addedPath:
        sys.path.insert(0, str(resolved))
    try:
        try:
            app = RuoApp(
                RouterProvider(router=createRouter(directory)),
                title=title,
                **options,
            )
            print(f"Running {title} from {directory.as_posix()}")
            app.run()
        except Exception as error:
            raise CLIError(str(error) or type(error).__name__) from error
    finally:
        if finder is not None and uninstallFinder is not None:
            uninstallFinder(finder)
        if addedPath:
            sys.path.remove(str(resolved))
    return 0


def _buildParser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ruo", description="Ruo cross-platform UI framework.")
    parser.add_argument("--version", action="version", version=_version())
    subparsers = parser.add_subparsers(dest="command")

    create = subparsers.add_parser(
        "create",
        aliases=["new"],
        help="scaffold a new Ruo app (alias: new)",
    )
    create.add_argument("path", help="directory to create")
    create.set_defaults(handler=_create)

    routes = subparsers.add_parser("routes", help="list the file-based routes of an app")
    routes.add_argument(
        "directory",
        nargs="?",
        default=None,
        help="app directory (default: from ruoconfig.py or 'app')",
    )
    routes.set_defaults(handler=_routes)

    run = subparsers.add_parser("run", help="run an app in a native window")
    run.add_argument(
        "directory",
        nargs="?",
        default=None,
        help="app directory (default: from ruoconfig.py or 'app')",
    )
    run.set_defaults(handler=_run)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the ``ruo`` command and return its exit code."""
    parser = _buildParser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    handler = getattr(args, "handler", None)
    if not callable(handler):
        parser.print_help()
        return 0
    try:
        return int(handler(args))
    except CLIError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
