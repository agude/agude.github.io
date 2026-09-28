#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Fetch book edition metadata from Wikidata for review front matter.

Example: Q302026

The positional Q-ID is a work/research key. Edition-specific claims are
returned only when an edition Q-ID is explicitly supplied with --edition-qid.
The operator must verify that the selected entity represents the reviewed
edition or version; Wikidata entity types do not reliably distinguish these.

Usage:
    # Search for a work or inspect a work-level research entity:
    uv run fetch_book_metadata.py Q302026

    # Fetch claims from an explicitly selected edition/version:
    uv run fetch_book_metadata.py Q302026 --edition-qid Q123456

    # By title (prints candidates for explicit Q-ID selection):
    uv run fetch_book_metadata.py "Hyperion"
"""

from __future__ import annotations

import argparse
import sys

from wikidata_utils import (
    extract_same_as_urls,
    fetch_entity,
    get_claim_strings,
    get_claim_time,
    is_qid,
    print_entity_candidates,
    resolve_qid,
    search_entity,
    yaml_quoted,
)

# Work-catalog identifiers are intentionally excluded. The shared extractor
# still emits the explicitly verified Wikidata entity and its sitelink.
EDITION_PROPERTY_MAP: list[tuple[str, str, str | None]] = []


def format_yaml(
    isbn: str | None,
    date_published: str | None,
    urls: list[str],
    title: str,
) -> str:
    """Format extracted data as YAML front matter fields."""
    lines = [f"# {title}"]

    if isbn:
        lines.append(f"isbn: {yaml_quoted(isbn)}")

    if date_published:
        lines.append(f"date_published: {yaml_quoted(date_published)}")

    if urls:
        lines.append("same_as_urls:")
        for url in urls:
            lines.append(f"  - {yaml_quoted(url)}")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch verified book edition metadata.")
    parser.add_argument("query", nargs="+", help="Work Q-ID or title")
    parser.add_argument(
        "--edition-qid",
        help="Explicit Wikidata Q-ID for the reviewed edition/version",
    )
    args = parser.parse_args()
    arg = " ".join(args.query)
    if not is_qid(arg):
        print_entity_candidates(search_entity(arg))
        return

    work_qid = resolve_qid(arg)
    work = fetch_entity(work_qid)
    title = work.get("labels", {}).get("en", {}).get("value", "")

    if args.edition_qid:
        edition_qid = resolve_qid(args.edition_qid)
        entity = fetch_entity(edition_qid)
        title = entity.get("labels", {}).get("en", {}).get("value", "") or title
        isbn_list = get_claim_strings(entity, "P212") or get_claim_strings(entity, "P957")
        isbn = isbn_list[0] if isbn_list else None
        date_published = get_claim_time(entity, "P577")
        urls = extract_same_as_urls(entity, edition_qid, EDITION_PROPERTY_MAP)
    else:
        print(
            "No edition metadata fetched. Supply --edition-qid after verifying the reviewed version.",
            file=sys.stderr,
        )
        isbn = date_published = None
        urls = []

    print(format_yaml(isbn, date_published, urls, title))


if __name__ == "__main__":
    main()
