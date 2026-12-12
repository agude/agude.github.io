"""Find when a book review got its rating, from the file's Git history."""

from __future__ import annotations

import subprocess
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

from blog.errors import BlogError
from blog.front_matter import FRONT_MATTER_ERRORS, parse_front_matter


class Commit(NamedTuple):
    hash: str
    authored: datetime


def find_rating_commit(path: Path, *, latest: bool = False) -> Commit | None:
    """Return the first commit that gave a review a rating, or None.

    With `latest`, returns the last commit that changed the rating to another
    one. Follows one rename. Raises BlogError if Git fails.
    """
    path = path.resolve()
    root = Path(_git(path.parent, "rev-parse", "--show-toplevel").strip())
    found = previous = None
    for commit, name in _history(root, path.relative_to(root).as_posix()):
        text = _text_at(root, commit.hash, name)
        if text is None:
            continue
        rating = _rating(text)
        if rating is not None and rating != previous:
            found = commit
            if not latest:
                break
        previous = rating
    return found


def _git(directory: Path, *arguments: str) -> str:
    try:
        result = subprocess.run(
            ["git", *arguments], cwd=directory, capture_output=True, check=True, encoding="utf-8"
        )
    except subprocess.CalledProcessError as error:
        raise BlogError(f"git {arguments[0]} failed: {error.stderr.strip()}") from error
    except OSError as error:
        raise BlogError(f"cannot run git: {error}") from error
    return result.stdout


def _history(root: Path, name: str) -> Iterator[tuple[Commit, str]]:
    """Yield each commit to a file, oldest first, with the file's name at the time."""
    commits = _commits(root, name)
    if commits and (old_name := _name_before(root, commits[0].hash, name)):
        yield from ((commit, old_name) for commit in _commits(root, old_name))
    yield from ((commit, name) for commit in commits)


def _commits(root: Path, name: str) -> list[Commit]:
    log = _git(root, "log", "--reverse", "--format=%H %aI", "--", name)
    fields = [line.split(" ", 1) for line in log.splitlines()]
    return [Commit(commit, datetime.fromisoformat(authored)) for commit, authored in fields]


def _name_before(root: Path, commit: str, name: str) -> str | None:
    """Return the name that a commit renamed a file from, or None."""
    output = _git(root, "diff-tree", "--no-commit-id", "-r", "-M", "-z", "--name-status", commit)
    fields = iter(output.split("\0"))
    for status in fields:
        if status.startswith(("R", "C")):
            old, new = next(fields), next(fields)
            if status.startswith("R") and new == name:
                return old
        elif status:
            next(fields)
    return None


def _text_at(root: Path, commit: str, name: str) -> str | None:
    """Return a file's text at a commit, or None if that commit deleted it."""
    if not _git(root, "ls-tree", commit, "--", name):
        return None
    return _git(root, "show", f"{commit}:{name}")


def _rating(text: str) -> int | None:
    """Return a review's rating, or None if it is not 1 to 5. The site accepts a quoted one."""
    try:
        rating = parse_front_matter(text).get("rating")
    except FRONT_MATTER_ERRORS:
        return None
    return int(rating) if str(rating) in ("1", "2", "3", "4", "5") else None
