#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Fetch book metadata from Wikidata for book review front matter.

Example: Q302026

Given a Wikidata Q-ID or a book title, queries the Wikidata API and
extracts wikidata_qid, isbn, date_published, and same_as_urls suitable for
book front matter. same_as_urls omits the Wikidata URL: the site builds it
from wikidata_qid.

Usage:
    # By Q-ID (preferred, unambiguous):
    uv run fetch_book_metadata.py Q302026

    # By title (prints candidates for explicit Q-ID selection):
    uv run fetch_book_metadata.py "Hyperion"
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from book_metadata import read_book_fields
from wikidata_utils import (
    fetch_entity,
    is_qid,
    print_entity_candidates,
    resolve_qid,
    search_entity,
)

# `uv run` puts only this script's directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from yaml_text import yaml_scalar


def format_yaml(
    qid: str,
    isbn: str | None,
    date_published: str | None,
    urls: list[str] | None,
    title: str,
) -> str:
    """Format extracted data as YAML front matter fields."""
    lines = [f"# {title}", f"wikidata_qid: {yaml_scalar(qid)}"]

    if isbn:
        lines.append(f"isbn: {yaml_scalar(isbn)}")

    if date_published:
        # A Wikidata date (YYYY, YYYY-MM, or YYYY-MM-DD), written unquoted
        # so a full date stays a YAML date.
        lines.append(f"date_published: {date_published}")

    if urls:
        lines.append("same_as_urls:")
        for url in urls:
            lines.append(f"  - {yaml_scalar(url)}")

    return "\n".join(lines)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if len(sys.argv) < 2:
        print("Usage: uv run fetch_book_metadata.py <Q-ID or book title>", file=sys.stderr)
        sys.exit(1)

    arg = " ".join(sys.argv[1:])
    if not is_qid(arg):
        print_entity_candidates(search_entity(arg))
        return

    qid = resolve_qid(arg)

    entity = fetch_entity(qid)
    title = entity.get("labels", {}).get("en", {}).get("value", "")

    fields = read_book_fields(entity, ("isbn", "date_published", "same_as_urls"))
    print(format_yaml(qid, fields["isbn"], fields["date_published"], fields["same_as_urls"], title))


if __name__ == "__main__":
    main()
