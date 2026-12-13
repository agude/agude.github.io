"""The `blog publish` commands. They check and preview, and never write a record."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from blog._command_line import add_command, add_family
from blog.atproto.publish import (
    BOOKS,
    CONFIG,
    PDS_URL,
    POSTS,
    AtprotoClient,
    PublishError,
    did_from_publication_uri,
    get_publication_uri,
    load_config,
    preview_sync,
    require_publication_uri,
    validate_documents,
)
from blog.site import find_root


def add_commands(families) -> None:
    """Add the commands to the `blog` parser."""
    publish = add_family(
        families,
        "publish",
        summary="Check and preview the standard.site records of posts and book reviews",
    )
    validate = add_command(
        publish,
        "validate",
        _validate,
        summary="Check that every post and book review can be published, without the network",
        example="publish validate",
        uses_root=True,
    )
    validate.add_argument(
        "--site-dir",
        type=Path,
        help="a built site, to compare its pages with the records in both directions",
    )
    add_site_time(validate)
    preview = add_command(
        publish,
        "preview",
        _preview,
        summary="Show what a sync would change now, from public records and without logging in",
        example="publish preview",
        uses_root=True,
    )
    add_site_time(preview)


def add_site_time(command: argparse.ArgumentParser, *, required: bool = False) -> None:
    """Add the cutoff, which must be the same for a build and everything that checks it."""
    command.add_argument(
        "--site-time",
        type=parse_site_time,
        required=required,
        help="skip documents dated after this ISO 8601 time with offset, as Jekyll's site.time does"
        + ("" if required else " (default: now)"),
    )


def parse_site_time(text: str) -> datetime:
    """Parse --site-time: ISO 8601 with a UTC offset, as Jekyll's `time:` takes."""
    try:
        value = datetime.fromisoformat(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"not an ISO 8601 timestamp: {text!r}") from exc
    if value.tzinfo is None:
        raise argparse.ArgumentTypeError(f"needs a UTC offset: {text!r}")
    return value


def _validate(args: argparse.Namespace) -> None:
    root = find_root(args.root)
    valid = validate_documents(
        root / POSTS,
        books_dir=root / BOOKS,
        site_dir=args.site_dir,
        expected_publication_uri=get_publication_uri(load_config(root / CONFIG)),
        site_time=args.site_time,
    )
    if not valid:
        raise PublishError("the posts and book reviews are not ready to publish")


def _preview(args: argparse.Namespace) -> None:
    root = find_root(args.root)
    config = load_config(root / CONFIG)
    publication_uri = require_publication_uri(config)
    # This client never logs in, even when BSKY_* is set, and refuses writes.
    client = AtprotoClient.read_only(PDS_URL, did_from_publication_uri(publication_uri))
    preview_sync(
        client,
        root / POSTS,
        publication_uri,
        config,
        books_dir=root / BOOKS,
        site_time=args.site_time,
    )
