#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["PyYAML", "requests"]
# ///
"""Update a book review file's front matter with Wikidata metadata.

Example: ../../_books/matter.md

Reads a _books/*.md file, fetches metadata from Wikidata, and writes
the results (wikidata_qid, isbn, date_published, awards, same_as_urls)
directly into the file's YAML front matter.

By default, only adds missing fields. Use --force to overwrite all, or
--only to refresh specific fields. Never overwrites existing values with
null (protects manually curated data).

Usage:
    uv run update_book_metadata.py _books/matter.md
    uv run update_book_metadata.py _books/matter.md --qid Q302026
    uv run update_book_metadata.py _books/matter.md --force
    uv run update_book_metadata.py _books/matter.md --only awards
    uv run update_book_metadata.py _books/matter.md --only awards,isbn
    uv run update_book_metadata.py _books/matter.md --log-level DEBUG
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from pathlib import Path

from book_metadata import read_book_fields
from wikidata_utils import (
    EntityCandidate,
    fetch_entity,
    print_entity_candidates,
    resolve_qid,
    search_entity,
)

# `uv run` puts only this script's directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from front_matter import FRONT_MATTER_ERRORS, parse_yaml_mapping, split_front_matter
from yaml_text import yaml_scalar

log = logging.getLogger(__name__)


def search_book_entity(title: str, author: str) -> list[EntityCandidate]:
    """Search for a book and rank candidates that mention the author first."""
    log.debug("Searching Wikidata for title=%r author=%r", title, author)
    candidates = search_entity(title, limit=15)

    # Sort: results whose description mentions the author's surname first.
    author_surname = author.split()[-1].lower() if author else ""
    if author_surname:
        candidates.sort(
            key=lambda candidate: author_surname not in candidate["description"].lower()
        )
    return candidates


# Fields this script manages, in output order.
MANAGED_FIELDS = ("wikidata_qid", "isbn", "date_published", "awards", "same_as_urls")


def _is_continuation(line: str) -> bool:
    """Return whether a line continues the previous top-level key's value.

    That is any indented line, or a `-` list item at any indent (YAML allows
    a block sequence at column 0 under its key).
    """
    return line[:1] in (" ", "\t") or line == "-" or line.startswith("- ")


def _field_span(lines: list[str], field: str) -> tuple[int, int] | None:
    """Return the [start, end) line range of a top-level field, or None.

    The span is the key line plus every following continuation line. Blank
    lines inside the value are included only when more of the value follows.
    """
    key = re.compile(rf"{re.escape(field)}:(?:[ \t]|$)")
    for start, line in enumerate(lines):
        if not key.match(line):
            continue
        end = start + 1
        scan = end
        while scan < len(lines):
            if not lines[scan].strip():
                scan += 1
                continue
            if not _is_continuation(lines[scan]):
                break
            scan += 1
            end = scan
        return start, end
    return None


def _strip_field(front_matter: str, field: str) -> str:
    """Remove a top-level field and its value lines; leave every other byte alone."""
    lines = front_matter.splitlines(keepends=True)
    span = _field_span(lines, field)
    if span is None:
        return front_matter
    start, end = span
    return "".join(lines[:start] + lines[end:])


def replace_fields(text: str, fields: list[str], new_yaml: str) -> str:
    """Return front matter text without `fields` and with `new_yaml` at the end.

    Raises one of FRONT_MATTER_ERRORS if the result would not hold exactly the
    old values with the new ones in place. That catches a field written in a way
    _strip_field does not find, such as with a quoted key, and an edit that
    would change another field.
    """
    kept = {key: value for key, value in parse_yaml_mapping(text).items() if key not in fields}
    for field in fields:
        text = _strip_field(text, field)
    if parse_yaml_mapping(text) != kept:
        raise ValueError(f"could not remove only these fields: {', '.join(fields)}")
    text += new_yaml
    if parse_yaml_mapping(text) != kept | parse_yaml_mapping(new_yaml):
        raise ValueError("the new fields would change another field")
    return text


def format_field(key: str, value) -> str:
    """Format a single field as YAML text."""
    if key == "awards":
        if not value:
            return ""
        lines = [f"{key}:"]
        for award in value:
            lines.append(f"  - {yaml_scalar(award)}")
        return "\n".join(lines)

    if value is None:
        return f"{key}: null"

    if key == "same_as_urls":
        lines = [f"{key}:"]
        for url in value:
            lines.append(f"  - {yaml_scalar(url)}")
        return "\n".join(lines)

    # A Wikidata date (YYYY, YYYY-MM, or YYYY-MM-DD), written unquoted so a
    # full date stays a YAML date.
    if key == "date_published":
        return f"{key}: {value}"

    if isinstance(value, str):
        return f"{key}: {yaml_scalar(value)}"

    return f"{key}: {value}"


def fetch_metadata(qid: str, fields: list[str]) -> dict:
    """Fetch the named fields from Wikidata. The Q-ID itself needs no request."""
    log.debug("Fetching %s for %s", ", ".join(fields), qid)
    metadata = {"wikidata_qid": qid}
    remote = [field for field in fields if field != "wikidata_qid"]
    if remote:
        metadata |= read_book_fields(fetch_entity(qid), remote)
    log.debug("Fetched: %s", metadata)
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Update book front matter with Wikidata metadata.")
    parser.add_argument("file", help="Path to a _books/*.md file")
    parser.add_argument("--qid", help="Wikidata Q-ID (skips search)")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing fields instead of skipping",
    )
    parser.add_argument(
        "--only",
        help=f"Comma-separated fields to update: {','.join(MANAGED_FIELDS)}",
    )
    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Set logging level (default: WARNING)",
    )
    args = parser.parse_args()

    # Configure logging.
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(levelname)s: %(message)s",
    )
    # Also enable urllib3 logging at DEBUG to see retry/backoff.
    if args.log_level == "DEBUG":
        logging.getLogger("urllib3").setLevel(logging.DEBUG)

    # Validate --only fields.
    only_fields: set[str] | None = None
    if args.only:
        only_fields = set(args.only.split(","))
        invalid = only_fields - set(MANAGED_FIELDS)
        if invalid:
            log.error("Unknown fields: %s", ", ".join(invalid))
            log.error("Valid fields: %s", ", ".join(MANAGED_FIELDS))
            sys.exit(1)

    # Parse the file.
    log.debug("Parsing %s", args.file)
    path = Path(args.file)
    try:
        parts = split_front_matter(path.read_text(encoding="utf-8"))
        existing = parts.parse() if parts else {}
    except FRONT_MATTER_ERRORS as error:
        log.error("Front matter of %s is invalid; not writing: %s", args.file, error)
        sys.exit(1)
    if parts is None:
        log.error("%s has no front matter", args.file)
        sys.exit(1)
    log.debug("Existing keys: %s", list(existing))

    # Resolve Q-ID: --qid flag → front matter → search by title.
    existing_qid = existing.get("wikidata_qid")
    if args.qid:
        qid = resolve_qid(args.qid)
    elif existing_qid:
        qid = resolve_qid(existing_qid)
        log.info("Using wikidata_qid from front matter: %s", qid)
    elif only_fields:
        # Can't fetch specific fields without a Q-ID.
        log.error("No explicit wikidata_qid supplied for %s", args.file)
        sys.exit(1)
    else:
        title = str(existing.get("title") or "")
        if not title:
            log.error("No title in %s front matter", args.file)
            sys.exit(1)
        authors = existing.get("book_authors") or [""]
        author = authors if isinstance(authors, str) else str(authors[0])
        candidates = search_book_entity(title, author)
        print_entity_candidates(candidates)
        log.error("No Q-ID selected; rerun with --qid <Q-ID> after reviewing candidates")
        sys.exit(1)

    # Fetch only the fields that could be written.
    scope = [field for field in MANAGED_FIELDS if only_fields is None or field in only_fields]
    overwrite = args.force or only_fields is not None
    candidates = [field for field in scope if overwrite or field not in existing]
    metadata = fetch_metadata(qid, candidates) if candidates else {}

    # Never overwrite an existing value with null.
    fields_to_write = [f for f in candidates if metadata[f] is not None or f not in existing]
    if not fields_to_write:
        log.info("All fields already present. Nothing to do.")
        return

    # Build new YAML lines, filtering out empty results (e.g., awards with no data).
    new_lines = []
    fields_written = []
    for field in fields_to_write:
        formatted = format_field(field, metadata[field])
        if formatted:
            new_lines.append(formatted)
            fields_written.append(field)

    if not new_lines:
        empty_fields = [f for f in fields_to_write if not metadata[f]]
        log.info("Skipping: no data for %s", ", ".join(empty_fields))
        return

    try:
        updated = replace_fields(parts.text, fields_to_write, "\n".join(new_lines) + "\n")
    except FRONT_MATTER_ERRORS as error:
        log.error("Cannot edit the front matter of %s safely; not writing: %s", args.file, error)
        sys.exit(1)
    path.write_text(parts.with_text(updated), encoding="utf-8")

    # Summary.
    for field in fields_written:
        val = metadata[field]
        action = "updated" if field in existing else "added"
        if field == "same_as_urls" and val:
            log.warning("%s: %s (%d URLs)", action, field, len(val))
        elif field == "awards" and val:
            log.warning("%s: %s = %s", action, field, ", ".join(val))
        else:
            log.warning("%s: %s = %s", action, field, val)

    # Report skipped fields.
    for field in scope:
        if field in fields_written:
            continue
        if field not in candidates:
            log.info("skipped: %s (already set)", field)
        elif field in existing:
            log.info("skipped: %s (would overwrite with null)", field)
        else:
            log.info("skipped: %s (no data from Wikidata)", field)

    log.warning("Updated %s", args.file)


if __name__ == "__main__":
    main()
