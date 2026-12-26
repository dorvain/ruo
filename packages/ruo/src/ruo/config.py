"""Project configuration loaded from ``ruoconfig.py`` and ``pyproject.toml``.

The project root is the nearest directory containing a ``ruoconfig.py`` or a
``pyproject.toml``. Settings found in ``ruoconfig.py`` (plain Python, not JSX)
take precedence over ``[tool.ruo]`` in ``pyproject.toml``.
"""

from __future__ import annotations

import runpy
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ruo.style import Style, StyleSheet, Theme, defineStyles

__all__ = ["CONFIG_FILE", "ConfigError", "ProjectConfig", "findConfigRoot", "loadConfig"]

CONFIG_FILE = "ruoconfig.py"
_CONFIG_KEYS = ("app", "title", "size", "theme", "styles")


class ConfigError(RuntimeError):
    """Raised when project configuration cannot be loaded or is invalid."""


@dataclass(frozen=True)
class ProjectConfig:
    """Settings read from the project directory."""

    root: Path
    app: str = "app"
    title: str | None = None
    size: tuple[int, int] | None = None
    theme: Theme | None = None
    styles: StyleSheet | None = None


def findConfigRoot(start: Path) -> Path:
    """Return the nearest directory with ``ruoconfig.py`` or a ``pyproject.toml``."""
    current = start.expanduser().resolve()
    for directory in (current, *current.parents):
        if (directory / CONFIG_FILE).is_file() or (directory / "pyproject.toml").is_file():
            return directory
    return current


def _readPyproject(root: Path) -> dict[str, Any]:
    path = root / "pyproject.toml"
    if not path.is_file():
        return {}
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ConfigError(f"cannot read {path}: {error}") from error
    tool = data.get("tool")
    if not isinstance(tool, Mapping):
        return {}
    section = tool.get("ruo")
    if not isinstance(section, Mapping):
        return {}
    return {str(key): value for key, value in section.items() if key in _CONFIG_KEYS}


def _readRuoconfig(root: Path) -> dict[str, Any]:
    path = root / CONFIG_FILE
    if not path.is_file():
        return {}
    try:
        namespace = runpy.run_path(str(path), run_name="ruoconfig")
    except Exception as error:
        raise ConfigError(f"cannot load {path}: {error}") from error
    return {key: namespace[key] for key in _CONFIG_KEYS if key in namespace}


def _parseSize(value: Any, label: str) -> tuple[int, int] | None:
    if value is None:
        return None
    valid = (
        isinstance(value, (tuple, list))
        and len(value) == 2
        and all(isinstance(item, int) and not isinstance(item, bool) and item > 0 for item in value)
    )
    if not valid:
        raise ConfigError(f"{label}: 'size' must be a (width, height) pair of positive integers")
    return (int(value[0]), int(value[1]))


def _validate(root: Path, data: Mapping[str, Any]) -> ProjectConfig:
    label = f"configuration in {root.as_posix()}"
    app = data.get("app", "app")
    if not isinstance(app, str) or not app.strip():
        raise ConfigError(f"{label}: 'app' must be a non-empty string")
    title = data.get("title")
    if title is not None and not isinstance(title, str):
        raise ConfigError(f"{label}: 'title' must be a string")
    size = _parseSize(data.get("size"), label)
    theme = data.get("theme")
    if theme is not None and not isinstance(theme, Theme):
        raise ConfigError(f"{label}: 'theme' must be a ruo.style.Theme")
    raw_styles = data.get("styles")
    styles: StyleSheet | None
    if isinstance(raw_styles, Mapping):
        classes: dict[str, Style] = {}
        for name, value in raw_styles.items():
            if not isinstance(value, Style):
                raise ConfigError(f"{label}: 'styles' values must be ruo.style.Style instances")
            classes[str(name)] = value
        styles = defineStyles(classes)
    elif raw_styles is None or isinstance(raw_styles, StyleSheet):
        styles = raw_styles
    else:
        raise ConfigError(f"{label}: 'styles' must be a StyleSheet or a mapping of Style objects")
    return ProjectConfig(root=root, app=app, title=title, size=size, theme=theme, styles=styles)


def loadConfig(start: Path | None = None) -> ProjectConfig:
    """Load project configuration starting the search at *start* (default: cwd)."""
    directory = Path.cwd() if start is None else start
    root = findConfigRoot(directory)
    data = _readPyproject(root)
    data.update(_readRuoconfig(root))
    return _validate(root, data)
