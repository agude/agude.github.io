"""Find and remove Liquid capture blocks whose variable is never used."""

from __future__ import annotations

import re
from collections.abc import Iterable

# A whole capture block, with or without whitespace control. Group 1 is the
# variable name and group 2 the body. The body match is non-greedy, so for
# nested blocks it ends at the inner `endcapture`; see _capture_blocks.
_CAPTURE_RE = re.compile(
    r"{%-?\s*capture\s+([A-Za-z0-9_]+)\s*-?%}(.*?){%-?\s*endcapture\s*-?%}", re.DOTALL
)

# Any Liquid output or tag region: {{ ... }}, {%- ... -%}, and so on.
_LIQUID_REGION_RE = re.compile(r"{{.*?}}|{%.*?%}", re.DOTALL)

# A region's delimiters, with their whitespace-control hyphens.
_DELIMITER_RE = re.compile(r"\A(?:{{|{%)-?|-?(?:}}|%})\Z")

# A capture's opening tag. In a region it defines its variable, which is not
# a use; in a capture body it marks a nested block.
_CAPTURE_OPEN_RE = re.compile(r"{%-?\s*capture\b")

_IDENTIFIER_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*")


class NestedCaptureError(ValueError):
    """A capture block contains another capture block."""


def _used_identifiers(content: str) -> set[str]:
    """Return every identifier that appears in a Liquid region of `content`.

    Capture opening tags are skipped, so defining a variable never counts
    as using it. Prose outside Liquid regions is ignored. Delimiters are
    stripped first, so the hyphen in `{{x-}}` is whitespace control and not
    part of the name, while `x-y` stays one identifier.
    """
    identifiers = set()
    for region in _LIQUID_REGION_RE.finditer(content):
        text = region.group(0)
        if _CAPTURE_OPEN_RE.match(text):
            continue
        identifiers.update(_IDENTIFIER_RE.findall(_DELIMITER_RE.sub("", text)))
    return identifiers


def _capture_blocks(content: str) -> list[re.Match]:
    """Return the match for every capture block in `content`.

    Raises:
        NestedCaptureError: a block's body opens another capture. The
            non-greedy match pairs the outer opening tag with the inner
            closing tag, so the spans it reports would be wrong.
    """
    blocks = list(_CAPTURE_RE.finditer(content))
    for block in blocks:
        if _CAPTURE_OPEN_RE.search(block.group(2)):
            line = content.count("\n", 0, block.start()) + 1
            raise NestedCaptureError(
                f"capture '{block.group(1)}' on line {line} contains a nested capture block"
            )
    return blocks


def find_unused_captures(content: str) -> list[tuple[str, re.Match]]:
    """
    Finds all capture blocks whose variable is never read.

    A variable is read if its name appears as an identifier in any Liquid
    output or tag region, including inside other capture bodies.

    Returns:
        A list of (variable_name, full_match_object) tuples for unused captures.

    Raises:
        NestedCaptureError: the content has nested capture blocks.
    """
    used = _used_identifiers(content)
    return [
        (match.group(1), match) for match in _capture_blocks(content) if match.group(1) not in used
    ]


def remove_blocks(content: str, matches: Iterable[re.Match]) -> str:
    """Return `content` without the matched blocks and each block's newline.

    When removing a group of blocks leaves a blank line directly after
    another blank line, the extra blank line is dropped too. Only these
    gaps change: blank-line runs elsewhere in the file are kept as written.
    """
    output = ""
    position = 0
    for match in sorted(matches, key=lambda m: m.start()):
        output += content[position : match.start()]
        position = match.end()
        position = _after_newline(content, position)
        if output.endswith(("\n\n", "\n\r\n")):
            position = _after_newline(content, position)
    return output + content[position:]


def _after_newline(content: str, position: int) -> int:
    """Return the position after the line ending at `position`, if there is one."""
    newline = re.compile(r"\r?\n").match(content, position)
    return newline.end() if newline else position
