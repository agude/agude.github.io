"""Tests for blog.books.stubs and `blog book new`."""

from datetime import date
from pathlib import Path

import pytest

from blog.books.stubs import TEMPLATE, new_review, number_word
from blog.cli import main
from blog.front_matter import parse_front_matter

# The template that the site really uses.
REAL_TEMPLATE = (Path(__file__).resolve().parents[2] / TEMPLATE).read_text(encoding="utf-8")


def review(**changes) -> str:
    book = {"title": "Ubik", "author": "Philip K. Dick", "qid": "Q617357"}
    return new_review(REAL_TEMPLATE, today=date(2026, 1, 2), **(book | changes))


@pytest.mark.parametrize(
    ("number", "word"),
    [
        (1, "first"),
        (10, "tenth"),
        (11, "11th"),
        (12, "12th"),
        (13, "13th"),
        (21, "21st"),
        (22, "22nd"),
        (23, "23rd"),
        (24, "24th"),
        (111, "111th"),
        (121, "121st"),
    ],
)
def test_number_word(number, word):
    assert number_word(number) == word


def test_the_front_matter_of_a_standalone_book():
    assert parse_front_matter(review()) == {
        "date": date(2026, 1, 2),
        "title": "Ubik",
        "book_authors": "Philip K. Dick",
        "series": None,
        "book_number": 1,
        "is_anthology": False,
        "rating": None,
        "image": "/books/covers/ubik.jpg",
        "wikidata_qid": "Q617357",
    }


@pytest.mark.parametrize("value", ["Title: Subtitle", 'A "B" #1', "[X] {Y}", "1_000", "No"])
def test_names_stay_strings(value):
    fields = parse_front_matter(review(title=value, author=value, series=value))
    assert [fields[name] for name in ("title", "book_authors", "series")] == [value] * 3


def test_only_a_book_in_a_series_mentions_one():
    standalone, second = review(), review(series="VALIS", book_number=2)
    assert "standalone novel" in standalone
    assert "series_text" not in standalone
    assert "is the second book in {% series_text page.series link=false %}" in second
    assert "{% capture this_series %}" in second


def test_no_marker_is_left():
    for text in (review(), review(series="VALIS")):
        assert "<!--" not in text
        assert "{% capture this_book %}" in text


@pytest.fixture
def template(site) -> Path:
    path = site / TEMPLATE
    path.parent.mkdir()
    path.write_text(REAL_TEMPLATE, encoding="utf-8")
    return site


BOOK = ["book", "new", "--author", "Susanna Clarke", "--qid", "Q1474920", "--title"]


def test_the_default_filename_comes_from_the_title(template):
    assert main([*BOOK, "Jonathan Strange & Mr Norrell"]) == 0
    created = (template / "_books/jonathan_strange_and_mr_norrell.md").read_text(encoding="utf-8")
    image = parse_front_matter(created)["image"]
    assert image == "/books/covers/jonathan_strange_and_mr_norrell.jpg"


def test_an_output_path_is_relative_to_the_working_directory(template, monkeypatch):
    monkeypatch.chdir(template / "_books")
    assert main([*BOOK, "Piranesi", "--output", "other.md"]) == 0
    assert (template / "_books/other.md").exists()


def test_an_existing_file_is_not_overwritten(template, capsys):
    path = template / "_books/piranesi.md"
    path.write_text("mine")
    assert main([*BOOK, "Piranesi"]) == 1
    assert path.read_text() == "mine"
    assert "piranesi.md" in capsys.readouterr().err


@pytest.mark.parametrize("options", [["A&B"], ["Piranesi", "--qid", "q1"]])
def test_a_book_the_site_could_not_build_is_refused(template, capsys, options):
    assert main([*BOOK, *options]) == 1
    assert "ERROR" in capsys.readouterr().err
    assert list((template / "_books").glob("*.md")) == []


def test_a_qid_is_required(template):
    with pytest.raises(SystemExit) as exit_info:
        main(["book", "new", "--title", "Piranesi", "--author", "Susanna Clarke"])
    assert exit_info.value.code == 2
