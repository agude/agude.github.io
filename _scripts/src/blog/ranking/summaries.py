"""Turn the start of a review into plain text for the ranking tools."""

from __future__ import annotations

import re


def extract_paragraphs(body: str) -> tuple[str, str]:
    """Extract the first two non-capture paragraphs from the body.

    Skips {% capture %} blocks and blank lines.
    """
    paragraphs = []
    current = []

    for line in body.strip().split("\n"):
        stripped = line.strip()

        if stripped == "":
            if current:
                text = " ".join(current)
                # Skip capture blocks and comment blocks
                if not re.match(r"^\{%\s*(capture|comment)\b", text):
                    paragraphs.append(text)
                current = []
            continue

        current.append(stripped)

    # Don't forget last paragraph
    if current:
        text = " ".join(current)
        if not re.match(r"^\{%\s*(capture|comment)\b", text):
            paragraphs.append(text)

    raw = _clean_liquid(paragraphs[0]) if len(paragraphs) > 0 else ""
    extra = _clean_liquid(paragraphs[1]) if len(paragraphs) > 1 else ""
    return raw, extra


def _clean_liquid(text: str) -> str:
    """Strip Liquid tags and output variables, clean up whitespace."""
    # Strip {% ... %} tags
    text = re.sub(r"\{%.*?%\}", "", text)
    # Strip {{ ... }} output tags
    text = re.sub(r"\{\{.*?\}\}", "", text)
    # Strip HTML tags
    text = re.sub(r"<[^>]+>", "", text)
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    # Remove common leading boilerplate
    # ", by , is the Nth book in ."
    text = re.sub(r"^[,\s]+", "", text)
    text = re.sub(r"^by\s*,?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(
        r"^is the \w+( and final)? book in\s*[.\s]*",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"^is an? [^.]*by\s*[.\s]*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^is an? [^.]*\.\s*", "", text, flags=re.IGNORECASE)
    # Clean up residual leading punctuation
    text = re.sub(r"^[,.\s]+", "", text)
    # Capitalize first letter
    if text:
        text = text[0].upper() + text[1:]
    return text
