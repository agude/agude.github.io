"""The `blog` command.

Each family adds its own subcommands, and each subcommand sets `run` to the
function that handles it. Results go to stdout, and errors to stderr.
Exit status: 0 for success, 1 for a failure, 2 for a wrong command line.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence

from blog.atproto import _cli as publish
from blog.books import _cli as books
from blog.content import _cli as content
from blog.errors import BlogError
from blog.ranking import _cli as ranking


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="blog", description="Tools for alexgude.com.")
    families = parser.add_subparsers(title="commands", metavar="COMMAND", required=True)
    books.add_commands(families)
    content.add_commands(families)
    publish.add_commands(families)
    ranking.add_commands(families)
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
