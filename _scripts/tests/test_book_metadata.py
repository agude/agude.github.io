"""Tests for blog.books.metadata."""

import datetime

import pytest
import yaml
from wikidata_fake import BOOK_GRAPH, FakeWikidata, serve, string_claim

from blog.books.lookup import WikidataError
from blog.books.metadata import (
    BOOK_URL_PROPERTIES,
    Edit,
    describe,
    plan_update,
    search_works,
)
from blog.front_matter import parse_front_matter, split_front_matter

# What BOOK_GRAPH has for its work.
NOVEL = {
    "wikidata_qid": "Q1",
    "isbn": "978-0-000-00000-0",
    "date_published": datetime.date(1989, 5, 26),
    "awards": ["hugo"],
    "same_as_urls": ["https://en.wikipedia.org/wiki/Fixture_Novel"],
}


def plan(content: str, *, graph=BOOK_GRAPH, qid="Q1", **options) -> Edit:
    lookup = options.pop("lookup", None) or FakeWikidata(graph)
    return plan_update(split_front_matter(content), qid=qid, lookup=lookup, **options)


def work(**claims) -> dict:
    """Return a graph whose only work, Q1, has these string claims."""
    return {"Q1": {"claims": {key: string_claim(key, text)[key] for key, text in claims.items()}}}


class TestFieldSelection:
    def test_missing_fields_are_added(self):
        edit = plan("---\ntitle: T\nisbn: mine\n---\nText.\n")
        assert parse_front_matter(edit.content) == {"title": "T", **NOVEL, "isbn": "mine"}
        assert edit.changed_fields == ("wikidata_qid", "date_published", "awards", "same_as_urls")

    def test_a_null_field_is_not_missing(self):
        edit = plan("---\nisbn: null\n---\n")
        assert parse_front_matter(edit.content)["isbn"] is None

    def test_force_replaces_existing_fields(self):
        edit = plan("---\nisbn: mine\nawards: [locus]\nrating: 5\n---\n", force=True)
        assert parse_front_matter(edit.content) == {"rating": 5, **NOVEL}

    @pytest.mark.parametrize("force", [False, True])
    def test_only_limits_the_fields_and_replaces_them(self, force):
        edit = plan("---\ntitle: T\nisbn: mine\n---\n", only={"awards", "isbn"}, force=force)
        assert parse_front_matter(edit.content) == {
            "title": "T",
            "isbn": NOVEL["isbn"],
            "awards": ["hugo"],
        }
        assert edit.changed_fields == ("isbn", "awards")

    def test_missing_data_never_replaces_a_value(self):
        content = "---\nwikidata_qid: Q1\nisbn: mine\nawards: [locus]\n---\n"
        edit = plan(content, graph=work(), only={"isbn", "awards"})
        assert edit == Edit(content, ())

    def test_missing_data_is_written_as_null_except_for_awards(self):
        edit = plan("---\ntitle: T\n---\n", graph=work())
        assert parse_front_matter(edit.content) == {
            "title": "T",
            "wikidata_qid": "Q1",
            "isbn": None,
            "date_published": None,
            "same_as_urls": None,
        }

    def test_values_that_are_up_to_date_stay_where_they_are(self):
        current = plan("---\ntitle: T\n---\n").content + "Text.\n"
        assert plan(current, force=True) == Edit(current, ())

    def test_an_unknown_field_is_refused_before_any_request(self):
        lookup = FakeWikidata(BOOK_GRAPH)
        with pytest.raises(ValueError, match="bogus"):
            plan("---\ntitle: T\n---\n", only=["isbn", "bogus"], lookup=lookup)
        assert not lookup.fetched

    @pytest.mark.parametrize("qid", ["", "nope", None, ["Q1"]])
    def test_a_bad_qid_is_refused(self, qid):
        with pytest.raises(ValueError, match="not a Wikidata Q-ID"):
            plan("---\ntitle: T\n---\n", qid=qid)

    def test_a_failed_request_is_not_missing_data(self):
        with pytest.raises(WikidataError):
            plan("---\ntitle: T\n---\n", graph={})


class TestChangingTheWork:
    """One review must not mix the metadata of two works."""

    @pytest.mark.parametrize(
        ("fields", "options"),
        [
            pytest.param("", {"only": {"isbn"}}, id="adding one field"),
            pytest.param("", {}, id="adding the missing fields"),
            pytest.param("isbn: old\n", {"only": {"wikidata_qid"}}, id="replacing only the Q-ID"),
        ],
    )
    def test_a_partial_change_is_refused_before_any_request(self, fields, options):
        lookup = FakeWikidata(BOOK_GRAPH)
        with pytest.raises(ValueError, match="Q9"):
            plan(f"---\nwikidata_qid: Q9\n{fields}---\n", lookup=lookup, **options)
        assert not lookup.fetched

    def test_force_replaces_the_work_and_its_metadata(self):
        edit = plan("---\nwikidata_qid: Q9\nisbn: old\nrating: 4\n---\n", force=True)
        assert parse_front_matter(edit.content) == {"rating": 4, **NOVEL}

    def test_a_value_that_the_new_work_lacks_is_refused(self):
        content = "---\nwikidata_qid: Q9\nawards: [locus]\n---\n"
        with pytest.raises(ValueError, match="awards"):
            plan(content, graph=work(), force=True)

    def test_empty_values_belong_to_no_work(self):
        content = "---\nwikidata_qid: Q9\nisbn: null\nawards: []\n---\n"
        edit = plan(content, only={"wikidata_qid"})
        assert parse_front_matter(edit.content)["wikidata_qid"] == "Q1"


class TestRequests:
    @pytest.mark.parametrize(
        ("only", "existing", "fetched"),
        [
            # Awards need the award entities; the ISBN needs the editions.
            ({"isbn"}, "", {"Q1", "Q10", "Q11"}),
            ({"awards"}, "", {"Q1", "Q20", "Q21", "Q22", "Q30"}),
            ({"date_published"}, "", {"Q1"}),
            ({"wikidata_qid"}, "", set()),
            (set(), "", set()),
            # Without `only`, just the missing fields.
            (None, "isbn: null\nawards:\n  - hugo\n", {"Q1"}),
            (None, "wikidata_qid: Q1\nisbn:\nawards:\ndate_published:\nsame_as_urls:\n", set()),
            (None, "", {"Q1", "Q10", "Q11", "Q20", "Q21", "Q22", "Q30"}),
        ],
    )
    def test_each_needed_entity_is_fetched_once(self, only, existing, fetched):
        lookup = FakeWikidata(BOOK_GRAPH)
        plan(f"---\ntitle: T\n{existing}---\n", only=only, lookup=lookup)
        assert dict(lookup.fetched) == dict.fromkeys(fetched, 1)

    def test_editions_are_not_fetched_for_a_work_with_an_isbn(self):
        novel = {"claims": BOOK_GRAPH["Q1"]["claims"] | string_claim("P957", "0316769487")}
        lookup = FakeWikidata(BOOK_GRAPH | {"Q1": novel})
        edit = plan("---\ntitle: T\n---\n", only={"isbn"}, lookup=lookup)
        assert parse_front_matter(edit.content)["isbn"] == "0316769487"
        assert set(lookup.fetched) == {"Q1"}


class TestEditing:
    """Everything but the changed field must stay byte for byte."""

    @pytest.mark.parametrize(
        ("opening", "closing"), [("---\n", "---\n"), ("--- \n", "---  \n"), ("---\n", "---")]
    )
    def test_a_new_field_goes_last(self, opening, closing):
        text = "title: 'Odd'   # comment\nnotes: |\n  one\n  ---\n  two\n\nlist: [a,  b]\n"
        body = "" if closing == "---" else "\n  Body  \n---\nMore\n"
        edit = plan(opening + text + closing + body, only={"wikidata_qid"})
        assert edit.content == opening + text + "wikidata_qid: Q1\n" + closing + body

    @pytest.mark.parametrize("indent", ["", "  ", "    "])
    def test_a_list_is_replaced_at_any_indent(self, indent):
        head = "---\n# Review\ntitle: T\n\n# Ratings\n"
        old = f"awards:\n{indent}- locus\n\n{indent}- nebula\n"
        edit = plan(head + old + "\nrating: 5\n---\nText.\n", only={"awards"})
        assert edit.content == head + "\nrating: 5\nawards:\n  - hugo\n---\nText.\n"

    def test_meaningful_trailing_newlines_are_kept(self):
        text = "notes: |+\n  first\n\n\n"
        edit = plan(f"---\n{text}---\nBody\n", only={"wikidata_qid"})
        assert edit.content == f"---\n{text}wikidata_qid: Q1\n---\nBody\n"

    def test_a_comment_after_the_value_is_kept(self):
        edit = plan("---\nawards:\n  - a\n  # next\n\n# all\nrating: 4\n---\n", only={"awards"})
        assert edit.content == "---\n  # next\n\n# all\nrating: 4\nawards:\n  - hugo\n---\n"

    @pytest.mark.parametrize(
        "field",
        [
            pytest.param("awards: [a] # curated", id="after the value"),
            pytest.param("awards: # curated\n  - a", id="after the key"),
            pytest.param("awards:\n  - a\n  # why\n  - b", id="between items"),
            pytest.param("awards:\n- a\n# why\n- b", id="between unindented items"),
        ],
    )
    def test_a_value_with_a_comment_is_refused(self, field):
        with pytest.raises(ValueError, match="comment"):
            plan(f"---\ntitle: T\n{field}\n---\n", only={"awards"})

    def test_a_hash_in_a_value_is_not_a_comment(self):
        edit = plan(
            '---\nsame_as_urls:\n  - "x #y"\n  - https://a/#b\n---\n', only={"same_as_urls"}
        )
        assert parse_front_matter(edit.content) == {"same_as_urls": NOVEL["same_as_urls"]}

    @pytest.mark.parametrize(
        "field",
        [
            pytest.param('"wikidata_qid": Q9', id="quoted key"),
            pytest.param("? wikidata_qid\n: Q9", id="explicit key"),
            pytest.param("wikidata_qid : Q9", id="space before the colon"),
            pytest.param("wikidata_qid: &q Q9\nother: *q", id="anchor used elsewhere"),
            pytest.param("wikidata_qid: Q8\nwikidata_qid: Q9", id="written twice"),
        ],
    )
    def test_a_field_that_cannot_be_replaced_is_refused(self, field):
        with pytest.raises((ValueError, yaml.YAMLError)):
            plan(f"---\ntitle: T\n{field}\n---\n", force=True)

    @pytest.mark.parametrize("text", ["[bad\n", "- a\n"])
    def test_invalid_front_matter_is_refused(self, text):
        with pytest.raises((ValueError, yaml.YAMLError)):
            plan(f"---\n{text}---\n")

    @pytest.mark.parametrize("isbn", ["0316769487", "123", "978-0-553-28368-3"])
    def test_an_isbn_stays_a_string(self, isbn):
        edit = plan("---\ntitle: T\n---\n", graph=work(P212=isbn), only={"isbn"})
        assert parse_front_matter(edit.content)["isbn"] == isbn


class TestDescribe:
    def test_fields_can_be_pasted_into_a_review(self):
        described = describe("Q1", FakeWikidata(BOOK_GRAPH))
        assert described.startswith("# Fixture Novel\n")
        assert yaml.safe_load(described) == {
            field: value for field, value in NOVEL.items() if field != "awards"
        }

    def test_missing_fields_are_left_out(self):
        assert yaml.safe_load(describe("Q1", FakeWikidata(work()))) == {"wikidata_qid": "Q1"}


def test_search_puts_works_that_name_the_author_first(monkeypatch):
    results = [
        {"id": "Q1", "label": "Hyperion", "description": "moon of Saturn"},
        {"id": "Q2", "label": "Hyperion", "description": "novel by Dan Simmons"},
    ]
    serve(monkeypatch, {}, search=results)
    assert [found.qid for found in search_works("Hyperion", "Dan Simmons")] == ["Q2", "Q1"]
    assert [found.qid for found in search_works("Hyperion", "")] == ["Q1", "Q2"]


# Each property's URL template, checked against the property's Wikidata
# label and formatter URL (P1630) on 2026-10-12. A wrong property ID puts
# another site's identifier into this site's URL pattern.
VERIFIED_BOOK_PROPERTIES = {
    "P856": None,  # official website
    "P8383": "https://www.goodreads.com/work/editions/{value}",  # Goodreads work ID
    "P648": "https://openlibrary.org/works/{value}",  # Open Library ID
    "P1274": "https://www.isfdb.org/cgi-bin/title.cgi?{value}",  # ISFDB title ID
    "P1417": "https://www.britannica.com/{value}",  # Britannica Online ID
    "P1085": "https://www.librarything.com/work/{value}",  # LibraryThing work ID
    "P2671": "https://www.google.com/search?kgmid={value}",  # Google Knowledge Graph ID
    "P646": "https://www.google.com/search?kgmid={value}",  # Freebase ID (Google KG MID)
}


def test_every_property_is_verified():
    templates = {property_id: template for property_id, _, template in BOOK_URL_PROPERTIES}
    assert templates == VERIFIED_BOOK_PROPERTIES
