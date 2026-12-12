# not-a-script
"""Read a book's metadata from its Wikidata entity.

Shared by fetch_book_metadata.py, which prints the fields, and
update_book_metadata.py, which writes them to a review.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable

from wikidata_utils import (
    extract_same_as_urls,
    fetch_awards,
    get_claim_strings,
    get_claim_time,
    get_earliest_edition_isbn,
)

log = logging.getLogger(__name__)

# Wikidata properties that map to useful book URLs.
# Labels are the properties' Wikidata labels. Tests pin each ID to its
# Wikidata formatter URL; check a new ID's label before adding it.
BOOK_PROPERTY_MAP: list[tuple[str, str, str | None]] = [
    ("P856", "official website", None),
    ("P8383", "Goodreads work ID", "https://www.goodreads.com/work/editions/{value}"),
    ("P648", "Open Library ID", "https://openlibrary.org/works/{value}"),
    ("P1274", "ISFDB title ID", "https://www.isfdb.org/cgi-bin/title.cgi?{value}"),
    ("P1417", "Britannica Online ID", "https://www.britannica.com/{value}"),
    ("P1085", "LibraryThing work ID", "https://www.librarything.com/work/{value}"),
    ("P2671", "Google Knowledge Graph ID", "https://www.google.com/search?kgmid={value}"),
    ("P646", "Freebase ID", "https://www.google.com/search?kgmid={value}"),
]


def read_isbn(entity: dict) -> str | None:
    """Return the work's ISBN-13, else its ISBN-10, else its earliest edition's ISBN.

    Old books only have an ISBN-10.
    """
    for property_id in ("P212", "P957"):
        isbns = get_claim_strings(entity, property_id)
        if isbns:
            return isbns[0]
    log.info("No ISBN on work entity, querying editions...")
    return get_earliest_edition_isbn(entity)


def read_publication_date(entity: dict) -> str | None:
    return get_claim_time(entity, "P577")


def read_same_as_urls(entity: dict) -> list[str]:
    return extract_same_as_urls(entity, BOOK_PROPERTY_MAP)


# Front matter field -> how to read it. The ISBN and the awards can each send
# more requests, so callers name the fields they need.
READERS = {
    "isbn": read_isbn,
    "date_published": read_publication_date,
    "awards": fetch_awards,
    "same_as_urls": read_same_as_urls,
}


def read_book_fields(entity: dict, fields: Iterable[str]) -> dict:
    """Return the named fields of a book entity, with None for one that has no data."""
    return {field: READERS[field](entity) or None for field in fields}
