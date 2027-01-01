# Release preparation and PyPI publishing

Mastaba's package metadata is in `pyproject.toml`: distribution name `mastaba`,
version `0.1.0`, Python `>=3.11`, runtime dependency `typer`, MIT license,
README description, and the `mastaba = mastaba.cli:app` console entry point.
Hatchling builds the wheel and source distribution. The public skills are
force-included in both artifacts.

## Before a release

1. Choose the next unused version and update `[project].version` in
   `pyproject.toml`. The project does not currently use dynamic versioning.
2. Run the checks in [CONTRIBUTING.md](../CONTRIBUTING.md), including `uv build`.
3. Review the built file list and metadata locally:

   ~~~sh
   uv build
   uv run python -m zipfile -l dist/mastaba-0.1.0-py3-none-any.whl
   uv run python -m tarfile -l dist/mastaba-0.1.0.tar.gz
   ~~~

   Replace `0.1.0` with the version being released. Check that both the wheel
   and source distribution contain the intended package and skills and no
   local secrets.
4. Merge the reviewed change to `main`, then create and push a matching
   `v<version>` tag, for example `v0.1.0`. The release workflow runs on `v*`
   tags, verifies the tag version against `pyproject.toml`, reruns tests and
   Ruff checks, builds both artifacts, and publishes through PyPI Trusted
   Publishing.

## PyPI Trusted Publisher setup

Before the first publication, configure a PyPI Trusted Publisher for the
`mastaba` project with owner `Elnubi7`, repository `mastaba`, workflow file
`.github/workflows/release.yml`, and environment `pypi`. Create the GitHub
`pypi` environment in repository settings. The workflow requests OIDC only in
the publish job and stores no PyPI token. If the project does not yet exist on
PyPI, use PyPI's pending publisher flow for the first release. Do not create or
publish a release until repository ownership, publisher settings, and the
reviewed tag are confirmed.

See the
[PyPI Trusted Publisher setup guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/),
[publishing guide](https://docs.pypi.org/trusted-publishers/using-a-publisher/),
and [uv publishing guide](https://docs.astral.sh/uv/guides/publish/) for current
account and workflow setup details.

The workflow publishes only on a version tag. A failed tag/version check or
quality check stops before upload. PyPI releases are immutable: correct a
mistake by releasing a new version rather than reusing a published version.
