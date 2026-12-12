"""Tests for _scripts/metadata/update_book_metadata.py."""

import datetime
import sys
from textwrap import dedent
from unittest.mock import patch

import pytest
import update_book_metadata
import yaml
from update_book_metadata import (
    MANAGED_FIELDS,
    _strip_field,
    format_field,
)
from wikidata_fake import BOOK_GRAPH, FakeWikidataApi


class TestFormatField:
    def test_simple_string(self):
        result = format_field("title", "Test Book")
        assert result == "title: Test Book"

    def test_string_needing_quotes(self):
        result = format_field("title", "Book: A Story")
        assert result == 'title: "Book: A Story"'

    def test_null_value(self):
        result = format_field("isbn", None)
        assert result == "isbn: null"

    def test_awards_list(self):
        result = format_field("awards", ["hugo", "nebula"])
        expected = "awards:\n  - hugo\n  - nebula"
        assert result == expected

    def test_awards_empty_returns_empty_string(self):
        result = format_field("awards", [])
        assert result == ""

    def test_awards_none_returns_empty_string(self):
        result = format_field("awards", None)
        assert result == ""

    def test_same_as_urls_list(self):
        result = format_field("same_as_urls", ["https://example.com", "https://test.com"])
        assert "same_as_urls:" in result
        # URLs contain colons so they get quoted
        assert '"https://example.com"' in result
        assert '"https://test.com"' in result

    def test_same_as_urls_quotes_special_chars(self):
        result = format_field("same_as_urls", ["https://example.com?foo=bar"])
        assert '"https://example.com?foo=bar"' in result


class TestFormatFieldTypes:
    @pytest.mark.parametrize("value", ["0316769487", "no", "null", "true", "123"])
    def test_string_values_round_trip(self, value):
        assert yaml.safe_load(format_field("isbn", value)) == {"isbn": value}

    def test_award_slugs_round_trip(self):
        parsed = yaml.safe_load(format_field("awards", ["hugo", "no"]))
        assert parsed == {"awards": ["hugo", "no"]}

    def test_full_date_keeps_date_type(self):
        parsed = yaml.safe_load(format_field("date_published", "2021-03-02"))
        assert parsed == {"date_published": datetime.date(2021, 3, 2)}

    def test_year_keeps_integer_type(self):
        assert yaml.safe_load(format_field("date_published", "1965")) == {"date_published": 1965}


class TestStripField:
    def test_strips_simple_field(self):
        front_matter = dedent("""\
            title: Test
            isbn: 123
            rating: 5
            """)
        result = _strip_field(front_matter, "isbn")
        assert "isbn" not in result
        assert "title: Test" in result
        assert "rating: 5" in result

    def test_strips_list_field(self):
        front_matter = dedent("""\
            title: Test
            awards:
              - hugo
              - nebula
            rating: 5
            """)
        result = _strip_field(front_matter, "awards")
        assert "awards" not in result
        assert "hugo" not in result
        assert "nebula" not in result
        assert "title: Test" in result
        assert "rating: 5" in result

    def test_no_double_newlines_after_strip(self):
        front_matter = dedent("""\
            title: Test
            awards:
              - hugo
            rating: 5
            """)
        result = _strip_field(front_matter, "awards")
        assert "\n\n" not in result

    def test_strips_field_at_end(self):
        front_matter = dedent("""\
            title: Test
            isbn: 123
            """)
        result = _strip_field(front_matter, "isbn")
        assert "isbn" not in result
        assert "title: Test" in result

    def test_field_not_present_unchanged(self):
        front_matter = "title: Test\n"
        result = _strip_field(front_matter, "isbn")
        assert result == "title: Test\n"


class TestManagedFieldsConstant:
    def test_contains_expected_fields(self):
        assert "wikidata_qid" in MANAGED_FIELDS
        assert "isbn" in MANAGED_FIELDS
        assert "date_published" in MANAGED_FIELDS
        assert "awards" in MANAGED_FIELDS
        assert "same_as_urls" in MANAGED_FIELDS

    def test_awards_before_same_as_urls(self):
        # Awards should come before same_as_urls in output order
        awards_idx = MANAGED_FIELDS.index("awards")
        urls_idx = MANAGED_FIELDS.index("same_as_urls")
        assert awards_idx < urls_idx


class TestMetadataSelection:
    def test_search_does_not_select_a_candidate(self, tmp_path, monkeypatch, capsys):
        book_file = tmp_path / "book.md"
        original = dedent("""\
            ---
            title: Hyperion
            book_authors: Dan Simmons
            rating: 5
            ---
            Review text.
            """)
        book_file.write_text(original, encoding="utf-8")
        candidates = [
            {
                "id": "Q1",
                "label": "Hyperion",
                "description": "novel by Dan Simmons",
                "aliases": [],
            },
            {
                "id": "Q2",
                "label": "Hyperion (film)",
                "description": "unrelated film",
                "aliases": [],
            },
        ]
        monkeypatch.setattr(
            sys,
            "argv",
            ["update_book_metadata.py", str(book_file)],
        )

        with (
            patch("update_book_metadata.search_book_entity", return_value=candidates),
            patch("update_book_metadata.fetch_metadata") as fetch_mock,
            pytest.raises(SystemExit),
        ):
            update_book_metadata.main()

        fetch_mock.assert_not_called()
        assert book_file.read_text(encoding="utf-8") == original
        assert "Q1" in capsys.readouterr().err

    def test_invalid_explicit_qid_fails_before_write(self, tmp_path, monkeypatch):
        book_file = tmp_path / "book.md"
        original = "---\ntitle: Hyperion\n---\nReview text.\n"
        book_file.write_text(original, encoding="utf-8")
        monkeypatch.setattr(
            sys,
            "argv",
            ["update_book_metadata.py", str(book_file), "--qid", "not-a-qid"],
        )

        with (
            patch("update_book_metadata.fetch_metadata") as fetch_mock,
            pytest.raises(SystemExit),
        ):
            update_book_metadata.main()

        fetch_mock.assert_not_called()
        assert book_file.read_text(encoding="utf-8") == original

    def test_explicit_qid_is_used_for_writes(self, tmp_path, monkeypatch):
        book_file = tmp_path / "book.md"
        book_file.write_text("---\ntitle: Hyperion\n---\nReview text.\n", encoding="utf-8")
        metadata = {
            "wikidata_qid": "Q1",
            "isbn": "978-0-553-28368-3",
            "date_published": None,
            "awards": None,
            "same_as_urls": None,
        }
        monkeypatch.setattr(
            sys,
            "argv",
            ["update_book_metadata.py", str(book_file), "--qid", "Q1"],
        )

        with patch("update_book_metadata.fetch_metadata", return_value=metadata) as fetch_mock:
            update_book_metadata.main()

        fetch_mock.assert_called_once_with("Q1", list(MANAGED_FIELDS))
        content = book_file.read_text(encoding="utf-8")
        assert "wikidata_qid: Q1" in content
        assert 'isbn: "978-0-553-28368-3"' in content


class TestFetchMetadata:
    def test_same_as_urls_exclude_wikidata_url(self):
        # The site builds the Wikidata link from wikidata_qid; a Wikidata URL
        # in same_as_urls fails the build.
        entity = {
            "sitelinks": {"enwiki": {"title": "Hyperion (Simmons novel)"}},
            "claims": {"P212": [{"mainsnak": {"datavalue": {"value": "978-0-553-28368-3"}}}]},
        }
        with patch("update_book_metadata.fetch_entity", return_value=entity):
            metadata = update_book_metadata.fetch_metadata("Q302026", MANAGED_FIELDS)

        assert metadata["wikidata_qid"] == "Q302026"
        assert metadata["same_as_urls"] == [
            "https://en.wikipedia.org/wiki/Hyperion_%28Simmons_novel%29"
        ]

    def test_fetches_each_entity_once(self):
        # The work has no ISBN, so the ISBN comes from its editions; two of
        # its awards share a parent; one award has no known family.
        api = FakeWikidataApi(BOOK_GRAPH)
        with patch("wikidata_utils.api_get", side_effect=api):
            metadata = update_book_metadata.fetch_metadata("Q1", MANAGED_FIELDS)

        assert metadata == {
            "wikidata_qid": "Q1",
            "isbn": "978-0-000-00000-0",
            "date_published": "1989-05-26",
            "awards": ["hugo"],
            "same_as_urls": ["https://en.wikipedia.org/wiki/Fixture_Novel"],
        }
        assert dict(api.fetched) == dict.fromkeys(
            ["Q1", "Q10", "Q11", "Q20", "Q21", "Q22", "Q30"], 1
        )


NEW_METADATA = {
    "wikidata_qid": "Q1",
    "isbn": "978-0-553-28368-3",
    "date_published": "1989-05-26",
    "awards": ["hugo"],
    "same_as_urls": ["https://new.example/one", "https://new.example/two"],
}


def run_main(monkeypatch, book_file, *flags, metadata=None):
    """Run main() on `book_file` with fetch_metadata mocked; return the mock."""
    monkeypatch.setattr(sys, "argv", ["update_book_metadata.py", str(book_file), *flags])
    with patch(
        "update_book_metadata.fetch_metadata", return_value=dict(metadata or NEW_METADATA)
    ) as fetch_mock:
        update_book_metadata.main()
    return fetch_mock


def front_matter_of(book_file) -> dict:
    return yaml.safe_load(book_file.read_text(encoding="utf-8").split("---", 2)[1])


class TestMainFrontMatterParsing:
    def test_blank_qid_does_not_swallow_next_field(self, tmp_path, monkeypatch):
        book_file = tmp_path / "book.md"
        original = "---\ntitle: Hyperion\nwikidata_qid:\nisbn: 978-0-553-28368-3\n---\nText.\n"
        book_file.write_text(original, encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["update_book_metadata.py", str(book_file)])

        with (
            patch("update_book_metadata.search_book_entity", return_value=[]) as search_mock,
            patch("update_book_metadata.fetch_metadata") as fetch_mock,
            pytest.raises(SystemExit),
        ):
            update_book_metadata.main()

        # A blank QID means "search", not "use the next line as the QID".
        search_mock.assert_called_once()
        fetch_mock.assert_not_called()
        assert book_file.read_text(encoding="utf-8") == original

    @pytest.mark.parametrize("indent", ["", "  ", "    "])
    def test_list_fields_are_replaced_at_any_indent(self, tmp_path, monkeypatch, indent):
        book_file = tmp_path / "book.md"
        book_file.write_text(
            "---\ntitle: Hyperion\n"
            f"awards:\n{indent}- locus\n{indent}- nebula\n"
            f"same_as_urls:\n{indent}- https://old.example/one\n{indent}- https://old.example/two\n"
            "rating: 5\n---\nText.\n",
            encoding="utf-8",
        )

        run_main(monkeypatch, book_file, "--qid", "Q1", "--only", "awards,same_as_urls")

        fm = front_matter_of(book_file)
        assert fm["awards"] == ["hugo"]
        assert fm["same_as_urls"] == NEW_METADATA["same_as_urls"]
        assert fm["title"] == "Hyperion"
        assert fm["rating"] == 5
        assert "old.example" not in book_file.read_text(encoding="utf-8")

    def test_comments_and_unmanaged_fields_are_preserved(self, tmp_path, monkeypatch):
        book_file = tmp_path / "book.md"
        head = "---\n# Review metadata\ntitle: Hyperion\n\n# Ratings\nrating: 5\n"
        book_file.write_text(head + "awards:\n  - locus\n---\nText.\n", encoding="utf-8")

        run_main(monkeypatch, book_file, "--qid", "Q1", "--only", "awards")

        assert book_file.read_text(encoding="utf-8") == head + "awards:\n  - hugo\n---\nText.\n"

    def test_unparseable_result_leaves_file_unchanged(self, tmp_path, monkeypatch):
        book_file = tmp_path / "book.md"
        original = "---\ntitle: [unclosed\n---\nText.\n"
        book_file.write_text(original, encoding="utf-8")

        with pytest.raises(SystemExit) as excinfo:
            run_main(monkeypatch, book_file, "--qid", "Q1")

        assert excinfo.value.code not in (0, None)
        assert book_file.read_text(encoding="utf-8") == original


class TestMainFieldSelection:
    """Field selection, tested through main() on real files."""

    def test_only_writes_just_the_named_fields(self, tmp_path, monkeypatch):
        book_file = tmp_path / "book.md"
        book_file.write_text("---\ntitle: Hyperion\nisbn: old\n---\nText.\n", encoding="utf-8")

        run_main(monkeypatch, book_file, "--qid", "Q1", "--only", "awards,isbn")

        fm = front_matter_of(book_file)
        assert fm == {"title": "Hyperion", "isbn": "978-0-553-28368-3", "awards": ["hugo"]}

    def test_unknown_only_field_exits_without_fetching(self, tmp_path, monkeypatch):
        book_file = tmp_path / "book.md"
        original = "---\ntitle: Hyperion\n---\nText.\n"
        book_file.write_text(original, encoding="utf-8")

        monkeypatch.setattr(
            sys,
            "argv",
            ["update_book_metadata.py", str(book_file), "--qid", "Q1", "--only", "awards,bogus"],
        )

        with (
            patch("update_book_metadata.fetch_metadata") as fetch_mock,
            pytest.raises(SystemExit) as excinfo,
        ):
            update_book_metadata.main()

        assert excinfo.value.code == 1
        fetch_mock.assert_not_called()
        assert book_file.read_text(encoding="utf-8") == original

    def test_force_never_overwrites_existing_value_with_null(self, tmp_path, monkeypatch):
        book_file = tmp_path / "book.md"
        book_file.write_text(
            "---\ntitle: Hyperion\nawards:\n  - locus\nisbn: old\n---\nText.\n", encoding="utf-8"
        )

        run_main(
            monkeypatch,
            book_file,
            "--qid",
            "Q1",
            "--force",
            metadata={**NEW_METADATA, "awards": None},
        )

        fm = front_matter_of(book_file)
        assert fm["awards"] == ["locus"]
        assert fm["isbn"] == "978-0-553-28368-3"

    def test_default_mode_adds_only_missing_fields(self, tmp_path, monkeypatch):
        book_file = tmp_path / "book.md"
        book_file.write_text(
            "---\ntitle: Hyperion\nwikidata_qid: Q1\nisbn: old\n---\nText.\n", encoding="utf-8"
        )

        run_main(monkeypatch, book_file)

        fm = front_matter_of(book_file)
        assert fm["isbn"] == "old"
        assert fm["awards"] == ["hugo"]
        assert fm["date_published"] == datetime.date(1989, 5, 26)


class TestRequests:
    """Which Wikidata entities each kind of update asks for."""

    @pytest.mark.parametrize(
        ("flags", "existing", "fetched"),
        [
            # Awards need the award entities; the ISBN needs the editions.
            (["--only", "isbn"], "", {"Q1", "Q10", "Q11"}),
            (["--only", "awards"], "", {"Q1", "Q20", "Q21", "Q22", "Q30"}),
            (["--only", "date_published"], "", {"Q1"}),
            (["--only", "wikidata_qid"], "", set()),
            # Without flags, only the missing fields.
            ([], "isbn: null\nawards:\n  - hugo\n", {"Q1"}),
            (
                [],
                "wikidata_qid: Q1\nisbn: x\nawards: []\ndate_published: 1989\nsame_as_urls:\n",
                set(),
            ),
        ],
    )
    def test_only_the_needed_entities_are_fetched(
        self, tmp_path, monkeypatch, flags, existing, fetched
    ):
        book_file = tmp_path / "book.md"
        book_file.write_text(f"---\ntitle: Novel\n{existing}---\nBody.\n", encoding="utf-8")
        api = FakeWikidataApi(BOOK_GRAPH)
        argv = ["update_book_metadata.py", str(book_file), "--qid", "Q1", *flags]
        monkeypatch.setattr(sys, "argv", argv)

        with patch("wikidata_utils.api_get", side_effect=api):
            update_book_metadata.main()

        assert set(api.fetched) == fetched


class TestFileHandling:
    @pytest.mark.parametrize(
        ("opening", "closing"), [("---\n", "---\n"), ("--- \n", "---  \n"), ("---\n", "---")]
    )
    def test_everything_but_the_new_field_is_unchanged(
        self, tmp_path, monkeypatch, opening, closing
    ):
        text = "title: 'Odd'   # comment\nnotes: |\n  one\n  ---\n  two\n\nlist: [a,  b]\n"
        body = "" if closing == "---" else "\n  Body  \n---\nMore\n"
        book_file = tmp_path / "book.md"
        book_file.write_text(opening + text + closing + body, encoding="utf-8")

        run_main(monkeypatch, book_file, "--qid", "Q1", "--only", "isbn")

        added = 'isbn: "978-0-553-28368-3"\n'
        assert book_file.read_text(encoding="utf-8") == opening + text + added + closing + body

    @pytest.mark.parametrize(
        "content", ["No front matter.\n", "---\ntitle: X\n", "---\n[bad\n---\n", "---\n- a\n---\n"]
    )
    def test_invalid_front_matter_is_never_rewritten(self, tmp_path, monkeypatch, content):
        book_file = tmp_path / "book.md"
        book_file.write_text(content, encoding="utf-8")

        with pytest.raises(SystemExit) as exit_info:
            run_main(monkeypatch, book_file, "--qid", "Q1")

        assert exit_info.value.code == 1
        assert book_file.read_text(encoding="utf-8") == content

    def test_the_first_author_in_a_list_ranks_the_candidates(self, tmp_path, monkeypatch):
        book_file = tmp_path / "book.md"
        book_file.write_text(
            "---\ntitle: The Difference Engine\nbook_authors:\n  - William Gibson\n---\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(sys, "argv", ["update_book_metadata.py", str(book_file)])
        with (
            patch("update_book_metadata.search_book_entity", return_value=[]) as search,
            pytest.raises(SystemExit),
        ):
            update_book_metadata.main()
        search.assert_called_once_with("The Difference Engine", "William Gibson")

    def test_meaningful_trailing_newlines_are_kept(self, tmp_path, monkeypatch):
        text = "title: T\nnotes: |+\n  first\n\n\n"
        book_file = tmp_path / "book.md"
        book_file.write_text(f"---\n{text}---\nBody\n", encoding="utf-8")

        run_main(monkeypatch, book_file, "--qid", "Q1", "--only", "wikidata_qid")

        expected = f"---\n{text}wikidata_qid: Q1\n---\nBody\n"
        assert book_file.read_text(encoding="utf-8") == expected
        assert front_matter_of(book_file)["notes"] == "first\n\n\n"

    @pytest.mark.parametrize(
        "field",
        [
            pytest.param('"wikidata_qid": Q9', id="quoted key"),
            pytest.param("? wikidata_qid\n: Q9", id="explicit key"),
            pytest.param("wikidata_qid : Q9", id="space before the colon"),
            pytest.param("wikidata_qid: &q Q9\nother: *q", id="anchor used elsewhere"),
        ],
    )
    def test_a_field_it_cannot_replace_is_refused(self, tmp_path, monkeypatch, field):
        book_file = tmp_path / "book.md"
        content = f"---\ntitle: T\n{field}\n---\nBody\n"
        book_file.write_text(content, encoding="utf-8")

        with pytest.raises(SystemExit) as exit_info:
            run_main(monkeypatch, book_file, "--qid", "Q1", "--force")

        assert exit_info.value.code == 1
        assert book_file.read_text(encoding="utf-8") == content
