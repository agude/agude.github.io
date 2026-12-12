"""Write ISBNs as hyphenated ISBN-13s."""

from __future__ import annotations

import isbnlib


def format_isbn(isbn: str) -> str:
    """Return an ISBN-10 or ISBN-13 as a hyphenated ISBN-13. Raises ValueError if it is invalid."""
    digits = isbnlib.to_isbn13(isbnlib.canonical(isbn))
    formatted = isbnlib.mask(digits) if digits else None
    if not formatted:
        raise ValueError(f"{isbn!r} is not a valid ISBN")
    return formatted
