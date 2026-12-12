"""The `blog content` commands."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from blog._command_line import add_command, add_family, add_files, expand, process_files
from blog.content.backdate import find_rating_commit
from blog.content.captures import find_unused_captures, remove_blocks
from blog.content.pages import plan_pages
from blog.content.paragraphs import wrap_first_paragraph
from blog.files import write_text
from blog.front_matter import find_scalar, replace_scalar, split_front_matter
from blog.site import find_root


def add_commands(families) -> None:
    """Add the commands to the `blog` parser."""
    content = add_family(families, "content", "Edit the text and pages of the site")

    add_command(
        content,
        "pages",
        _create_pages,
        summary="Create the missing author and series pages for the book reviews",
        example="content pages",
        uses_root=True,
    )

    wrap = add_command(
        content,
        "wrap",
        _wrap,
        summary="Wrap the first paragraph of Markdown files to 78 columns",
        example="content wrap _books/matter.md",
    )
    add_files(wrap)

    captures = add_command(
        content,
        "captures",
        _clean_captures,
        summary="List the unused Liquid captures in Markdown files",
        example="content captures _books/matter.md --write",
    )
    add_files(captures)
    captures.add_argument("--write", action="store_true", help="remove them too")

    backdate = add_command(
        content,
        "backdate",
        _backdate,
        summary="Set the date of book reviews to when their rating was committed",
        example="content backdate _books/matter.md --dry-run",
    )
    add_files(backdate)
    backdate.add_argument(
        "--latest", action="store_true", help="use the last change of the rating, not the first"
    )
    backdate.add_argument(
        "--force", action="store_true", help="replace a date that already has a time"
    )
    backdate.add_argument(
        "--dry-run", action="store_true", help="show the changes without writing them"
    )


def _create_pages(args: argparse.Namespace) -> None:
    pages = plan_pages(find_root(args.root))
    for path, text in pages.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        write_text(path, text, new=True)
        print(f"Created {path}")
    if not pages:
        print("Every author and series has a page.")


def _wrap(args: argparse.Namespace) -> None:
    def wrap(path: Path, text: str) -> None:
        parts = split_front_matter(text)
        if parts is None:
            print(f"{path}: skipped, because it has no front matter")
            return
        wrapped = parts.with_body(wrap_first_paragraph(parts.body))
        if wrapped == text:
            print(f"{path}: already wrapped")
            return
        write_text(path, wrapped)
        print(f"{path}: wrapped")

    process_files(expand(args.files), wrap)


def _clean_captures(args: argparse.Namespace) -> None:
    def clean(path: Path, text: str) -> None:
        unused = find_unused_captures(text)
        if not unused:
            print(f"{path}: no unused captures")
            return
        for name, block in unused:
            print(f"{path}:{text.count('\n', 0, block.start()) + 1}: {name} is unused")
        if args.write:
            write_text(path, remove_blocks(text, [block for _, block in unused]))
            print(f"{path}: removed {len(unused)}")

    process_files(expand(args.files), clean)
    if not args.write:
        print("Nothing was changed. Pass --write to remove unused captures.")


def _backdate(args: argparse.Namespace) -> None:
    def backdate(path: Path, text: str) -> None:
        parts = split_front_matter(text)
        date = find_scalar(parts.text, "date") if parts else None
        if date is None:
            raise ValueError("it has no date")
        if not args.force and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date.value):
            print(f"{path}: skipped, because its date has a time; use --force to replace it")
            return
        commit = find_rating_commit(path, latest=args.latest)
        if commit is None:
            print(f"{path}: skipped, because no commit gave it a rating")
            return
        new_date = commit.authored.strftime("%Y-%m-%d %H:%M:%S %z")
        if date.value == new_date:
            print(f"{path}: already correct")
            return
        edited = parts.with_text(replace_scalar(parts.text, "date", new_date))
        if not args.dry_run:
            write_text(path, edited)
        print(f"{path}: {date.value} -> {new_date} (commit {commit.hash[:8]})")

    process_files(expand(args.files), backdate)
    if args.dry_run:
        print("Nothing was changed, because of --dry-run.")
