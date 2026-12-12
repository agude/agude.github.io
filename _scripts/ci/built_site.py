# not-a-script
"""Load pages of a built site in headless Chromium.

Shared by check_image_sizes.py and check_color_scheme.py: their command-line
arguments, their exit codes, and a browser that serves the site from disk.
Each check chooses its own pages, viewports, densities, and color schemes.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

EXIT_CLEAN = 0
EXIT_FAILED = 1
EXIT_UNUSABLE = 2

SITE_ORIGIN = "https://site.test"


@dataclass(frozen=True)
class BuiltSite:
    """A built site directory and the URLs its pages use for themselves."""

    root: Path
    baseurl: str = ""
    site_url: str = "https://alexgude.com"

    def url(self, path: str) -> str:
        """Return the address that loads the page at `path` in the browser."""
        return SITE_ORIGIN + self.baseurl + path


def parse_site(description: str, argv: list[str] | None) -> BuiltSite:
    """Read the site from the command line; exit 2 when it is not built."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("site", type=Path, help="the built site directory (_site)")
    parser.add_argument("--baseurl", default="", help="the site's baseurl, if any")
    parser.add_argument(
        "--site-url",
        default=BuiltSite.site_url,
        help="the production URL that absolute URLs use",
    )
    args = parser.parse_args(argv)
    if not (args.site / "index.html").is_file():
        print(f"error: {args.site} is not a built site (no index.html)", file=sys.stderr)
        sys.exit(EXIT_UNUSABLE)
    return BuiltSite(args.site, args.baseurl.rstrip("/"), args.site_url.rstrip("/"))


def route_handler(site: BuiltSite) -> Callable[..., Awaitable[None]]:
    """Serve the site's own URLs from disk; every other request gets 404.

    The production origin is served too, because absolute `src` values name
    it; no request leaves the machine. Paths are percent-decoded, so pages
    with non-ASCII names (`/books/authors/hergé/`) resolve to their files.
    """
    root = site.root.resolve()
    origins = (SITE_ORIGIN, site.site_url)

    async def handle(route) -> None:
        url = route.request.url
        origin = next((o for o in origins if url.startswith(o + "/")), None)
        if origin is None:
            await route.fulfill(status=404, body="")
            return
        path = unquote(url[len(origin) :].split("?")[0].split("#")[0]).removeprefix(site.baseurl)
        file = (root / path.lstrip("/")).resolve()
        if file.is_dir():
            file = file / "index.html"
        if file.is_file() and file.is_relative_to(root):
            await route.fulfill(path=str(file))
        else:
            await route.fulfill(status=404, body="")

    return handle


@asynccontextmanager
async def open_browser(site: BuiltSite) -> AsyncIterator[Callable]:
    """Start Chromium and yield `new_context(**options)`.

    `new_context` is an async context manager. Its options are Playwright's,
    and every context it opens serves the site.
    """
    # Imported here so the browser-free functions load without Playwright.
    from playwright.async_api import async_playwright

    handler = route_handler(site)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()

        @asynccontextmanager
        async def new_context(**options):
            context = await browser.new_context(**options)
            try:
                await context.route("**/*", handler)
                yield context
            finally:
                await context.close()

        try:
            yield new_context
        finally:
            await browser.close()
