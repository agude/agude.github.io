"""Tests for content/make_pages.py pure functions."""

import make_pages
import pytest
import yaml
from make_pages import (
    build_known_authors,
    extract_metadata_from_books,
    normalize_filename,
)


class TestNormalizeFilename:
    def test_lowercases(self):
        assert normalize_filename("John Smith") == "john_smith"

    def test_replaces_special_chars(self):
        assert normalize_filename("O'Brien") == "o_brien"
        assert normalize_filename("Name-With-Hyphens") == "name-with-hyphens"  # hyphens preserved

    def test_replaces_spaced_ampersand_with_and(self):
        assert normalize_filename("Strange & Norrell") == "strange_and_norrell"
        assert normalize_filename("Fafhrd & the Gray Mouser") == "fafhrd_and_the_gray_mouser"
        assert normalize_filename("Strange\t&\u00a0Norrell") == "strange_and_norrell"

    @pytest.mark.parametrize(
        "name",
        [
            "Strange&Norrell",
            "Strange &Norrell",
            "Strange& Norrell",
            "& Norrell",
            "Strange &",
            "Strange && Norrell",
            "Strange & & Norrell",
            "Strange &amp; Norrell",
        ],
    )
    def test_rejects_ampersand_without_whitespace_on_both_sides(self, name):
        with pytest.raises(ValueError, match="without whitespace on both sides"):
            normalize_filename(name)

    def test_collapses_multiple_underscores(self):
        assert normalize_filename("Name   With   Spaces") == "name_with_spaces"

    def test_strips_leading_trailing_underscores(self):
        assert normalize_filename("_Name_") == "name"
        assert normalize_filename("__test__") == "test"

    def test_handles_unicode(self):
        assert normalize_filename("José García") == "josé_garcía"
        assert normalize_filename("Tête-à-Tête") == "tête-à-tête"


class TestInvalidFrontMatter:
    @pytest.mark.parametrize("content", ["---\n[invalid yaml\n---\n", "---\ntitle: X\n"])
    def test_stops_and_names_the_file_before_writing(self, tmp_path, monkeypatch, capsys, content):
        books = tmp_path / "_books"
        books.mkdir()
        (books / "good.md").write_text("---\nbook_authors: Jane Doe\n---\n")
        (books / "broken.md").write_text(content)
        monkeypatch.setattr("sys.argv", ["make_pages.py", "--project-root", str(tmp_path)])

        with pytest.raises(SystemExit) as exit_info:
            make_pages.main()

        assert exit_info.value.code == 1
        assert "broken.md" in capsys.readouterr().err
        assert not (tmp_path / "books").exists()


class TestBuildKnownAuthors:
    def test_reads_pen_names_from_a_page_that_ends_at_its_front_matter(self, tmp_path):
        # The page template ends this way. Missing the pen name would create a
        # second page for the same author.
        page = "---\ntitle: Iain M. Banks\npen_names:\n  - Iain Banks\n---"
        (tmp_path / "iain_m_banks.md").write_text(page)
        assert build_known_authors(tmp_path) == {"iain_m_banks", "iain_banks"}


class TestExtractMetadataFromBooks:
    def test_extracts_authors_and_series(self, tmp_path):
        (tmp_path / "book1.md").write_text(
            "---\ntitle: Book 1\nbook_authors: Jane Doe\nseries: Test Series\n---\n"
        )
        (tmp_path / "book2.md").write_text(
            "---\ntitle: Book 2\nbook_authors:\n  - John Smith\n  - Jane Doe\n---\n"
        )

        authors, series = extract_metadata_from_books(tmp_path)
        assert "Jane Doe" in authors
        assert "John Smith" in authors
        assert "Test Series" in series

    def test_deduplicates_authors(self, tmp_path):
        (tmp_path / "book1.md").write_text("---\nbook_authors: Jane Doe\n---\n")
        (tmp_path / "book2.md").write_text("---\nbook_authors: Jane Doe\n---\n")

        authors, _ = extract_metadata_from_books(tmp_path)
        assert authors.count("Jane Doe") == 1

    def test_empty_dir_returns_empty_lists(self, tmp_path):
        authors, series = extract_metadata_from_books(tmp_path)
        assert authors == []
        assert series == []


class TestTemplates:
    def test_author_template_has_wikidata_qid_field(self):
        # Author pages require wikidata_qid. The stub leaves it blank so the
        # build names the missing field until the QID is filled in.
        page = make_pages.TEMPLATES["author"].format(item="Iain M. Banks", title="Iain M. Banks")
        fm = yaml.safe_load(page.strip("-\n"))
        assert "wikidata_qid" in fm
        assert fm["wikidata_qid"] is None


class TestWritePagesYaml:
    @pytest.mark.parametrize("kind", ["author", "series"])
    @pytest.mark.parametrize("item", ["No: A Story", "No", "null", "123", "Title # One"])
    def test_title_round_trips(self, tmp_path, kind, item):
        make_pages.write_pages([item], tmp_path, make_pages.TEMPLATES[kind])

        (page,) = tmp_path.glob("*.md")
        fm = yaml.safe_load(page.read_text(encoding="utf-8").strip("-\n"))
        assert fm["title"] == item
        assert item in fm["description"]


class TestMainAmpersandError:
    def test_bad_name_exits_before_writing_any_page(self, tmp_path, monkeypatch, capsys):
        books = tmp_path / "_books"
        books.mkdir()
        (books / "book.md").write_text(
            '---\nbook_authors: "Susanna Clarke"\nseries: "Strange&Norrell"\n---\n',
            encoding="utf-8",
        )
        monkeypatch.setattr("sys.argv", ["make_pages.py", "--project-root", str(tmp_path)])

        with pytest.raises(SystemExit) as exc:
            make_pages.main()

        assert exc.value.code == 1
        assert "'Strange&Norrell' has an '&' without whitespace" in capsys.readouterr().err
        assert not (tmp_path / "books").exists()
