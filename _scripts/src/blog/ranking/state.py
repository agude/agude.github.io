"""Build the state file that the ranking tools load: books, votes, and the ranked list.

Reviews own a book's title, rating, and other facts. The tools own the votes,
the ELO scores, and the summaries, which exist nowhere else.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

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
    return state


def build_state(
    reviews: Iterable[Review], ranked_titles: Iterable[str], previous: dict | None = None
) -> dict:
    """Return the new state, with everything that the tools own from the previous one.

    Ranked titles without a review are left out. Books that are not ranked yet
    go at the end of the list.
    """
    previous = previous or {"meta": {}, "matches": [], "books": {}}
    books = {}
    slug_of = {}
    for review in sorted(reviews, key=lambda review: review.path):
        slug = review.path.stem
        books[slug] = _book(review, previous["books"].get(slug, {}))
        slug_of[review.title.lower()] = slug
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
        if key not in from_review and value is not None
    }
    return from_review | new | from_tools
