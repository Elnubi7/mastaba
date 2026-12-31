"""Validate installed Mastaba distributions and generated component projects."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProjectConfiguration:
    """One independent generated-project matrix entry."""

    name: str
    components: tuple[str, ...]


CONFIGURATIONS = (
    ProjectConfiguration("core", ("core",)),
    ProjectConfiguration("core-evaluation", ("evaluation",)),
    ProjectConfiguration("llm-evaluation", ("llm", "evaluation")),
    ProjectConfiguration("rag-evaluation", ("rag", "evaluation")),
    ProjectConfiguration("agent-evaluation", ("agent", "evaluation")),
    ProjectConfiguration("complete-stack", ("llm", "rag", "agent", "evaluation")),
)

EXPECTED_COMPONENTS = {
    "core": ("core",),
    "core-evaluation": ("core", "evaluation"),
    "llm-evaluation": ("core", "llm", "evaluation"),
    "rag-evaluation": ("core", "llm", "rag", "evaluation"),
    "agent-evaluation": (
        "core",
        "llm",
        "tool-registry",
        "agent",
        "evaluation",
    ),
    "complete-stack": (
        "core",
        "llm",
        "rag",
        "tool-registry",
        "agent",
        "evaluation",
    ),
}

MODULES_BY_COMPONENT = {
    "core": ("core.config", "core.database", "api.main"),
    "evaluation": ("evaluation", "evaluation.runner"),
    "llm": ("llm.contracts", "llm.registry"),
    "rag": ("rag.contracts", "schemas.rag"),
    "tool-registry": ("tools.registry",),
    "agent": ("agents.contracts", "agents.runner"),
}
PACKAGE_BY_COMPONENT = {
    "core": "core",
    "evaluation": "evaluation",
    "llm": "llm",
    "rag": "rag",
    "tool-registry": "tools",
    "agent": "agents",
}


def console_script(environment: Path, name: str, windows: bool | None = None) -> Path:
    """Return the platform-specific path to an installed console script."""
    is_windows = os.name == "nt" if windows is None else windows
    if is_windows:
        return environment / "Scripts" / f"{name}.exe"
    return environment / "bin" / name


def python_executable(environment: Path, windows: bool | None = None) -> Path:
    """Return the platform-specific path to a virtual environment Python."""
    is_windows = os.name == "nt" if windows is None else windows
    if is_windows:
        return environment / "Scripts" / "python.exe"
    return environment / "bin" / "python"


def _run(
    label: str,
    arguments: list[str],
    *,
    cwd: Path,
    environment: dict[str, str],
    timeout: int = 300,
) -> str:
    """Run one command and keep complete output in the CI log."""
    print(f"\n[{label}] {' '.join(arguments)}", flush=True)
    result = subprocess.run(
        arguments,
        cwd=cwd,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(
            result.stderr,
            file=sys.stderr,
            end="" if result.stderr.endswith("\n") else "\n",
        )
    if result.returncode:
        raise RuntimeError(f"{label} failed with exit code {result.returncode}")
    return result.stdout


def _project_version(repository: Path) -> str:
    project = tomllib.loads((repository / "pyproject.toml").read_text(encoding="utf-8"))
    return project["project"]["version"]


def _skill_names(repository: Path) -> tuple[str, ...]:
    return tuple(
        sorted(
            path.parent.name
            for path in (repository / ".agents" / "skills").glob("*/SKILL.md")
        )
    )


def _verify_installed_distribution(
    environment_root: Path,
    *,
    version: str,
    skill_names: tuple[str, ...],
    cwd: Path,
    environment: dict[str, str],
) -> None:
    cli = console_script(environment_root, "mastaba")
    python = python_executable(environment_root)
    version_output = _run(
        "installed CLI version",
        [str(cli), "--version"],
        cwd=cwd,
        environment=environment,
    )
    if version_output.strip() != version:
        raise RuntimeError(
            f"installed CLI reported {version_output.strip()!r}; expected {version!r}"
        )

    add_help = _run(
        "installed CLI component help",
        [str(cli), "add", "--help"],
        cwd=cwd,
        environment=environment,
    )
    if "evaluation" not in add_help:
        raise RuntimeError("installed CLI help does not list Evaluation")

    resource_code = (
        "from mastaba.components import skill_content; "
        f"names = {skill_names!r}; "
        "assert all('Use this skill' in skill_content(name) for name in names)"
    )
    _run(
        "installed skill resources",
        [str(python), "-c", resource_code],
        cwd=cwd,
        environment=environment,
    )


def _verify_generated_project(
    configuration: ProjectConfiguration,
    *,
    cli: Path,
    root: Path,
    environment: dict[str, str],
) -> None:
    project = root / "projects" / configuration.name
    project_name = f"ci-{configuration.name}"
    arguments = [str(cli), "init", project_name, "--destination", str(project)]
    for component in configuration.components:
        arguments.extend(("--component", component))
    _run(
        f"{configuration.name}: generate",
        arguments,
        cwd=root,
        environment=environment,
    )

    manifest_path = project / ".mastaba" / "components.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = EXPECTED_COMPONENTS[configuration.name]
    if tuple(manifest["components"]) != expected:
        raise RuntimeError(
            f"{configuration.name}: component closure {manifest['components']!r} "
            f"does not match {expected!r}"
        )
    package_name = manifest["package_name"]
    package_root = project / "src" / package_name
    for component in expected:
        if component == "core":
            continue
        component_directory = {
            "tool-registry": "tools",
            "agent": "agents",
        }.get(component, component)
        if not (package_root / component_directory).is_dir():
            raise RuntimeError(
                f"{configuration.name}: missing generated {component} package"
            )
    evaluation_installed = "evaluation" in expected
    if (package_root / "evaluation").exists() != evaluation_installed:
        raise RuntimeError(
            f"{configuration.name}: Evaluation component isolation failed"
        )

    _run(
        f"{configuration.name}: uv sync --all-groups",
        ["uv", "sync", "--all-groups"],
        cwd=project,
        environment=environment,
        timeout=600,
    )
    _run(
        f"{configuration.name}: generated tests",
        ["uv", "run", "--no-sync", "pytest", "-q"],
        cwd=project,
        environment=environment,
        timeout=300,
    )
    _run(
        f"{configuration.name}: Ruff lint",
        ["uv", "run", "--no-sync", "ruff", "check", "."],
        cwd=project,
        environment=environment,
    )
    _run(
        f"{configuration.name}: Ruff format",
        ["uv", "run", "--no-sync", "ruff", "format", "--check", "."],
        cwd=project,
        environment=environment,
    )

    modules = tuple(
        module for component in expected for module in MODULES_BY_COMPONENT[component]
    )
    optional_components = ("evaluation", "llm", "rag", "agent")
    absent = tuple(
        PACKAGE_BY_COMPONENT[component]
        for component in optional_components
        if component not in expected
    )
    import_code = (
        "import importlib, importlib.util; "
        f"package = {package_name!r}; modules = {modules!r}; absent = {absent!r}; "
        "[importlib.import_module(f'{package}.{module}') for module in modules]; "
        "assert all(importlib.util.find_spec(f'{package}.{name}') is None "
        "for name in absent)"
    )
    _run(
        f"{configuration.name}: imports and isolation",
        ["uv", "run", "--no-sync", "python", "-c", import_code],
        cwd=project,
        environment=environment,
    )

    if evaluation_installed:
        output = _run(
            f"{configuration.name}: deterministic Evaluation smoke",
            ["uv", "run", "--no-sync", "python", "evals/run_example.py"],
            cwd=project,
            environment=environment,
        )
        result = json.loads(output)
        if result["summaries"][0]["mean"] != 1.0:
            raise RuntimeError(
                f"{configuration.name}: Evaluation smoke score was not 1.0"
            )


def validate_wheel_matrix(repository: Path) -> None:
    """Build/install a wheel and validate six independent project closures."""
    version = _project_version(repository)
    skills = _skill_names(repository)
    with tempfile.TemporaryDirectory(prefix="msta-wheel-") as temporary:
        root = Path(temporary)
        artifacts = root / "artifacts"
        artifacts.mkdir()
        environment = os.environ.copy()
        environment.setdefault("UV_CACHE_DIR", str(root / "uv-cache"))
        environment["UV_PYTHON"] = "3.11"

        _run(
            "build wheel",
            [
                "uv",
                "build",
                "--no-build-isolation",
                "--wheel",
                "--out-dir",
                str(artifacts),
            ],
            cwd=repository,
            environment=environment,
        )
        wheels = tuple(artifacts.glob("*.whl"))
        if len(wheels) != 1:
            raise RuntimeError(f"expected one wheel, found {len(wheels)}")

        installed_environment = root / "wheel-env"
        _run(
            "create wheel environment",
            ["uv", "venv", "--python", "3.11", str(installed_environment)],
            cwd=root,
            environment=environment,
        )
        installed_python = python_executable(installed_environment)
        _run(
            "install wheel",
            ["uv", "pip", "install", "--python", str(installed_python), str(wheels[0])],
            cwd=root,
            environment=environment,
            timeout=300,
        )
        _verify_installed_distribution(
            installed_environment,
            version=version,
            skill_names=skills,
            cwd=root,
            environment=environment,
        )

        for configuration in CONFIGURATIONS:
            _verify_generated_project(
                configuration,
                cli=console_script(installed_environment, "mastaba"),
                root=root,
                environment=environment,
            )


def validate_sdist(repository: Path) -> None:
    """Extract an sdist and verify that its wheel installs and runs."""
    version = _project_version(repository)
    skills = _skill_names(repository)
    with tempfile.TemporaryDirectory(prefix="msta-sdist-") as temporary:
        root = Path(temporary)
        artifacts = root / "artifacts"
        artifacts.mkdir()
        environment = os.environ.copy()
        environment.setdefault("UV_CACHE_DIR", str(root / "uv-cache"))
        environment["UV_PYTHON"] = "3.11"

        _run(
            "build sdist",
            [
                "uv",
                "build",
                "--no-build-isolation",
                "--sdist",
                "--out-dir",
                str(artifacts),
            ],
            cwd=repository,
            environment=environment,
        )
        sdists = tuple(artifacts.glob("*.tar.gz"))
        if len(sdists) != 1:
            raise RuntimeError(f"expected one sdist, found {len(sdists)}")

        extraction = root / "extracted"
        extraction.mkdir()
        with tarfile.open(sdists[0]) as archive:
            archive.extractall(extraction, filter="data")
        source_roots = tuple(path for path in extraction.iterdir() if path.is_dir())
        if len(source_roots) != 1:
            raise RuntimeError(
                f"expected one extracted source root, found {source_roots}"
            )
        source_root = source_roots[0]
        if (source_root / "uv.lock").exists():
            raise RuntimeError("sdist unexpectedly contains uv.lock")

        wheel_output = root / "from-sdist"
        wheel_output.mkdir()
        _run(
            "build wheel from extracted sdist",
            [
                "uv",
                "build",
                "--no-build-isolation",
                "--wheel",
                "--out-dir",
                str(wheel_output),
            ],
            cwd=source_root,
            environment=environment,
        )
        wheels = tuple(wheel_output.glob("*.whl"))
        if len(wheels) != 1:
            raise RuntimeError(f"expected one sdist-built wheel, found {len(wheels)}")

        installed_environment = root / "sdist-wheel-env"
        _run(
            "create sdist wheel environment",
            ["uv", "venv", "--python", "3.11", str(installed_environment)],
            cwd=root,
            environment=environment,
        )
        _run(
            "install wheel built from sdist",
            [
                "uv",
                "pip",
                "install",
                "--python",
                str(python_executable(installed_environment)),
                str(wheels[0]),
            ],
            cwd=root,
            environment=environment,
            timeout=300,
        )
        _verify_installed_distribution(
            installed_environment,
            version=version,
            skill_names=skills,
            cwd=root,
            environment=environment,
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("wheel-matrix", "sdist"))
    options = parser.parse_args()
    repository = Path(__file__).resolve().parents[1]
    try:
        if options.mode == "wheel-matrix":
            validate_wheel_matrix(repository)
        else:
            validate_sdist(repository)
    except (
        OSError,
        RuntimeError,
        subprocess.TimeoutExpired,
        tarfile.TarError,
    ) as error:
        print(f"Distribution validation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
