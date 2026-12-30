"""Project creation and safe in-place component installation."""

import json
import keyword
import os
import re
import tempfile
import tomllib
from pathlib import Path
from typing import Iterable

from mastaba.components import (
    COMPONENTS,
    ComponentError,
    component_dependencies,
    component_files,
    component_manifest,
    component_skills,
    resolve_components,
)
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


class ComponentConflictError(ComponentError):
    """Raised when an installation would overwrite or corrupt user data."""


def _atomic_write(path: Path, content: str) -> None:
    """Replace one file only after its UTF-8 contents have been fully written."""
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.mastaba-", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        output = os.fdopen(descriptor, "w", encoding="utf-8", newline="\n")
        descriptor = -1
        with output:
            output.write(content)
        temporary.replace(path)
    except BaseException:
        if descriptor >= 0:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)
        raise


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


def initialize_project(
    name: str,
    destination: Path | None = None,
    components: Iterable[str] | None = None,
) -> Path:
    """Create a generated application without replacing existing data."""
    package_name = validate_project_name(name)
    selected = resolve_components(components)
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
        for relative_path, content in project_files(
            name, package_name, selected
        ).items():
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


def _replace_managed_block(
    existing: str, desired: str, start_marker: str, end_marker: str, label: str
) -> str:
    """Replace one generator-owned section while retaining all surrounding text."""
    start = existing.find(start_marker)
    end = existing.find(end_marker, start + len(start_marker))
    desired_start = desired.find(start_marker)
    desired_end = desired.find(end_marker, desired_start + len(start_marker))
    if min(start, end, desired_start, desired_end) < 0:
        raise ComponentConflictError(
            f"cannot update {label}: generated markers are missing; preserve the file "
            "and restore its Mastaba-managed section before retrying"
        )
    desired_block = desired[desired_start : desired_end + len(end_marker)]
    return existing[:start] + desired_block + existing[end + len(end_marker) :]


def _extract_managed_block(text: str, start_marker: str, end_marker: str) -> str:
    start = text.find(start_marker)
    end = text.find(end_marker, start + len(start_marker))
    if start < 0 or end < 0:
        return ""
    return text[start : end + len(end_marker)]


def _merge_dependency_block(existing: str, desired: str) -> str:
    start_marker = "# mastaba:dependencies:start"
    end_marker = "# mastaba:dependencies:end"
    start = existing.find(start_marker)
    end = existing.find(end_marker, start + len(start_marker))
    desired_start = desired.find(start_marker)
    desired_end = desired.find(end_marker, desired_start + len(start_marker))
    if min(start, end, desired_start, desired_end) < 0:
        raise ComponentConflictError(
            "cannot update pyproject.toml: dependency markers are missing; "
            "restore the Mastaba-managed dependency section before retrying"
        )
    old_lines = existing[start + len(start_marker) : end].splitlines()
    desired_lines = desired[
        desired_start + len(start_marker) : desired_end
    ].splitlines()
    managed_names = {
        _dependency_name(match.group(1))
        for line in old_lines
        if (match := re.fullmatch(r'\s*"([^"\n]+)"\s*,?\s*', line)) is not None
    }
    seen = set(_project_dependencies(existing)) - managed_names
    merged: list[str] = []
    for line in (*old_lines, *desired_lines):
        stripped = line.strip().rstrip(",")
        if not stripped:
            continue
        if not (stripped.startswith('"') and stripped.endswith('"')):
            if line not in merged:
                merged.append(line)
            continue
        requirement = stripped[1:-1]
        key = _dependency_name(requirement)
        if key not in seen:
            merged.append(f'    "{requirement}",')
            seen.add(key)
    replacement = "\n" + "\n".join(merged) + "\n"
    return existing[: start + len(start_marker)] + replacement + existing[end:]


def _dependency_name(requirement: str) -> str:
    name = re.split(r"[<=>!~; ]", requirement, maxsplit=1)[0]
    return name.split("[", maxsplit=1)[0].lower().replace("_", "-").replace(".", "-")


def _project_dependencies(text: str) -> dict[str, str]:
    try:
        project = tomllib.loads(text).get("project", {})
        requirements = project.get("dependencies", [])
    except (AttributeError, tomllib.TOMLDecodeError) as error:
        raise ComponentConflictError("cannot inspect project dependencies") from error
    if not isinstance(requirements, list) or not all(
        isinstance(item, str) for item in requirements
    ):
        raise ComponentConflictError("project dependencies must be a string list")
    result: dict[str, str] = {}
    for requirement in requirements:
        name = _dependency_name(requirement)
        if not name:
            raise ComponentConflictError("project contains an invalid dependency")
        previous = result.get(name)
        if previous is not None and previous != requirement:
            raise ComponentConflictError(
                f"project has conflicting declarations for dependency {name}: "
                f"{previous!r} and {requirement!r}"
            )
        result[name] = requirement
    return result


def _managed_dependencies(text: str) -> dict[str, str]:
    start_marker = "# mastaba:dependencies:start"
    end_marker = "# mastaba:dependencies:end"
    start = text.find(start_marker)
    end = text.find(end_marker, start + len(start_marker))
    if start < 0 or end < 0:
        raise ComponentConflictError(
            "cannot inspect pyproject.toml: dependency markers are missing"
        )
    return _project_dependencies(text)


def _merge_environment_block(existing: str, desired: str) -> str:
    start_marker = "# mastaba:environment:start"
    end_marker = "# mastaba:environment:end"
    start = existing.find(start_marker)
    end = existing.find(end_marker, start + len(start_marker))
    desired_start = desired.find(start_marker)
    desired_end = desired.find(end_marker, desired_start + len(start_marker))
    if min(start, end, desired_start, desired_end) < 0:
        raise ComponentConflictError(
            "cannot update .env.example: environment markers are missing; "
            "restore the Mastaba-managed section before retrying"
        )
    current_lines = existing[start + len(start_marker) : end].splitlines()
    desired_lines = desired[
        desired_start + len(start_marker) : desired_end
    ].splitlines()
    current_keys = {
        line.split("=", 1)[0].strip()
        for line in current_lines
        if "=" in line and not line.lstrip().startswith("#")
    }
    new_lines = [
        line
        for line in desired_lines
        if (
            (
                "=" in line
                and not line.lstrip().startswith("#")
                and line.split("=", 1)[0].strip() not in current_keys
            )
            or ("=" not in line and line not in current_lines)
        )
    ]
    block_body = "\n" + "\n".join((*current_lines, *new_lines)) + "\n"
    return existing[: start + len(start_marker)] + block_body + existing[end:]


def _managed_environment_keys(text: str) -> set[str]:
    start_marker = "# mastaba:environment:start"
    end_marker = "# mastaba:environment:end"
    start = text.find(start_marker)
    end = text.find(end_marker, start + len(start_marker))
    if start < 0 or end < 0:
        raise ComponentConflictError(
            "cannot inspect .env.example: environment markers are missing"
        )
    return {
        line.split("=", 1)[0].strip()
        for line in text[start + len(start_marker) : end].splitlines()
        if "=" in line and not line.lstrip().startswith("#")
    }


def _manifest_at(project_root: Path) -> dict:
    metadata_dir = project_root / ".mastaba"
    manifest_path = project_root / ".mastaba" / "components.json"
    if metadata_dir.is_symlink() or manifest_path.is_symlink():
        raise ComponentConflictError("component manifest must not be a symlink")
    if not manifest_path.is_file():
        raise ComponentError(
            f"{project_root} is not a Mastaba component-managed project: "
            "missing .mastaba/components.json"
        )
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ComponentError(
            "component manifest is unreadable; restore a valid generated manifest"
        ) from error
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ComponentError("unsupported or invalid Mastaba component manifest")
    if not isinstance(manifest.get("project_name"), str) or not isinstance(
        manifest.get("package_name"), str
    ):
        raise ComponentError("component manifest is missing project identity fields")
    if not isinstance(manifest.get("components"), list) or not isinstance(
        manifest.get("skills"), list
    ):
        raise ComponentError("component manifest has invalid component or skill lists")
    if not isinstance(manifest.get("requirements"), dict):
        raise ComponentError("component manifest is missing requirement records")
    if not all(
        isinstance(item, str) for item in manifest["components"] + manifest["skills"]
    ):
        raise ComponentError("component manifest names must be strings")
    try:
        expected_package = validate_project_name(manifest["project_name"])
    except ProjectNameError as error:
        raise ComponentError("component manifest project name is invalid") from error
    if manifest["package_name"] != expected_package:
        raise ComponentError(
            "component manifest package name does not match its project"
        )
    if set(manifest["requirements"]) != set(manifest["components"]):
        raise ComponentError(
            "component requirement records do not match installed components"
        )
    return manifest


def install_component(component_name: str, project: Path | None = None) -> bool:
    """Install one component and its dependency closure without overwriting files.

    Returns ``True`` when files changed and ``False`` when the component was
    already installed.
    """
    root = (project or Path.cwd()).expanduser().resolve()
    if not root.is_dir():
        raise ComponentError(f"project directory does not exist: {root}")
    manifest = _manifest_at(root)
    current = resolve_components(manifest["components"])
    if current != tuple(manifest["components"]):
        raise ComponentError(
            "component manifest is not canonical; resolve its requirements "
            "before retrying"
        )
    if tuple(manifest["skills"]) != component_skills(current):
        raise ComponentError(
            "component manifest skill list does not match installed components"
        )
    selected = resolve_components((*current, component_name))

    name = manifest["project_name"]
    package_name = manifest["package_name"]
    project_config = root / "pyproject.toml"
    env_example = root / ".env.example"
    if project_config.is_symlink() or env_example.is_symlink():
        raise ComponentConflictError(
            "managed project configuration must not be a symlink"
        )
    if not project_config.is_file() or not env_example.is_file():
        raise ComponentConflictError("generated project configuration is missing")
    project_config_text = project_config.read_text(encoding="utf-8")
    try:
        tomllib.loads(project_config_text)
    except tomllib.TOMLDecodeError as error:
        raise ComponentConflictError(
            "pyproject.toml is invalid; repair it before adding a component"
        ) from error
    actual_dependencies = _managed_dependencies(project_config_text)
    for requirement in component_dependencies(current):
        dependency_name = re.split(r"[<=>!~; ]", requirement, maxsplit=1)[0]
        dependency_name = dependency_name.split("[", maxsplit=1)[0].lower()
        if actual_dependencies.get(dependency_name) != requirement:
            raise ComponentConflictError(
                f"installed dependency is missing or changed: {requirement}; "
                "restore its generated declaration before adding another component"
            )
    expected_new_dependencies = component_dependencies(selected)
    for requirement in expected_new_dependencies:
        dependency_name = re.split(r"[<=>!~; ]", requirement, maxsplit=1)[0]
        dependency_name = dependency_name.split("[", maxsplit=1)[0].lower()
        current_declaration = actual_dependencies.get(dependency_name)
        if current_declaration is not None and current_declaration != requirement:
            raise ComponentConflictError(
                f"component dependency conflict for {dependency_name}: found "
                f"{current_declaration!r}, expected {requirement!r}"
            )
    current_environment = _managed_environment_keys(
        env_example.read_text(encoding="utf-8")
    )
    expected_environment = {
        key for item in current for key in COMPONENTS[item].environment
    }
    missing_environment = expected_environment - current_environment
    if missing_environment:
        missing = ", ".join(sorted(missing_environment))
        raise ComponentConflictError(
            f"installed configuration is missing environment keys: {missing}"
        )
    current_files = {
        path.replace("@PACKAGE@", package_name) for path in component_files(current)
    }
    selected_files = {
        path.replace("@PACKAGE@", package_name) for path in component_files(selected)
    }
    for relative_path in current_files:
        current_path = root / relative_path
        if current_path.is_symlink():
            raise ComponentConflictError(
                f"installed requirement must not be a symlink: {relative_path}"
            )
        if not current_path.is_file():
            raise ComponentConflictError(
                f"installed requirement is missing: {relative_path}; restore it "
                f"before adding {component_name!r}"
            )

    desired = project_files(name, package_name, selected)
    current_skill_names = set(component_skills(current))
    new_skill_names = set(component_skills(selected)) - current_skill_names
    new_paths = selected_files - current_files
    for skill_name in new_skill_names:
        new_paths.add(f".agents/skills/{skill_name}/SKILL.md")
    for relative_path in new_paths:
        candidate = root / relative_path
        if candidate.exists() or candidate.is_symlink():
            raise ComponentConflictError(
                f"cannot add {component_name!r}: {relative_path} already exists; "
                "move or preserve that file and resolve the conflict manually"
            )

    for skill_name in current_skill_names:
        skill_path = root / ".agents" / "skills" / skill_name / "SKILL.md"
        if skill_path.is_symlink():
            raise ComponentConflictError(
                "installed skill must not be a symlink: "
                f".agents/skills/{skill_name}/SKILL.md"
            )
        if not skill_path.is_file():
            raise ComponentConflictError(
                f"installed skill is missing: .agents/skills/{skill_name}/SKILL.md"
            )

    if selected == current:
        return False

    managed_paths = ("pyproject.toml", "README.md", ".env.example")
    updated_existing: dict[Path, str] = {}
    for relative_path in managed_paths:
        target = root / relative_path
        if target.is_symlink():
            raise ComponentConflictError(
                f"generated project file must not be a symlink: {relative_path}"
            )
        if not target.is_file():
            raise ComponentConflictError(
                f"generated project file is missing: {relative_path}"
            )
        original = target.read_text(encoding="utf-8")
        desired_text = desired[relative_path]
        if relative_path == "pyproject.toml":
            updated = _merge_dependency_block(original, desired_text)
            try:
                tomllib.loads(updated)
            except tomllib.TOMLDecodeError as error:
                raise ComponentConflictError(
                    "updated pyproject.toml would be invalid; repair the custom "
                    "configuration before adding this component"
                ) from error
        elif relative_path == ".env.example":
            updated = _merge_environment_block(original, desired_text)
        else:
            old_generated = project_files(name, package_name, current)[relative_path]
            blocks = (
                (
                    "<!-- mastaba:components:start -->",
                    "<!-- mastaba:components:end -->",
                ),
                (
                    "<!-- mastaba:configuration:start -->",
                    "<!-- mastaba:configuration:end -->",
                ),
            )
            updated = original
            for start_marker, end_marker in blocks:
                old_block = _extract_managed_block(original, start_marker, end_marker)
                if not old_block:
                    raise ComponentConflictError(
                        "cannot update README.md: Mastaba component markers are missing"
                    )
                if old_block != _extract_managed_block(
                    old_generated, start_marker, end_marker
                ):
                    raise ComponentConflictError(
                        "cannot update README.md: custom content was added inside a "
                        "Mastaba-managed section; move it outside the section first"
                    )
                updated = _replace_managed_block(
                    updated,
                    desired_text,
                    start_marker,
                    end_marker,
                    "README.md",
                )
        if updated != original:
            updated_existing[target] = updated

    created: list[Path] = []
    created_directories: list[Path] = []
    manifest_path = root / ".mastaba" / "components.json"
    original_existing = {
        path: path.read_text(encoding="utf-8") for path in updated_existing
    }
    original_existing[manifest_path] = manifest_path.read_text(encoding="utf-8")
    try:
        for relative_path in sorted(new_paths):
            target = root / relative_path
            if not target.resolve().is_relative_to(root):
                raise ComponentConflictError(
                    f"component path escapes project root: {relative_path}"
                )
            parent = target.parent
            missing_parents: list[Path] = []
            while parent != root and not parent.exists():
                missing_parents.append(parent)
                parent = parent.parent
            target.parent.mkdir(parents=True, exist_ok=True)
            created_directories.extend(missing_parents)
            created.append(target)
            with target.open("x", encoding="utf-8", newline="\n") as output:
                output.write(desired[relative_path])
        for target, content in updated_existing.items():
            _atomic_write(target, content)
        _atomic_write(
            manifest_path,
            component_manifest(name, package_name, selected),
        )
    except BaseException:
        for target in created:
            target.unlink(missing_ok=True)
        for directory in reversed(created_directories):
            try:
                directory.rmdir()
            except OSError:
                pass
        for target, content in original_existing.items():
            _atomic_write(target, content)
        raise
    return True
