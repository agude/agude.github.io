"""The `blog book` and `blog author` commands."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from blog.books import _wikidata, authors, editions, metadata
from blog.errors import BlogError
from blog.front_matter import FRONT_MATTER_ERRORS, split_front_matter


def add_commands(families, parents: list[argparse.ArgumentParser]) -> None:
    """Add the commands to the `blog` parser. Each one takes the options in `parents`."""

    def add(commands, name: str, run, summary: str, example: str) -> argparse.ArgumentParser:
        command = commands.add_parser(
            name,
            parents=parents,
            help=summary,
            description=f"{summary}.",
            epilog=f"Example: blog {example}",
        )
        command.set_defaults(run=run)
        return command

    def add_query(command: argparse.ArgumentParser, name: str) -> None:
        command.add_argument(
            "query",
            nargs="+",
            metavar="QUERY",
            help=f"a Wikidata Q-ID, or {name} to list the candidates for",
        )

    book = families.add_parser("book", help="book metadata from Wikidata")
    book_commands = book.add_subparsers(title="commands", metavar="COMMAND", required=True)

    show = add(
        book_commands,
        "metadata",
        _show_book,
        "Print a work's metadata as front matter",
        "book metadata Q302026",
    )
    add_query(show, "a title")

    show_editions = add(
        book_commands,
        "editions",
        _show_editions,
        "List a work's editions, and say which ISBN `update` would use",
        "book editions Q302026",
    )
    add_query(show_editions, "a title")

    update = add(
        book_commands,
        "update",
        _update_book,
        "Write a work's metadata to a review, by default only the missing fields",
        "book update _books/matter.md --only isbn",
    )
    update.add_argument("file", type=Path, help="the review to edit")
    update.add_argument("--qid", help="the work's Q-ID (default: the review's wikidata_qid)")
    update.add_argument("--force", action="store_true", help="replace existing values too")
    update.add_argument(
        "--only",
        metavar="FIELDS",
        help=f"replace only these fields, separated by commas: {','.join(metadata.MANAGED_FIELDS)}",
    )

    author = families.add_parser("author", help="author metadata from Wikidata")
    author_commands = author.add_subparsers(title="commands", metavar="COMMAND", required=True)
    show_author = add(
        author_commands,
        "metadata",
        _show_author,
        "Print an author's metadata as front matter",
        "author metadata Q312579",
    )
    add_query(show_author, "a name")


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
        with path.open(encoding="utf-8", newline="") as review:
            content = review.read()
        parts = split_front_matter(content)
        if parts is None:
            raise ValueError("it has no front matter, or its line endings are not \\n")
        existing = parts.parse()
    except (OSError, *FRONT_MATTER_ERRORS) as error:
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
    try:
        path.write_text(edit.content, encoding="utf-8", newline="")
    except OSError as error:
        raise BlogError(f"cannot write {path}: {error}") from error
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
