"""Reading a ranking, placing a book and checking the published list."""

from pathlib import Path
from urllib.parse import unquote, urlparse

import pytest

from blog.cli import main
from blog.front_matter import split_front_matter
from blog.ranking.ranked_list import PAGE, read_ranked_list


def page(ranked_list: str):
    return split_front_matter(f"---\nranked_list:\n{ranked_list}layout: page\n---\nBody.\n")


class TestReading:
    def test_each_title_gets_the_rating_of_its_tier(self):
        parts = page(
            "  # 5 Stars\n  - One\n\n  - 'Don''t'\n  # 2 Stars\n"
            '  - "He: \\"hi\\""\n  # 1 Star\n  - A---B\n'
        )
        ratings = read_ranked_list(parts)
        assert list(ratings.items()) == [("One", 5), ("Don't", 5), ('He: "hi"', 2), ("A---B", 1)]

    @pytest.mark.parametrize(
        "ranked_list",
        [
            pytest.param("", id="empty"),
            pytest.param("  - One\n", id="no tier"),
            pytest.param("  # 6 Stars\n  - One\n", id="impossible tier"),
            pytest.param("  # 5 Stars\n  - 1984\n", id="number as a title"),
            pytest.param("  # 5 Stars\n  - One\n  - one\n", id="repeated title"),
            pytest.param("  # 5 Stars\n  # note\n  - One\n", id="another comment"),
            pytest.param("  # 5 Stars\n  - One\n    more\n", id="title on two lines"),
            pytest.param("  # 5 Stars\n  [One, Two]\n", id="list on one line"),
            pytest.param("  # 5 Stars\n  - |\n    - One\n", id="title that looks like a list"),
        ],
    )
    def test_a_list_it_could_misread_is_refused(self, ranked_list):
        with pytest.raises(ValueError):
            read_ranked_list(page(ranked_list))


@pytest.fixture
def library(site):
    """A checkout whose ratings and ranked list disagree about Dune and Emma."""
    add(site, "_books/dune.md", "---\ntitle: Dune\nrating: 5 # up\n---\nrating: 4\n")
    add(site, "_books/emma.md", "---\ntitle: 'EMMA'\nrating: 4\n---\nText.\n")
    add(site, "_books/hyperion.md", "---\ntitle: Hyperion\nrating: 4\n---\nText.\n")
    # An archived review has the same title and an older rating.
    archived = "---\ntitle: Hyperion\ncanonical_url: /books/hyperion/\nrating: 1\n---\nOld.\n"
    add(site, "_books/hyperion/review-2023-10-17.md", archived)
    ranked = "  # 5 Stars\n  - Emma\n  # 4 Stars\n  - Hyperion\n  - Dune\n"
    add(site, str(PAGE), f"---\nranked_list:\n{ranked}---\nBody.\n")
    return site


def add(site, name: str, text: str) -> None:
    path = site / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def files(site) -> dict[str, str]:
    paths = [path for path in site.rglob("*") if path.is_file()]
    return {str(path.relative_to(site)): path.read_text(encoding="utf-8") for path in paths}


@pytest.mark.parametrize("command", ["calculate", "validate"])
@pytest.mark.parametrize(
    ("name", "text", "named"),
    [
        pytest.param("_books/copy.md", "---\ntitle: dune\n---\n", "copy.md", id="same title"),
        pytest.param(
            "_books/dune.md", "---\ntitle: Other\n---\n", "no review: 'Dune'", id="no review"
        ),
        pytest.param(
            "_books/dune.md", "---\ntitle: Dune\nrating:\n---\n", "dune.md has no", id="unrated"
        ),
        pytest.param(
            "_books/dune.md", "---\ntitle: Dune\nrating: 9\n---\n", "rating 9", id="bad rating"
        ),
    ],
)
def test_a_book_without_one_rated_review_stops_everything(
    library, capsys, command, name, text, named
):
    add(library, "_site/books/emma/index.html", "Emma")
    add(library, name, text)
    before = files(library)
    assert main(["ranking", command]) == 1
    assert named in capsys.readouterr().err
    assert files(library) == before


class TestValidate:
    @pytest.fixture
    def built(self, library):
        """The library with its ranking in order, and a page for each current review."""
        ranked = "  # 5 Stars\n  - Dune\n  # 4 Stars\n  - Emma\n  - Hyperion\n"
        add(library, str(PAGE), f"---\nranked_list:\n{ranked}---\n")
        for name in ("dune", "emma", "hyperion"):
            self.publish(library, name)
        return library

    @staticmethod
    def publish(site, name: str) -> None:
        add(site, f"_site/books/{name}/index.html", "<!DOCTYPE html>")

    def test_placing_a_book_before_and_after_publication(self, built, calculator, capsys):
        add(built, "_books/new.md", "---\ntitle: New Book\nrating: 4\n---\n")
        assert main(["ranking", "validate"]) == 0
        assert "New Book" not in calculator()
        self.publish(built, "new")
        assert main(["ranking", "validate"]) == 1
        assert "New Book" in capsys.readouterr().err
        assert "New Book" not in calculator()
        page_path = built / PAGE
        page_path.write_text(page_path.read_text().replace("  - Emma", "  - New Book\n  - Emma"))
        assert main(["ranking", "validate"]) == 0

    def test_a_complete_ranking_passes(self, built):
        # The archived review is published too, and needs no place of its own.
        self.publish(built, "hyperion/review-2023-10-17")
        assert main(["ranking", "validate"]) == 0

    @pytest.mark.parametrize("rating", ["2", "'2'", "9"])
    def test_a_published_rated_review_must_be_ranked(self, built, capsys, rating):
        add(built, "_books/new.md", f"---\ntitle: New One\nrating: {rating}\n---\n")
        self.publish(built, "new")
        assert main(["ranking", "validate"]) == 1
        error = capsys.readouterr().err
        assert "'New One'" in error
        expected = "rating 9" if rating == "9" else "rating 2"
        assert expected in error

    def test_a_draft_or_a_review_without_a_page_need_not_be(self, built):
        add(built, "_books/draft.md", "---\ntitle: Draft\nrating: null\n---\n")
        self.publish(built, "draft")
        # The build writes no page for a future or an unpublished review.
        add(built, "_books/future.md", "---\ntitle: Future\nrating: 3\n---\n")
        assert main(["ranking", "validate"]) == 0

    def test_every_problem_is_listed(self, built, capsys):
        add(built, "_books/new.md", "---\ntitle: New\nrating: 2\n---\n")
        self.publish(built, "new")
        ranked = "  # 4 Stars\n  - Emma\n  # 5 Stars\n  - Hyperion\n  - Ghost\n"
        add(built, str(PAGE), f"---\nranked_list:\n{ranked}---\n")
        assert main(["ranking", "validate"]) == 1
        errors = capsys.readouterr().err
        for part in ("'New'", "'Dune'", "'Ghost'", "'Hyperion' is under 5", "not in order"):
            assert part in errors
        assert "'Emma'" not in errors

    def test_it_changes_nothing(self, built):
        before = files(built)
        main(["ranking", "validate"])
        assert files(built) == before

    def test_another_built_site_can_be_named(self, built):
        (built / "_site").rename(built / "other site")
        assert main(["ranking", "validate"]) == 1
        assert main(["ranking", "validate", "--site-dir", "other site"]) == 0


@pytest.mark.parametrize("command", ["calculate", "validate"])
@pytest.mark.parametrize("broken", ["_books/dune.md", str(PAGE)])
@pytest.mark.parametrize("text", ["---\ntitle: Never closed\n", "---\n[bad\n---\n", "None.\n"])
def test_invalid_front_matter_is_named_before_any_write(library, capsys, command, broken, text):
    add(library, broken, text)
    before = files(library)
    assert main(["ranking", command]) == 1
    assert Path(broken).name in capsys.readouterr().err
    assert files(library) == before


@pytest.fixture
def calculator(monkeypatch):
    """Read the page handed to the system browser and remove the temporary file."""
    opened = []
    monkeypatch.setattr("webbrowser.open", lambda uri: opened.append(uri) or True)

    def generate():
        assert main(["ranking", "calculate"]) == 0
        page = Path(unquote(urlparse(opened.pop()).path))
        try:
            return page.read_text(encoding="utf-8")
        finally:
            page.unlink()

    return generate


def test_calculator_keeps_the_list_order_despite_rating_changes(library, calculator):
    add(library, "_books/new.md", "---\ntitle: New Book\nrating: 3\n---\n")
    before = files(library)
    html = calculator()
    assert html.index("EMMA") < html.index("Hyperion") < html.index("Dune")
    assert html.count("Hyperion") == 1
    assert "New Book" not in html
    assert files(library) == before


def test_calculator_escapes_titles_and_only_loads_local_covers(library, calculator):
    add(library, "books/covers/é #1.jpg", "cover")
    add(
        library,
        "_books/emma.md",
        "---\ntitle: EMMA\nrating: 4\nimage: '/books/covers/é #1.jpg'\n---\n",
    )
    add(
        library,
        "_books/dune.md",
        "---\ntitle: Dune\nrating: 5\nimage: /books/covers/../../_config.yml\n---\n",
    )
    title = "A #1: </strong> & <script>"
    add(library, "_books/new.md", f"---\ntitle: '{title}'\nrating: 4\n---\n")
    add(
        library,
        str(PAGE),
        f"---\nranked_list:\n  # 4 Stars\n  - Emma\n  - Dune\n  - '{title}'\n---\n",
    )
    html = calculator()
    assert "A #1: &lt;/strong&gt; &amp; &lt;script&gt;" in html
    assert (library / "books/covers/é #1.jpg").resolve().as_uri() in html
    assert "_config.yml" not in html
