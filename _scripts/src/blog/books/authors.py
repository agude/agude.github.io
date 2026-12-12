"""Read an author's metadata from Wikidata.

Takes a Wikidata lookup. Raises WikidataError when a request fails.
"""

from __future__ import annotations

from typing import NamedTuple

from blog.books._wikidata import UrlProperty, claim_strings, label, same_as_urls
from blog.books.lookup import Lookup, get_entity
from blog.yaml_text import yaml_list, yaml_scalar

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


class AuthorMetadata(NamedTuple):
    """What Wikidata knows about a person. The lists are empty if it knows nothing."""

    qid: str
    name: str
    pen_names: list[str]
    same_as_urls: list[str]


def read_author(qid: str, lookup: Lookup) -> AuthorMetadata:
    """Look a person up. Raises WikidataError if the item does not exist."""
    author = get_entity(qid, lookup)
    return AuthorMetadata(
        qid,
        label(author),
        list(dict.fromkeys(claim_strings(author, "P742"))),
        same_as_urls(author, AUTHOR_URL_PROPERTIES),
    )


def describe(qid: str, lookup: Lookup) -> str:
    """Return an author's metadata as YAML front matter fields."""
    author = read_author(qid, lookup)
    lines = [f"title: {yaml_scalar(author.name)}", f"wikidata_qid: {qid}"]
    if author.pen_names:
        lines += yaml_list("pen_names", author.pen_names)
    return "\n".join(lines + yaml_list("same_as_urls", author.same_as_urls))
