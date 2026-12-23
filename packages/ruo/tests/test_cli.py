"""Tests for the Ruo command line interface."""

from __future__ import annotations

import importlib.metadata
from pathlib import Path
from typing import Any

import pytest

from ruo.cli import main


def run(capsys: pytest.CaptureFixture[str], argv: list[str]) -> tuple[int, str, str]:
    code = main(argv)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_version_prints_the_package_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    out = capsys.readouterr().out.strip()
    assert out == importlib.metadata.version("ruo")


def test_no_arguments_prints_help(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err = run(capsys, [])
    assert code == 0
    assert "usage:" in out
    assert "create" in out
    assert "routes" in out
    assert "run" in out
    assert err == ""


def test_create_scaffolds_an_expo_like_app(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    target = tmp_path / "my-app"
    code, out, err = run(capsys, ["create", str(target)])
    assert code == 0
    assert err == ""
    assert "Created app at" in out

    assert (target / "pyproject.toml").is_file()
    assert (target / "README.md").is_file()
    assert (target / ".gitignore").is_file()
    assert (target / "app" / "_layout.py").is_file()
    assert (target / "app" / "index.py").is_file()
    assert (target / "app" / "about.py").is_file()
    assert (target / "app" / "users" / "[id].py").is_file()
    assert (target / "app" / "+not-found.py").is_file()

    pyproject = (target / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "my-app"' in pyproject
    assert '"ruo' in pyproject
    assert "ruo-router" in pyproject
    assert "ruo-ui" in pyproject
    assert "ruo-toga[toga]" in pyproject

    readme = (target / "README.md").read_text(encoding="utf-8")
    assert "my-app" in readme
    assert "ruo run" in readme
    assert "ruo run" in out


def test_create_normalizes_the_package_name(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    target = tmp_path / "My Cool App"
    code, _, _ = run(capsys, ["create", str(target)])
    assert code == 0
    pyproject = (target / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "my-cool-app"' in pyproject


def test_create_accepts_an_existing_empty_directory(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    target = tmp_path / "empty"
    target.mkdir()
    code, _, _ = run(capsys, ["create", str(target)])
    assert code == 0
    assert (target / "app" / "index.py").is_file()


def test_create_refuses_a_non_empty_directory(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    target = tmp_path / "taken"
    target.mkdir()
    (target / "keep.txt").write_text("data", encoding="utf-8")
    code, out, err = run(capsys, ["create", str(target)])
    assert code == 1
    assert out == ""
    assert "not empty" in err
    assert (target / "keep.txt").read_text(encoding="utf-8") == "data"
    assert not (target / "app").exists()


def test_create_refuses_a_file_target(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    target = tmp_path / "file.txt"
    target.write_text("data", encoding="utf-8")
    code, _, err = run(capsys, ["create", str(target)])
    assert code == 1
    assert "not a directory" in err


def test_routes_lists_every_discovered_route(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    target = tmp_path / "app"
    code, _, _ = run(capsys, ["create", str(target)])
    assert code == 0

    code, out, err = run(capsys, ["routes", str(target / "app")])
    assert code == 0
    assert err == ""
    assert "/" in out
    assert "/about" in out
    assert "/users/[id]" in out
    assert "app/index.py" in out
    assert "app/about.py" in out
    assert "app/users/[id].py" in out


def test_routes_defaults_to_the_app_directory_in_cwd(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run(capsys, ["create", str(tmp_path / "demo")])
    monkeypatch.chdir(tmp_path / "demo")
    code, out, _ = run(capsys, ["routes"])
    assert code == 0
    assert "/users/[id]" in out


def test_routes_reports_a_missing_directory(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    code, out, err = run(capsys, ["routes", str(tmp_path / "missing")])
    assert code == 1
    assert out == ""
    assert "missing" in err


def test_routes_reports_an_empty_directory_and_not_found(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    code, out, _ = run(capsys, ["routes", str(tmp_path)])
    assert code == 0
    assert "No routes found" in out

    (tmp_path / "+not-found.py").write_text("x = 1\n", encoding="utf-8")
    code, out, _ = run(capsys, ["routes", str(tmp_path)])
    assert code == 0
    assert "No routes found" in out
    assert "+not-found.py" in out


def test_scaffolded_app_renders_and_navigates_through_the_router(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    from ruo_router import RouterProvider, createRouter
    from ruo_test import render

    target = tmp_path / "demo-app"
    code, _, _ = run(capsys, ["create", str(target)])
    assert code == 0
    app_dir = target / "app"
    router = createRouter(app_dir)
    result = render(RouterProvider(router=router))

    result.getByText("Welcome to Ruo")
    result.getByText("Count: 0")
    result.fireEvent(result.getByTestID("increment"), "press")
    result.getByText("Count: 1")

    result.fireEvent(result.getByText("About"), "press")
    assert router.current.pathname == "/about"
    result.getByText("This app was scaffolded by the Ruo CLI.")

    result.fireEvent(result.getByText("Back home"), "press")
    assert router.current.pathname == "/"

    result.fireEvent(result.getByText("Profile"), "press")
    assert router.current.pathname == "/users/42"
    result.getByText("Profile for 42")

    router.push("/missing")
    result.getByText("Not Found")
    result.getByText("No route matches /missing")


def test_scaffolded_app_uses_the_root_layout(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    from ruo_router import RouterProvider, createRouter
    from ruo_test import render

    target = tmp_path / "layout-app"
    run(capsys, ["create", str(target)])
    app_dir = target / "app"
    router = createRouter(app_dir)
    result = render(RouterProvider(router=router))
    view = result.getByTestID("screen")
    assert view.props["style"].backgroundColor == "#0B0C10"
    assert view.frame is not None
    assert (view.frame.width, view.frame.height) == (390, 844)


def test_run_launches_the_scaffolded_app_through_toga(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import ruo_toga
    from ruo_test import render

    target = tmp_path / "demo-app"
    run(capsys, ["create", str(target)])
    events: list[Any] = []

    class FakeRuoApp:
        def __init__(self, element: Any, *, title: str = "Ruo") -> None:
            events.append(("init", element, title))

        def run(self) -> None:
            events.append(("run",))

    monkeypatch.setattr(ruo_toga, "RuoApp", FakeRuoApp)
    code, out, err = run(capsys, ["run", str(target / "app")])
    assert code == 0
    assert err == ""
    assert "Running demo-app" in out
    assert events[0][0] == "init"
    assert events[0][2] == "demo-app"
    assert events[1] == ("run",)
    result = render(events[0][1])
    result.getByText("Welcome to Ruo")


def test_run_reports_a_missing_directory(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    code, out, err = run(capsys, ["run", str(tmp_path / "missing")])
    assert code == 1
    assert out == ""
    assert "missing" in err


def test_run_reports_a_missing_toga_extra(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import ruo_toga

    target = tmp_path / "demo"
    run(capsys, ["create", str(target)])

    class MissingToga:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            raise ModuleNotFoundError(
                "Toga is not installed; install ruo-toga[toga] to use TogaBackend"
            )

    monkeypatch.setattr(ruo_toga, "RuoApp", MissingToga)
    code, out, err = run(capsys, ["run", str(target / "app")])
    assert code == 1
    assert out == ""
    assert "ruo-toga[toga]" in err


def test_run_reports_route_construction_errors_as_cli_errors(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import ruo_toga

    target = tmp_path / "demo"
    run(capsys, ["create", str(target)])

    class BrokenApp:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            raise SyntaxError("invalid syntax (index.py, line 1)")

    monkeypatch.setattr(ruo_toga, "RuoApp", BrokenApp)
    code, out, err = run(capsys, ["run", str(target / "app")])
    assert code == 1
    assert out == ""
    assert "invalid syntax" in err
    assert "Traceback" not in err


def test_run_reports_runtime_errors_as_cli_errors(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import ruo_toga

    target = tmp_path / "demo"
    run(capsys, ["create", str(target)])

    class FailingApp:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        def run(self) -> None:
            raise RuntimeError("route exploded")

    monkeypatch.setattr(ruo_toga, "RuoApp", FailingApp)
    code, out, err = run(capsys, ["run", str(target / "app")])
    assert code == 1
    assert "Running demo" in out
    assert "route exploded" in err
    assert "Traceback" not in err
