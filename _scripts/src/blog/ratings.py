"""What counts as a book rating."""

from __future__ import annotations


def parse_rating(value: object) -> int | None:
    """Return a front matter rating as 1 to 5, or None if it is not one.

    The site accepts a quoted rating, so this does too.
    """
    return int(str(value)) if str(value) in ("1", "2", "3", "4", "5") else None
