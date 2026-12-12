# not-a-script
"""Read the YAML front matter of a Markdown file, and put edited text back.

Every script that reads or rewrites front matter uses this module, so they all
agree with Jekyll about where the block ends. CLIs outside this directory
import it after adding it to sys.path, because `uv run` puts only the script's
own directory on the path.
"""

from __future__ import annotations

import re
from typing import NamedTuple

import yaml

# As in Jekyll::Document::YAML_FRONT_MATTER_REGEXP, the first line is `---`, and
# the next line that is exactly `---` or `...` closes the block. Trailing spaces
# are allowed. So `---` inside a value, an indented `---` in a block scalar, and
# `----` do not close it. The text group is lazy (`??`) so an empty block closes
# at once instead of running on to a later `---` line in the body.
_FRONT_MATTER_RE = re.compile(r"\A(---[ \t]*\n)(.*?\n)??((?:---|\.\.\.)[ \t]*(?:\n|\Z))", re.DOTALL)
_OPENING_RE = re.compile(r"\A---[ \t]*(?:\n|\Z)")


class FrontMatter(NamedTuple):
    """A file's parts. Joined in order, they are the file, byte for byte."""

    opening: str
    text: str  # the YAML, with its final newline; empty for an empty block
    closing: str
    body: str

    def with_text(self, text: str) -> str:
        """Return the whole file with `text` as its YAML."""
        if text and not text.endswith("\n"):
            text += "\n"
        return self.opening + text + self.closing + self.body


def split_front_matter(content: str) -> FrontMatter | None:
    """Split a file into its parts, or return None if it has no front matter block."""
    match = _FRONT_MATTER_RE.match(content)
    if match is None:
        return None
    opening, text, closing = match.groups(default="")
    return FrontMatter(opening, text, closing, content[match.end() :])


def parse_front_matter(content: str) -> dict:
    """Return the front matter as a mapping; `{}` if it is absent or empty.

    Raises ValueError if the block is never closed or is not a mapping, and
    yaml.YAMLError if it is not valid YAML.
    """
    parts = split_front_matter(content)
    if parts is None:
        if _OPENING_RE.match(content):
            raise ValueError("front matter has no closing --- line")
        return {}
    parsed = yaml.safe_load(parts.text)
    if parsed is None:
        return {}
    if not isinstance(parsed, dict):
        raise ValueError(f"front matter is not a YAML mapping (got {type(parsed).__name__})")
    return parsed
