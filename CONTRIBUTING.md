# Contributing

Contributions should keep the CLI and generated projects usable on Windows,
Linux (including WSL), and macOS. Follow the generated project boundaries in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Keep dependencies and generated
files component-owned, preserve user files when adding components, and add
deterministic tests for behavior changes.

## Development setup

Install Python 3.11 or newer and [uv](https://docs.astral.sh/uv/getting-started/installation/).
From the repository root, install the project and all development dependencies:

~~~sh
uv sync --all-groups
~~~

The command creates `.venv` and installs the CLI, test tools, lint tools, and
component development dependencies. The repository `pyproject.toml` is the
source of dependency and Python version requirements.

## Checks

Run the same checks as `.github/workflows/ci.yml`:

~~~sh
uv run pytest
uv run ruff check .
uv run ruff format --check .
~~~

For a release candidate, also verify that both package formats build:

~~~sh
uv build
~~~

When changing generated templates, update the matching generated-project
tests. Generated project tests do not need a live database or provider API;
keep examples deterministic where possible.

## Pull requests

Open a focused pull request against `main`. Include the behavior changed and
the checks run. CI must pass before merge. Do not commit `.env` files, API
tokens, or other credentials.
