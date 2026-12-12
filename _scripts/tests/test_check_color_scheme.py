"""Tests for the browser-free parts of ci/check_color_scheme.py.

The browser readings themselves run in `just check-colors`; these tests
cover which pages are read and how readings become failures.
"""

from check_color_scheme import (
    PAGE_BACKGROUND,
    PROBES,
    STYLESHEET,
    Probe,
    Reading,
    contrast_failures,
    failures,
    site_pages,
)

LINK = Probe("content link", "a", "color", ("main", "p"))
WHITE = "rgb(255, 255, 255)"
DARK = "rgb(26, 30, 35)"
BACKGROUND = {"light": WHITE, "dark": DARK}


def test_selector_joins_ancestors_and_target():
    assert LINK.selector == "main p a"
    assert PAGE_BACKGROUND.selector == "body"


def test_probe_names_are_unique():
    assert len({p.name for p in PROBES}) == len(PROBES)


def test_site_pages_skips_unstyled_pages_and_redirects(tmp_path):
    styled = f'<link rel="stylesheet" href="{STYLESHEET}">'
    pages = {
        "index.html": styled,
        "404.html": styled,
        "books/hergé/index.html": styled,
        "2016/old/index.html": f'{styled}<meta http-equiv="refresh" content="0; url=/new/">',
        "files/export/index.html": "<p>No site stylesheet.</p>",
    }
    for name, text in pages.items():
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    assert site_pages(tmp_path) == ["/404.html", "/books/hergé/", "/"]


def test_switching_probes_pass():
    readings = [
        Reading("/", PAGE_BACKGROUND, WHITE, DARK),
        Reading("/", LINK, "rgb(51, 100, 163)", "rgb(119, 160, 212)"),
    ]
    assert failures(readings, BACKGROUND, (PAGE_BACKGROUND, LINK)) == []


def test_same_value_in_both_schemes_fails():
    readings = [
        Reading("/", PAGE_BACKGROUND, WHITE, DARK),
        Reading("/", LINK, "rgb(51, 100, 163)", "rgb(51, 100, 163)"),
    ]
    (failure,) = failures(readings, BACKGROUND, (PAGE_BACKGROUND, LINK))
    assert "`content link`" in failure
    assert "in both schemes" in failure


def test_wrong_page_background_fails():
    readings = [Reading("/", PAGE_BACKGROUND, WHITE, "rgb(0, 0, 0)")]
    (failure,) = failures(readings, BACKGROUND, (PAGE_BACKGROUND,))
    assert "rgb(0, 0, 0) in dark, expected rgb(26, 30, 35)" in failure


def test_probe_that_matched_no_page_fails():
    readings = [Reading("/", PAGE_BACKGROUND, WHITE, DARK)]
    (failure,) = failures(readings, BACKGROUND, (PAGE_BACKGROUND, LINK))
    assert failure == "`content link` (main p a) matched no page"


CARD = Probe("hover card", ".book-link-preview", "background-color", ("main",))
LINKS_ON_PAGE = Reading("/", LINK, "rgb(51, 100, 163)", "rgb(119, 160, 212)", WHITE, DARK)
GOOD_CARD = Reading("/", CARD, WHITE, "rgb(39, 45, 53)", WHITE, "rgb(39, 45, 53)")


def test_clear_text_passes():
    assert contrast_failures([LINKS_ON_PAGE, GOOD_CARD]) == []


def test_text_is_compared_with_the_background_behind_it():
    boxed = Reading("/b/", LINK, "rgb(51, 100, 163)", "rgb(119, 160, 212)", WHITE, WHITE, 3)
    (error,) = contrast_failures([LINKS_ON_PAGE, GOOD_CARD, boxed])
    assert error.startswith("/b/ `content link`")
    assert "3 elements" in error
    assert "dark: rgb(119, 160, 212) on rgb(255, 255, 255)" in error


def test_links_must_be_clear_on_the_hover_cards_of_their_page():
    pale = Reading("/", CARD, WHITE, "rgb(110, 140, 180)", WHITE, "rgb(110, 140, 180)")
    (error,) = contrast_failures([LINKS_ON_PAGE, GOOD_CARD, pale])
    assert "on a hover card, dark" in error

    (error,) = contrast_failures([LINKS_ON_PAGE])
    assert "no page has both" in error


def test_a_background_without_one_color_is_a_failure():
    on_image = Reading("/b/", LINK, WHITE, DARK, 'url("a.png")', "rgba(0, 0, 0, 0.5)")
    errors = contrast_failures([LINKS_ON_PAGE, GOOD_CARD, on_image])
    assert len(errors) == 2
    assert all("expected opaque rgb()" in error for error in errors)


def test_an_exception_applies_only_in_light_mode():
    quote = Probe("blockquote text", "blockquote", "color", ("main",))
    gray = Reading("/", quote, "rgb(122, 122, 122)", "rgb(120, 120, 120)", WHITE, DARK)
    (error,) = contrast_failures([LINKS_ON_PAGE, GOOD_CARD, gray])
    assert "`blockquote text`" in error
    assert "dark:" in error
