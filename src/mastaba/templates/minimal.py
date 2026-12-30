"""Minimal scaffold used until full application templates are introduced."""


def project_files(name: str, package_name: str) -> dict[str, str]:
    """Return relative paths and UTF-8 contents for the minimal scaffold."""
    return {
        "pyproject.toml": (
            "[build-system]\n"
            'requires = ["hatchling>=1.27"]\n'
            'build-backend = "hatchling.build"\n\n'
            "[project]\n"
            f'name = "{name}"\n'
            'version = "0.1.0"\n'
            'requires-python = ">=3.11"\n'
            'dependencies = []\n\n'
            "[tool.hatch.build.targets.wheel]\n"
            f'packages = ["src/{package_name}"]\n'
        ),
        f"src/{package_name}/__init__.py": f'"""{name} project package."""\n',
    }
