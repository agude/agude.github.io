"""The options and behavior that the commands of every family share."""

from __future__ import annotations

import argparse
import glob
import sys
from collections.abc import Callable
from pathlib import Path

from blog.errors import BlogError
from blog.files import read_text
from blog.front_matter import FRONT_MATTER_ERRORS

LOGGING_OPTIONS = argparse.ArgumentParser(add_help=False)
LOGGING_OPTIONS.add_argument(
    "--log-level",
    default="WARNING",
    choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    help="how much to report on stderr (default: WARNING)",
)


def add_family(families, name: str, summary: str):
    """Add a command that only groups others, and return where to add those."""
    family = families.add_parser(name, help=summary, description=f"{summary}.")
    return family.add_subparsers(title="commands", metavar="COMMAND", required=True)


def add_command(
    family,
    name: str,
    run: Callable[[argparse.Namespace], None],
    *,
    summary: str,
    example: str,
    uses_root: bool = False,
) -> argparse.ArgumentParser:
    """Add a command that calls `run` with its arguments, and return its parser."""
    command = family.add_parser(
        name,
        parents=[LOGGING_OPTIONS],
        help=summary,
        description=f"{summary}.",
        epilog=f"Example: blog {example}",
    )
    command.set_defaults(run=run)
    if uses_root:
        command.add_argument(
            "--root",
            type=Path,
            help="the site's checkout (default: the one that holds the working directory)",
        )
    return command


def add_files(command: argparse.ArgumentParser, *, optional_default: str | None = None) -> None:
    """Add the argument that names the files to process."""
    default = f" (default: {optional_default})" if optional_default else ""
    command.add_argument(
        "files",
        nargs="*" if optional_default else "+",
        metavar="FILE",
        help=f"a path or a glob pattern{default}",
    )


def expand(patterns: list[str]) -> list[Path]:
    """Return the files that paths and glob patterns name, each one once.

    A pattern that matches nothing stays as a path, so reading it fails.
    """
    paths = []
    for pattern in patterns:
        matches = [] if Path(pattern).exists() else sorted(glob.glob(pattern, recursive=True))
        paths += matches or [pattern]
    return list(dict.fromkeys(Path(path) for path in paths))


def process_files(paths: list[Path], process: Callable[[Path, str], None]) -> None:
    """Call `process` with each file's path and text.

    `process` raises BlogError, or one of FRONT_MATTER_ERRORS, for a file that it
    leaves unchanged. The other files are still processed, and then the command
    fails.
    """
    failed = 0
    for path in paths:
        try:
            try:
                process(path, read_text(path))
            except FRONT_MATTER_ERRORS as error:
                raise BlogError(f"{path} is unchanged: {error}") from error
        except BlogError as error:
            print(f"ERROR: {error}", file=sys.stderr)
            failed += 1
    if failed:
        raise BlogError(f"{failed} of {len(paths)} files failed")
