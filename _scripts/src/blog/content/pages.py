"""Read, write, and plan the author and series pages that the book reviews need."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path
from typing import NamedTuple

from blog.books.authors import AuthorMetadata
from blog.errors import BlogError
from blog.filenames import page_stem
from blog.files import read_text
from blog.front_matter import FRONT_MATTER_ERRORS, parse_front_matter
from blog.yaml_text import yaml_list, yaml_scalar

AUTHOR_PAGES = Path("books/authors")
SERIES_PAGES = Path("books/series")


def author_page(name: str, author: AuthorMetadata | None = None) -> str:
    """Return an author's page, with blank metadata if there is none.

    The build fails on a blank wikidata_qid until a person fills it in.
    """
    pen_names = [other for other in author.pen_names if other != name] if author else []
    return "\n".join(
        [
            "---",
            "layout: author_page",
            f"title: {yaml_scalar(name)}",
            f"wikidata_qid: {author.qid}" if author else "wikidata_qid:",
            *yaml_list("pen_names", pen_names),
            "description: >",
            f"    Alex Gude's reviews of books written by {name}.",
            *yaml_list("same_as_urls", author.same_as_urls if author else []),
            "---",
        ]
    )


def series_page(name: str) -> str:
    """Return a series page."""
    return "\n".join(
        [
            "---",
            "layout: series_page",
            f"title: {yaml_scalar(name)}",
            "description: >",
            f"    Alex Gude's reviews of books written in the {name} series.",
            "---",
        ]
    )


class Page(NamedTuple):
    """An author or series page, as far as finding it needs."""

    path: Path
    title: str
    pen_names: list[str]
    qid: str | None


def read_pages(directory: Path) -> list[Page]:
    """Return the pages in a directory that have a title; its index has none."""
    pages = []
    for path in sorted(directory.glob("*.md")):
        fields = read_fields(path)
        if title := fields.get("title"):
            pen_names = _names(fields.get("pen_names"))
            pages.append(Page(path, str(title), pen_names, fields.get("wikidata_qid")))
    return pages


def name_key(name: object) -> str:
    """Return a name as the site compares it: without case or extra spaces."""
    return " ".join(str(name).lower().split())


def find_by_name(pages: Iterable[Page], name: str) -> Page | None:
    """Return the page with a title or a pen name. Raises BlogError if two have it."""
    key = name_key(name)
    found = [page for page in pages if key in map(name_key, (page.title, *page.pen_names))]
    if len(found) > 1:
        raise BlogError(f"{found[0].path} and {found[1].path} both have the name {name!r}")
    return found[0] if found else None


def plan_page(pages: Iterable[Page], directory: Path, name: str) -> Path | None:
    """Return the path of the page that a name needs, or None if it has one.

    Raises BlogError if the page exists with another spelling of the name, which
    the site would not link, and ValueError if the name gives no filename.
    """
    if find_by_name(pages, name):
        return None
    path = directory / f"{page_stem(name)}.md"
    if path.exists():
        spelling = next((repr(page.title) for page in pages if page.path == path), "no name")
        raise BlogError(f"{path} already exists, for {spelling}, not {name!r}")
    return path


def plan_pages(root: Path) -> dict[Path, str]:
    """Return the text of each page to create, by path. The caller writes them.

    An author with a page under another name (one of its pen_names) needs none.
    Raises BlogError, naming the file, if a name or front matter is invalid.
    """
    authors: dict[str, Path] = {}
    series: dict[str, Path] = {}
    for path in sorted((root / "_books").glob("*.md")):
        review = read_fields(path)
        for names, field in ((authors, "book_authors"), (series, "series")):
            for name in _names(review.get(field)):
                names.setdefault(name, path)
    return _missing_pages(root / AUTHOR_PAGES, authors, author_page) | _missing_pages(
        root / SERIES_PAGES, series, series_page
    )


def _missing_pages(
    directory: Path, names: dict[str, Path], render: Callable[[str], str]
) -> dict[Path, str]:
    """Return the missing pages for names, each with a review that has it."""
    pages = read_pages(directory)
    name_of: dict[Path, str] = {}
    for name, review in sorted(names.items()):
        try:
            path = plan_page(pages, directory, name)
        except (BlogError, ValueError) as error:
            raise BlogError(f"{review}: {error}") from error
        if path in name_of:
            raise BlogError(f"{name_of[path]!r} and {name!r} would both get the page {path}")
        if path:
            name_of[path] = name
    return {path: render(name) for path, name in name_of.items()}


def read_fields(path: Path) -> dict:
    """Return a file's front matter. Raises BlogError, naming the file, if it is invalid."""
    try:
        return parse_front_matter(read_text(path))
    except FRONT_MATTER_ERRORS as error:
        raise BlogError(f"{path}: {error}") from error


def _names(value: object) -> list[str]:
    """Return the names in a field that holds one, a list, or nothing."""
    values = value if isinstance(value, list) else [value]
    return [name.strip() for name in values if isinstance(name, str) and name.strip()]
