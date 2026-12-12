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
_FRONT_MATTER_RE = re.compile(
    r"\A(---[ \t]*\r?\n)(.*?\n)??((?:---|\.\.\.)[ \t]*(?:\r?\n|\Z))", re.DOTALL
)
_OPENING_RE = re.compile(r"\A---[ \t]*(?:\r?\n|\Z)")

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


def has_comment(text: str) -> bool:
    """Return whether YAML text has a comment: a `#` that is outside every token."""
    position = 0
    for token in yaml.scan(text):
        if "#" in text[position : token.start_mark.index]:
            return True
        position = max(position, token.end_mark.index)
    return False


class FrontMatter(NamedTuple):
    """A file's parts. Joined in order, they are the file, byte for byte."""

    opening: str
    text: str  # the YAML, with its final newline; empty for an empty block
    closing: str
    body: str

    def parse(self) -> dict:
        """Return the YAML as a mapping. Raises as parse_yaml_mapping does."""
        return parse_yaml_mapping(self.text)

    @property
    def newline(self) -> str:
        """Return the line ending that the front matter uses."""
        return "\r\n" if self.opening.endswith("\r\n") else "\n"

    def scalar(self, field: str) -> str | None:
        """Return a top-level value as it is written, without its quotes.

        Parsing would turn an unquoted 0306406152 into an octal int and lose the
        digits. Returns None if the field is absent or null. Raises one of
        FRONT_MATTER_ERRORS if the front matter is invalid, or if the value is
        not a plain or quoted scalar on one line.
        """
        node = _find_scalar(self.text, field)
        return None if node is None else node.value

    def with_scalar(self, field: str, value: str) -> str:
        """Return the whole file with another value for a field that has one.

        Only the value changes, so its quotes, spacing, and comments stay. Raises
        as `scalar` does, and ValueError if the field has no value or if `value`
        would need other quotes.
        """
        node = _find_scalar(self.text, field)
        if node is None:
            raise ValueError(f"there is no {field}")
        quote = node.style or ""
        start, end = node.start_mark.index, node.end_mark.index
        text = f"{self.text[:start]}{quote}{value}{quote}{self.text[end:]}"
        edited = self._replace(text=text)
        if edited.parse() | {field: None} != self.parse() | {field: None} or (
            edited.scalar(field) != value
        ):
            raise ValueError(f"the {field} cannot be replaced safely")
        return edited.with_text(text)

    def with_text(self, text: str) -> str:
        """Return the whole file with `text` as its YAML."""
        if text and not text.endswith("\n"):
            text += self.newline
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


def _find_scalar(text: str, field: str) -> yaml.ScalarNode | None:
    """Return the YAML node of a top-level value, or None if it is absent or null.

    Only a node knows where the value is, and how it is written.
    """
    parse_yaml_mapping(text)  # yaml.compose accepts more than valid front matter.
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    pairs = [(key, value) for key, value in root.value if key.value == field] if root else []
    if len(pairs) > 1:
        raise ValueError(f"there is more than one {field} field")
    if not pairs or pairs[0][1].tag == _NULL_TAG:
        return None
    key, node = pairs[0]
    if not isinstance(node, yaml.ScalarNode) or node.start_mark.line != node.end_mark.line:
        raise ValueError(f"the {field} field is not a value on one line")
    # The node of an alias is the value that it points to, further up. The node
    # of a value with an anchor or a tag starts there, not at the value.
    written = text[node.start_mark.index : node.end_mark.index]
    is_alias = node.start_mark.index < key.end_mark.index
    if is_alias or not written.startswith(node.style or node.value):
        raise ValueError(f"the {field} field has an anchor, an alias, or a tag")
    return node
