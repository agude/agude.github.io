"""Build the state file that the ranking tools load: books, votes, and the ranked list.

Each part of the file has one owner:

- the reviews: a book's title, authors, series, rating, image, and first paragraphs;
- the ranked page: the order of ranked_list;
- the ranking tools: the votes, the ELO scores, the match counts, and the
  summaries, which exist nowhere else;
- this module: total_matches, and the first values of a new book.

Anything else belongs to a tool that this module does not know, and is kept.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from blog.errors import BlogError
from blog.ranking.reviews import Review
from blog.ranking.summaries import extract_paragraphs

STATE_FILE = Path("_scripts/ranking/book_ranking_state.json")

_DEFAULT_CREATED = "2026-03-01"

# Start a new book at a score for its rating, so the first matchups are useful.
# A gap of 200 points means that the higher book should win about 75% of the time.
_ELO_OF_RATING = {1: 1100, 2: 1300, 3: 1500, 4: 1700, 5: 1900}
_ELO_OF_UNRATED = 1500


def parse_state(text: str) -> dict:
    """Return the state that a file holds. Raises ValueError if it is damaged.

    The file holds votes that exist nowhere else, so never replace one that
    cannot be read.
    """
    state = json.loads(text)
    shape = {"meta": dict, "matches": list, "books": dict}
    if not isinstance(state, dict) or not all(
        isinstance(state.get(key), kind) for key, kind in shape.items()
    ):
        raise ValueError("it is not a ranking state")
    if broken := [slug for slug, book in state["books"].items() if not isinstance(book, dict)]:
        raise ValueError(f"these books have no data: {', '.join(broken)}")
    return state


def build_state(
    reviews: Iterable[Review],
    ranked_titles: Iterable[str],
    previous: dict | None = None,
    *,
    prune: bool = False,
) -> dict:
    """Return the new state, with everything that the tools own from the previous one.

    Ranked titles without a review are left out. Books that are not ranked yet
    go at the end of the list.

    Raises BlogError if there are no reviews, or if two have the same filename,
    which names a book in the state. Unless `prune` is set, raises it too if a
    book in the previous state has no review now: its file may have been renamed.
    """
    previous = previous or {"meta": {}, "matches": [], "books": {}}
    review_of: dict[str, Review] = {}
    for review in sorted(reviews, key=lambda review: review.path):
        other = review_of.setdefault(review.path.stem, review)
        if other is not review:
            raise BlogError(f"{other.path} and {review.path} have the same filename")
    if not review_of:
        raise BlogError("there are no reviews")
    gone = sorted(set(previous["books"]) - set(review_of))
    if gone and not prune:
        raise BlogError(
            f"no review has the filename of these books: {', '.join(gone)}. If a review was "
            "renamed, rename its book in the state file. To drop their scores and summaries, "
            "use --prune"
        )
    books = {
        slug: _book(review, previous["books"].get(slug, {})) for slug, review in review_of.items()
    }
    slug_of = {review.title.lower(): slug for slug, review in review_of.items()}
    ranked = [slug_of[title.lower()] for title in ranked_titles if title.lower() in slug_of]
    matches = previous["matches"]
    meta = {"created": _DEFAULT_CREATED, **previous["meta"], "total_matches": len(matches)}
    return {
        **previous,
        "meta": meta,
        "matches": matches,
        "books": books,
        "ranked_list": ranked + sorted(set(books) - set(ranked)),
    }


def adds_nothing(
    other: dict, state: dict, reviews: Iterable[Review], ranked_titles: Iterable[str]
) -> bool:
    """Return whether another copy of the state holds nothing that `state` lacks.

    An older copy can differ only because reviews changed since. Then building a
    new state from that copy gives `state` again.
    """
    try:
        return build_state(reviews, ranked_titles, other) == state
    except BlogError:
        return False


def format_state(state: dict) -> str:
    return json.dumps(state, indent=2, ensure_ascii=False) + "\n"


def _book(review: Review, previous: dict) -> dict:
    authors = review.fields.get("book_authors", [])
    summary_raw, summary_extra = extract_paragraphs(review.parts.body)
    from_review = {
        "title": review.title,
        "authors": [authors] if isinstance(authors, str) else authors,
        "series": review.fields.get("series"),
        "book_number": review.fields.get("book_number"),
        "rating": review.rating,
        "image": review.fields.get("image"),
        "summary_raw": summary_raw,
        "summary_extra": summary_extra,
    }
    new = {"summary": "", "elo": _ELO_OF_RATING.get(review.rating, _ELO_OF_UNRATED), "matches": 0}
    from_tools = {
        key: value
        for key, value in previous.items()
        if key not in from_review and not (key in new and value is None)
    }
    return from_review | new | from_tools
