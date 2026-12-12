"""Read a work's editions, and choose the one whose ISBN to use.

Takes a Wikidata lookup. Raises WikidataError when a request fails.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Iterator
from itertools import batched
from typing import NamedTuple

from blog.books._wikidata import claim_qids, claim_strings, label
from blog.books.lookup import LOOKUP_LIMIT, Lookup, get_entity

log = logging.getLogger(__name__)

_ENGLISH = "Q1860"


class Edition(NamedTuple):
    qid: str
    label: str
    isbn: str | None
    is_english: bool


def read_isbn(entity: dict) -> str | None:
    """Return the entity's own ISBN-13, else its ISBN-10. Old books only have an ISBN-10."""
    isbns = claim_strings(entity, "P212") or claim_strings(entity, "P957")
    return isbns[0] if isbns else None


def read_editions(work: dict, lookup: Lookup) -> Iterator[Edition]:
    """Yield the editions (P747) of a work entity, in claim order.

    Looks them up one batch at a time, so a caller that stops early skips the
    remaining requests.
    """
    for qids in batched(claim_qids(work, "P747"), LOOKUP_LIMIT):
        entities = lookup(qids)
        for qid in qids:
            entity = entities.get(qid, {})
            is_english = _ENGLISH in claim_qids(entity, "P407")
            yield Edition(qid, label(entity), read_isbn(entity), is_english)


def select_isbn(editions: Iterable[Edition]) -> str | None:
    """Return the first English edition's ISBN, else the first ISBN, else None.

    Stops reading `editions` at the first English ISBN.
    """
    fallback = None
    for edition in editions:
        if edition.isbn and edition.is_english:
            return edition.isbn
        fallback = fallback or edition.isbn
    if fallback:
        log.info("No English edition has an ISBN; using %s", fallback)
    return fallback


def describe(work_qid: str, lookup: Lookup) -> str:
    """Return a table of a work's editions that says which ISBN a review would get."""
    work = get_entity(work_qid, lookup)
    editions = list(read_editions(work, lookup))
    if not editions:
        return f"No editions (P747) found for {work_qid}."
    work_isbn = read_isbn(work)
    selected = None if work_isbn else select_isbn(editions)
    lines = [f"Editions of {work_qid}:"]
    for edition in editions:
        language = "en" if edition.is_english else "?"
        marker = " <- selected" if edition.isbn and edition.isbn == selected else ""
        isbn = edition.isbn or "(no ISBN)"
        lines.append(f"  [{language}] {edition.qid}  {edition.label}  {isbn}{marker}")
    if work_isbn:
        lines.append(f"The work has its own ISBN, which comes first: {work_isbn}")
    return "\n".join(lines)
