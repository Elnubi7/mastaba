"""Portable behavior of the installed-distribution CI helper."""

import importlib.util
import sys
from pathlib import Path

_SCRIPT_PATH = (
    Path(__file__).resolve().parents[1] / "scripts" / "validate_distribution.py"
)
_SCRIPT_SPEC = importlib.util.spec_from_file_location(
    "mastaba_ci_distribution_validation", _SCRIPT_PATH
)
assert _SCRIPT_SPEC is not None and _SCRIPT_SPEC.loader is not None
_SCRIPT = importlib.util.module_from_spec(_SCRIPT_SPEC)
sys.modules[_SCRIPT_SPEC.name] = _SCRIPT
_SCRIPT_SPEC.loader.exec_module(_SCRIPT)
CONFIGURATIONS = _SCRIPT.CONFIGURATIONS
EXPECTED_COMPONENTS = _SCRIPT.EXPECTED_COMPONENTS
PACKAGE_BY_COMPONENT = _SCRIPT.PACKAGE_BY_COMPONENT
console_script = _SCRIPT.console_script
python_executable = _SCRIPT.python_executable


def test_distribution_ci_matrix_has_all_component_closures() -> None:
    assert tuple(item.name for item in CONFIGURATIONS) == (
        "core",
        "core-evaluation",
        "llm-evaluation",
        "rag-evaluation",
        "agent-evaluation",
        "complete-stack",
    )
    assert EXPECTED_COMPONENTS["core"] == ("core",)
    assert EXPECTED_COMPONENTS["rag-evaluation"] == (
        "core",
        "llm",
        "rag",
        "evaluation",
    )
    assert EXPECTED_COMPONENTS["agent-evaluation"] == (
        "core",
        "llm",
        "tool-registry",
        "agent",
        "evaluation",
    )
    assert PACKAGE_BY_COMPONENT["agent"] == "agents"
    assert PACKAGE_BY_COMPONENT["tool-registry"] == "tools"


def test_installed_executable_paths_cover_windows_and_posix() -> None:
    environment = Path("audit-env")

    posix_cli = console_script(environment, "mastaba", windows=False)
    windows_cli = console_script(environment, "mastaba", windows=True)
    assert posix_cli.parts[-2:] == ("bin", "mastaba")
    assert windows_cli.parts[-2:] == ("Scripts", "mastaba.exe")

    assert python_executable(environment, windows=False).parts[-2:] == (
        "bin",
        "python",
    )
    assert python_executable(environment, windows=True).parts[-2:] == (
        "Scripts",
        "python.exe",
    )
