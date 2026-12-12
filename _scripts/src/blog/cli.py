"""The `blog` command.

Each family adds its own subcommands, and each subcommand sets `run` to the
function that handles it. Results go to stdout, and everything else to stderr.
Exit status: 0 for success, 1 for a failure, 2 for a wrong command line.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence

from blog.books import _cli as books
from blog.errors import BlogError


def _parser() -> argparse.ArgumentParser:
    logging_options = argparse.ArgumentParser(add_help=False)
    logging_options.add_argument(
        "--log-level",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="how much to report on stderr (default: WARNING)",
    )
    parser = argparse.ArgumentParser(prog="blog", description="Tools for alexgude.com.")
    families = parser.add_subparsers(title="commands", metavar="COMMAND", required=True)
    books.add_commands(families, parents=[logging_options])
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command and return its exit status."""
    args = _parser().parse_args(argv)
    logging.basicConfig(level=args.log_level, format="%(levelname)s: %(message)s")
    try:
        args.run(args)
    except BlogError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0
