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

# What reading a file's front matter can raise. yaml.YAMLError is not a ValueError.
FRONT_MATTER_ERRORS = (ValueError, yaml.YAMLError)


def parse_yaml_mapping(text: str) -> dict:
    """Return YAML text as a mapping; `{}` if it has no fields.

    Raises yaml.YAMLError if it is not valid YAML, and ValueError if it is
    not a mapping.
    """
    parsed = yaml.safe_load(text)
    if parsed is None:
        return {}
    if not isinstance(parsed, dict):
        raise ValueError(f"front matter is not a YAML mapping (got {type(parsed).__name__})")
    return parsed


class FrontMatter(NamedTuple):
    """A file's parts. Joined in order, they are the file, byte for byte."""

    opening: str
    text: str  # the YAML, with its final newline; empty for an empty block
    closing: str
    body: str

    def parse(self) -> dict:
        """Return the YAML as a mapping. Raises as parse_yaml_mapping does."""
        return parse_yaml_mapping(self.text)

    def with_text(self, text: str) -> str:
        """Return the whole file with `text` as its YAML."""
        if text and not text.endswith("\n"):
            text += "\n"
        return self.opening + text + self.closing + self.body

    def with_body(self, body: str) -> str:
        """Return the whole file with `body` after its front matter."""
        return self.opening + self.text + self.closing + body


def split_front_matter(content: str) -> FrontMatter | None:
    """Split a file into its parts, or return None if it has no front matter.

    Raises ValueError if the file opens a block and never closes it.
    """
    match = _FRONT_MATTER_RE.match(content)
    if match is None:
        if _OPENING_RE.match(content):
            raise ValueError("front matter has no closing --- line")
        return None
    opening, text, closing = match.groups(default="")
    return FrontMatter(opening, text, closing, content[match.end() :])


def parse_front_matter(content: str) -> dict:
    """Return a file's front matter as a mapping; `{}` if it is absent or empty.

    For callers that only read. Raises one of FRONT_MATTER_ERRORS if the block
    is unclosed, invalid, or not a mapping.
    """
    parts = split_front_matter(content)
    return {} if parts is None else parts.parse()
