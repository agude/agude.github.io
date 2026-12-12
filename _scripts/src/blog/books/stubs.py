"""Write the first draft of a book review from the site's template."""

from __future__ import annotations

from datetime import date

from blog.books._wikidata import is_qid
from blog.filenames import review_stem
from blog.yaml_text import yaml_scalar

TEMPLATE = "_books/_template/book_template.md"

_NUMBER_WORDS = (
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "ninth",
    "tenth",
)


def new_review(
    template: str,
    *,
    title: str,
    author: str,
    qid: str,
    today: date,
    series: str | None = None,
    book_number: int = 1,
) -> str:
    """Return a review with its front matter, opening sentence, and Liquid captures.

    Raises ValueError for a title without a filename, or for a bad Q-ID: the
    site builds the Wikidata link from it, and fails without one.
    """
    if not is_qid(qid):
        raise ValueError(f"{qid!r} is not a Wikidata Q-ID, such as Q617357")
    front_matter = "\n".join(
        [
            f"date: {today.isoformat()}",
            f"title: {yaml_scalar(title)}",
            f"book_authors: {yaml_scalar(author)}",
            f"series: {yaml_scalar(series)}" if series else "series: null",
            f"book_number: {book_number}",
            "is_anthology: false",
            "rating: null",
            f"image: /books/covers/{review_stem(title)}.jpg",
            f"wikidata_qid: {qid}",
        ]
    )
    place = (
        f"the {number_word(book_number)} book in {{% series_text page.series link=false %}}"
        if series
        else "a standalone novel"
    )
    opening = (
        "{% book_link page.title %}, by {% author_link page.book_authors link=false %}, "
        f"is {place}."
    )
    # Fill in the values last, so nothing in them is read as a marker.
    lines = [line for line in template.splitlines() if series or "<!-- IF_SERIES -->" not in line]
    filled = {"<!-- FRONT_MATTER -->": front_matter, "<!-- OPENING -->": opening}
    return "\n".join(filled.get(line, line.replace("<!-- IF_SERIES -->", "")) for line in lines)


def number_word(number: int) -> str:
    """Return "first" to "tenth", then "11th", "12th", and so on."""
    if 1 <= number <= len(_NUMBER_WORDS):
        return _NUMBER_WORDS[number - 1]
    # 11th, 12th, and 13th break the rule for the last digit.
    teens = 11 <= number % 100 <= 13
    suffix = "th" if teens else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"
