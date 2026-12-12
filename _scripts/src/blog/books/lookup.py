"""The contract between the code that uses Wikidata entities and their source.

Functions that need entities take a Lookup, so they work the same with
wikidata.org and with entities from anywhere else.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from blog.errors import BlogError

# The most Q-IDs that one lookup accepts.
LOOKUP_LIMIT = 50

# Given at most LOOKUP_LIMIT Q-IDs, returns the entities that exist, by Q-ID, in
# any order. Raises WikidataError if the request fails.
Lookup = Callable[[Sequence[str]], dict[str, dict]]


class WikidataError(BlogError):
    """Wikidata could not be reached, or did not return what was asked for."""


def get_entity(qid: str, lookup: Lookup) -> dict:
    """Return one entity. Raises WikidataError if it does not exist."""
    entities = lookup([qid])
    if qid not in entities:
        raise WikidataError(f"Wikidata has no item {qid}; it may have been merged or deleted")
    return entities[qid]
