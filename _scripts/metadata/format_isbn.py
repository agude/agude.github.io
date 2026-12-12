#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["isbnlib", "PyYAML"]
# ///
"""Format ISBN values in book review front matter.

Reads _books/*.md files and rewrites each isbn field with correct
hyphenation using isbnlib. Handles ISBN-10, ISBN-13, missing hyphens,
and incorrect hyphens. Skips files with no isbn or isbn: null. Leaves a file
unchanged, and exits 1 after the others, if it cannot edit the file safely.

Usage:
    uv run format_isbn.py                           # all books
    uv run format_isbn.py _books/matter.md          # single file
    uv run format_isbn.py '_books/hyperion/*.md'    # glob pattern
    uv run format_isbn.py --dry-run                 # preview changes
"""

from __future__ import annotations

import argparse
import glob
import sys
from pathlib import Path

import isbnlib
import yaml

# `uv run` puts only this script's directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from front_matter import FRONT_MATTER_ERRORS, parse_yaml_mapping, split_front_matter

NULL_TAG = "tag:yaml.org,2002:null"


class UnsupportedFieldError(ValueError):
    """The isbn field is written in a way this script cannot edit safely."""


def format_isbn(raw: str) -> str | None:
    """Return a properly hyphenated ISBN-13, or None if invalid.

    Accepts ISBN-10 or ISBN-13 with or without hyphens. ISBN-10 values
    are converted to ISBN-13 before formatting.
    """
    canonical = isbnlib.canonical(raw)
    if not canonical:
        return None

    if len(canonical) == 10:
        canonical = isbnlib.to_isbn13(canonical)
        if not canonical:
            return None

    formatted = isbnlib.mask(canonical)
    if not formatted:
        return None

    return formatted


def find_isbn(text: str) -> yaml.ScalarNode | None:
    """Return the YAML node of the isbn value, or None if it is absent or null.

    A node holds the value as it is written. YAML 1.1 would turn an unquoted
    0306406152 into an octal int and lose the digits.
    """
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    nodes = [value for key, value in root.value if key.value == "isbn"] if root else []
    if len(nodes) > 1:
        raise UnsupportedFieldError("there is more than one isbn field")
    if not nodes or nodes[0].tag == NULL_TAG:
        return None
    node = nodes[0]
    if not isinstance(node, yaml.ScalarNode) or node.start_mark.line != node.end_mark.line:
        raise UnsupportedFieldError("the isbn field is not a value on one line")
    return node


def process_file(path: str, dry_run: bool) -> bool:
    """Format the isbn field in a single file. Returns True if changed.

    Replaces only the digits, so quotes, spacing, and comments stay. Raises
    OSError or one of FRONT_MATTER_ERRORS, leaving the file unchanged, if it
    cannot read the file or edit the field safely.
    """
    parts = split_front_matter(Path(path).read_text(encoding="utf-8"))
    if parts is None:
        return False
    fields = parts.parse()
    node = find_isbn(parts.text)
    if node is None:
        return False

    formatted = format_isbn(node.value)
    if formatted is None:
        print(f"  WARNING: invalid ISBN {node.value!r} in {path}", file=sys.stderr)
        return False
    if formatted == node.value:
        return False

    quote = node.style or ""
    start, end = node.start_mark.index, node.end_mark.index
    new_text = f"{parts.text[:start]}{quote}{formatted}{quote}{parts.text[end:]}"
    if parse_yaml_mapping(new_text) != fields | {"isbn": formatted}:
        raise UnsupportedFieldError("formatting the isbn would change another field")

    if not dry_run:
        Path(path).write_text(parts.with_text(new_text), encoding="utf-8")
    print(f"  {path}: isbn: {node.value} -> isbn: {formatted}")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Format ISBNs in book front matter.")
    parser.add_argument("files", nargs="*", help="Paths to _books/*.md files (default: all)")
    parser.add_argument("--dry-run", action="store_true", help="Show changes without writing")
    args = parser.parse_args()

    if args.files:
        paths = sorted(p for pattern in args.files for p in glob.glob(pattern, recursive=True))
    else:
        found = glob.glob("_books/**/*.md", recursive=True)
        # The template for new reviews has a placeholder for its front matter.
        paths = sorted(path for path in found if "_template" not in Path(path).parts)

    changed = 0
    failed = 0
    for path in paths:
        try:
            changed += process_file(path, args.dry_run)
        except (OSError, *FRONT_MATTER_ERRORS) as error:
            print(f"  ERROR: {path} was not changed: {error}", file=sys.stderr)
            failed += 1

    label = "would change" if args.dry_run else "changed"
    print(f"\n{changed}/{len(paths)} files {label}.")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
