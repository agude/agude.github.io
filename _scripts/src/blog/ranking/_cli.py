"""The `blog ranking` commands."""

from __future__ import annotations

import argparse
import tempfile
import webbrowser
from pathlib import Path

from blog._command_line import add_command, add_family
from blog.errors import BlogError
from blog.files import read_text
from blog.front_matter import FRONT_MATTER_ERRORS, split_front_matter
from blog.ranking.calculator import render_calculator
from blog.ranking.check import find_problems
from blog.ranking.ranked_list import PAGE, match_reviews, read_ranked_list
from blog.ranking.reviews import Review, read_reviews
from blog.site import find_root


def add_commands(families) -> None:
    """Add the commands to the `blog` parser."""
    ranking = add_family(families, "ranking", f"Place books and check {PAGE}")
    add_command(
        ranking,
        "calculate",
        _calculate,
        summary="Open the placement calculator in your browser",
        example="ranking calculate",
        uses_root=True,
    )
    validate = add_command(
        ranking,
        "validate",
        _validate,
        summary=f"Check that {PAGE} has every published review, under its rating",
        example="ranking validate",
        uses_root=True,
    )
    validate.add_argument(
        "--site-dir",
        type=Path,
        help="the built site, which shows what is published (default: _site)",
    )


def _read_ranking(root: Path) -> dict[str, int]:
    try:
        parts = split_front_matter(read_text(root / PAGE))
        if parts is None:
            raise ValueError("missing front matter")
        return read_ranked_list(parts)
    except FRONT_MATTER_ERRORS as error:
        raise BlogError(f"cannot read {root / PAGE}: {error}") from error


def _calculate(args: argparse.Namespace) -> None:
    root = find_root(args.root)
    ranked = _read_ranking(root)
    books, problems = match_reviews(ranked, read_reviews(root))
    if problems:
        raise BlogError("\n".join(problems))
    rows = ((books[title], tier) for title, tier in ranked.items())
    page = render_calculator(rows, root / "books/covers")
    # The browser may open the file after this process exits.
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", suffix=".html", prefix="ranking-", delete=False
        ) as output:
            output.write(page)
    except OSError as error:
        raise BlogError(f"cannot write the calculator: {error}") from error

    path = Path(output.name)
    print(path)
    if not webbrowser.open(path.as_uri()):
        raise BlogError(f"open the calculator manually at {path}")


def _validate(args: argparse.Namespace) -> None:
    root = find_root(args.root)
    site = args.site_dir or root / "_site"

    def is_published(review: Review) -> bool:
        # Ask the build, which has already decided about dates and `published`.
        page = review.path.relative_to(root / "_books").with_suffix("")
        return (site / "books" / page / "index.html").is_file()

    ranked = _read_ranking(root)
    reviews = read_reviews(root)
    if not any(map(is_published, reviews)):
        raise BlogError(f"{site} has no book reviews; run `just build` first")
    if problems := find_problems(ranked, reviews, is_published):
        raise BlogError("the ranking does not match the reviews:\n  " + "\n  ".join(problems))
    print(f"{PAGE} has every published review, under its rating ({len(ranked)} books).")
