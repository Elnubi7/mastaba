"""Built distributions retain skill data needed by installed Mastaba CLIs."""

import os
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path


def test_wheel_and_sdist_include_skills_and_installed_cli_can_read_them(
    tmp_path: Path,
) -> None:
    repository = Path(__file__).resolve().parents[1]
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    environment = os.environ.copy()
    environment["UV_CACHE_DIR"] = str(tmp_path / "uv-cache")
    build = subprocess.run(
        [
            "uv",
            "build",
            "--no-build-isolation",
            "--out-dir",
            str(artifacts),
        ],
        cwd=repository,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )
    assert build.returncode == 0, build.stdout + build.stderr

    wheel_path = next(artifacts.glob("*.whl"))
    sdist_path = next(artifacts.glob("*.tar.gz"))
    with zipfile.ZipFile(wheel_path) as wheel:
        wheel_paths = set(wheel.namelist())
        wheel_skills = {
            path.split("/_skills/", 1)[1]
            for path in wheel.namelist()
            if "/_skills/" in path and path.endswith("/SKILL.md")
        }
        metadata_path = next(
            path for path in wheel_paths if path.endswith(".dist-info/METADATA")
        )
        entry_points_path = next(
            path for path in wheel_paths if path.endswith(".dist-info/entry_points.txt")
        )
        metadata = wheel.read(metadata_path).decode("utf-8")
        entry_points = wheel.read(entry_points_path).decode("utf-8")
    with tarfile.open(sdist_path) as sdist:
        sdist_paths = set(sdist.getnames())
        source_skills = {
            path.split("/.agents/skills/", 1)[1]
            for path in sdist.getnames()
            if "/.agents/skills/" in path and path.endswith("/SKILL.md")
        }
    expected_runtime = {
        "mastaba/cli.py",
        "mastaba/components.py",
        "mastaba/project.py",
        "mastaba/templates/foundation.py",
    }
    assert expected_runtime <= wheel_paths
    sdist_root = next(iter(sdist_paths)).split("/", 1)[0]
    expected_sdist_runtime = {f"{sdist_root}/src/{path}" for path in expected_runtime}
    assert expected_sdist_runtime <= sdist_paths
    assert not any(path == "scripts" or "/scripts/" in path for path in sdist_paths)
    assert not any(path.startswith("scripts/") for path in wheel_paths)
    assert any(path.endswith(".dist-info/licenses/LICENSE") for path in wheel_paths)
    assert f"{sdist_root}/LICENSE" in sdist_paths
    expected_skills = {
        f"{name}/SKILL.md"
        for name in (
            "add-rag-source",
            "add-tool",
            "agent-engineering",
            "api-engineering",
            "backend-engineering",
            "database-engineering",
            "llm-engineering",
            "testing-quality-engineering",
            "write-eval",
        )
    }
    assert wheel_skills == expected_skills
    assert source_skills == expected_skills

    internal_paths = (
        "PLAN.md",
        "AGENTS.md",
        "docs/ARCHITECTURE.md",
        "uv.lock",
    )
    for internal_path in internal_paths:
        assert not any(
            path == internal_path or path.endswith(f"/{internal_path}")
            for path in wheel_paths
        )
        assert not any(
            path == internal_path or path.endswith(f"/{internal_path}")
            for path in sdist_paths
        )
    assert "Name: mastaba" in metadata
    assert "Version: 0.1.0" in metadata
    assert "Requires-Python: >=3.11" in metadata
    assert "Requires-Dist: typer<1,>=0.15" in metadata
    assert "mastaba = mastaba.cli:app" in entry_points

    environment_root = tmp_path / "install"
    subprocess.run(
        [sys.executable, "-m", "venv", str(environment_root)],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    python = environment_root / (
        "Scripts/python.exe" if os.name == "nt" else "bin/python"
    )
    installation = subprocess.run(
        [str(python), "-m", "pip", "install", "--no-deps", str(wheel_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert installation.returncode == 0, installation.stdout + installation.stderr
    resource_check = subprocess.run(
        [
            str(python),
            "-c",
            "from mastaba.components import skill_content; "
            "assert 'Use this skill' in skill_content('agent-engineering'); "
            "assert 'evaluation' in skill_content('write-eval').lower()",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )
    assert resource_check.returncode == 0, resource_check.stdout + resource_check.stderr
