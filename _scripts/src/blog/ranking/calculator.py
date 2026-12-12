"""Render the ordered reviews as an offline placement calculator."""

from collections.abc import Iterable
from html import escape
from importlib.resources import files
from pathlib import Path

from blog.ranking.reviews import Review


def render_calculator(books: Iterable[tuple[Review, int]], covers: Path) -> str:
    """Preserve the supplied order. Missing covers leave a title-only row."""
    template = files("blog.ranking").joinpath("calculator.html").read_text(encoding="utf-8")
    covers = covers.resolve()
    rows = []
    for book, tier in books:
        image = ""
        if book.image and book.image.startswith("/books/covers/"):
            cover = (covers / book.image.removeprefix("/books/covers/")).resolve()
            if cover.is_relative_to(covers) and cover.is_file():
                image = f'<img src="{cover.as_uri()}" alt="" loading="lazy">'
        rows.append(
            f'<li data-tier="{tier}">{image}<strong>{escape(book.title)}</strong>'
            f"<small>{tier}★ · <span></span></small>"
            '<button type="button" aria-pressed="false">Beats</button>'
            '<button type="button" aria-pressed="false">Loses to</button></li>'
        )
    return template.replace("<!-- books -->", "\n".join(rows))
