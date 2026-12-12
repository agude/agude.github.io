"""The `blog ranking` commands."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

from blog._command_line import add_command, add_family
from blog.errors import BlogError
from blog.files import read_text, replace_text, write_text
from blog.front_matter import FRONT_MATTER_ERRORS, FrontMatter
from blog.ranking.check import find_problems
from blog.ranking.ranked_list import PAGE, match_reviews, read_ranked_list, with_ranked_list
from blog.ranking.reviews import Review, read_page, read_reviews
from blog.ranking.state import STATE_FILE, adds_nothing, build_state, format_state, parse_state
from blog.site import find_root


def add_commands(families) -> None:
    """Add the commands to the `blog` parser."""
    ranking = add_family(families, "ranking", f"Rank the books and rate them, with {PAGE}")
    extract = add_command(
        ranking,
        "extract",
        _extract,
        summary="Update the ranking tools' state file from the reviews, and keep the votes",
        example="ranking extract",
        uses_root=True,
    )
    extract.add_argument(
        "--prune",
        action="store_true",
        help="drop the books that have no review now, with their scores and summaries",
    )
    export = add_command(
        ranking,
        "export",
        _export,
        summary="Copy the state file to where the ranking tools can load it",
        example="ranking export ~/Downloads",
        uses_root=True,
    )
    export.add_argument("directory", type=Path, metavar="DIRECTORY")
    export.add_argument(
        "--replace",
        action="store_true",
        help="replace a copy that may hold newer votes, and keep a backup of it",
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
    update_list = add_command(
        ranking,
        "update-list",
        _update_list,
        summary=f"Move each book in {PAGE} to the tier of its review's rating",
        example="ranking update-list --dry-run",
        uses_root=True,
    )
    update_reviews = add_command(
        ranking,
        "update-reviews",
        _update_reviews,
        summary=f"Set the rating of each review to the book's tier in {PAGE}",
        example="ranking update-reviews --dry-run",
        uses_root=True,
    )
    for command in (update_list, update_reviews):
        command.add_argument(
            "--dry-run", action="store_true", help="show the changes without writing them"
        )


def _read_page(root: Path) -> tuple[FrontMatter, dict[str, int]]:
    """Return the ranking page, and the rating of each title in its list."""
    parts, _ = read_page(root / PAGE)
    try:
        return parts, read_ranked_list(parts)
    except FRONT_MATTER_ERRORS as error:
        raise BlogError(f"cannot read {root / PAGE}: {error}") from error


def _extract(args: argparse.Namespace) -> None:
    root = find_root(args.root)
    path = root / STATE_FILE
    previous = None
    if path.exists():
        try:
            previous = parse_state(read_text(path))
        except ValueError as error:
            raise BlogError(f"{path} is unchanged, because it is damaged: {error}") from error
    _, ranked = _read_page(root)
    reviews = read_reviews(root)
    state = build_state(reviews, ranked, previous, prune=args.prune)

    titles = {review.title.lower() for review in reviews}
    for title in ranked:
        if title.lower() not in titles:
            print(f"WARNING: no review has the ranked title {title!r}", file=sys.stderr)
    old_books = previous["books"] if previous else {}
    for slug in sorted(set(old_books) - set(state["books"])):
        print(f"Dropped {slug}.")

    replace_text(path, format_state(state))
    new = len(set(state["books"]) - set(old_books))
    print(f"Wrote {len(state['books'])} books ({new} new) to {path}")
    print(f"Kept {len(state['matches'])} votes.")


def _export(args: argparse.Namespace) -> None:
    root = find_root(args.root)
    text = read_text(root / STATE_FILE)
    copy = args.directory / STATE_FILE.name
    if copy.exists():
        old_text = read_text(copy)
        if old_text == text:
            print(f"{copy} is already up to date.")
            return
        if not _is_safe_to_replace(old_text, text, root):
            if not args.replace:
                raise BlogError(
                    f"{copy} is unchanged, because it may hold votes that {root / STATE_FILE} "
                    "does not. To keep them, copy it there and run this again. To discard them, "
                    "use --replace, which keeps a backup"
                )
            backup = copy.with_name(f"{copy.stem}.backup-{datetime.now():%Y%m%d-%H%M%S}.json")
            write_text(backup, old_text, new=True)
            print(f"Saved the old copy as {backup}")
    replace_text(copy, text)
    print(f"Copied the ranking state to {copy}")


def _is_safe_to_replace(old_text: str, text: str, root: Path) -> bool:
    """Return whether an exported copy holds nothing that the state file lacks."""
    _, ranked = _read_page(root)
    try:
        return adds_nothing(parse_state(old_text), parse_state(text), read_reviews(root), ranked)
    except ValueError:
        return False


def _validate(args: argparse.Namespace) -> None:
    root = find_root(args.root)
    site = args.site_dir or root / "_site"

    def is_published(review: Review) -> bool:
        # Ask the build, which has already decided about dates and `published`.
        page = review.path.relative_to(root / "_books").with_suffix("")
        return (site / "books" / page / "index.html").is_file()

    _, ranked = _read_page(root)
    reviews = read_reviews(root)
    if not any(map(is_published, reviews)):
        raise BlogError(f"{site} has no book reviews; run `just build` first")
    if problems := find_problems(ranked, reviews, is_published):
        raise BlogError("the ranking does not match the reviews:\n  " + "\n  ".join(problems))
    print(f"{PAGE} has every published review, under its rating ({len(ranked)} books).")


def _matched_reviews(ranked: dict[str, int], root: Path) -> dict[str, Review]:
    """Return the review of each ranked title, or fail before anything is changed."""
    found, problems = match_reviews(ranked, read_reviews(root))
    if problems:
        raise BlogError("nothing was changed:\n  " + "\n  ".join(problems))
    return found


def _update_list(args: argparse.Namespace) -> None:
    root = find_root(args.root)
    parts, ranked = _read_page(root)
    reviews = _matched_reviews(ranked, root)
    ratings = {title: review.rating for title, review in reviews.items()}
    try:
        page = with_ranked_list(parts, ratings)
    except FRONT_MATTER_ERRORS as error:
        raise BlogError(f"{root / PAGE} is unchanged: {error}") from error
    _print_changes(ranked, ratings, args)
    if not args.dry_run and page != "".join(parts):
        write_text(root / PAGE, page)


def _update_reviews(args: argparse.Namespace) -> None:
    root = find_root(args.root)
    _, ranked = _read_page(root)
    reviews = _matched_reviews(ranked, root)
    # Plan every edit before the first write, so a review that cannot be edited
    # stops them all. If a write fails, the earlier ones stay; run it again.
    edits = {}
    for title, review in reviews.items():
        if review.rating != ranked[title]:
            try:
                edits[review.path] = review.parts.with_scalar("rating", str(ranked[title]))
            except FRONT_MATTER_ERRORS as error:
                raise BlogError(f"nothing was changed: {review.path}: {error}") from error
    _print_changes({title: review.rating for title, review in reviews.items()}, ranked, args)
    if not args.dry_run:
        for path, text in edits.items():
            write_text(path, text)


def _print_changes(old: dict[str, int], new: dict[str, int], args: argparse.Namespace) -> None:
    changed = [title for title in old if old[title] != new[title]]
    for title in changed:
        print(f"{title}: {old[title]} -> {new[title]}")
    print(f"{len(changed)} of {len(old)} ratings differ.")
    if args.dry_run:
        print("Nothing was changed, because of --dry-run.")
