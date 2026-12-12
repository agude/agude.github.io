"""Check that the ranked list and the published reviews agree."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping

from blog.ranking.ranked_list import PAGE, match_reviews
from blog.ranking.reviews import Review


def find_problems(
    ranked: Mapping[str, int],
    reviews: Iterable[Review],
    is_published: Callable[[Review], bool],
) -> list[str]:
    """Return what to fix, given each ranked title with its tier.

    The site build refuses a ranked title without a rated review, and ratings
    out of order. It cannot see the tiers, which are comments, and it does not
    look for a rated review that the list leaves out.
    """
    reviews = list(reviews)
    found, problems = match_reviews(ranked, reviews)
    for title, review in found.items():
        if review.rating != ranked[title]:
            problems.append(
                f"{title!r} is under {ranked[title]} stars, but {review.path} has {review.rating}"
            )
    tiers = list(ranked.values())
    if tiers != sorted(tiers, reverse=True):
        problems.append("the tiers are not in order from 5 stars to 1")

    ranked_titles = {title.lower() for title in ranked}
    for review in reviews:
        if (
            review.title.lower() not in ranked_titles
            and review.raw_rating is not None
            and is_published(review)
        ):
            rating = review.rating if review.rating is not None else review.raw_rating
            problems.append(
                f"{review.title!r} is published with the rating {rating!r}, but it is not in {PAGE}"
            )
    return problems
