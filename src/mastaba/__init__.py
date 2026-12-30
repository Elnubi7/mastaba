"""Mastaba CLI package."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("mastaba")
except PackageNotFoundError:
    __version__ = "0.1.0"
