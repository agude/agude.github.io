"""Find the site's checkout, and the files in it that the tools share."""

from __future__ import annotations

import os
from pathlib import Path

from blog.errors import BlogError


def _is_root(directory: Path) -> bool:
    return (directory / "_config.yml").is_file() and (directory / "_books").is_dir()


def find_root(explicit: Path | None = None) -> Path:
    """Return the root of the checkout, relative to the working directory.

    That is `explicit` if it is given, else the nearest directory at or above
    the working directory. Raises BlogError if it is not a checkout of the site.
    """
    if explicit is not None:
        if not _is_root(explicit):
            raise BlogError(f"{explicit} is not a checkout of the site")
        return explicit
    here = Path.cwd()
    for directory in (here, *here.parents):
        if _is_root(directory):
            return Path(os.path.relpath(directory))
    raise BlogError("not inside a checkout of the site; name one with --root")


def review_paths(root: Path) -> list[Path]:
    """Return every book review, without the templates, which are in `_` directories."""
    books = root / "_books"
    paths = sorted(books.rglob("*.md"))
    return [path for path in paths if not str(path.relative_to(books)).startswith("_")]
