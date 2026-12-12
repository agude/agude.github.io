"""Tests for blog.ranking.ranked_list and the commands that move ratings in and out of it."""

from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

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
    def test_moving_a_book_and_moving_it_back_restores_the_real_page(self):
        content = REAL_PAGE.read_bytes().decode()
        parts = split_front_matter(content)
        ratings = read_ranked_list(parts)
        last_best = [title for title, rating in ratings.items() if rating == 5][-1]
        moved = with_ranked_list(parts, ratings | {last_best: 4})
        assert moved != content
        assert with_ranked_list(split_front_matter(moved), ratings) == content

    def test_the_same_ratings_change_no_byte(self):
        parts = page("# 4 Stars\n\n- One  # signed\n# 5 Stars\n- 'Two'\n")
        assert with_ranked_list(parts, read_ranked_list(parts)) == "".join(parts)

    def test_a_comment_on_a_title_is_not_lost(self):
        parts = page("  # 5 Stars\n  - One  # signed\n")
        with pytest.raises(ValueError, match="comment"):
            with_ranked_list(parts, {"One": 4})

    def test_a_hash_in_a_title_is_not_a_comment(self):
        parts = page("  # 5 Stars\n  - 'Book #1 # x'\n  - C#\n")
        assert "# 4 Stars" in with_ranked_list(parts, {"Book #1 # x": 4, "C#": 4})

    @given(st.lists(st.tuples(st.integers(1, 5), st.integers(1, 5)), min_size=1, max_size=12))
    def test_the_list_agrees_with_the_reviews_after_an_update(self, tiers):
        old = {f"Book {number}": tier for number, (tier, _) in enumerate(tiers)}
        new = {f"Book {number}": rating for number, (_, rating) in enumerate(tiers)}
        start = "".join(f"  # {tier} Stars\n  - {title}\n" for title, tier in old.items())

        updated = split_front_matter(with_ranked_list(page(start), new))

        result = read_ranked_list(updated)
        assert result == new
        for tier in set(new.values()):
            assert [t for t in result if new[t] == tier] == [t for t in new if new[t] == tier]
        assert with_ranked_list(updated, result) == "".join(updated)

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


def test_update_list_moves_books_to_the_tier_of_their_review(library):
    before = files(library)
    assert main(["ranking", "update-list"]) == 0
    moved = "  # 5 Stars\n  - Dune\n  # 4 Stars\n  - Emma\n  - Hyperion\n"
    assert files(library) == before | {str(PAGE): f"---\nranked_list:\n{moved}---\nBody.\n"}


def test_update_reviews_gives_reviews_the_rating_of_their_tier(library):
    before = files(library)
    assert main(["ranking", "update-reviews"]) == 0
    assert files(library) == before | {
        "_books/dune.md": "---\ntitle: Dune\nrating: 4 # up\n---\nrating: 4\n",
        "_books/emma.md": "---\ntitle: 'EMMA'\nrating: 5\n---\nText.\n",
    }


@pytest.mark.parametrize("command", ["update-list", "update-reviews"])
def test_a_dry_run_shows_the_changes_and_writes_nothing(library, capsys, command):
    before = files(library)
    assert main(["ranking", command, "--dry-run"]) == 0
    output = capsys.readouterr().out
    assert "Dune" in output
    assert "Emma" in output
    assert "Hyperion" not in output
    assert files(library) == before


@pytest.mark.parametrize("command", ["update-list", "update-reviews"])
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
    add(library, name, text)
    before = files(library)
    assert main(["ranking", command]) == 1
    assert named in capsys.readouterr().err
    assert files(library) == before


class TestValidate:
    @pytest.fixture
    def built(self, library):
        """The library with its ranking in order, and a page for each current review."""
        assert main(["ranking", "update-list"]) == 0
        for name in ("dune", "emma", "hyperion"):
            self.publish(library, name)
        return library

    @staticmethod
    def publish(site, name: str) -> None:
        add(site, f"_site/books/{name}/index.html", "<!DOCTYPE html>")

    def test_a_complete_ranking_passes(self, built):
        # The archived review is published too, and needs no place of its own.
        self.publish(built, "hyperion/review-2023-10-17")
        assert main(["ranking", "validate"]) == 0

    @pytest.mark.parametrize("rating", ["2", "'2'", "9"])
    def test_a_published_rated_review_must_be_ranked(self, built, capsys, rating):
        add(built, "_books/new.md", f"---\ntitle: New One\nrating: {rating}\n---\n")
        self.publish(built, "new")
        assert main(["ranking", "validate"]) == 1
        assert "'New One'" in capsys.readouterr().err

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


def test_the_two_updates_settle(library):
    # After one brings the sides together, neither has anything to do.
    assert main(["ranking", "update-reviews"]) == 0
    settled = files(library)
    assert main(["ranking", "update-list"]) == 0
    assert main(["ranking", "update-reviews"]) == 0
    assert files(library) == settled


def test_an_unrated_book_that_is_not_ranked_blocks_nothing(library):
    add(library, "_books/draft.md", "---\ntitle: Draft\nrating: null\n---\n")
    assert main(["ranking", "update-reviews"]) == 0
    assert "rating: 5" in files(library)["_books/emma.md"]


def test_update_reviews_writes_nothing_if_one_review_cannot_be_edited(library, capsys):
    add(library, "_books/hyperion.md", "---\ntitle: Hyperion\nrating: &x 1\n---\n")
    before = files(library)
    assert main(["ranking", "update-reviews"]) == 1
    assert "hyperion.md" in capsys.readouterr().err
    assert files(library) == before


@pytest.mark.parametrize("command", ["extract", "update-list", "update-reviews"])
@pytest.mark.parametrize("broken", ["_books/dune.md", str(PAGE)])
@pytest.mark.parametrize("text", ["---\ntitle: Never closed\n", "---\n[bad\n---\n", "None.\n"])
def test_invalid_front_matter_is_named_before_any_write(library, capsys, command, broken, text):
    (library / STATE_FILE).parent.mkdir(parents=True)
    add(library, broken, text)
    before = files(library)
    assert main(["ranking", command]) == 1
    assert Path(broken).name in capsys.readouterr().err
    assert files(library) == before
