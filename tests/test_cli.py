import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from mastaba import __version__
from mastaba.cli import app
from mastaba.components import COMPONENTS

runner = CliRunner()


def test_init_creates_minimal_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["init", "my-project"])

    assert result.exit_code == 0, result.output
    project = tmp_path / "my-project"
    assert (project / "pyproject.toml").is_file()
    assert (project / "src" / "my_project" / "__init__.py").is_file()
    assert 'name = "my-project"' in (project / "pyproject.toml").read_text(
        encoding="utf-8"
    )


@pytest.mark.parametrize("name", ["../escape", "Uppercase", "bad_name", "-bad", "bad-"])
def test_init_rejects_invalid_project_names(name: str, tmp_path: Path) -> None:
    destination = tmp_path / "output"
    arguments = ["init", "--destination", str(destination)]
    if name.startswith("-"):
        arguments.extend(["--", name])
    else:
        arguments.append(name)
    result = runner.invoke(app, arguments)

    assert result.exit_code == 2
    assert "project name" in result.output
    assert not destination.exists()


@pytest.mark.parametrize("name", ["class", "async", "con", "nul", "com1"])
def test_init_rejects_reserved_names(name: str, tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["init", name, "--destination", str(tmp_path / "output")]
    )

    assert result.exit_code == 2
    assert "reserved" in result.output


def test_init_does_not_overwrite_existing_destination(tmp_path: Path) -> None:
    destination = tmp_path / "existing"
    destination.mkdir()
    sentinel = destination / "keep.txt"
    sentinel.write_text("keep this data", encoding="utf-8")

    result = runner.invoke(
        app, ["init", "my-project", "--destination", str(destination)]
    )

    assert result.exit_code == 1
    assert "destination already exists" in result.output
    assert sentinel.read_text(encoding="utf-8") == "keep this data"
    assert not (destination / "pyproject.toml").exists()


def test_init_uses_custom_destination(tmp_path: Path) -> None:
    destination = tmp_path / "nested" / "custom-location"

    result = runner.invoke(
        app, ["init", "my-project", "--destination", str(destination)]
    )

    assert result.exit_code == 0, result.output
    assert (destination / "src" / "my_project" / "__init__.py").is_file()


def test_init_supports_destination_short_option(tmp_path: Path) -> None:
    destination = tmp_path / "custom"

    result = runner.invoke(app, ["init", "my-project", "-d", str(destination)])

    assert result.exit_code == 0, result.output
    assert (destination / "pyproject.toml").is_file()


def test_generated_text_uses_lf_line_endings(tmp_path: Path) -> None:
    destination = tmp_path / "portable-project"
    result = runner.invoke(
        app, ["init", "my-project", "--destination", str(destination)]
    )

    assert result.exit_code == 0, result.output
    generated_text = (destination / "pyproject.toml").read_bytes()
    assert b"\r\n" not in generated_text


def test_help_shows_commands() -> None:
    result = runner.invoke(app, ["--help"])
    normalized_output = re.sub(r"\x1B(?:\[[0-?]*[ -/]*[@-~]|[@-_])", "", result.output)

    assert result.exit_code == 0
    assert "init" in normalized_output
    assert "--version" in normalized_output


def test_init_help_describes_core_only_default() -> None:
    result = runner.invoke(app, ["init", "--help"])

    assert result.exit_code == 0
    assert "defaults to Core only" in result.output


def test_add_help_lists_registered_components() -> None:
    result = runner.invoke(app, ["add", "--help"])

    assert result.exit_code == 0
    assert all(component in result.output for component in COMPONENTS)


def test_init_help_lists_registered_components() -> None:
    result = runner.invoke(app, ["init", "--help"])

    assert result.exit_code == 0
    assert all(component in result.output for component in COMPONENTS)
    assert "defaults to Core only" in result.output


def test_version_option() -> None:
    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.output.strip() == __version__
