"""Wrap paragraphs of Markdown."""

from __future__ import annotations

import re
import textwrap

_WIDTH = 78


def wrap_first_paragraph(body: str) -> str:
    """Return Markdown with its first paragraph wrapped; everything else is unchanged."""
    match = re.match(r"((?:[ \t]*\r?\n)*)((?:.*\S.*(?:\n|\Z))+)", body)
    if match is None:
        return body
    blank_lines, paragraph = match.groups()
    text = " ".join(line.strip() for line in paragraph.splitlines())
    lines = textwrap.wrap(text, width=_WIDTH, break_long_words=False, break_on_hyphens=False)
    newline = "\r\n" if "\r\n" in body else "\n"
    wrapped = "".join(line + newline for line in lines)
    return blank_lines + wrapped + body[match.end() :]
