"""Tests for blog.ranking.ranked_list and the commands that move ratings in and out of it."""

from pathlib import Path

import pytest

from blog.cli import main
from blog.front_matter import parse_front_matter, split_front_matter
from blog.ranking.ranked_list import PAGE, read_ranked_list, with_ranked_list
from blog.ranking.state import STATE_FILE

REAL_PAGE = Path(__file__).resolve().parents[2] / PAGE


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


class TestWriting:
    def test_the_real_page_comes_back_byte_for_byte(self):
        content = REAL_PAGE.read_bytes().decode()
        parts = split_front_matter(content)
        assert with_ranked_list(parts, read_ranked_list(parts)) == content

    @pytest.mark.parametrize("title", ["No", "null", "123", "Book #1", "A: B", "'Q'", 'Say "hi"'])
    def test_titles_stay_strings(self, title):
        parts = page("  # 5 Stars\n  - Old\n")
        assert parse_front_matter(with_ranked_list(parts, {title: 3}))["ranked_list"] == [title]

    def test_only_the_list_changes(self):
        parts = split_front_matter(
            "---\r\na: 'x' # y\r\nranked_list: # best first\r\n- Old\r\n"
            "# 1 Star\r\n\r\n# next\r\nb: |+\r\n  z\r\n\r\n---\r\n- Old\r\n".replace(
                "- Old", "# 4 Stars\r\n- Old", 1
            )
        )
        assert with_ranked_list(parts, {"B": 4, "A": 5, "C": 4}) == (
            "---\r\na: 'x' # y\r\nranked_list: # best first\r\n"
            "  # 5 Stars\r\n  - A\r\n  # 4 Stars\r\n  - B\r\n  - C\r\n"
            "\r\n# next\r\nb: |+\r\n  z\r\n\r\n---\r\n- Old\r\n"
        )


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


def test_pull_ratings_moves_books_to_the_tier_of_their_review(library):
    before = files(library)
    assert main(["ranking", "pull-ratings"]) == 0
    moved = "  # 5 Stars\n  - Dune\n  # 4 Stars\n  - Emma\n  - Hyperion\n"
    assert files(library) == before | {str(PAGE): f"---\nranked_list:\n{moved}---\nBody.\n"}


def test_push_ratings_gives_reviews_the_rating_of_their_tier(library):
    before = files(library)
    assert main(["ranking", "push-ratings"]) == 0
    assert files(library) == before | {
        "_books/dune.md": "---\ntitle: Dune\nrating: 4 # up\n---\nrating: 4\n",
        "_books/emma.md": "---\ntitle: 'EMMA'\nrating: 5\n---\nText.\n",
    }


@pytest.mark.parametrize("command", ["pull-ratings", "push-ratings"])
def test_a_dry_run_shows_the_changes_and_writes_nothing(library, capsys, command):
    before = files(library)
    assert main(["ranking", command, "--dry-run"]) == 0
    output = capsys.readouterr().out
    assert "Dune" in output
    assert "Emma" in output
    assert "Hyperion" not in output
    assert files(library) == before


@pytest.mark.parametrize("command", ["pull-ratings", "push-ratings"])
@pytest.mark.parametrize(
    ("name", "text", "named"),
    [
        pytest.param("_books/copy.md", "---\ntitle: dune\n---\n", "copy.md", id="same title"),
        pytest.param("_books/dune.md", "---\ntitle: Other\n---\n", "Dune", id="no review"),
        pytest.param("_books/dune.md", "---\ntitle: Dune\nrating:\n---\n", "Dune", id="unrated"),
    ],
)
def test_a_book_without_one_rated_review_stops_everything(
    library, capsys, command, name, text, named
):
    add(library, name, text)
    before = files(library)
    assert main(["ranking", command]) == 1
    assert named in capsys.readouterr().err
    assert files(library) == before


def test_push_ratings_writes_nothing_if_one_review_cannot_be_edited(library, capsys):
    add(library, "_books/hyperion.md", "---\ntitle: Hyperion\nrating: &x 1\n---\n")
    before = files(library)
    assert main(["ranking", "push-ratings"]) == 1
    assert "hyperion.md" in capsys.readouterr().err
    assert files(library) == before


@pytest.mark.parametrize("command", ["extract", "pull-ratings", "push-ratings"])
@pytest.mark.parametrize("broken", ["_books/dune.md", str(PAGE)])
@pytest.mark.parametrize("text", ["---\ntitle: Never closed\n", "---\n[bad\n---\n", "None.\n"])
def test_invalid_front_matter_is_named_before_any_write(library, capsys, command, broken, text):
    (library / STATE_FILE).parent.mkdir(parents=True)
    add(library, broken, text)
    before = files(library)
    assert main(["ranking", command]) == 1
    assert Path(broken).name in capsys.readouterr().err
    assert files(library) == before
