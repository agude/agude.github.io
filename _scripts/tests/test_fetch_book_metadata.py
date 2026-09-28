"""Tests for metadata/fetch_book_metadata.py pure functions."""

import sys
from unittest.mock import patch

import fetch_book_metadata
from fetch_book_metadata import EDITION_PROPERTY_MAP, format_yaml


class TestFormatYaml:
    def test_full_metadata(self):
        result = format_yaml(
            isbn="978-0-553-28368-3",
            date_published="1989-05",
            urls=["https://www.wikidata.org/wiki/Q302026"],
            title="Hyperion",
        )
        assert "# Hyperion" in result
        assert "isbn: 978-0-553-28368-3" in result
        assert "date_published: 1989-05" in result
        assert "same_as_urls:" in result
        assert "https://www.wikidata.org/wiki/Q302026" in result

    def test_no_isbn(self):
        result = format_yaml(
            isbn=None,
            date_published="2020",
            urls=["https://example.com"],
            title="Test Book",
        )
        assert "isbn" not in result
        assert "date_published: 2020" in result

    def test_no_date(self):
        result = format_yaml(
            isbn="978-0-123-45678-9",
            date_published=None,
            urls=["https://example.com"],
            title="Test Book",
        )
        assert "date_published" not in result
        assert "isbn: 978-0-123-45678-9" in result

    def test_no_urls(self):
        result = format_yaml(
            isbn="978-0-123-45678-9",
            date_published="2020",
            urls=[],
            title="Test Book",
        )
        assert "same_as_urls" not in result

    def test_multiple_urls(self):
        result = format_yaml(
            isbn=None,
            date_published=None,
            urls=["https://one.com", "https://two.com"],
            title="Test",
        )
        assert "  - " in result
        assert "https://one.com" in result
        assert "https://two.com" in result

    def test_title_as_comment(self):
        result = format_yaml(
            isbn=None,
            date_published=None,
            urls=[],
            title="Some Book Title",
        )
        assert result.startswith("# Some Book Title")


class TestMain:
    def test_title_search_only_prints_candidates(self, monkeypatch, capsys):
        candidates = [
            {
                "id": "Q1",
                "label": "Hyperion",
                "description": "science fiction novel",
                "aliases": ["Hyperion Cantos"],
            }
        ]
        monkeypatch.setattr(sys, "argv", ["fetch_book_metadata.py", "Hyperion"])

        with (
            patch("fetch_book_metadata.search_entity", return_value=candidates),
            patch("fetch_book_metadata.fetch_entity") as fetch_mock,
        ):
            fetch_book_metadata.main()

        fetch_mock.assert_not_called()
        output = capsys.readouterr().err
        assert "Q1" in output
        assert "selected" not in output.lower()

    def test_non_qid_argument_is_query_only(self, monkeypatch):
        monkeypatch.setattr(sys, "argv", ["fetch_book_metadata.py", "Q-not-valid"])

        with patch("fetch_book_metadata.search_entity") as search_mock:
            fetch_book_metadata.main()

        search_mock.assert_called_once_with("Q-not-valid")

    def test_work_qid_does_not_emit_edition_claims(self, monkeypatch, capsys):
        monkeypatch.setattr(sys, "argv", ["fetch_book_metadata.py", "Q1"])
        work = {"labels": {"en": {"value": "Test Work"}}}

        with (
            patch("fetch_book_metadata.fetch_entity", return_value=work) as fetch_mock,
            patch("fetch_book_metadata.get_claim_strings") as isbn_mock,
            patch("fetch_book_metadata.get_claim_time") as date_mock,
            patch("fetch_book_metadata.extract_same_as_urls") as urls_mock,
        ):
            fetch_book_metadata.main()

        fetch_mock.assert_called_once_with("Q1")
        isbn_mock.assert_not_called()
        date_mock.assert_not_called()
        urls_mock.assert_not_called()
        output = capsys.readouterr()
        assert output.out == "# Test Work\n"
        assert "No edition metadata fetched" in output.err

    def test_explicit_edition_qid_emits_only_edition_claims(self, monkeypatch, capsys):
        monkeypatch.setattr(
            sys,
            "argv",
            ["fetch_book_metadata.py", "Q1", "--edition-qid", "Q2"],
        )
        work = {"labels": {"en": {"value": "Test Work"}}}
        edition = {"labels": {"en": {"value": "Test Edition"}}}

        with (
            patch("fetch_book_metadata.fetch_entity", side_effect=[work, edition]),
            patch("fetch_book_metadata.get_claim_strings", return_value=["978-0-123-45678-9"]),
            patch("fetch_book_metadata.get_claim_time", return_value="2020-01"),
            patch(
                "fetch_book_metadata.extract_same_as_urls",
                return_value=["https://www.wikidata.org/wiki/Q2"],
            ) as urls_mock,
        ):
            fetch_book_metadata.main()

        urls_mock.assert_called_once_with(edition, "Q2", EDITION_PROPERTY_MAP)
        output = capsys.readouterr().out
        assert "# Test Edition" in output
        assert "isbn: 978-0-123-45678-9" in output
        assert "date_published: 2020-01" in output
        assert "https://www.wikidata.org/wiki/Q2" in output
