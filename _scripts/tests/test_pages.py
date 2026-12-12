"""Tests for blog.content.pages and `blog content pages`."""

import pytest

from blog.cli import main
from blog.front_matter import parse_front_matter


def add(site, name: str, text: str) -> None:
    path = site / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def pages(site) -> set[str]:
    return {str(path.relative_to(site / "books")) for path in site.glob("books/*/*.md")}


def test_each_author_and_series_gets_one_page(site):
    add(site, "_books/a.md", "---\nbook_authors: Jane Doe\nseries: The Series\n---\n")
    add(site, "_books/b.md", "---\nbook_authors:\n  - John Roe\n  - Jane Doe\nseries: null\n---\n")

    assert main(["content", "pages"]) == 0

    assert pages(site) == {"authors/jane_doe.md", "authors/john_roe.md", "series/the_series.md"}


def test_existing_pages_and_pen_names_are_left_alone(site):
    # The page ends at its front matter, as new pages do.
    page = "---\ntitle: Iain M. Banks\npen_names:\n  - Iain Banks\n---"
    add(site, "books/authors/iain_m_banks.md", page)
    add(site, "books/series/culture.md", "---\ntitle: Culture\n---\nmine")
    review = "---\nbook_authors: [Iain Banks, Iain M. Banks]\nseries: Culture\n---\n"
    add(site, "_books/a.md", review)

    assert main(["content", "pages"]) == 0

    assert pages(site) == {"authors/iain_m_banks.md", "series/culture.md"}
    assert (site / "books/series/culture.md").read_text(
        encoding="utf-8"
    ) == "---\ntitle: Culture\n---\nmine"
    assert (site / "books/authors/iain_m_banks.md").read_text(encoding="utf-8") == page


def test_a_name_that_is_not_spelled_like_its_page_is_refused(site, capsys):
    # The site would not link the review to the page.
    add(site, "books/authors/iain_m_banks.md", "---\ntitle: Iain M. Banks\n---")
    add(site, "_books/a.md", "---\nbook_authors: Iain M Banks\n---\n")
    assert main(["content", "pages"]) == 1
    errors = capsys.readouterr().err
    assert "Iain M Banks" in errors
    assert "Iain M. Banks" in errors


def test_a_name_without_a_filename_can_be_a_pen_name(site):
    add(site, "books/authors/x.md", "---\ntitle: X\npen_names: [A&B]\n---")
    add(site, "_books/a.md", "---\nbook_authors: A&B\n---\n")
    assert main(["content", "pages"]) == 0
    assert pages(site) == {"authors/x.md"}


@pytest.mark.parametrize("name", ["No: A Story", "null", "123", "Title # One"])
def test_names_stay_strings(site, name):
    add(site, "_books/a.md", f"---\nbook_authors: '{name}'\nseries: '{name}'\n---\n")
    assert main(["content", "pages"]) == 0
    for path in site.glob("books/*/*.md"):
        fields = parse_front_matter(path.read_text(encoding="utf-8"))
        assert fields["title"] == name
        assert name in fields["description"]
    assert len(pages(site)) == 2


def test_an_author_page_has_a_blank_qid(site):
    # The build fails on the blank field, so a person fills it in.
    add(site, "_books/a.md", "---\nbook_authors: Jane Doe\n---\n")
    main(["content", "pages"])
    fields = parse_front_matter((site / "books/authors/jane_doe.md").read_text(encoding="utf-8"))
    assert fields["wikidata_qid"] is None


@pytest.mark.parametrize(
    "bad", ["---\n[invalid yaml\n---\n", "---\ntitle: X\n", "---\nseries: A&B\n---\n"]
)
def test_an_invalid_review_is_named_and_nothing_is_written(site, capsys, bad):
    add(site, "_books/good.md", "---\nbook_authors: Jane Doe\n---\n")
    add(site, "_books/z_broken.md", bad)
    assert main(["content", "pages"]) == 1
    assert "z_broken.md" in capsys.readouterr().err
    assert pages(site) == set()


@pytest.mark.parametrize(
    "fields", ['book_authors: ["A. B", "A B"]', "series: A. B\n---\n"], ids=["authors", "series"]
)
def test_two_names_for_one_new_page_are_refused(site, capsys, fields):
    add(site, "_books/a.md", f"---\n{fields}\n---\n")
    add(site, "_books/b.md", "---\nseries: A B\n---\n")
    assert main(["content", "pages"]) == 1
    errors = capsys.readouterr().err
    assert all(text in errors for text in ("'A. B'", "'A B'", "a_b.md"))
    assert pages(site) == set()


def test_root_names_another_checkout(site, tmp_path, monkeypatch):
    add(site, "_books/a.md", "---\nbook_authors: Jane Doe\n---\n")
    monkeypatch.chdir(tmp_path)
    assert main(["content", "pages"]) == 1
    assert main(["content", "pages", "--root", str(site)]) == 0
    assert pages(site) == {"authors/jane_doe.md"}
