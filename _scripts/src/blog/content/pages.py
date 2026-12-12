"""Plan the author and series pages that the book reviews need."""

from __future__ import annotations

from pathlib import Path

from blog.errors import BlogError
from blog.filenames import page_stem
from blog.files import read_text
from blog.front_matter import FRONT_MATTER_ERRORS, parse_front_matter
from blog.yaml_text import yaml_scalar

# wikidata_qid is required, so the build fails until a person fills it in.
_AUTHOR_PAGE = """---
layout: author_page
title: {title}
wikidata_qid:
pen_names:
description: >
    Alex Gude's reviews of books written by {name}.
same_as_urls:
---"""

_SERIES_PAGE = """---
layout: series_page
title: {title}
description: >
    Alex Gude's reviews of books written in the {name} series.
---"""


def plan_pages(root: Path) -> dict[Path, str]:
    """Return the text of each page to create, by path. The caller writes them.

    An author with a page under another name (one of its pen_names) needs none.
    Raises BlogError, naming the file, if a name or front matter is invalid.
    """
    authors: set[str] = set()
    series: set[str] = set()
    for path in sorted((root / "_books").glob("*.md")):
        review = _read(path)
        authors |= _names(path, review.get("book_authors"))
        series |= _names(path, review.get("series"))

    known = set()
    author_pages = root / "books/authors"
    for path in author_pages.glob("*.md"):
        page = _read(path)
        names = _names(path, page.get("title")) | _names(path, page.get("pen_names"))
        known |= {page_stem(name) for name in names}

    new_authors = {name for name in authors if page_stem(name) not in known}
    return _new_pages(author_pages, new_authors, _AUTHOR_PAGE) | _new_pages(
        root / "books/series", series, _SERIES_PAGE
    )


def _new_pages(directory: Path, names: set[str], template: str) -> dict[Path, str]:
    """Return the missing pages for some names. Raises BlogError if two would share a page."""
    name_of: dict[Path, str] = {}
    for name in sorted(names):
        path = directory / f"{page_stem(name)}.md"
        if path.exists():
            continue
        if path in name_of:
            raise BlogError(f"{name_of[path]!r} and {name!r} would both get the page {path}")
        name_of[path] = name
    return {
        path: template.format(title=yaml_scalar(name), name=name) for path, name in name_of.items()
    }


def _read(path: Path) -> dict:
    try:
        return parse_front_matter(read_text(path))
    except FRONT_MATTER_ERRORS as error:
        raise BlogError(f"{path}: {error}") from error


def _names(path: Path, value: object) -> set[str]:
    """Return the names in a field that holds one, a list, or nothing."""
    values = value if isinstance(value, list) else [value]
    names = {name.strip() for name in values if isinstance(name, str) and name.strip()}
    for name in names:
        try:
            page_stem(name)
        except ValueError as error:
            raise BlogError(f"{path}: {error}") from error
    return names
