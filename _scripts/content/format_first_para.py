#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["PyYAML"]
# ///
"""Re-wrap the first paragraph of a Markdown file to 78 columns.

Example: _books/some_book.md
"""

import glob
import re
import sys
import textwrap
from pathlib import Path

# `uv run` puts only this script's directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from front_matter import split_front_matter


def wrap_paragraph(para_lines):
    text = " ".join(para_lines)
    return textwrap.fill(text, width=78, break_long_words=False, break_on_hyphens=False)


def wrap_first_paragraph(body):
    """Return `body` with its first paragraph wrapped; everything else is unchanged."""
    match = re.match(r"((?:[ \t]*\n)*)((?:.*\S.*(?:\n|\Z))+)", body)
    if match is None:
        return body
    blank_lines, paragraph = match.groups()
    lines = [line.strip() for line in paragraph.splitlines()]
    return blank_lines + wrap_paragraph(lines) + "\n" + body[match.end() :]


def format_first_paragraph(filepath):
    """Wrap the first paragraph after the front matter. Leave a file without one alone.

    Raises OSError if the file cannot be read, and ValueError if its front
    matter is never closed.
    """
    filepath = Path(filepath)
    parts = split_front_matter(filepath.read_text(encoding="utf-8"))
    if parts is None:
        print(f"Skipping {filepath} (no front matter)")
        return
    filepath.write_text(parts.with_body(wrap_first_paragraph(parts.body)), encoding="utf-8")


def main():
    if len(sys.argv) < 2:
        print("Usage: python format_first_para.py <file1.md> [file2.md] [*.md]")
        sys.exit(1)

    files_to_process = []
    for arg in sys.argv[1:]:
        if "*" in arg or "?" in arg:
            files_to_process.extend(glob.glob(arg, recursive=True))
        else:
            files_to_process.append(arg)

    if not files_to_process:
        print("No files found matching the provided arguments.")
        sys.exit(1)

    failed = False
    for filepath in files_to_process:
        print(f"Processing: {filepath}")
        try:
            format_first_paragraph(filepath)
        except (OSError, ValueError) as error:
            print(f"Error: {filepath}: {error}", file=sys.stderr)
            failed = True

    if failed:
        sys.exit(1)
    print("Done!")


if __name__ == "__main__":
    main()
