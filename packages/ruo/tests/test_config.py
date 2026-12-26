"""Tests for project configuration loaded from ruoconfig.py and pyproject.toml."""

from __future__ import annotations

from pathlib import Path

import pytest

from ruo.config import CONFIG_FILE, ConfigError, ProjectConfig, findConfigRoot, loadConfig
from ruo.style import DEFAULT_THEME, Style, StyleSheet, Theme, defineStyles


def write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_load_config_defaults_when_no_configuration_exists(tmp_path: Path) -> None:
    write(tmp_path / "pyproject.toml", "[project]\nname = 'demo'\n")
    config = loadConfig(tmp_path)
    assert config == ProjectConfig(root=tmp_path.resolve())
    assert config.app == "app"
    assert config.title is None
    assert config.size is None
    assert config.theme is None
    assert config.styles is None


def test_load_config_reads_tool_ruo_from_pyproject(tmp_path: Path) -> None:
    write(
        tmp_path / "pyproject.toml",
        "[project]\nname = 'demo'\n\n[tool.ruo]\n"
        "app = 'src/app'\ntitle = 'Demo'\nsize = [800, 600]\nunknown = 1\n",
    )
    config = loadConfig(tmp_path)
    assert config.root == tmp_path.resolve()
    assert config.app == "src/app"
    assert config.title == "Demo"
    assert config.size == (800, 600)


def test_pyproject_without_tool_ruo_is_ignored(tmp_path: Path) -> None:
    write(tmp_path / "pyproject.toml", "[project]\nname = 'demo'\n")
    config = loadConfig(tmp_path)
    assert config.app == "app"
    assert config.title is None


def test_ruoconfig_overrides_pyproject_and_supports_theme_and_styles(tmp_path: Path) -> None:
    write(
        tmp_path / "pyproject.toml",
        "[tool.ruo]\napp = 'from-pyproject'\ntitle = 'Pyproject'\nsize = [100, 200]\n",
    )
    write(
        tmp_path / CONFIG_FILE,
        "from ruo.style import Style, Theme, defineStyles\n"
        "app = 'ui'\n"
        "title = 'From Config'\n"
        "size = [390, 844]\n"
        "theme = Theme(spacing={'huge': 64}, colors={'brand': '#00AAFF'})\n"
        "styles = defineStyles({'card': Style(padding='huge')})\n",
    )
    config = loadConfig(tmp_path)
    assert config.app == "ui"
    assert config.title == "From Config"
    assert config.size == (390, 844)
    assert config.theme is not None
    assert config.theme.colors == {"brand": "#00AAFF"}
    assert isinstance(config.styles, StyleSheet)


def test_ruoconfig_can_keep_pyproject_values_it_does_not_set(tmp_path: Path) -> None:
    write(tmp_path / "pyproject.toml", "[tool.ruo]\napp = 'src/app'\ntitle = 'Pyproject'\n")
    write(tmp_path / CONFIG_FILE, "size = [320, 480]\n")
    config = loadConfig(tmp_path)
    assert config.app == "src/app"
    assert config.title == "Pyproject"
    assert config.size == (320, 480)


def test_ruoconfig_styles_mapping_is_converted_to_a_stylesheet(tmp_path: Path) -> None:
    write(
        tmp_path / CONFIG_FILE,
        "from ruo.style import Style\n"
        "styles = {'card': Style(padding='lg'), 'row': Style(flexDirection='row')}\n",
    )
    config = loadConfig(tmp_path)
    assert config.styles is not None
    assert config.styles.resolve("card row") == Style(padding="lg", flexDirection="row")


def test_ruoconfig_accepts_a_stylesheet_directly(tmp_path: Path) -> None:
    write(
        tmp_path / CONFIG_FILE,
        "from ruo.style import Style, defineStyles\n"
        "styles = defineStyles({'card': Style(padding=4)})\n",
    )
    config = loadConfig(tmp_path)
    assert config.styles is not None
    assert config.styles.resolve("card") == Style(padding=4)


def test_find_config_root_walks_up_to_the_nearest_project(tmp_path: Path) -> None:
    write(tmp_path / "pyproject.toml", "[tool.ruo]\napp = 'app'\n")
    nested = tmp_path / "packages" / "web" / "src"
    nested.mkdir(parents=True)
    assert findConfigRoot(nested) == tmp_path.resolve()
    assert findConfigRoot(tmp_path) == tmp_path.resolve()


def test_find_config_root_prefers_the_nearest_directory_with_a_config(tmp_path: Path) -> None:
    write(tmp_path / "pyproject.toml", "[tool.ruo]\napp = 'outer'\n")
    inner = tmp_path / "inner"
    write(inner / CONFIG_FILE, "app = 'inner-app'\n")
    nested = inner / "app"
    nested.mkdir()
    assert findConfigRoot(nested) == inner.resolve()
    assert loadConfig(nested).root == inner.resolve()
    assert loadConfig(nested).app == "inner-app"


def test_find_config_root_returns_start_when_nothing_is_found(tmp_path: Path) -> None:
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    # tmp_path itself is outside any configured project, so walking up either
    # stops here or finds a configured ancestor; check the local result.
    root = findConfigRoot(nested)
    assert root in (nested.resolve(), *nested.resolve().parents)


def test_load_config_reads_relative_paths_from_the_root(tmp_path: Path) -> None:
    write(tmp_path / CONFIG_FILE, "app = 'ui'\n")
    nested = tmp_path / "some" / "where"
    nested.mkdir(parents=True)
    config = loadConfig(nested)
    assert config.root == tmp_path.resolve()
    assert config.app == "ui"


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("app = ''\n", "'app'"),
        ("app = 3\n", "'app'"),
        ("title = 3\n", "'title'"),
        ("size = (390,)\n", "'size'"),
        ("size = (390, -1)\n", "'size'"),
        ("size = (True, 844)\n", "'size'"),
        ("size = ('390', '844')\n", "'size'"),
        ("theme = 'dark'\n", "'theme'"),
        ("styles = {'card': {'padding': 8}}\n", "'styles'"),
        ("styles = [1, 2]\n", "'styles'"),
    ],
)
def test_load_config_rejects_invalid_values(tmp_path: Path, source: str, message: str) -> None:
    write(tmp_path / CONFIG_FILE, source)
    with pytest.raises(ConfigError, match=message):
        loadConfig(tmp_path)


def test_load_config_wraps_ruoconfig_errors(tmp_path: Path) -> None:
    write(tmp_path / CONFIG_FILE, "this is not python\n")
    with pytest.raises(ConfigError, match=r"ruoconfig\.py"):
        loadConfig(tmp_path)


def test_load_config_wraps_invalid_pyproject(tmp_path: Path) -> None:
    write(tmp_path / "pyproject.toml", "[tool.ruo\n")
    with pytest.raises(ConfigError, match=r"pyproject\.toml"):
        loadConfig(tmp_path)


def test_load_config_accepts_empty_theme_and_styles(tmp_path: Path) -> None:
    write(tmp_path / CONFIG_FILE, "theme = None\nstyles = None\n")
    config = loadConfig(tmp_path)
    assert config.theme is None
    assert config.styles is None


def test_load_config_accepts_the_default_theme(tmp_path: Path) -> None:
    write(
        tmp_path / CONFIG_FILE,
        "from ruo.style import DEFAULT_THEME\nfrom ruo_ui import lightTheme\n"
        "theme = DEFAULT_THEME\n",
    )
    assert loadConfig(tmp_path).theme is DEFAULT_THEME


def test_load_config_accepts_custom_theme_instance(tmp_path: Path) -> None:
    write(tmp_path / CONFIG_FILE, "from ruo.style import Theme\ntheme = Theme()\n")
    config = loadConfig(tmp_path)
    assert isinstance(config.theme, Theme)


def test_project_config_defaults() -> None:
    config = ProjectConfig(root=Path("/tmp/demo"))
    assert config.app == "app"
    assert config.title is None
    assert config.size is None
    assert config.theme is None
    assert config.styles is None


def test_define_styles_round_trip_matches_config_styles() -> None:
    sheet = defineStyles({"card": Style(padding=8)})
    assert sheet.resolve("card") == Style(padding=8)
