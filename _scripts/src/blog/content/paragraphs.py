"""Wrap paragraphs of Markdown."""

from __future__ import annotations

import re
import textwrap

_WIDTH = 78


def wrap_first_paragraph(body: str) -> str:
    """Return Markdown with its first paragraph wrapped; everything else is unchanged."""
    match = re.match(r"((?:[ \t]*\n)*)((?:.*\S.*(?:\n|\Z))+)", body)
    if match is None:
        return body
    blank_lines, paragraph = match.groups()
    text = " ".join(line.strip() for line in paragraph.splitlines())
    wrapped = textwrap.fill(text, width=_WIDTH, break_long_words=False, break_on_hyphens=False)
    return f"{blank_lines}{wrapped}\n{body[match.end() :]}"
