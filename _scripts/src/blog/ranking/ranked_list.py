"""Read and write the ranked_list in books/by_rating.md.

The list holds titles, best first. A `# 5 Stars` comment starts each tier. YAML
drops comments, so the tiers are read from the lines.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from pathlib import Path

import yaml

from blog.errors import BlogError
from blog.front_matter import FrontMatter, has_comment, parse_yaml_mapping
from blog.ranking.reviews import Review
from blog.ratings import parse_rating
from blog.yaml_text import yaml_scalar

PAGE = Path("books/by_rating.md")

_TIER = re.compile(r"#\s*(\d+)\s*Stars?", re.IGNORECASE)


def read_ranked_list(parts: FrontMatter) -> dict[str, int]:
    """Return the rating of each title's tier, in order.

    Raises ValueError if the list is empty or is not written as one title per
    line under tier comments, or if a title repeats, ignoring case.
    """
    titles, first, end = _locate(parts)
    lines = parts.text.splitlines()[first:end]
    ratings = []
    tier = None
    for line in map(str.strip, lines):
        if match := _TIER.fullmatch(line):
            tier = parse_rating(match.group(1))
            if tier is None:
                raise ValueError(f"{line!r} is not a tier from 1 to 5 stars")
        elif line.startswith("- "):
            if tier is None:
                raise ValueError("a title comes before the first `# N Stars` comment")
            ratings.append(tier)
        elif line:
            raise ValueError(f"ranked_list has a line that is not a title or a tier: {line!r}")
    if len(ratings) != len(titles):
        raise ValueError("ranked_list does not have one title on each `- ` line")

    seen = set()
    for title in titles:
        if title.lower() in seen:
            raise ValueError(f"ranked_list has {title!r} more than once")
        seen.add(title.lower())
    return dict(zip(titles, ratings, strict=True))


def with_ranked_list(parts: FrontMatter, ratings: Mapping[str, int]) -> str:
    """Return the whole page with its list replaced by these titles, grouped by rating.

    Titles keep their order within a tier. If nothing differs, returns the page as
    it is. Raises ValueError as read_ranked_list does, or if the edit would lose a
    comment on a title or change another field.
    """
    if list(read_ranked_list(parts).items()) == list(ratings.items()):
        return "".join(parts)
    _, first, end = _locate(parts)
    new_lines = []
    ordered = []
    for tier in sorted(set(ratings.values()), reverse=True):
        titles = [title for title, rating in ratings.items() if rating == tier]
        new_lines += [f"  # {tier} Stars", *(f"  - {yaml_scalar(title)}" for title in titles)]
        ordered += titles
    old_lines = parts.text.splitlines(keepends=True)
    for line in old_lines[first:end]:
        if line.strip().startswith("- ") and has_comment(line):
            raise ValueError(f"a new ranked_list would lose the comment in {line.strip()!r}")
    new_list = "".join(line + parts.newline for line in new_lines)
    text = "".join(old_lines[:first]) + new_list + "".join(old_lines[end:])
    if parse_yaml_mapping(text) != parts.parse() | {"ranked_list": ordered}:
        raise ValueError("the new ranked_list would change another field")
    return parts.with_text(text)


def _locate(parts: FrontMatter) -> tuple[list[str], int, int]:
    """Return the titles, and the range of lines that hold them and their tiers."""
    titles = parts.parse().get("ranked_list")
    if not isinstance(titles, list) or not titles:
        raise ValueError("there is no ranked_list, or it is empty")
    if not_text := [title for title in titles if not isinstance(title, str)]:
        raise ValueError(f"ranked_list has titles that YAML does not read as text: {not_text}")
    root = yaml.compose(parts.text, Loader=yaml.SafeLoader)
    ((key, items),) = [pair for pair in root.value if pair[0].value == "ranked_list"]
    first = key.end_mark.line + 1
    end = items.value[-1].end_mark.line + 1
    # A tier can have lost its last title.
    lines = parts.text.splitlines()
    while end < len(lines) and _TIER.fullmatch(lines[end].strip()):
        end += 1
    return titles, first, end


def match_reviews(titles: Iterable[str], reviews: Iterable[Review]) -> dict[str, Review]:
    """Return the review of each title. Raises BlogError if one is missing or has no rating."""
    by_title = {review.title.lower(): review for review in reviews}
    found = {}
    problems = []
    for title in titles:
        review = by_title.get(title.lower())
        if review is None:
            problems.append(f"a ranked title has no review: {title!r}")
        elif review.fields.get("rating") is None:
            problems.append(f"{review.path} has no rating, but it is ranked")
        elif review.rating is None:
            problems.append(f"{review.path} has the rating {review.fields['rating']!r}, not 1 to 5")
        else:
            found[title] = review
    if problems:
        raise BlogError("nothing was changed:\n  " + "\n  ".join(problems))
    return found
