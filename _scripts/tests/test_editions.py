"""Tests for blog.books.editions."""

import pytest
from wikidata_fake import BOOK_GRAPH, FakeWikidata, item_claims, string_claim

from blog.books.editions import Edition, describe, read_editions, select_isbn
from blog.books.lookup import LOOKUP_LIMIT

ENGLISH, FRENCH = "Q1860", "Q150"


def edition(isbn: str | None, language: str | None = None, *, property_id="P212") -> dict:
    claims = string_claim(property_id, isbn) if isbn else {}
    return {"claims": claims | (item_claims("P407", language) if language else {})}


def isbn_of(*editions: dict) -> str | None:
    """Return the ISBN chosen for a work with these editions."""
    graph = {f"Q{number}": entity for number, entity in enumerate(editions, start=10)}
    work = {"claims": item_claims("P747", *graph)}
    return select_isbn(read_editions(work, FakeWikidata(graph)))


@pytest.mark.parametrize(
    ("editions", "isbn"),
    [
        pytest.param([], None, id="no editions"),
        pytest.param([edition(None, ENGLISH)], None, id="no ISBNs"),
        pytest.param([edition("fr", FRENCH), edition("en", ENGLISH)], "en", id="English first"),
        pytest.param([edition("?"), edition("en", ENGLISH)], "en", id="no language named"),
        pytest.param([edition("fr", FRENCH), edition("de")], "fr", id="no English edition"),
        pytest.param([edition(None, ENGLISH), edition("fr")], "fr", id="English without ISBN"),
        pytest.param([edition("ten", property_id="P957")], "ten", id="ISBN-10 only"),
    ],
)
def test_selected_isbn(editions, isbn):
    assert isbn_of(*editions) == isbn


def test_the_isbn_13_is_preferred():
    both = {"claims": string_claim("P957", "ten") | string_claim("P212", "thirteen")}
    assert isbn_of(both) == "thirteen"


def test_an_early_english_isbn_saves_the_later_requests():
    qids = [f"Q{number}" for number in range(100, 160)]
    lookup = FakeWikidata({qids[0]: edition("en", ENGLISH)})

    assert select_isbn(read_editions({"claims": item_claims("P747", *qids)}, lookup)) == "en"
    assert 0 < len(lookup.fetched) < len(qids)


def test_the_first_english_isbn_can_be_in_a_later_batch():
    qids = [f"Q{number}" for number in range(100, 100 + 2 * LOOKUP_LIMIT + 1)]
    graph = {
        qids[0]: edition("fr", FRENCH),
        qids[LOOKUP_LIMIT]: edition("first", ENGLISH),
        qids[LOOKUP_LIMIT + 1]: edition("second", ENGLISH),
    }
    lookup = FakeWikidata(graph)

    assert select_isbn(read_editions({"claims": item_claims("P747", *qids)}, lookup)) == "first"
    assert qids[-1] not in lookup.fetched


def test_every_edition_of_a_long_list_is_read():
    qids = [f"Q{number}" for number in range(100, 160)]
    work = {"claims": item_claims("P747", *qids)}
    assert [found.qid for found in read_editions(work, FakeWikidata({}))] == qids


def test_editions_have_their_label_and_language():
    assert list(read_editions(BOOK_GRAPH["Q1"], FakeWikidata(BOOK_GRAPH))) == [
        Edition("Q10", "French edition", "978-2-000-00000-0", False),
        Edition("Q11", "English edition", "978-0-000-00000-0", True),
    ]


def test_describe_marks_the_selected_edition():
    lines = describe("Q1", FakeWikidata(BOOK_GRAPH)).splitlines()
    (selected,) = [line for line in lines if "selected" in line]
    assert "Q11" in selected
    assert any("Q10" in line for line in lines)


def test_describe_selects_no_edition_if_the_work_has_an_isbn():
    claims = BOOK_GRAPH["Q1"]["claims"] | string_claim("P957", "0316769487")
    table = describe("Q1", FakeWikidata(BOOK_GRAPH | {"Q1": {"claims": claims}}))
    assert "Q11" in table
    assert "selected" not in table
    assert "0316769487" in table


def test_describe_does_not_mark_an_edition_without_an_isbn():
    graph = {"Q1": {"claims": item_claims("P747", "Q2")}, "Q2": edition(None)}
    table = describe("Q1", FakeWikidata(graph))
    assert "(no ISBN)" in table
    assert "selected" not in table


def test_describe_reports_a_work_without_editions():
    assert "No editions" in describe("Q1", FakeWikidata({"Q1": {}}))
