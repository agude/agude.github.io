"""Plan a new book review and the author and series pages that it needs.

The caller has already decided who the author is and which Wikidata items are
right. This checks that against the site, and refuses what does not fit.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from blog.books._wikidata import is_qid
from blog.books.authors import read_author
from blog.books.lookup import Lookup
from blog.books.metadata import plan_update
from blog.books.stubs import TEMPLATE, new_review
from blog.content.pages import (
    AUTHOR_PAGES,
    SERIES_PAGES,
    Page,
    author_page,
    find_by_name,
    name_key,
    plan_page,
    read_fields,
    read_pages,
    series_page,
)
from blog.errors import BlogError
from blog.filenames import review_stem
from blog.files import read_text
from blog.front_matter import split_front_matter
from blog.site import review_paths


def plan_book(
    root: Path,
    *,
    title: str,
    author: str,
    qid: str,
    author_qid: str | None = None,
    series: str | None = None,
    book_number: int = 1,
    output: Path | None = None,
    today: date,
    lookup: Lookup,
) -> dict[Path, str]:
    """Return the text of each file to create, by path, with the review last.

    The review gets the metadata that `book update` would add. An author or a
    series that already has a page keeps it. Everything is checked against the
    site before the first lookup, and the caller writes the files.

    Raises BlogError if the book, a file, or an identity conflicts with the
    site, WikidataError if a lookup fails, and ValueError for a name without a
    filename or a bad Q-ID.
    """
    review_path = output or root / "_books" / f"{review_stem(title)}.md"
    _check_new_file(review_path)
    _check_new_book(root, title, qid)
    draft = new_review(
        read_text(root / TEMPLATE),
        title=title,
        author=author,
        qid=qid,
        series=series,
        book_number=book_number,
        today=today,
    )
    authors = read_pages(root / AUTHOR_PAGES)
    author_path = plan_page(authors, root / AUTHOR_PAGES, author)
    _check_author(authors, author, author_qid, work_qid=qid)
    series_path = None
    if series:
        series_path = plan_page(read_pages(root / SERIES_PAGES), root / SERIES_PAGES, series)
    for path in filter(None, (author_path, series_path)):
        if path.resolve() == review_path.resolve():
            raise BlogError(f"the review cannot be {review_path}, which the book needs as a page")

    files = {}
    if series_path:
        files[series_path] = series_page(series)
    if author_path:
        person = read_author(author_qid, lookup)
        for pen_name in person.pen_names:
            if taken := find_by_name(authors, pen_name):
                raise BlogError(
                    f"{author_qid} has the pen name {pen_name!r}, which is on {taken.path}; "
                    f"if they are one person, add {author!r} to the pen_names there"
                )
        files[author_path] = author_page(author, person)
    files[review_path] = plan_update(split_front_matter(draft), qid=qid, lookup=lookup).content
    return files


def _check_new_file(path: Path) -> None:
    if path.exists():
        raise BlogError(f"{path} already exists")
    if not path.parent.is_dir():
        raise BlogError(f"{path.parent} is not a directory")


def _check_new_book(root: Path, title: str, qid: str) -> None:
    for path in review_paths(root):
        fields = read_fields(path)
        if fields.get("wikidata_qid") == qid:
            raise BlogError(f"{path} already reviews {qid}")
        if name_key(fields.get("title")) == name_key(title):
            raise BlogError(f"{path} already has the title {title!r}")


def _check_author(authors: list[Page], name: str, qid: str | None, *, work_qid: str) -> None:
    """Raise BlogError if a Q-ID is missing, or does not fit the pages on the site."""
    if qid is not None and not is_qid(qid):
        raise ValueError(f"{qid!r} is not a Wikidata Q-ID, such as Q312579")
    if qid == work_qid:
        raise BlogError(f"{qid} cannot be both the work and its author")
    if page := find_by_name(authors, name):
        if not is_qid(page.qid):
            raise BlogError(f"{page.path} has no valid wikidata_qid; add it first")
        if page.qid == work_qid:
            raise BlogError(f"{page.path} has the Q-ID of the work, {work_qid}")
        if qid not in (None, page.qid):
            raise BlogError(f"{page.path} has the wikidata_qid {page.qid}, not {qid}")
    elif qid is None:
        raise BlogError(
            f"{name!r} has no page, so it needs --author-qid; "
            f"`blog author metadata {name!r}` lists the candidates"
        )
    elif same := [page for page in authors if page.qid == qid]:
        raise BlogError(
            f"{qid} is on {same[0].path}, for {same[0].title!r}; use that name, "
            f"or add {name!r} to its pen_names"
        )
