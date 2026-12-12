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
    add(site, "books/series/culture.md", "mine")
    review = "---\nbook_authors: [Iain Banks, Iain M. Banks]\nseries: Culture\n---\n"
    add(site, "_books/a.md", review)

    assert main(["content", "pages"]) == 0

    assert pages(site) == {"authors/iain_m_banks.md", "series/culture.md"}
    assert (site / "books/series/culture.md").read_text(encoding="utf-8") == "mine"
    assert (site / "books/authors/iain_m_banks.md").read_text(encoding="utf-8") == page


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


def test_root_names_another_checkout(site, tmp_path, monkeypatch):
    add(site, "_books/a.md", "---\nbook_authors: Jane Doe\n---\n")
    monkeypatch.chdir(tmp_path)
    assert main(["content", "pages"]) == 1
    assert main(["content", "pages", "--root", str(site)]) == 0
    assert pages(site) == {"authors/jane_doe.md"}
