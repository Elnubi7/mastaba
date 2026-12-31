"""Command-line interface for Mastaba."""

from pathlib import Path
from typing import Annotated

import typer

from mastaba import __version__
from mastaba.components import COMPONENTS, ComponentError
from mastaba.project import (
    DestinationExistsError,
    ProjectNameError,
    initialize_project,
    install_component,
)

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
    component: Annotated[
        list[str] | None,
        typer.Option(
            "--component",
            "-c",
            help=(
                "Component to include (repeatable); defaults to Core only. "
                f"Available: {', '.join(COMPONENTS)}."
            ),
        ),
    ] = None,
) -> None:
    """Initialize a project with the selected components and skills."""
    try:
        project_path = initialize_project(name, destination, component)
    except ProjectNameError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=2) from error
    except ComponentError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=2) from error
    except DestinationExistsError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=1) from error
    except OSError as error:
        typer.echo(f"Error: could not create project: {error}", err=True)
        raise typer.Exit(code=1) from error

    typer.echo(f"Created project {name!r} at {project_path}")


@app.command()
def add(
    component: Annotated[
        str,
        typer.Argument(help=f"Component to add: {', '.join(COMPONENTS)}."),
    ],
    project: Annotated[
        Path | None,
        typer.Option(
            "--project",
            "-p",
            help="Generated project directory. Defaults to the current directory.",
        ),
    ] = None,
) -> None:
    """Add a component, its requirements, tests, configuration, and skills."""
    try:
        changed = install_component(component, project)
    except ComponentError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=2) from error
    except OSError as error:
        typer.echo(f"Error: could not add component: {error}", err=True)
        raise typer.Exit(code=1) from error

    if changed:
        typer.echo(f"Added component {component!r} and its declared requirements.")
    else:
        typer.echo(f"Component {component!r} is already installed.")
