"""Project name validation and filesystem initialization."""

import keyword
import re
from pathlib import Path

from mastaba.templates.foundation import project_files

_PROJECT_NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
_WINDOWS_RESERVED_NAMES = {
    "aux",
    "con",
    "nul",
    "prn",
    *(f"com{number}" for number in range(1, 10)),
    *(f"lpt{number}" for number in range(1, 10)),
}


class ProjectNameError(ValueError):
    """Raised when a project name is not portable or valid."""


class DestinationExistsError(FileExistsError):
    """Raised when initialization would overwrite an existing destination."""


def validate_project_name(name: str) -> str:
    """Return the importable package name for a valid project name."""
    if not _PROJECT_NAME.fullmatch(name):
        raise ProjectNameError(
            "project name must start with a lowercase letter and contain only "
            "lowercase letters, digits, and single hyphens"
        )

    package_name = name.replace("-", "_")
    if keyword.iskeyword(package_name):
        raise ProjectNameError(f"{name!r} is a reserved Python keyword")
    if name in _WINDOWS_RESERVED_NAMES:
        raise ProjectNameError(f"{name!r} is a reserved Windows device name")
    return package_name


def initialize_project(name: str, destination: Path | None = None) -> Path:
    """Create a generated application without replacing existing data."""
    package_name = validate_project_name(name)
    target = Path(destination) if destination is not None else Path.cwd() / name
    target = target.expanduser()

    if target.exists() or target.is_symlink():
        raise DestinationExistsError(f"destination already exists: {target}")

    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        target.mkdir()
    except FileExistsError as error:
        raise DestinationExistsError(f"destination already exists: {target}") from error

    created_files: list[Path] = []
    try:
        for relative_path, content in project_files(name, package_name).items():
            file_path = target / relative_path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8", newline="\n")
            created_files.append(file_path)
    except OSError:
        for file_path in created_files:
            file_path.unlink(missing_ok=True)
        try:
            target.rmdir()
        except OSError:
            pass
        raise

    return target
