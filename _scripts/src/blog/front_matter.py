"""Read the YAML front matter of a Markdown file, and put edited text back.

Every tool that reads or rewrites front matter uses this module, so they all
agree with Jekyll about where the block ends.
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


_NULL_TAG = "tag:yaml.org,2002:null"


def find_scalar(text: str, field: str) -> yaml.ScalarNode | None:
    """Return the YAML node of a top-level value, or None if it is absent or null.

    The node holds the value as it is written. Parsing would turn an unquoted
    0306406152 into an octal int and lose the digits. Raises ValueError if the
    field appears twice or is not a value on one line.
    """
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    nodes = [value for key, value in root.value if key.value == field] if root else []
    if len(nodes) > 1:
        raise ValueError(f"there is more than one {field} field")
    if not nodes or nodes[0].tag == _NULL_TAG:
        return None
    node = nodes[0]
    if not isinstance(node, yaml.ScalarNode) or node.start_mark.line != node.end_mark.line:
        raise ValueError(f"the {field} field is not a value on one line")
    return node


def replace_scalar(text: str, field: str, value: str) -> str:
    """Return front matter text with a new value for a field that has one.

    Only the value changes, so its quotes, spacing, and comments stay. `value`
    must need no quotes. Raises one of FRONT_MATTER_ERRORS if the field has no
    value, or if it cannot be replaced safely.
    """
    node = find_scalar(text, field)
    if node is None:
        raise ValueError(f"there is no {field}")
    quote = node.style or ""
    start, end = node.start_mark.index, node.end_mark.index
    edited = f"{text[:start]}{quote}{value}{quote}{text[end:]}"
    # Composing the result also fails if another field used an anchor on the old value.
    if find_scalar(edited, field).value != value:
        raise ValueError(f"the {field} cannot be replaced safely")
    return edited
