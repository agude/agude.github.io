#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Assemble a book review stub from the template and CLI arguments.

Reads _books/_template/book_template.md, replaces sentinel comments with
generated values, and writes the result. After running this script, call
update_book_metadata.py to enrich the front matter with Wikidata data.

Usage:
    uv run stub_book.py \
        --title "Ubik" \
        --author "Philip K. Dick" \
        --qid Q617357

    uv run stub_book.py \
        --title "The Honor of the Queen" \
        --author "David Weber" \
        --series "Honor Harrington" \
        --book-number 2 \
        --qid Q3400447
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

# `uv run` puts only this script's directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from yaml_text import yaml_scalar

_SCRIPT_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _SCRIPT_DIR.parent.parent  # _scripts/skills/ -> project root
TEMPLATE_PATH = _PROJECT_ROOT / "_books" / "_template" / "book_template.md"
_QID_PATTERN = re.compile(r"Q[1-9][0-9]*")
_SPACED_AMPERSAND = re.compile(r"\s&\s")


def wikidata_qid(value: str) -> str:
    """Validate a Wikidata item ID for --qid.

    Every book requires wikidata_qid: the site builds the book's Wikidata
    link from it and fails the build when it is missing or malformed.
    """
    if not _QID_PATTERN.fullmatch(value):
        raise argparse.ArgumentTypeError(
            f"{value!r} is not a Wikidata item ID (Q followed by a number, e.g. Q617357)"
        )
    return value


def slugify(title: str) -> str:
    """Convert title to snake_case filename, preserving unicode letters.

    The filename sets the review's URL (/books/:path/), so an "&" must not
    vanish. An "&" with whitespace on both sides becomes "and", matching
    make_pages.normalize_filename. Any other "&" ("S&N", "S &", "S && N",
    "S &amp; N") raises ValueError.
    """
    slug = _SPACED_AMPERSAND.sub(" and ", title.lower())
    if "&" in slug:
        raise ValueError(f"{title!r} has an '&' without whitespace on both sides.")
    slug = re.sub(r"[''']", "", slug)  # Remove apostrophes
    # Normalize unicode and replace non-letter/digit with underscore
    slug = unicodedata.normalize("NFC", slug)
    slug = re.sub(r"[^\w]+", "_", slug, flags=re.UNICODE)
    return slug.strip("_")


def ordinal(n: int) -> str:
    """Return ordinal string for a number (1st, 2nd, 3rd, etc.)."""
    # 11th/12th/13th break the digit rule.
    suffix = "th" if 11 <= n % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def number_word(n: int) -> str:
    """Return word for numbers 1-10, digits otherwise."""
    words = {
        1: "first",
        2: "second",
        3: "third",
        4: "fourth",
        5: "fifth",
        6: "sixth",
        7: "seventh",
        8: "eighth",
        9: "ninth",
        10: "tenth",
    }
    return words.get(n, ordinal(n))


def build_front_matter(
    *,
    title: str,
    author: str,
    series: str | None,
    book_number: int,
    qid: str,
) -> str:
    """Build YAML front matter content."""
    slug = slugify(title)
    today = date.today().isoformat()

    lines = [
        f"date: {today}",
        f"title: {yaml_scalar(title)}",
        f"book_authors: {yaml_scalar(author)}",
        f"series: {yaml_scalar(series)}" if series else "series: null",
        f"book_number: {book_number}",
        "is_anthology: false",
        "rating: null",
        f"image: /books/covers/{slug}.jpg",
        f"wikidata_qid: {yaml_scalar(qid)}",
    ]

    return "\n".join(lines)


def build_opening(
    *,
    series: str | None,
    book_number: int,
) -> str:
    """Build the opening paragraph with Liquid tags."""
    base = "{% book_link page.title %}, by {% author_link page.book_authors link=false %}"

    if series:
        if book_number > 1:
            return f"{base}, is the {number_word(book_number)} book in {{% series_text page.series link=false %}}."
        return f"{base}, is the first book in {{% series_text page.series link=false %}}."
    return f"{base}, is a standalone novel."


def build_template(
    *,
    front_matter: str,
    opening: str,
    is_series: bool,
) -> str:
    """Read the template and replace sentinel sections."""
    if not TEMPLATE_PATH.exists():
        print(f"Error: template not found at {TEMPLATE_PATH}", file=sys.stderr)
        sys.exit(1)

    text = TEMPLATE_PATH.read_text()

    # Replace sentinels
    text = text.replace("<!-- FRONT_MATTER -->", front_matter)
    text = text.replace("<!-- OPENING -->", opening)

    # Handle conditional series capture
    output_lines = []
    for line in text.splitlines():
        if "<!-- IF_SERIES -->" in line:
            if is_series:
                output_lines.append(line.replace("<!-- IF_SERIES -->", ""))
            # else: drop the line entirely
        else:
            output_lines.append(line)

    return "\n".join(output_lines)


def write_new_file(output_path: Path, content: str) -> None:
    """Write content only when the output path is not already occupied."""
    try:
        with output_path.open("x", encoding="utf-8") as output_file:
            output_file.write(content)
    except FileExistsError:
        print(f"Error: output path already exists: {output_path}", file=sys.stderr)
        raise SystemExit(1) from None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Assemble a book review stub from template and arguments.",
    )
    parser.add_argument(
        "--title",
        required=True,
        help="Book title",
    )
    parser.add_argument(
        "--author",
        required=True,
        help="Author name",
    )
    parser.add_argument(
        "--series",
        default=None,
        help="Series name (omit for standalone)",
    )
    parser.add_argument(
        "--book-number",
        type=int,
        default=1,
        help="Book number in series (default: 1)",
    )
    parser.add_argument(
        "--qid",
        required=True,
        type=wikidata_qid,
        help="Wikidata work Q-ID (required; the site builds the Wikidata link from it)",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Output path (default: _books/<slug>.md)",
    )

    args = parser.parse_args()

    try:
        slug = slugify(args.title)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    front_matter = build_front_matter(
        title=args.title,
        author=args.author,
        series=args.series,
        book_number=args.book_number,
        qid=args.qid,
    )

    opening = build_opening(
        series=args.series,
        book_number=args.book_number,
    )

    content = build_template(
        front_matter=front_matter,
        opening=opening,
        is_series=bool(args.series),
    )

    output_path = Path(args.output) if args.output else _PROJECT_ROOT / "_books" / f"{slug}.md"

    write_new_file(output_path, content)
    print(f"Wrote {output_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
