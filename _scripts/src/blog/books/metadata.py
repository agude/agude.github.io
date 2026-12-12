"""Read a book's metadata from Wikidata, and plan how to put it in a review.

`describe` returns a work's metadata as front matter, to read or copy.
`plan_update` returns the edit that puts it in a review; the caller writes it.
Both take a Wikidata lookup, and raise WikidataError when a request fails.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Collection, Iterable
from dataclasses import dataclass

from blog.books._awards import read_awards
from blog.books._wikidata import (
    Candidate,
    Lookup,
    UrlProperty,
    claim_date,
    get_entity,
    is_qid,
    label,
    same_as_urls,
    search,
)
from blog.books.editions import read_editions, read_isbn, select_isbn
from blog.front_matter import FrontMatter, parse_yaml_mapping
from blog.yaml_text import yaml_scalar

log = logging.getLogger(__name__)

# The front matter fields that this module writes, in output order.
MANAGED_FIELDS = ("wikidata_qid", "isbn", "date_published", "awards", "same_as_urls")

# Labels are the properties' Wikidata labels. Tests pin each ID to its Wikidata
# formatter URL; check a new ID's label before adding it.
BOOK_URL_PROPERTIES: list[UrlProperty] = [
    ("P856", "official website", None),
    ("P8383", "Goodreads work ID", "https://www.goodreads.com/work/editions/{value}"),
    ("P648", "Open Library ID", "https://openlibrary.org/works/{value}"),
    ("P1274", "ISFDB title ID", "https://www.isfdb.org/cgi-bin/title.cgi?{value}"),
    ("P1417", "Britannica Online ID", "https://www.britannica.com/{value}"),
    ("P1085", "LibraryThing work ID", "https://www.librarything.com/work/{value}"),
    ("P2671", "Google Knowledge Graph ID", "https://www.google.com/search?kgmid={value}"),
    ("P646", "Freebase ID", "https://www.google.com/search?kgmid={value}"),
]


def _work_isbn(work: dict, lookup: Lookup) -> str | None:
    return read_isbn(work) or select_isbn(read_editions(work, lookup))


# Front matter field -> how to read it from a work. The ISBN and the awards can
# each send more requests, so callers name the fields they need.
_READERS = {
    "isbn": _work_isbn,
    "date_published": lambda work, _lookup: claim_date(work, "P577"),
    "awards": read_awards,
    "same_as_urls": lambda work, _lookup: same_as_urls(work, BOOK_URL_PROPERTIES),
}


def _read_fields(work: dict, fields: Iterable[str], lookup: Lookup) -> dict:
    """Return the named fields of a work, with None for one that has no data."""
    return {field: _READERS[field](work, lookup) or None for field in fields}


def search_works(title: str, author: str) -> list[Candidate]:
    """Search for a book, listing first the results that mention the author's surname."""
    surname = author.split()[-1].lower() if author.strip() else ""
    candidates = search(title, limit=15)
    return sorted(candidates, key=lambda candidate: surname not in candidate.description.lower())


def describe(qid: str, lookup: Lookup) -> str:
    """Return a work's metadata as YAML, under a comment with its English title."""
    work = get_entity(qid, lookup)
    values = _read_fields(work, ("isbn", "date_published", "same_as_urls"), lookup)
    found = {"wikidata_qid": qid} | {field: value for field, value in values.items() if value}
    return f"# {label(work)}\n" + _format_fields(found).rstrip("\n")


@dataclass(frozen=True)
class Edit:
    """A proposed review. `content` is the whole file."""

    content: str
    changed_fields: tuple[str, ...]


def plan_update(
    parts: FrontMatter,
    *,
    qid: str,
    only: Collection[str] | None = None,
    force: bool = False,
    lookup: Lookup,
) -> Edit:
    """Return the edit that puts a work's metadata in a review's front matter.

    Adds the missing fields. `force` also replaces existing ones, and `only`
    replaces or adds just the fields it names. An existing value is never
    replaced with nothing. Looks up only what the chosen fields need.

    Raises ValueError for a bad Q-ID or field name. Raises that or
    yaml.YAMLError for front matter that is invalid or that it cannot edit
    without changing another field.
    """
    if not is_qid(qid):
        raise ValueError(f"{qid!r} is not a Wikidata Q-ID")
    if unknown := set(only or ()) - set(MANAGED_FIELDS):
        raise ValueError(
            f"unknown fields: {', '.join(sorted(map(repr, unknown)))}; "
            f"choose from {', '.join(MANAGED_FIELDS)}"
        )
    existing = parts.parse()
    scope = [field for field in MANAGED_FIELDS if only is None or field in only]
    replace = force or only is not None
    wanted = [field for field in scope if replace or field not in existing]

    values: dict = {}
    if "wikidata_qid" in wanted:
        values["wikidata_qid"] = qid
    if remote := [field for field in wanted if field != "wikidata_qid"]:
        values |= _read_fields(get_entity(qid, lookup), remote, lookup)

    changes = {}
    for field, value in values.items():
        # A missing award list stays out of the front matter. Another missing
        # value is written as null, which shows that Wikidata was checked.
        if value is None and (field in existing or field == "awards"):
            log.info("Wikidata has no data for %s", field)
        elif field in existing and _as_parsed(field, value) == existing[field]:
            log.info("%s is already up to date", field)
        else:
            changes[field] = value
    if not changes:
        return Edit(parts.with_text(parts.text), ())
    text = _replace_fields(parts.text, changes)
    return Edit(parts.with_text(text), tuple(changes))


def _as_parsed(field: str, value) -> object:
    """Return a value as it would be read back from front matter."""
    return parse_yaml_mapping(_format_fields({field: value}))[field]


def _format_fields(values: dict) -> str:
    """Return fields as YAML, ending in a newline."""
    lines = []
    for field, value in values.items():
        if value is None:
            lines.append(f"{field}: null")
        elif isinstance(value, list):
            lines += [f"{field}:", *(f"  - {yaml_scalar(item)}" for item in value)]
        elif field == "date_published":
            # YYYY, YYYY-MM, or YYYY-MM-DD, unquoted so that a full date stays a date.
            lines.append(f"{field}: {value}")
        else:
            lines.append(f"{field}: {yaml_scalar(value)}")
    return "".join(f"{line}\n" for line in lines)


def _replace_fields(text: str, values: dict) -> str:
    """Return front matter text with the old fields removed and `values` at the end.

    Raises ValueError or yaml.YAMLError if the result would not hold exactly
    the old values with the new ones in place. That catches a field written in a
    way that _strip_field does not find, such as with a quoted key or twice, and
    an edit that would change another field.
    """
    kept = {key: value for key, value in parse_yaml_mapping(text).items() if key not in values}
    for field in values:
        text = _strip_field(text, field)
    if parse_yaml_mapping(text) != kept:
        raise ValueError(f"could not remove only these fields: {', '.join(values)}")
    added = _format_fields(values)
    text += added
    if parse_yaml_mapping(text) != kept | parse_yaml_mapping(added):
        raise ValueError("the new fields would change another field")
    return text


def _strip_field(text: str, field: str) -> str:
    """Remove a top-level field and its value; leave every other byte alone."""
    lines = text.splitlines(keepends=True)
    key = re.compile(rf"{re.escape(field)}:(?:[ \t]|$)")
    start = next((number for number, line in enumerate(lines) if key.match(line)), None)
    if start is None:
        return text
    # The value is every following continuation line. A blank line belongs to it
    # only when more of the value follows.
    end = start + 1
    for number in range(end, len(lines)):
        if _is_continuation(lines[number]):
            end = number + 1
        elif lines[number].strip():
            break
    return "".join(lines[:start] + lines[end:])


def _is_continuation(line: str) -> bool:
    """Return whether a line continues the previous top-level key's value.

    That is any indented line with text, or a `-` list item at any indent (YAML
    allows a block sequence at column 0 under its key).
    """
    if not line.strip():
        return False
    return line[0] in " \t" or line.rstrip() == "-" or line.startswith("- ")
