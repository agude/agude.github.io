"""Tests for blog.books.authors."""

import pytest
import yaml
from wikidata_fake import FakeWikidata, string_claim

from blog.books.authors import AUTHOR_URL_PROPERTIES, describe


def author(label: str, *pen_names: str) -> dict:
    names = [{"mainsnak": {"datavalue": {"value": name}}} for name in pen_names]
    return {
        "labels": {"en": {"value": label}},
        "sitelinks": {"enwiki": {"title": "Iain Banks"}},
        "claims": {"P742": names, **string_claim("P2671", "/g/11h0zktk17")},
    }


def described(entity: dict) -> dict:
    return yaml.safe_load(describe("Q312579", FakeWikidata({"Q312579": entity})))


def test_the_fields_of_an_author_page():
    assert described(author("Iain Banks", "Iain M. Banks", "Banks, Iain: M.")) == {
        "title": "Iain Banks",
        "wikidata_qid": "Q312579",
        "pen_names": ["Iain M. Banks", "Banks, Iain: M."],
        # Not Wikidata: the site builds that URL, and fails if it is listed.
        "same_as_urls": [
            "https://en.wikipedia.org/wiki/Iain_Banks",
            "https://www.google.com/search?kgmid=/g/11h0zktk17",
        ],
    }


def test_no_pen_names():
    assert "pen_names" not in described(author("Iain Banks"))


@pytest.mark.parametrize("value", ["no", "null", "123", "Name: Colon", 'Say "hi"'])
def test_names_stay_strings(value):
    fields = described(author(value, value))
    assert (fields["title"], fields["pen_names"]) == (value, [value])


# Each property's URL template, checked against the property's Wikidata
# label and formatter URL (P1630) on 2026-10-12. A wrong property ID puts
# another site's identifier into this site's URL pattern.
VERIFIED_AUTHOR_PROPERTIES = {
    "P856": None,  # official website
    "P2963": "https://www.goodreads.com/author/show/{value}",  # Goodreads author ID
    "P244": "https://id.loc.gov/authorities/names/{value}.html",  # Library of Congress
    "P648": "https://openlibrary.org/authors/{value}",  # Open Library ID
    "P1233": "https://www.isfdb.org/cgi-bin/ea.cgi?{value}",  # ISFDB author ID
    "P1417": "https://www.britannica.com/{value}",  # Britannica Online ID
    "P345": "https://www.imdb.com/name/{value}/",  # IMDb ID
    "P7400": "https://www.librarything.com/author/{value}",  # LibraryThing author ID
    "P2949": "https://www.wikitree.com/wiki/{value}",  # WikiTree person ID
    "P5357": "https://sf-encyclopedia.com/entry/{value}",  # Encyclopedia of Science Fiction ID
    "P10883": "https://sf-encyclopedia.com/fe/{value}",  # The Encyclopedia of Fantasy ID
    "P1263": "https://www.nndb.com/people/{value}/",  # NNDB people ID
    "P2671": "https://www.google.com/search?kgmid={value}",  # Google Knowledge Graph ID
    "P646": "https://www.google.com/search?kgmid={value}",  # Freebase ID (Google KG MID)
}


def test_every_property_is_verified():
    templates = {property_id: template for property_id, _, template in AUTHOR_URL_PROPERTIES}
    assert templates == VERIFIED_AUTHOR_PROPERTIES
