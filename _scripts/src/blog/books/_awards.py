"""Turn the awards on a Wikidata entity into the award names that the site uses."""

from __future__ import annotations

import logging
from collections import deque

from blog.books._wikidata import claim_qids, label
from blog.books.lookup import Lookup, get_entity

log = logging.getLogger(__name__)

# The Wikidata item of each award family -> its name in front matter. A specific
# award, such as the Hugo Award for Best Novel, links to its family through P361
# (part of) or P279 (subclass of). The site does not use the awards in comments.
AWARD_FAMILIES = {
    "Q188914": "hugo",
    "Q194285": "nebula",
    "Q754655": "locus",
    # "Q594886": "world_fantasy",
    # "Q787680": "bsfa",
    # "Q708830": "clarke",
    # "Q582610": "sturgeon",
    # "Q1030402": "campbell",
    # "Q142392": "prometheus",
    # "Q6418326": "kitschies",
    # "Q5157154": "compton_crook",
}

_MAX_DEPTH = 5


def read_awards(work: dict, lookup: Lookup) -> list[str]:
    """Return the sorted names of the award families that a work entity has won (P166)."""
    # Awards share ancestors, so fetch each entity once.
    entities: dict[str, dict] = {}

    def cached(qid: str) -> dict:
        if qid not in entities:
            entities[qid] = get_entity(qid, lookup)
        return entities[qid]

    families = set()
    for award in claim_qids(work, "P166"):
        family = _find_family(award, cached)
        if family:
            families.add(family)
        else:
            log.info("Unknown award family: %s (%s)", label(cached(award)), award)
    return sorted(families)


def _find_family(award: str, entity_of) -> str | None:
    """Return the nearest known family among an award and its ancestors, or None.

    Searches breadth first, at most _MAX_DEPTH levels up. At equal depth, a P361
    parent comes before a P279 parent.
    """
    seen = {award}
    queue = deque([(award, 0)])
    while queue:
        qid, depth = queue.popleft()
        if qid in AWARD_FAMILIES:
            return AWARD_FAMILIES[qid]
        if depth == _MAX_DEPTH:
            continue
        for parent in claim_qids(entity_of(qid), "P361") + claim_qids(entity_of(qid), "P279"):
            if parent not in seen:
                seen.add(parent)
                queue.append((parent, depth + 1))
    return None
