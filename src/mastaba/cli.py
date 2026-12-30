"""Command-line interface for Mastaba."""

from pathlib import Path
from typing import Annotated

import typer

from mastaba import __version__
from mastaba.project import DestinationExistsError, ProjectNameError, initialize_project

app = typer.Typer(
    name="mastaba",
    no_args_is_help=True,
    help="Create and manage AI engineering project foundations.",
)


def _show_version(value: bool) -> None:
    if value:
        typer.echo(__version__)
        raise typer.Exit()


@app.callback()
def root(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_show_version,
            is_eager=True,
            show_default=False,
            help="Show the Mastaba version and exit.",
        ),
    ] = False,
) -> None:
    """Mastaba: a foundation for AI engineering projects."""


@app.command()
def init(
    name: Annotated[
        str,
        typer.Argument(help="Project name (lowercase letters, digits, hyphens)."),
    ],
    destination: Annotated[
        Path | None,
        typer.Option(
            "--destination",
            "-d",
            help="Exact output directory. Defaults to ./<name>.",
            file_okay=False,
            dir_okay=True,
            writable=True,
            resolve_path=False,
        ),
    ] = None,
) -> None:
    """Initialize a Mastaba application foundation."""
    try:
        project_path = initialize_project(name, destination)
    except ProjectNameError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=2) from error
    except DestinationExistsError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=1) from error
    except OSError as error:
        typer.echo(f"Error: could not create project: {error}", err=True)
        raise typer.Exit(code=1) from error

    typer.echo(f"Created project {name!r} at {project_path}")
