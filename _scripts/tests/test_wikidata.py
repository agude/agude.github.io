"""Tests for blog.books._wikidata: requests, and the decoding of claims."""

import pytest
import requests
from wikidata_fake import BOOK_GRAPH, serve

from blog.books._wikidata import (
    claim_date,
    claim_qids,
    claim_strings,
    is_qid,
    lookup,
    same_as_urls,
    search,
)
from blog.books.lookup import WikidataError, get_entity


@pytest.mark.parametrize("value", ["Q1", "Q302026"])
def test_qids_are_accepted(value):
    assert is_qid(value)


@pytest.mark.parametrize("value", ["", "Q", "Q0", "Q01", "q1", "Q1 ", "Q1|Q2", "title", None, 1])
def test_other_values_are_not_qids(value):
    assert not is_qid(value)


class TestRequests:
    def test_lookup_returns_only_the_entities_that_exist(self, monkeypatch):
        serve(monkeypatch, BOOK_GRAPH)
        assert lookup(["Q10", "Q404"]) == {"Q10": BOOK_GRAPH["Q10"]}

    def test_an_entity_that_does_not_exist_is_an_error(self, monkeypatch):
        serve(monkeypatch, BOOK_GRAPH)
        with pytest.raises(WikidataError, match="Q404"):
            get_entity("Q404", lookup)

    def test_search_returns_every_candidate_in_order(self, monkeypatch):
        results = [
            {"id": "Q1", "label": "One", "description": "a novel", "aliases": ["Uno"]},
            {"id": "Q2"},
        ]
        serve(monkeypatch, {}, search=results)
        assert search("title") == [("Q1", "One", "a novel", ["Uno"]), ("Q2", "", "", [])]

    @pytest.mark.parametrize(
        ("status", "body"),
        [
            pytest.param(500, b"", id="server error"),
            pytest.param(200, b"<html>", id="not JSON"),
            pytest.param(200, b'{"error": {"info": "Bad ID"}}', id="API error"),
        ],
    )
    def test_a_bad_response_is_an_error(self, monkeypatch, status, body):
        def get(*_args, **_options):
            response = requests.Response()
            response.status_code, response._content = status, body
            return response

        monkeypatch.setattr(requests.Session, "get", get)
        with pytest.raises(WikidataError):
            lookup(["Q1"])

    def test_no_connection_is_an_error(self, monkeypatch):
        def get(*_args, **_options):
            raise requests.ConnectionError("offline")

        monkeypatch.setattr(requests.Session, "get", get)
        with pytest.raises(WikidataError, match="offline"):
            lookup(["Q1"])


def test_claims_without_a_known_value_are_skipped():
    unknown = {"mainsnak": {"snaktype": "somevalue"}}
    known = {"mainsnak": {"datavalue": {"value": {"id": "Q5"}}}}
    assert claim_qids({"claims": {"P1": [unknown, known]}}, "P1") == ["Q5"]


class TestClaimStrings:
    def test_extracts_string_values(self):
        entity = {
            "claims": {
                "P123": [
                    {"mainsnak": {"datavalue": {"value": "first"}}},
                    {"mainsnak": {"datavalue": {"value": "second"}}},
                ]
            }
        }
        result = claim_strings(entity, "P123")
        assert result == ["first", "second"]

    def test_missing_property_returns_empty(self):
        entity = {"claims": {}}
        result = claim_strings(entity, "P123")
        assert result == []

    def test_skips_non_string_values(self):
        entity = {
            "claims": {
                "P123": [
                    {"mainsnak": {"datavalue": {"value": "string"}}},
                    {"mainsnak": {"datavalue": {"value": {"id": "Q123"}}}},
                ]
            }
        }
        result = claim_strings(entity, "P123")
        assert result == ["string"]

    def test_skips_empty_strings(self):
        entity = {
            "claims": {
                "P123": [
                    {"mainsnak": {"datavalue": {"value": ""}}},
                    {"mainsnak": {"datavalue": {"value": "valid"}}},
                ]
            }
        }
        result = claim_strings(entity, "P123")
        assert result == ["valid"]


class TestClaimDate:
    def test_full_date(self):
        entity = {
            "claims": {
                "P577": [{"mainsnak": {"datavalue": {"value": {"time": "+1985-06-15T00:00:00Z"}}}}]
            }
        }
        result = claim_date(entity, "P577")
        assert result == "1985-06-15"

    def test_year_month_only(self):
        entity = {
            "claims": {
                "P577": [{"mainsnak": {"datavalue": {"value": {"time": "+1985-06-00T00:00:00Z"}}}}]
            }
        }
        result = claim_date(entity, "P577")
        assert result == "1985-06"

    def test_year_only(self):
        entity = {
            "claims": {
                "P577": [{"mainsnak": {"datavalue": {"value": {"time": "+1985-00-00T00:00:00Z"}}}}]
            }
        }
        result = claim_date(entity, "P577")
        assert result == "1985"

    def test_missing_property_returns_none(self):
        entity = {"claims": {}}
        result = claim_date(entity, "P577")
        assert result is None

    def test_takes_first_value(self):
        entity = {
            "claims": {
                "P577": [
                    {"mainsnak": {"datavalue": {"value": {"time": "+1985-01-01T00:00:00Z"}}}},
                    {"mainsnak": {"datavalue": {"value": {"time": "+1990-01-01T00:00:00Z"}}}},
                ]
            }
        }
        result = claim_date(entity, "P577")
        assert result == "1985-01-01"


class TestSameAsUrls:
    def test_excludes_wikidata_url(self):
        # Books and authors build their Wikidata link from wikidata_qid at
        # site build time; a Wikidata URL in same_as_urls fails the build.
        entity = {"sitelinks": {"enwiki": {"title": "Test Article"}}, "claims": {}}
        result = same_as_urls(entity, [])
        assert result == ["https://en.wikipedia.org/wiki/Test_Article"]

    def test_includes_wikipedia_url(self):
        entity = {
            "sitelinks": {"enwiki": {"title": "Test Article"}},
            "claims": {},
        }
        result = same_as_urls(entity, [])
        assert "https://en.wikipedia.org/wiki/Test_Article" in result

    def test_wikipedia_title_with_spaces(self):
        entity = {
            "sitelinks": {"enwiki": {"title": "The Left Hand of Darkness"}},
            "claims": {},
        }
        result = same_as_urls(entity, [])
        assert "https://en.wikipedia.org/wiki/The_Left_Hand_of_Darkness" in result

    def test_applies_property_template(self):
        entity = {
            "sitelinks": {},
            "claims": {"P123": [{"mainsnak": {"datavalue": {"value": "12345"}}}]},
        }
        property_map = [("P123", "Test", "https://example.com/{value}")]
        result = same_as_urls(entity, property_map)
        assert "https://example.com/12345" in result

    def test_deduplicates_urls(self):
        entity = {
            "sitelinks": {},
            "claims": {
                "P1": [{"mainsnak": {"datavalue": {"value": "https://example.com"}}}],
                "P2": [{"mainsnak": {"datavalue": {"value": "https://example.com"}}}],
            },
        }
        property_map = [
            ("P1", "First", None),
            ("P2", "Second", None),
        ]
        result = same_as_urls(entity, property_map)
        assert result.count("https://example.com") == 1
