#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Update a book review file's front matter with Wikidata metadata.

Example: ../../_books/matter.md

Reads a _books/*.md file and writes work-level research metadata plus
optional, explicitly selected edition metadata into its YAML front matter.
The existing wikidata_qid is a work/research key. ISBN, date_published, and
same_as_urls are fetched only from an explicit --edition-qid.

By default, only adds missing fields. Use --force to overwrite all, or
--only to refresh specific fields. Never overwrites existing values with
null (protects manually curated data).

Usage:
    uv run update_book_metadata.py _books/matter.md
    uv run update_book_metadata.py _books/matter.md --qid Q302026
    uv run update_book_metadata.py _books/matter.md --edition-qid Q123456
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

from fetch_book_metadata import EDITION_PROPERTY_MAP
from wikidata_utils import (
    EntityCandidate,
    extract_same_as_urls,
    fetch_awards,
    fetch_entity,
    get_claim_strings,
    get_claim_time,
    print_entity_candidates,
    resolve_qid,
    search_entity,
    yaml_quoted,
)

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

# Regex to match a managed field and any indented continuation lines
# (e.g. same_as_urls list items).
_MANAGED_RE = re.compile(
    r"^(?:" + "|".join(MANAGED_FIELDS) + r"):.*(?:\n  - .*)*",
    re.MULTILINE,
)


def extract_front_matter_keys(front_matter: str) -> dict[str, str]:
    """Extract top-level key: value pairs from front matter text.

    Returns a dict mapping key names to their scalar string values.
    List values and complex structures are not parsed; only presence
    of the key matters for most uses. For scalar values we strip
    surrounding quotes.
    """
    result: dict[str, str] = {}
    for match in re.finditer(r"^(\w+):\s*(.*)$", front_matter, re.MULTILINE):
        key = match.group(1)
        val = match.group(2).strip()
        # Strip quotes.
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
            val = val[1:-1]
        result[key] = val
    return result


def is_missing_field(existing: dict[str, str], field: str) -> bool:
    """Treat YAML nulls as missing without mistaking populated lists for nulls."""
    if field not in existing:
        return True

    value = existing[field].strip()
    if value.casefold() == "null" or value == "~":
        return True

    return not value and field not in {"awards", "same_as_urls"}


def parse_file(path: str) -> tuple[str, str, str]:
    """Split a Jekyll file into (front_matter_text, closing_marker, body).

    Returns the front matter content (between the --- markers, not including
    the markers themselves), the closing --- line, and everything after it.
    """
    with Path(path).open(encoding="utf-8") as f:
        content = f.read()

    if not content.startswith("---\n"):
        log.error("%s does not start with ---", path)
        sys.exit(1)

    end = content.index("\n---", 4)
    front_matter = content[4 : end + 1]  # includes trailing newline
    body = content[end + 5 :]  # skip past \n---\n
    return front_matter, "---\n", body


def strip_managed_fields(front_matter: str) -> str:
    """Remove lines for managed fields from front matter text."""
    result = _MANAGED_RE.sub("", front_matter)
    # Clean up any resulting double blank lines.
    while "\n\n\n" in result:
        result = result.replace("\n\n\n", "\n\n")
    return result


def _strip_field(front_matter: str, field: str) -> str:
    """Remove a single field (and any indented continuation) from front matter."""
    pattern = re.compile(rf"^{field}:.*(?:\n  - .*)*\n?", re.MULTILINE)
    result = pattern.sub("", front_matter)
    # Collapse any double newlines left behind.
    while "\n\n" in result:
        result = result.replace("\n\n", "\n")
    return result


def format_field(key: str, value) -> str:
    """Format a single field as YAML text."""
    if key == "awards":
        if not value:
            return ""
        lines = [f"{key}:"]
        for award in value:
            lines.append(f"  - {award}")
        return "\n".join(lines)

    if value is None:
        return f"{key}: null"

    if key == "same_as_urls":
        lines = [f"{key}:"]
        for url in value:
            lines.append(f"  - {yaml_quoted(url)}")
        return "\n".join(lines)

    if isinstance(value, str):
        return f"{key}: {yaml_quoted(value)}"

    return f"{key}: {value}"


def fetch_metadata(qid: str, edition_qid: str | None = None) -> dict:
    """Fetch work metadata and edition claims only for an explicit edition Q-ID."""
    log.debug("Fetching metadata for %s", qid)
    # Awards describe the research work and remain attached to the work Q-ID.
    awards = fetch_awards(qid)

    # Edition claims must come from a version the operator explicitly selected.
    isbn = date_published = None
    urls = []
    if edition_qid:
        edition = fetch_entity(edition_qid)
        isbn_list = get_claim_strings(edition, "P212") or get_claim_strings(edition, "P957")
        isbn = isbn_list[0] if isbn_list else None
        date_published = get_claim_time(edition, "P577")
        urls = extract_same_as_urls(edition, edition_qid, EDITION_PROPERTY_MAP)

    log.debug(
        "Fetched: isbn=%s date=%s awards=%s urls=%d",
        isbn,
        date_published,
        awards,
        len(urls) if urls else 0,
    )

    return {
        "wikidata_qid": qid,
        "isbn": isbn,
        "date_published": date_published,
        "awards": awards if awards else None,
        "same_as_urls": urls if urls else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Update book front matter with Wikidata metadata.")
    parser.add_argument("file", help="Path to a _books/*.md file")
    parser.add_argument("--qid", help="Work/research Wikidata Q-ID (skips search)")
    parser.add_argument(
        "--edition-qid",
        help="Explicit Wikidata Q-ID for the reviewed edition/version; enables ISBN, date, and sameAs fetching",
    )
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
    front_matter, closing, body = parse_file(args.file)
    existing = extract_front_matter_keys(front_matter)
    log.debug("Existing keys: %s", list(existing.keys()))

    # Resolve the work/research Q-ID: --qid flag → front matter → search by title.
    existing_qid = existing.get("wikidata_qid")
    if args.qid:
        qid = resolve_qid(args.qid)
    elif existing_qid and existing_qid != "null":
        qid = resolve_qid(existing_qid)
        log.info("Using wikidata_qid from front matter: %s", qid)
    elif only_fields:
        # Can't fetch specific fields without a Q-ID.
        log.error("No explicit wikidata_qid supplied for %s", args.file)
        sys.exit(1)
    else:
        title = existing.get("title", "")
        if not title:
            log.error("No title in %s front matter", args.file)
            sys.exit(1)
        author = existing.get("book_authors", "")
        candidates = search_book_entity(title, author)
        print_entity_candidates(candidates)
        log.error("No Q-ID selected; rerun with --qid <Q-ID> after reviewing candidates")
        sys.exit(1)

    # Never interpret the work/research Q-ID as an edition identifier.
    edition_qid = resolve_qid(args.edition_qid) if args.edition_qid else None
    metadata = fetch_metadata(qid, edition_qid)

    # Determine which fields to write.
    if args.force or only_fields:
        candidates = list(only_fields) if only_fields else list(MANAGED_FIELDS)
        # Never overwrite existing non-null values with null.
        fields_to_write = [f for f in candidates if metadata[f] is not None]
    else:
        fields_to_write = [
            f for f in MANAGED_FIELDS if is_missing_field(existing, f) and metadata[f] is not None
        ]

    for field in fields_to_write:
        if field in existing:
            front_matter = _strip_field(front_matter, field)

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

    # Ensure front matter ends with exactly one newline before we append.
    front_matter = front_matter.rstrip("\n") + "\n"

    # Assemble and write.
    updated_front_matter = front_matter + "\n".join(new_lines) + "\n"
    output = "---\n" + updated_front_matter + closing + body

    with Path(args.file).open("w", encoding="utf-8") as f:
        f.write(output)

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
    scope = set(only_fields) if only_fields else set(MANAGED_FIELDS)
    for field in MANAGED_FIELDS:
        if field in fields_written:
            continue
        if field not in scope:
            continue  # Not requested via --only.
        if field in existing and metadata[field] is None:
            log.info("skipped: %s (would overwrite with null)", field)
        elif field in existing:
            log.info("skipped: %s (already set)", field)
        elif not metadata[field]:
            log.info("skipped: %s (no data from Wikidata)", field)

    log.warning("Updated %s", args.file)


if __name__ == "__main__":
    main()
