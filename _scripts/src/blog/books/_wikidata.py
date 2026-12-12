"""Search Wikidata, look entities up, and decode their claims.

Functions that need entities take a Lookup instead of calling `lookup`, so
they work the same with entities from anywhere else.
"""

from __future__ import annotations

import logging
import re
import urllib.parse
from collections.abc import Callable, Sequence
from functools import cache
from typing import NamedTuple

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from blog.errors import BlogError

log = logging.getLogger(__name__)

_API = "https://www.wikidata.org/w/api.php"
_USER_AGENT = "alexgude-blog-scripts/0.1 (wikidata metadata fetcher)"

# The most Q-IDs that one request accepts.
LOOKUP_LIMIT = 50

# Given at most LOOKUP_LIMIT Q-IDs, returns the entities that exist, by Q-ID.
# Raises WikidataError if the request fails.
Lookup = Callable[[Sequence[str]], dict[str, dict]]

# (property, its Wikidata label, URL template), where the template is None if
# the claim's value is already a URL.
UrlProperty = tuple[str, str, str | None]


class WikidataError(BlogError):
    """Wikidata could not be reached, or did not return what was asked for."""


class Candidate(NamedTuple):
    """A search result, with what a person needs to recognize it."""

    qid: str
    label: str
    description: str
    aliases: list[str]


def is_qid(value: object) -> bool:
    """Return whether a value is a Wikidata item ID, such as Q302026."""
    return isinstance(value, str) and re.fullmatch(r"Q[1-9][0-9]*", value) is not None


@cache
def _session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = _USER_AGENT
    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def _get(params: dict[str, str]) -> dict:
    """Send one API request and return its JSON."""
    log.debug("Wikidata request: %s", params)
    try:
        response = _session().get(_API, params={**params, "format": "json"}, timeout=15)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as error:
        raise WikidataError(f"Wikidata request failed: {error}") from error
    # The API reports its own errors, such as a malformed ID, with status 200.
    if "error" in data:
        raise WikidataError(f"Wikidata refused the request: {data['error'].get('info')}")
    return data


def lookup(qids: Sequence[str]) -> dict[str, dict]:
    """Look entities up on wikidata.org. This is the Lookup that the commands use."""
    data = _get(
        {
            "action": "wbgetentities",
            "ids": "|".join(qids),
            "props": "claims|sitelinks|labels",
            "languages": "en",
        }
    )
    return {qid: entity for qid, entity in data["entities"].items() if "missing" not in entity}


def get_entity(qid: str, lookup: Lookup) -> dict:
    """Return one entity. Raises WikidataError if it does not exist."""
    entities = lookup([qid])
    if qid not in entities:
        raise WikidataError(f"Wikidata has no item {qid}; it may have been merged or deleted")
    return entities[qid]


def search(name: str, *, limit: int = 5) -> list[Candidate]:
    """Return the items that match a name. The caller must not choose one by itself."""
    data = _get(
        {
            "action": "wbsearchentities",
            "search": name,
            "language": "en",
            "type": "item",
            "limit": str(limit),
        }
    )
    return [
        Candidate(
            result["id"],
            result.get("label", ""),
            result.get("description", ""),
            result.get("aliases", []),
        )
        for result in data["search"]
    ]


def label(entity: dict) -> str:
    """Return an entity's English label, or an empty string."""
    return entity.get("labels", {}).get("en", {}).get("value", "")


def _claim_values(entity: dict, property_id: str) -> list:
    """Return the values of a property's claims. A claim can have no known value."""
    snaks = [claim["mainsnak"] for claim in entity.get("claims", {}).get(property_id, [])]
    return [snak["datavalue"]["value"] for snak in snaks if "datavalue" in snak]


def claim_strings(entity: dict, property_id: str) -> list[str]:
    """Return the strings among a property's values."""
    values = _claim_values(entity, property_id)
    return [value for value in values if isinstance(value, str) and value]


def claim_qids(entity: dict, property_id: str) -> list[str]:
    """Return the Q-IDs of the items among a property's values."""
    values = _claim_values(entity, property_id)
    return [value["id"] for value in values if isinstance(value, dict) and "id" in value]


def claim_date(entity: dict, property_id: str) -> str | None:
    """Return a property's first date as YYYY, YYYY-MM, or YYYY-MM-DD.

    Wikidata writes 00 for an unknown month or day: +1989-06-00T00:00:00Z.
    """
    for value in _claim_values(entity, property_id):
        if isinstance(value, dict) and "time" in value:
            year, month, day = value["time"].lstrip("+").split("T")[0].split("-")
            if month == "00":
                return year
            return f"{year}-{month}" if day == "00" else f"{year}-{month}-{day}"
    return None


def same_as_urls(entity: dict, properties: list[UrlProperty]) -> list[str]:
    """Return an entity's English Wikipedia URL and one URL for each property it has.

    Omits the Wikidata URL: the site builds it from wikidata_qid, and a
    Wikidata URL in same_as_urls fails the build.
    """
    urls = []
    if article := entity.get("sitelinks", {}).get("enwiki", {}).get("title"):
        slug = urllib.parse.quote(article.replace(" ", "_"), safe="")
        urls.append(f"https://en.wikipedia.org/wiki/{slug}")
    for property_id, _label, template in properties:
        # Later claims are usually other languages or editions.
        for value in claim_strings(entity, property_id)[:1]:
            urls.append(template.format(value=value) if template else value)
    return list(dict.fromkeys(urls))
