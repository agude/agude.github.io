"""Read the book reviews that the ranking covers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from blog.errors import BlogError
from blog.files import read_text
from blog.front_matter import FRONT_MATTER_ERRORS, parse_front_matter
from blog.ratings import parse_rating
from blog.site import review_paths


@dataclass(frozen=True)
class Review:
    """A review file as it was when it was read."""

    path: Path
    title: str
    raw_rating: object
    image: str | None

    @property
    def rating(self) -> int | None:
        return parse_rating(self.raw_rating)


def read_reviews(root: Path) -> list[Review]:
    """Return the current review of each book.

    Leaves out an archived review, which has a canonical_url and the title of
    the current one. Raises BlogError if a title is missing or is not unique,
    ignoring case, because the ranked list names books by title.
    """
    reviews: dict[str, Review] = {}
    for path in review_paths(root):
        try:
            fields = parse_front_matter(read_text(path))
        except FRONT_MATTER_ERRORS as error:
            raise BlogError(f"cannot read {path}: {error}") from error
        if "canonical_url" in fields:
            continue
        title = fields.get("title")
        if not isinstance(title, str):
            raise BlogError(f"{path} has no title, or one that YAML does not read as text")
        image = fields.get("image")
        review = Review(
            path, title, fields.get("rating"), image if isinstance(image, str) else None
        )
        other = reviews.setdefault(title.lower(), review)
        if other is not review:
            raise BlogError(
                f"{other.path} and {path} both have the title {title!r}; "
                "give one a canonical_url or another title"
            )
    return list(reviews.values())
