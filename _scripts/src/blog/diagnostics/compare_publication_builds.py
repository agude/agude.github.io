"""Check that publishing changed only the document links in a rebuilt site.

CI builds the site, runs every check on it, and publishes AT Protocol records.
It then rebuilds, because the publisher supplies the URI that each published
page links to. The rebuild deploys without repeating the browser checks, so
this check must show that those results still apply:

- both builds have the same files;
- each page that the publication map names gained exactly its document link,
  inside <head>, and nothing else;
- every other file is byte-identical.

The map must exist and name only pages that were built. An empty map requires
identical builds. Only a run that skipped the publisher has no map: say so
with --publication-skipped, which also requires identical builds.

The link must be a real element in <head>, so the page is parsed to find it.
The rest of the page is compared as bytes. The whitespace that touches the
link may change, because the template and the HTML compressor decide it.

Exit codes: 0 when only the links changed, 1 when anything else did, 2 on bad
input.

Usage:
    uv run --locked --project _scripts python -m blog.diagnostics.compare_publication_builds \\
        before/ _site/ --map _data/standard_site.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from blog.diagnostics.golden_diff import differences

EXIT_CLEAN = 0
EXIT_FAILED = 1
EXIT_UNUSABLE = 2

DOCUMENT_REL = "site.standard.document"
DOCUMENT_URI = re.compile(
    r"at://did:[a-z]+:[A-Za-z0-9._:-]+/site\.standard\.document/[A-Za-z0-9._~:-]+"
)


class UnusableInput(Exception):
    """The map or a build cannot be compared."""


def read_map(path: Path) -> dict[Path, str]:
    """Return the publication map as page file -> document URI."""
    try:
        published = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise UnusableInput(f"cannot read the publication map {path}: {error}") from error
    if not isinstance(published, dict):
        raise UnusableInput(f"the publication map {path} is not a JSON object")

    pages = {}
    for url, uri in published.items():
        if not re.fullmatch(r"/(?:[^/]+/)+", url) or ".." in url.split("/"):
            raise UnusableInput(f"the publication map names {url!r}, which is not a page path")
        if not isinstance(uri, str) or not DOCUMENT_URI.fullmatch(uri):
            raise UnusableInput(f"the publication map gives {url} a malformed URI: {uri!r}")
        pages[Path(url.strip("/")) / "index.html"] = uri
    return pages


class _HeadLinks(HTMLParser):
    """Collect the document links that are elements in a page's <head>."""

    # A browser reads markup inside these as text, or never renders it.
    INERT = frozenset(["title", "style", "script", "template", "noscript"])

    def __init__(self, page: bytes):
        super().__init__()
        self.uris: list[str | None] = []
        self._in_head = False
        self._inert: str | None = None
        self.feed(page.decode("utf-8", errors="replace"))
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("head", "body"):
            self._in_head = tag == "head"
        elif self._in_head and self._inert is None:
            attributes = dict(attrs)
            if tag in self.INERT:
                self._inert = tag
            elif tag == "link" and DOCUMENT_REL in (attributes.get("rel") or "").split():
                self.uris.append(attributes.get("href"))

    def handle_endtag(self, tag: str) -> None:
        if tag == self._inert:
            self._inert = None
        elif tag == "head":
            self._in_head = False


def only_adds(before: bytes, after: bytes, markup: bytes) -> bool:
    """Return whether `after` is `before` with one `markup` inserted.

    The whitespace that touches the inserted markup may differ.
    """
    for match in re.finditer(re.escape(markup), after):
        left = after[: match.start()].rstrip()
        right = after[match.end() :].lstrip()
        gap = before[len(left) : len(before) - len(right)]
        if before == left + gap + right and not gap.strip():
            return True
    return False


def link_problem(before: bytes, after: bytes, uri: str) -> str | None:
    """Return why `after` is not `before` plus the link to `uri`, or None.

    Parsing shows that the page gained a working link. Comparing bytes shows
    that it gained nothing else.
    """
    if _HeadLinks(before).uris:
        return "had a document link before publication"
    uris = _HeadLinks(after).uris
    if uris != [uri]:
        return f"has document links {uris} in <head>, expected one to {uri}"
    if not only_adds(before, after, f'<link rel="{DOCUMENT_REL}" href="{uri}">'.encode()):
        return "changed outside its document link"
    return None


def problems(before: Path, after: Path, published: dict[Path, str]) -> list[str]:
    """Return every difference that the published links do not explain."""
    found = differences(before, after)
    result = [f"{path}: missing from the rebuilt site" for path in sorted(found.missing)]
    result += [f"{path}: added by the rebuild" for path in sorted(found.extra)]
    for path in sorted(found.changed - published.keys()):
        result.append(f"{path}: changed, but the publication map does not name it")
    for path, uri in sorted(published.items()):
        if not (before / path).is_file() or not (after / path).is_file():
            result.append(f"{path}: named by the publication map, but not built")
            continue
        problem = link_problem((before / path).read_bytes(), (after / path).read_bytes(), uri)
        if problem:
            result.append(f"{path}: {problem}")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("before", type=Path, help="the build that passed every check")
    parser.add_argument("after", type=Path, help="the rebuilt site, which will deploy")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--map", type=Path, help="the publisher's page -> document URI map")
    source.add_argument(
        "--publication-skipped",
        action="store_true",
        help="the publisher did not run, so the builds must be identical",
    )
    args = parser.parse_args(argv)

    try:
        for site in (args.before, args.after):
            if not (site / "index.html").is_file():
                raise UnusableInput(f"{site} is not a built site (no index.html)")
        published = {} if args.publication_skipped else read_map(args.map)
    except UnusableInput as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_UNUSABLE

    failures = problems(args.before, args.after, published)
    for failure in failures:
        print(f"FAIL {failure}")
    print(f"{len(published)} published pages, {len(failures)} failures")
    return EXIT_FAILED if failures else EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
