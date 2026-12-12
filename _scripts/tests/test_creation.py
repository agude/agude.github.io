"""Tests for `blog book new`, with Wikidata served from a fixed graph."""

import datetime
from pathlib import Path

import pytest
from wikidata_fake import BOOK_GRAPH, serve

from blog.books.stubs import TEMPLATE
from blog.cli import main
from blog.front_matter import parse_front_matter

REAL_TEMPLATE = (Path(__file__).resolve().parents[2] / TEMPLATE).read_text(encoding="utf-8")

# A work and a person about whom Wikidata knows nothing.
GRAPH = BOOK_GRAPH | {"Q3": {"labels": {}, "claims": {}}, "Q4": {"labels": {}, "claims": {}}}

NEW = ["book", "new", "--title", "Fixture Novel", "--author", "A. Writer", "--qid", "Q1"]
KNOWN_AUTHOR = (
    "---\nlayout: author_page\ntitle: A. Writer\nwikidata_qid: Q2\npen_names:\n  - Pen Name\n---"
)


@pytest.fixture
def library(site):
    """A checkout with the real template and one unrelated book, author, and series."""
    add(site, TEMPLATE, REAL_TEMPLATE)
    add(site, "_books/old.md", "---\ntitle: Old\nwikidata_qid: Q9\nbook_authors: Old Hand\n---\n")
    add(site, "books/authors/old_hand.md", "---\ntitle: Old Hand\nwikidata_qid: Q8\n---")
    add(site, "books/authors/index.md", "---\nlayout: page\n---\n")
    add(site, "books/series/saga.md", "---\ntitle: Saga\n---")
    return site


@pytest.fixture
def requests_for(monkeypatch):
    return serve(monkeypatch, GRAPH)


def add(site, name: str, text: str) -> None:
    path = site / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def files(site) -> dict[str, str]:
    paths = [path for path in site.rglob("*") if path.is_file()]
    return {str(path.relative_to(site)): path.read_text(encoding="utf-8") for path in paths}


def create(site, *options: str) -> dict[str, str]:
    """Run the command; return the new files, after checking that no other changed."""
    before = files(site)
    assert main([*NEW, *options]) == 0
    after = files(site)
    assert before.items() <= after.items()
    return {name: text for name, text in after.items() if name not in before}


def test_a_known_author_needs_one_new_file(library, requests_for):
    add(library, "books/authors/a_writer.md", KNOWN_AUTHOR)
    created = create(library, "--series", "Saga", "--book-number", "2")

    assert list(created) == ["_books/fixture_novel.md"]
    (review,) = created.values()
    assert parse_front_matter(review) == {
        "date": datetime.date.today(),
        "title": "Fixture Novel",
        "book_authors": "A. Writer",
        "series": "Saga",
        "book_number": 2,
        "is_anthology": False,
        "rating": None,
        "image": "/books/covers/fixture_novel.jpg",
        "wikidata_qid": "Q1",
        "isbn": "978-0-000-00000-0",
        "date_published": datetime.date(1989, 5, 26),
        "awards": ["hugo"],
        "same_as_urls": ["https://en.wikipedia.org/wiki/Fixture_Novel"],
    }
    assert "is the second book in" in review
    assert max(requests_for.values()) == 1


def test_a_new_author_and_series_get_complete_pages(library, requests_for):
    created = create(library, "--author-qid", "Q2", "--series", "New: Saga")

    assert set(created) == {
        "_books/fixture_novel.md",
        "books/authors/a_writer.md",
        "books/series/new_saga.md",
    }
    assert parse_front_matter(created["books/authors/a_writer.md"]) == {
        "layout": "author_page",
        "title": "A. Writer",
        "wikidata_qid": "Q2",
        # Without the name that the page already has. A pen name needs no filename.
        "pen_names": ["Ann: O.", "A&O"],
        "description": "Alex Gude's reviews of books written by A. Writer.\n",
        "same_as_urls": [
            "https://en.wikipedia.org/wiki/Ann_Other",
            "https://openlibrary.org/authors/OL1A",
        ],
    }
    assert parse_front_matter(created["books/series/new_saga.md"]) == {
        "layout": "series_page",
        "title": "New: Saga",
        "description": "Alex Gude's reviews of books written in the New: Saga series.\n",
    }


def test_both_commands_can_read_the_pages_that_it_creates(library, requests_for):
    create(library, "--author-qid", "Q2", "--series", "New Saga")
    before = files(library)
    assert main(["content", "pages"]) == 0
    assert files(library) == before
    # The author is now known, by any of their names.
    created = create(library, "--title", "Second", "--qid", "Q3", "--author", "A&O")
    assert list(created) == ["_books/second.md"]


@pytest.mark.parametrize("name", ["pen name", "A.  WRITER"])
def test_an_author_is_found_by_pen_name_and_without_case(library, requests_for, name):
    add(library, "books/authors/a_writer.md", KNOWN_AUTHOR)
    assert list(create(library, "--author", name)) == ["_books/fixture_novel.md"]


def test_the_review_is_what_book_update_would_make(library, requests_for, capsys):
    add(library, "books/authors/a_writer.md", KNOWN_AUTHOR)
    (review,) = create(library).values()
    assert main(["book", "update", "_books/fixture_novel.md"]) == 0
    assert (library / "_books/fixture_novel.md").read_text(encoding="utf-8") == review


def test_missing_optional_data_does_not_stop_it(library, requests_for):
    created = create(library, "--qid", "Q3", "--author-qid", "Q4", "--title", 'Say "No": 1')
    fields = parse_front_matter(created["_books/say_no_1.md"])
    assert fields["title"] == 'Say "No": 1'
    assert (fields["isbn"], fields["same_as_urls"]) == (None, None)
    assert "awards" not in fields
    author = parse_front_matter(created["books/authors/a_writer.md"])
    assert (author["wikidata_qid"], author["pen_names"]) == ("Q4", None)


def test_the_output_is_relative_to_the_working_directory(library, requests_for, monkeypatch):
    add(library, "books/authors/a_writer.md", KNOWN_AUTHOR)
    monkeypatch.chdir(library / "_books")
    assert list(create(library, "--output", "other.md")) == ["_books/other.md"]


def refused(site, capsys, *options: str) -> str:
    before = files(site)
    assert main([*NEW, *options]) == 1
    assert files(site) == before
    return capsys.readouterr().err


@pytest.mark.parametrize(
    ("existing", "options", "named"),
    [
        pytest.param({}, [], "--author-qid", id="unknown author"),
        pytest.param({}, ["--author-qid", "nope"], "nope", id="bad author Q-ID"),
        pytest.param({}, ["--author-qid", "Q8"], "old_hand.md", id="author under another name"),
        pytest.param({}, ["--author", "Old Hand", "--author-qid", "Q2"], "Q8", id="other Q-ID"),
        pytest.param({}, ["--author", "Old-Hand?"], "--author-qid", id="another filename"),
        pytest.param({}, ["--author", "Old. Hand"], "Old Hand", id="author spelled differently"),
        pytest.param(
            {"books/authors/a_writer.md": "---\ntitle: A. Writer\nwikidata_qid:\n---"},
            [],
            "a_writer.md",
            id="author without a Q-ID",
        ),
        pytest.param(
            {"books/authors/a_writer.md": "---\ntitle: [bad\n---"}, [], "a_writer.md", id="bad page"
        ),
        pytest.param({}, ["--author", "Old Hand", "--qid", "Q9"], "old.md", id="work reviewed"),
        pytest.param(
            {},
            ["--author", "Old Hand", "--title", "OLD", "-o", "_books/new.md"],
            "old.md",
            id="title reviewed",
        ),
        pytest.param(
            {}, ["--author", "Old Hand", "--series", "Saga!"], "Saga", id="series spelling"
        ),
        pytest.param({}, ["--author", "Old Hand", "--qid", "q1"], "q1", id="bad work Q-ID"),
        pytest.param({}, ["--author", "Old Hand", "--title", "A&B"], "&", id="title"),
        pytest.param(
            {"_books/fixture_novel.md": "---\ntitle: Mine\n---\n"},
            ["--author", "Old Hand"],
            "fixture_novel.md",
            id="file exists",
        ),
        pytest.param({}, ["--author", "Old Hand", "-o", "no/a.md"], "no", id="no directory"),
        pytest.param({}, ["--author-qid", "Q1"], "Q1", id="one Q-ID for the work and the author"),
        pytest.param(
            {"books/authors/a_writer.md": KNOWN_AUTHOR.replace("Q2", "Q1")},
            [],
            "a_writer.md",
            id="the Q-ID of an existing author",
        ),
    ],
)
def test_a_conflict_with_the_site_is_refused_before_any_request(
    library, requests_for, capsys, existing, options, named
):
    for name, text in existing.items():
        add(library, name, text)
    assert named in refused(library, capsys, *options)
    assert not requests_for


@pytest.mark.parametrize("page", ["books/authors/a_writer.md", "books/series/new_saga.md"])
@pytest.mark.parametrize("spelling", ["{}", "./_books/../{}", "{root}/{}"])
def test_a_review_cannot_take_the_place_of_a_page(library, requests_for, capsys, page, spelling):
    output = spelling.format(page, root=library)
    options = ["--author-qid", "Q2", "--series", "New Saga", "--output", output]
    assert Path(page).name in refused(library, capsys, *options)
    assert not requests_for


@pytest.mark.parametrize(
    "options", [["--qid", "Q404", "--author-qid", "Q2"], ["--author-qid", "Q404"]]
)
def test_a_failed_lookup_creates_nothing(library, requests_for, capsys, options):
    assert "Q404" in refused(library, capsys, *options)


def test_a_pen_name_of_another_author_is_refused(library, requests_for, capsys):
    # The site would send that author's links to the new page.
    add(library, "books/authors/ann.md", "---\ntitle: 'Ann: O.'\nwikidata_qid: Q7\n---")
    assert "ann.md" in refused(library, capsys, "--author-qid", "Q2")


def test_a_failed_write_names_the_files_that_exist(library, requests_for, capsys):
    (library / "_books").chmod(0o555)
    try:
        assert main([*NEW, "--author-qid", "Q2"]) == 1
    finally:
        (library / "_books").chmod(0o755)
    errors = capsys.readouterr().err
    assert "cannot write _books/fixture_novel.md" in errors
    assert "already created: books/authors/a_writer.md" in errors


def test_a_work_qid_is_required(library):
    with pytest.raises(SystemExit) as exit_info:
        main(["book", "new", "--title", "Piranesi", "--author", "Susanna Clarke"])
    assert exit_info.value.code == 2
