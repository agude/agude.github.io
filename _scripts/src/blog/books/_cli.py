"""The `blog book` and `blog author` commands."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from blog._command_line import add_command, add_family, add_files, expand, process_files
from blog.books import _wikidata, authors, editions, metadata
from blog.books.creation import plan_book
from blog.books.isbn import format_isbn
from blog.errors import BlogError
from blog.files import create_files, read_text, write_text
from blog.front_matter import (
    FRONT_MATTER_ERRORS,
    split_front_matter,
)
from blog.site import find_root, review_paths


def add_commands(families) -> None:
    """Add the commands to the `blog` parser."""
    book = add_family(families, "book", "Create book reviews, and edit their metadata")

    new = add_command(
        book,
        "new",
        _new_book,
        summary="Create a review with its metadata, and any author or series page it lacks",
        example='book new --title Ubik --author "Philip K. Dick" --qid Q617357',
        uses_root=True,
    )
    new.add_argument("--title", required=True)
    new.add_argument("--author", required=True)
    new.add_argument("--qid", required=True, help="the work's Wikidata Q-ID")
    new.add_argument("--author-qid", help="the author's Q-ID, needed if they have no page yet")
    new.add_argument("--series", help="leave it out for a standalone book")
    new.add_argument(
        "--book-number", type=int, default=1, help="its number in the series (default: 1)"
    )
    new.add_argument(
        "-o", "--output", type=Path, help="the file to create (default: _books/<title>.md)"
    )

    show = add_command(
        book,
        "metadata",
        _show_book,
        summary="Print a work's metadata from Wikidata as front matter",
        example="book metadata Q302026",
    )
    _add_query(show, "a title")

    show_editions = add_command(
        book,
        "editions",
        _show_editions,
        summary="List a work's editions, and say which ISBN `update` would use",
        example="book editions Q302026",
    )
    _add_query(show_editions, "a title")

    update = add_command(
        book,
        "update",
        _update_book,
        summary="Write a work's metadata to a review, by default only the missing fields",
        example="book update _books/matter.md --only isbn",
    )
    update.add_argument("file", type=Path, help="the review to edit")
    update.add_argument("--qid", help="the work's Q-ID (default: the review's wikidata_qid)")
    update.add_argument("--force", action="store_true", help="replace existing values too")
    update.add_argument(
        "--only",
        metavar="FIELDS",
        help=f"replace only these fields, separated by commas: {','.join(metadata.MANAGED_FIELDS)}",
    )

    format_isbns = add_command(
        book,
        "format-isbn",
        _format_isbns,
        summary="Write the ISBNs in reviews as hyphenated ISBN-13s",
        example="book format-isbn --dry-run",
        uses_root=True,
    )
    add_files(format_isbns, optional_default="every review")
    format_isbns.add_argument(
        "--dry-run", action="store_true", help="show the changes without writing them"
    )

    author = add_family(families, "author", "Read author metadata")
    show_author = add_command(
        author,
        "metadata",
        _show_author,
        summary="Print an author's metadata from Wikidata as front matter",
        example="author metadata Q312579",
    )
    _add_query(show_author, "a name")


def _add_query(command: argparse.ArgumentParser, name: str) -> None:
    command.add_argument(
        "query",
        nargs="+",
        metavar="QUERY",
        help=f"a Wikidata Q-ID, or {name} to list the candidates for",
    )


def _new_book(args: argparse.Namespace) -> None:
    try:
        files = plan_book(
            find_root(args.root),
            title=args.title,
            author=args.author,
            qid=args.qid,
            author_qid=args.author_qid,
            series=args.series,
            book_number=args.book_number,
            output=args.output,
            today=date.today(),
            lookup=_wikidata.lookup,
        )
    except FRONT_MATTER_ERRORS as error:
        raise BlogError(f"nothing was created: {error}") from error
    create_files(files)


def _format_isbns(args: argparse.Namespace) -> None:
    if args.files and args.root:
        raise BlogError("--root finds every review, so it cannot be used with named files")

    def format_one(path: Path, text: str) -> None:
        parts = split_front_matter(text)
        isbn = parts.scalar("isbn") if parts else None
        if isbn is None:
            return
        formatted = format_isbn(isbn)
        if formatted == isbn:
            return
        edited = parts.with_scalar("isbn", formatted)
        if not args.dry_run:
            write_text(path, edited)
        print(f"{path}: {isbn} -> {formatted}")

    paths = expand(args.files) if args.files else review_paths(find_root(args.root))
    process_files(paths, format_one)
    print(f"Checked {len(paths)} files.")
    if args.dry_run:
        print("Nothing was changed, because of --dry-run.")


def _selected_qid(args: argparse.Namespace) -> str | None:
    """Return the Q-ID in a query, or None after listing the candidates for a name."""
    query = " ".join(args.query)
    if _wikidata.is_qid(query):
        return query
    _print_candidates(_wikidata.search(query))
    return None


def _print_candidates(candidates: list[_wikidata.Candidate]) -> None:
    """List search results on stderr, for a person to choose from."""
    print(
        "Wikidata candidates:" if candidates else "No Wikidata candidates found.", file=sys.stderr
    )
    for index, candidate in enumerate(candidates):
        details = [candidate.description] if candidate.description else []
        if candidate.aliases:
            details.append(f"aliases: {', '.join(candidate.aliases)}")
        suffix = f" — {'; '.join(details)}" if details else ""
        print(f"  [{index}] {candidate.qid}  {candidate.label}{suffix}", file=sys.stderr)


def _show_book(args: argparse.Namespace) -> None:
    if qid := _selected_qid(args):
        print(metadata.describe(qid, _wikidata.lookup))


def _show_editions(args: argparse.Namespace) -> None:
    if qid := _selected_qid(args):
        print(editions.describe(qid, _wikidata.lookup))


def _show_author(args: argparse.Namespace) -> None:
    if qid := _selected_qid(args):
        print(authors.describe(qid, _wikidata.lookup))


def _update_book(args: argparse.Namespace) -> None:
    path: Path = args.file
    only = None if args.only is None else args.only.split(",")
    try:
        metadata.check_fields(only or ())
    except ValueError as error:
        raise BlogError(str(error)) from error
    try:
        parts = split_front_matter(read_text(path))
        if parts is None:
            raise ValueError("it has no front matter")
        existing = parts.parse()
    except FRONT_MATTER_ERRORS as error:
        raise BlogError(f"cannot read {path}: {error}") from error

    qid = args.qid or existing.get("wikidata_qid")
    if not qid:
        _suggest_works(path, existing)
    try:
        edit = metadata.plan_update(
            parts, qid=qid, only=only, force=args.force, lookup=_wikidata.lookup
        )
    except FRONT_MATTER_ERRORS as error:
        raise BlogError(f"{path} is unchanged: {error}") from error

    if not edit.changed_fields:
        print(f"Nothing to change in {path}", file=sys.stderr)
        return
    write_text(path, edit.content)
    written = split_front_matter(edit.content).parse()
    for field in edit.changed_fields:
        action = "updated" if field in existing else "added"
        print(f"{action}: {field} = {written[field]}", file=sys.stderr)
    print(f"Updated {path}", file=sys.stderr)


def _suggest_works(path: Path, existing: dict) -> None:
    """List the works that could be the reviewed book, then fail: a person must choose."""
    if title := str(existing.get("title") or ""):
        names = existing.get("book_authors") or [""]
        author = names if isinstance(names, str) else str(names[0])
        _print_candidates(metadata.search_works(title, author))
    raise BlogError(f"{path} has no wikidata_qid; choose a work and rerun with --qid")
