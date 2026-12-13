"""The commands that log in to the PDS: the CI sync, and manual recovery.

They are not `blog` commands, and no recipe runs them, so that nobody publishes
by accident. Run them from the checkout:

    uv run --locked --project _scripts python -m blog.atproto._admin COMMAND

`publish` runs only in the deploy workflow. The operator's reference,
atproto-standard-site.md, says when and how to run the others.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from blog.atproto._cli import add_site_time
from blog.atproto.publish import (
    BOOKS,
    CONFIG,
    PDS_URL,
    POSTS,
    AtprotoClient,
    PublishError,
    delete_orphans,
    init_publication,
    load_config,
    require_publication_uri,
    sync_documents,
)
from blog.errors import BlogError
from blog.site import find_root


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m blog.atproto._admin",
        description="Write standard.site records. Every command logs in with BSKY_*.",
    )
    commands = parser.add_subparsers(
        metavar="COMMAND",
        required=True,
    )

    publish = commands.add_parser(
        "publish",
        help="sync the records with the posts and book reviews (CI only)",
    )
    publish.add_argument(
        "--data-out",
        type=Path,
        required=True,
        help="where to write the map from page to record",
    )
    add_site_time(publish, required=True)
    publish.set_defaults(run=_publish)

    orphans = commands.add_parser(
        "delete-orphans",
        help="list the records that match no local document",
        allow_abbrev=False,  # argparse would accept --y as the confirmation
    )
    orphans.add_argument(
        "--yes",
        action="store_true",
        help="delete them",
    )
    orphans.set_defaults(run=_delete_orphans)

    init = commands.add_parser(
        "init-publication",
        help="create the publication record, once",
    )
    init.set_defaults(run=_init_publication)

    for command in (publish, orphans, init):
        command.add_argument(
            "--root",
            type=Path,
            help="the site's checkout (default: the one that holds the working directory)",
        )
    return parser


def _environment(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise PublishError(f"environment variable {name!r} is not set")
    return value


def _log_in() -> AtprotoClient:
    return AtprotoClient(PDS_URL, _environment("BSKY_HANDLE"), _environment("BSKY_APP_PASSWORD"))


def _publish(args: argparse.Namespace, root: Path, config: dict) -> None:
    publication_uri = require_publication_uri(config)
    sync_documents(
        _log_in(),
        root / POSTS,
        root / BOOKS,
        args.data_out,
        publication_uri,
        config,
        site_time=args.site_time,
    )


def _delete_orphans(args: argparse.Namespace, root: Path, config: dict) -> None:
    publication_uri = require_publication_uri(config)
    delete_orphans(_log_in(), root / POSTS, root / BOOKS, publication_uri, confirmed=args.yes)


def _init_publication(args: argparse.Namespace, root: Path, config: dict) -> None:
    init_publication(_log_in(), config)


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command and return its exit status."""
    args = _parser().parse_args(argv)
    try:
        root = find_root(args.root)
        args.run(args, root, load_config(root / CONFIG))
    except BlogError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
