"""Tests for `blog ranking extract`: the state file that the ranking tools load."""

import json

import pytest

from blog.cli import main
from blog.ranking.state import STATE_FILE
from blog.ranking.summaries import extract_paragraphs


@pytest.mark.parametrize(
    ("body", "paragraphs"),
    [
        ("", ("", "")),
        ("\nFirst\nline.\n\nSecond.\n\nThird.\n", ("First line.", "Second.")),
        ("{% capture x %}a{% endcapture %}\n\nText.\n", ("Text.", "")),
        ("{% comment %}\na\n{% endcomment %}\n\nText.\n", ("Text.", "")),
        ("the {% book_link 'X' %} is <cite>good</cite>, {{ y }} yes.", ("The is good, yes.", "")),
        # The standard opening says nothing that the tools do not show already.
        (
            "{% book_link page.title %}, by {% author_link x %}, is the first book in "
            "{% series_text y %}. It follows a ship.",
            ("It follows a ship.", ""),
        ),
    ],
)
def test_paragraphs_are_plain_text(body, paragraphs):
    assert extract_paragraphs(body) == paragraphs


@pytest.fixture
def library(site):
    """A checkout with three reviews, of which two are ranked, and the tools' directory."""
    add_review(site, "dune", "title: Dune\nrating: 4\nbook_authors: Frank Herbert")
    add_review(site, "emma", "title: Emma\nrating: 5\nbook_authors: [A, B]\nbook_number: 4.5")
    add_review(site, "new_one", "title: New One\nrating: 2")
    (site / "books").mkdir()
    (site / "books/by_rating.md").write_text(
        "---\nranked_list:\n  # 5 Stars\n  - Emma\n  # 4 Stars\n  - DUNE\n---\n"
    )
    (site / STATE_FILE).parent.mkdir(parents=True)
    return site


def add_review(site, slug: str, fields: str) -> None:
    (site / f"_books/{slug}.md").write_text(f"---\n{fields}\n---\n\nAbout it.\n")


def extract(site) -> dict:
    assert main(["ranking", "extract"]) == 0
    return json.loads((site / STATE_FILE).read_text(encoding="utf-8"))


def test_the_first_state_comes_from_the_reviews(library):
    state = extract(library)
    assert state["ranked_list"] == ["emma", "dune", "new_one"]
    assert state["matches"] == []
    assert state["books"]["emma"] == {
        "title": "Emma",
        "authors": ["A", "B"],
        "series": None,
        "book_number": 4.5,
        "rating": 5,
        "image": None,
        "summary_raw": "About it.",
        "summary_extra": "",
        "summary": "",
        "elo": 1900,
        "matches": 0,
    }
    assert state["books"]["dune"]["authors"] == ["Frank Herbert"]


def test_a_second_run_changes_nothing(library):
    extract(library)
    before = (library / STATE_FILE).read_bytes()
    extract(library)
    assert (library / STATE_FILE).read_bytes() == before


def test_what_the_tools_wrote_is_kept(library):
    state = extract(library)
    votes = [{"left": "emma", "right": "dune", "result": "left", "timestamp": "x"}]
    state["matches"] = votes
    state["meta"] = {"created": "2020-01-01", "total_matches": 1, "note": "é"}
    state["added_by_a_tool"] = [1]
    state["books"]["dune"] |= {
        "summary": "Sand.",
        "elo": 1234,
        "matches": 0,
        "extra": True,
        "blank": None,
    }
    state["books"]["emma"] |= {"summary": None, "elo": None}
    (library / STATE_FILE).write_text(json.dumps(state), encoding="utf-8")
    add_review(library, "dune", "title: Dune!\nrating: 1")
    add_review(library, "later", "title: Later\nrating: 3")

    after = extract(library)

    assert after["matches"] == votes
    assert after["meta"] == state["meta"]
    assert after["added_by_a_tool"] == [1]
    dune = after["books"]["dune"]
    expected = {"summary": "Sand.", "elo": 1234, "matches": 0, "extra": True, "blank": None}
    assert {key: dune[key] for key in expected} == expected
    # The tools need these, so a null gets the value of a new book.
    assert (after["books"]["emma"]["summary"], after["books"]["emma"]["elo"]) == ("", 1900)
    # The review still owns its own facts.
    assert (dune["title"], dune["rating"]) == ("Dune!", 1)
    assert after["books"]["later"]["elo"] == 1500


@pytest.mark.parametrize(
    "damaged",
    [
        "",
        "{not json",
        "[]",
        "{}",
        '{"meta": {}, "books": {}}',
        '{"meta": {}, "matches": 1, "books": {}}',
        '{"meta": {}, "matches": [], "books": {"dune": null}}',
    ],
)
def test_a_damaged_state_is_never_overwritten(library, capsys, damaged):
    (library / STATE_FILE).write_text(damaged)
    assert main(["ranking", "extract"]) == 1
    assert (library / STATE_FILE).read_text() == damaged
    assert STATE_FILE.name in capsys.readouterr().err


def refused(site, capsys, *options: str) -> str:
    """Check that a run fails and leaves the state file alone; return its error."""
    before = (site / STATE_FILE).read_bytes()
    assert main(["ranking", "extract", *options]) == 1
    assert (site / STATE_FILE).read_bytes() == before
    assert [path.name for path in (site / STATE_FILE).parent.iterdir()] == [STATE_FILE.name]
    return capsys.readouterr().err


def test_a_book_is_dropped_only_with_prune(library, capsys):
    votes = [{"left": "emma", "right": "dune", "result": "left", "timestamp": "x"}]
    (library / STATE_FILE).write_text(json.dumps(extract(library) | {"matches": votes}))
    (library / "_books/dune.md").rename(library / "_books/dune_2.md")

    errors = refused(library, capsys)
    assert "dune" in errors
    assert "--prune" in errors

    assert main(["ranking", "extract", "--prune"]) == 0
    state = json.loads((library / STATE_FILE).read_text())
    assert set(state["books"]) == {"dune_2", "emma", "new_one"}
    assert state["matches"] == votes


@pytest.mark.parametrize("options", [[], ["--prune"]])
def test_a_checkout_without_reviews_is_refused(library, capsys, options):
    extract(library)
    for path in (library / "_books").iterdir():
        path.unlink()
    assert "no reviews" in refused(library, capsys, *options)


def test_two_reviews_with_one_filename_are_refused(library, capsys):
    extract(library)
    (library / "_books/family").mkdir()
    add_review(library, "family/dune", "title: Another\nrating: 1")
    errors = refused(library, capsys)
    assert "_books/dune.md" in errors
    assert "_books/family/dune.md" in errors


def test_a_ranked_title_without_a_review_is_reported(library, capsys):
    add_review(library, "dune", "title: Arrakis\nrating: 4")
    extract(library)
    assert "'DUNE'" in capsys.readouterr().err


def test_a_failed_write_leaves_the_old_state(library, capsys, monkeypatch):
    extract(library)
    add_review(library, "later", "title: Later\nrating: 3")

    def fail(*_arguments):
        raise OSError("disk full")

    monkeypatch.setattr("pathlib.Path.replace", fail)
    assert "disk full" in refused(library, capsys)


class TestExport:
    """Votes that were saved only in the exported copy must not be lost."""

    @pytest.fixture
    def downloads(self, library, tmp_path):
        extract(library)
        directory = tmp_path / "Down loads"
        directory.mkdir()
        return directory

    @staticmethod
    def export(directory, *options: str) -> int:
        return main(["ranking", "export", str(directory), *options])

    @staticmethod
    def vote(path) -> str:
        state = json.loads(path.read_text(encoding="utf-8"))
        state["matches"].append({"left": "emma", "right": "dune", "result": "left"})
        state["books"]["emma"] |= {"elo": 1910, "matches": 1}
        path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        return path.read_text(encoding="utf-8")

    def test_the_first_copy_and_the_same_copy(self, library, downloads):
        for _ in range(2):
            assert self.export(downloads) == 0
            copies = [path.read_bytes() for path in downloads.iterdir()]
            assert copies == [(library / STATE_FILE).read_bytes()]

    def test_newer_votes_are_kept(self, library, downloads, capsys):
        self.export(downloads)
        copy = downloads / STATE_FILE.name
        voted = self.vote(copy)

        assert self.export(downloads) == 1
        assert copy.read_text(encoding="utf-8") == voted
        assert "--replace" in capsys.readouterr().err

        # Copying them back, as the message says, settles it.
        (library / STATE_FILE).write_text(voted, encoding="utf-8")
        assert len(extract(library)["matches"]) == 1
        assert self.export(downloads) == 0
        assert copy.read_bytes() == (library / STATE_FILE).read_bytes()

    def test_replace_keeps_a_backup(self, library, downloads):
        self.export(downloads)
        copy = downloads / STATE_FILE.name
        voted = self.vote(copy)
        assert self.export(downloads, "--replace") == 0
        assert copy.read_bytes() == (library / STATE_FILE).read_bytes()
        (backup,) = set(downloads.iterdir()) - {copy}
        assert backup.read_text(encoding="utf-8") == voted

    def test_a_copy_without_newer_votes_is_replaced(self, library, downloads):
        self.export(downloads)
        add_review(library, "later", "title: Later\nrating: 3")
        add_review(library, "dune", "title: Dune\nrating: 1")
        extract(library)
        assert self.export(downloads) == 0
        assert "later" in (downloads / STATE_FILE.name).read_text(encoding="utf-8")
        assert len(list(downloads.iterdir())) == 1

    def test_a_copy_it_cannot_read_is_kept(self, downloads):
        copy = downloads / STATE_FILE.name
        copy.write_text("{half", encoding="utf-8")
        assert self.export(downloads) == 1
        assert copy.read_text(encoding="utf-8") == "{half"
