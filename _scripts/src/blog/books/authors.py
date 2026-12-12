"""Describe an author as front matter for an author page.

Takes a Wikidata lookup. Raises WikidataError when a request fails.
"""

from __future__ import annotations

from blog.books._wikidata import (
    Lookup,
    UrlProperty,
    claim_strings,
    get_entity,
    label,
    same_as_urls,
)
from blog.yaml_text import yaml_scalar

# Labels are the properties' Wikidata labels. Tests pin each ID to its Wikidata
# formatter URL; check a new ID's label before adding it.
AUTHOR_URL_PROPERTIES: list[UrlProperty] = [
    ("P856", "official website", None),
    ("P2963", "Goodreads author ID", "https://www.goodreads.com/author/show/{value}"),
    (
        "P244",
        "Library of Congress Authorities ID",
        "https://id.loc.gov/authorities/names/{value}.html",
    ),
    ("P648", "Open Library ID", "https://openlibrary.org/authors/{value}"),
    ("P1233", "ISFDB author ID", "https://www.isfdb.org/cgi-bin/ea.cgi?{value}"),
    ("P1417", "Britannica Online ID", "https://www.britannica.com/{value}"),
    ("P345", "IMDb ID", "https://www.imdb.com/name/{value}/"),
    ("P7400", "LibraryThing author ID", "https://www.librarything.com/author/{value}"),
    ("P2949", "WikiTree person ID", "https://www.wikitree.com/wiki/{value}"),
    ("P5357", "Encyclopedia of Science Fiction ID", "https://sf-encyclopedia.com/entry/{value}"),
    ("P10883", "The Encyclopedia of Fantasy ID", "https://sf-encyclopedia.com/fe/{value}"),
    ("P1263", "NNDB people ID", "https://www.nndb.com/people/{value}/"),
    ("P2671", "Google Knowledge Graph ID", "https://www.google.com/search?kgmid={value}"),
    ("P646", "Freebase ID", "https://www.google.com/search?kgmid={value}"),
]


def describe(qid: str, lookup: Lookup) -> str:
    """Return an author's metadata as YAML front matter fields."""
    author = get_entity(qid, lookup)
    lines = [f"title: {yaml_scalar(label(author))}", f"wikidata_qid: {qid}"]
    if pen_names := claim_strings(author, "P742"):
        lines += ["pen_names:", *(f"  - {yaml_scalar(name)}" for name in pen_names)]
    urls = same_as_urls(author, AUTHOR_URL_PROPERTIES)
    lines += ["same_as_urls:", *(f"  - {yaml_scalar(url)}" for url in urls)]
    return "\n".join(lines)
