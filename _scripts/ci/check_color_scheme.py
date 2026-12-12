#!/usr/bin/env python3
"""Check color switching and text contrast in light and dark schemes.

The color tokens in `_sass/_variables.scss` are `light-dark()` values, which
resolve against the `color-scheme` an element inherits. If `:root` loses
`color-scheme: light dark`, or a subtree sets `color-scheme: light`, those
elements stop switching while the source still parses and every contrast
ratio still passes. This check catches that in a browser.

Each probe names an element and a CSS property that a scheme-dependent token
styles. Every page in `_site/` that links the site stylesheet (redirect stubs
excluded) is loaded in headless Chromium once with
`prefers-color-scheme: light` and once with `dark`, and each probe reads every
matching element. An element fails when:

- its computed value is the same in both schemes;
- it is the page background and does not equal `white` (light) or
  `theme_color_dark` from `_config.yml` (dark);
- it is text that does not clear the contrast minimum on the background behind
  it, which is that of the nearest ancestor that has one.

Links must also clear it on the hover cards of their page. Every probe must match
an element on at least one page.

Exit codes: 0 when every check passes, 1 when any fails, 2 on bad input or
when a page does not load with status 200.

Usage:
    uv run --group browser python ci/check_color_scheme.py ../_site
Example: ../_site
"""

from __future__ import annotations

import asyncio
import re
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import yaml
from built_site import (
    EXIT_CLEAN,
    EXIT_FAILED,
    EXIT_UNUSABLE,
    BuiltSite,
    open_browser,
    parse_site,
)

CONFIG_YML = Path(__file__).resolve().parents[2] / "_config.yml"
STYLESHEET = "/assets/css/main.css"
REDIRECT = 'http-equiv="refresh"'
# Browser tabs open at once. Each one reads many pages, because opening a tab
# for every page doubles the time.
TABS = 8
SKIPPED = re.compile(r"\.(?:avif|gif|jpe?g|png|svg|webp|woff2?|ttf|otf)(?:\?.*)?$")
SCHEMES = ("light", "dark")


@dataclass(frozen=True)
class Probe:
    """An element and the CSS property a scheme-dependent token styles.

    `target` and each `within` entry are a simple CSS selector; `within` lists
    ancestors from outermost to innermost, as a descendant selector.
    """

    name: str
    target: str
    prop: str
    within: tuple[str, ...] = ()

    @property
    def selector(self) -> str:
        return " ".join((*self.within, self.target))


PAGE_BACKGROUND = Probe("page background", "body", "background-color")

# Code in running text. The code blocks in footnote previews are also inside a
# paragraph, and are dark in both schemes by design.
INLINE_CODE = "code:not(.fnp-pre > code)"

# Probes inside `main` stay clear of the sidebar, which is dark in both
# schemes by design.
PROBES = (
    PAGE_BACKGROUND,
    Probe("muted text", ".markdown-alt-link", "color", ("main",)),
    Probe("body text", "body", "color"),
    Probe("content link", "a", "color", ("main", "p")),
    Probe("heading", "h2", "color", ("main",)),
    Probe("strong", "strong", "color", ("main",)),
    Probe("blockquote text", "blockquote", "color", ("main",)),
    Probe("blockquote rule", "blockquote", "border-left-color", ("main",)),
    Probe("inline code text", INLINE_CODE, "color", ("main", "p")),
    Probe("inline code background", INLINE_CODE, "background-color", ("main", "p")),
    Probe("horizontal rule", "hr", "border-top-color", ("main",)),
    Probe("hover card", ".book-link-preview", "background-color", ("main",)),
    Probe("hover card author", ".book-link-preview-author", "color", ("main",)),
)


def site_pages(site: Path) -> list[str]:
    """Return the path of every page that uses the site stylesheet.

    Redirect stubs are skipped: they navigate away before they can be read.
    """
    paths = []
    for file in sorted(site.rglob("*.html")):
        text = file.read_text(encoding="utf-8", errors="replace")
        if STYLESHEET not in text or REDIRECT in text:
            continue
        path = "/" + file.relative_to(site).as_posix()
        paths.append(path.removesuffix("index.html"))
    return paths


@dataclass(frozen=True)
class Reading:
    """What some elements of one page that a probe matches have in common.

    `light` and `dark` are the computed value in each scheme, and `light_behind`
    and `dark_behind` the background behind the element.
    """

    page: str
    probe: Probe
    light: str
    dark: str
    light_behind: str = ""
    dark_behind: str = ""
    count: int = 1

    @property
    def where(self) -> str:
        return f"{self.page} `{self.probe.name}` ({self.probe.selector}, {self.count} elements)"


# Minimum contrast for normal text. Preserve two existing light-mode
# exceptions until the palette is updated. Dark mode has no exceptions.
LIGHT_MINIMUM = {"inline code text": 3.9, "blockquote text": 4.2}
LINK = "content link"
CARD = "hover card"


def luminance(color: str) -> float:
    """WCAG relative luminance for an opaque computed sRGB color."""
    match = re.fullmatch(r"rgb\((\d+), (\d+), (\d+)\)", color)
    if not match:
        raise ValueError(f"expected opaque rgb(), got {color!r}")
    channels = [int(value) / 255 for value in match.groups()]
    red, green, blue = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_failure(name: str, scheme: str, text: str, background: str) -> str | None:
    """Describe text that is too close to its background, or return None."""
    minimum = LIGHT_MINIMUM.get(name, 4.5) if scheme == "light" else 4.5
    try:
        dimmer, brighter = sorted((luminance(text), luminance(background)))
    except ValueError as error:
        return f"{scheme}: {error}"
    ratio = (brighter + 0.05) / (dimmer + 0.05)
    if ratio >= minimum:
        return None
    return f"{scheme}: {text} on {background} is {ratio:.3f}:1, below {minimum}:1"


def contrast_failures(readings: list[Reading]) -> list[str]:
    """Return the text that is too close to the background behind it, or to a hover card."""
    errors = []
    cards: dict[str, list[Reading]] = {}
    for reading in readings:
        if reading.probe.name == CARD:
            cards.setdefault(reading.page, []).append(reading)
        elif reading.probe.prop == "color":
            for scheme, text, behind in (
                ("light", reading.light, reading.light_behind),
                ("dark", reading.dark, reading.dark_behind),
            ):
                if error := contrast_failure(reading.probe.name, scheme, text, behind):
                    errors.append(f"{reading.where} {error}")

    links_with_cards = [r for r in readings if r.probe.name == LINK and r.page in cards]
    if not links_with_cards:
        errors.append("no page has both a content link and a hover card")
    for link in links_with_cards:
        for card in cards[link.page]:
            for scheme in SCHEMES:
                colors = getattr(link, scheme), getattr(card, scheme)
                if error := contrast_failure(LINK, scheme, *colors):
                    errors.append(f"{link.where} on a hover card, {error}")
    return errors


def failures(
    readings: list[Reading], background: dict[str, str], probes: tuple[Probe, ...] = PROBES
) -> list[str]:
    """Return every failed check.

    `background` maps each scheme to the expected page background, as the
    browser computes it.
    """
    read = {r.probe for r in readings}
    found = [f"`{p.name}` ({p.selector}) matched no page" for p in probes if p not in read]
    for r in readings:
        if r.light == r.dark:
            found.append(f"{r.where}: {r.light} in both schemes")
        if r.probe == PAGE_BACKGROUND:
            for scheme, value in zip(SCHEMES, (r.light, r.dark), strict=True):
                if value != background[scheme]:
                    found.append(f"{r.where}: {value} in {scheme}, expected {background[scheme]}")
    return found


# For each probe, the value of every matching element and the background behind
# it. An image or a translucent color behind it is returned as it is, and then
# has no luminance.
READ_JS = """
probes => {
  const behind = el => {
    for (let node = el; node; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.backgroundImage !== 'none') return style.backgroundImage;
      if (style.backgroundColor !== 'rgba(0, 0, 0, 0)') return style.backgroundColor;
    }
    return 'no background';
  };
  return probes.map(([selector, prop]) => Array.from(
    document.querySelectorAll(selector),
    el => [getComputedStyle(el).getPropertyValue(prop), behind(el)]
  ));
}
"""

# The browser's computed form of a CSS color, so expected values compare
# equal to computed ones without color math here.
NORMALIZE_JS = """
value => {
  const el = document.createElement('div');
  el.style.color = value;
  document.body.append(el);
  const computed = getComputedStyle(el).color;
  el.remove();
  return computed;
}
"""


# For each probe, the (value, background behind it) of each matching element.
PageValues = list[list[tuple[str, str]]]


async def read_in_tab(
    context, site: BuiltSite, paths: Iterator[str]
) -> tuple[dict[str, PageValues], dict[str, str]]:
    """Load pages one after another in a new tab, until `paths` has no more.

    Returns the value of each probe on each page that loads with status 200,
    and what went wrong with each other page.
    """
    from playwright.async_api import Error as BrowserError

    query = [[p.selector, p.prop] for p in PROBES]
    values, errors = {}, {}
    tab = await context.new_page()
    for path in paths:
        try:
            response = await tab.goto(site.url(path))
        except BrowserError as error:
            errors[path] = error.message
            continue
        if response is None or response.status != 200:
            errors[path] = str(response.status) if response else "no response"
            continue
        values[path] = await tab.evaluate(READ_JS, query)
    return values, errors


async def read_site(
    site: BuiltSite, pages: list[str], expected: dict[str, str]
) -> tuple[list[Reading], dict[str, str], list[str]]:
    """Read every probe on every page in each scheme.

    Returns the readings for probes found on a page, `expected` (scheme ->
    CSS color) normalized by the browser, and every page that did not load
    with status 200 or did not have the same elements in both schemes. Readings
    are empty when there is such a page.
    """
    values: dict[tuple[str, str], PageValues] = {}
    errors: list[str] = []
    normalized: dict[str, str] = {}

    async with open_browser(site) as new_context:
        for scheme in SCHEMES:
            async with new_context(color_scheme=scheme) as context:
                # Images and fonts carry no colors this check reads.
                await context.route(SKIPPED, lambda route: route.abort())
                # The tabs share one iterator, so each page is read once.
                paths = iter(pages)
                tabs = [read_in_tab(context, site, paths) for _ in range(TABS)]
                for tab_values, tab_errors in await asyncio.gather(*tabs):
                    values |= {(path, scheme): found for path, found in tab_values.items()}
                    errors += [f"{path}: {error} in {scheme}" for path, error in tab_errors.items()]
                blank = await context.new_page()
                normalized[scheme] = await blank.evaluate(NORMALIZE_JS, expected[scheme])

    readings = []
    if not errors:
        for path in pages:
            for probe, light, dark in zip(
                PROBES, values[path, "light"], values[path, "dark"], strict=True
            ):
                if len(light) != len(dark):
                    errors.append(
                        f"{path}: `{probe.name}` matched {len(light)} elements in light, "
                        f"{len(dark)} in dark"
                    )
                readings += group(path, probe, light, dark)
    return ([] if errors else readings), normalized, sorted(errors)


def group(
    page: str, probe: Probe, light: list[tuple[str, str]], dark: list[tuple[str, str]]
) -> list[Reading]:
    """Return one reading for all elements of a page that look the same."""
    counts = Counter((*a, *b) for a, b in zip(light, dark, strict=False))
    return [
        Reading(page, probe, light_value, dark_value, light_behind, dark_behind, count)
        for (light_value, light_behind, dark_value, dark_behind), count in counts.items()
    ]


def report(readings: list[Reading]) -> str:
    """Return a table of each probe's page and element counts and distinct values."""
    lines = ["| Probe | Pages | Elements | Light | Dark |", "|---|---|---|---|---|"]
    for probe in PROBES:
        rs = [r for r in readings if r.probe == probe]
        light = ", ".join(sorted({r.light for r in rs})) or "-"
        dark = ", ".join(sorted({r.dark for r in rs})) or "-"
        pages, elements = len({r.page for r in rs}), sum(r.count for r in rs)
        lines.append(f"| {probe.name} | {pages} | {elements} | {light} | {dark} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    site = parse_site(__doc__.split("\n")[0], argv)
    config = yaml.safe_load(CONFIG_YML.read_text(encoding="utf-8"))
    expected = {"light": "white", "dark": config["theme_color_dark"]}

    pages = site_pages(site.root)
    if not pages:
        print(f"error: no page in {site.root} links {STYLESHEET}", file=sys.stderr)
        return EXIT_UNUSABLE
    readings, background, unloaded = asyncio.run(read_site(site, pages, expected))
    if unloaded:
        for error in unloaded:
            print(f"error: {error}", file=sys.stderr)
        return EXIT_UNUSABLE
    if not readings:
        print("error: read no probes", file=sys.stderr)
        return EXIT_UNUSABLE

    failed = failures(readings, background) + contrast_failures(readings)
    print(report(readings))
    print(
        f"\n{len(pages)} pages, {sum(r.count for r in readings)} elements, {len(failed)} failures"
    )
    for failure in failed:
        print(f"FAIL {failure}")
    return EXIT_FAILED if failed else EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
