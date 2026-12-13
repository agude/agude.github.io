"""Tests for the browser-free parts of ci/check_image_sizes.py.

The browser measurement itself runs in `just check-images`; these tests
cover the checks applied to its measurements, the viewport widths derived
from the stylesheet, how pages are sampled per slot and per layout, and
the lazy Largest Contentful Paint failure.
"""

from pathlib import Path

import pytest
from check_image_sizes import (
    VARIABLES_SCSS,
    LargestPaint,
    Measurement,
    parse_srcset,
    problems,
    report,
    sample_pages,
    sample_paint_pages,
    sizes_to_resolve,
    slot_key,
    split_sizes,
    viewport_widths,
)


def measure(**overrides) -> Measurement:
    """A passing srcset measurement: a 300px slot at 1x given a 300w file."""
    values = {
        "page": "/books/dune/",
        "viewport": 1280,
        "dpr": 1,
        "slot": "img.book-cover-lead",
        "src": "/books/covers/dune.jpg",
        "slot_width": 300.0,
        "declared": 300.0,
        "has_srcset": True,
        "vector": False,
        "delivered": 300,
        "widest_available": 1000,
    }
    values.update(overrides)
    return Measurement(**values)


# --- problems ---


def test_matching_measurement_passes():
    assert problems(measure()) == []


@pytest.mark.parametrize("declared", [250.0, 340.0])
def test_sizes_outside_tolerance_fails(declared):
    [problem] = problems(measure(declared=declared, delivered=600))
    assert "sizes declares" in problem


def test_auto_sizes_is_not_compared():
    assert problems(measure(declared=None)) == []


def test_too_narrow_file_fails_when_source_is_wider():
    [problem] = problems(measure(dpr=2, delivered=300))
    assert "for a 600px need" in problem


def test_too_narrow_file_passes_when_source_is_the_limit():
    assert problems(measure(dpr=2, delivered=300, widest_available=300)) == []


def test_three_x_needs_only_two_x():
    assert problems(measure(dpr=3, delivered=600)) == []


def test_oversized_file_fails():
    [problem] = problems(measure(slot_width=140.0, declared=None, delivered=300))
    assert "over 2x" in problem


@pytest.mark.parametrize(
    "overrides",
    [{"has_srcset": False}, {"vector": True}, {"slot_width": 0.0}],
)
def test_unchecked_images_pass(overrides):
    assert problems(measure(delivered=4000, declared=10.0, **overrides)) == []


def test_wrong_descriptor_fails():
    mismatch = "/d/one.png is 1w, srcset says 600w"
    [problem] = problems(measure(mismatches=(mismatch,)))
    assert mismatch in problem


# --- parse_srcset ---


@pytest.mark.parametrize(
    ("srcset", "candidates"),
    [
        ("", []),
        ("/a-300.webp 300w, /a-600.webp 600w", [("/a-300.webp", 300), ("/a-600.webp", 600)]),
        (
            "/desk,_smoking,_2.webp 300w, /b,c.jpg 600w",
            [("/desk,_smoking,_2.webp", 300), ("/b,c.jpg", 600)],
        ),
        ("/a.webp 300w,/b.webp 600w", [("/a.webp", 300), ("/b.webp", 600)]),
        ("\n /a.webp  300w ,\n /b.webp 600w\n", [("/a.webp", 300), ("/b.webp", 600)]),
        # Not a width, so not a candidate that this check measures.
        ("/a.webp 1x, /b.webp 2x", []),
    ],
)
def test_parse_srcset(srcset, candidates):
    assert parse_srcset(srcset) == candidates


# --- report ---


def test_report_fails_slot_never_measured():
    table, failures = report([measure()], {"img.book-cover-lead": ["/a/"], ".hidden img": ["/b/"]})
    assert "`img.book-cover-lead`" in table
    assert failures == ["`.hidden img` on /b/ was never visible, so it was not measured"]


def test_report_fails_lazy_largest_paint():
    paints = [
        LargestPaint("/books/authors/x/", 390, ".card-element.card-book-cover img /c.jpg", True),
        LargestPaint("/books/dune/", 390, "img.book-cover-lead /d.jpg", False),
        LargestPaint("/", 390, "p", False),
    ]
    _, failures = report([measure()], {"img.book-cover-lead": ["/a/"]}, paints)
    assert failures == [
        "/books/authors/x/ @ 390px: the Largest Contentful Paint element, "
        '`.card-element.card-book-cover img /c.jpg`, has loading="lazy"'
    ]


def test_report_fails_missing_paint_reading():
    _, failures = report(
        [measure()], {"img.book-cover-lead": ["/a/"]}, [LargestPaint("/x/", 390, None, False)]
    )
    assert failures == [
        "/x/ @ 390px: no Largest Contentful Paint reading, so the lazy-image check could not run"
    ]


# --- split_sizes and sizes_to_resolve ---


def test_split_sizes_keeps_function_lengths_whole():
    sizes = (
        "(min-width: 82.5em) 197px, (min-width: 64em) calc((100vw - 524px) / 3), "
        "(min-width: 38em) min(50vw - 28px, 352px), calc(50vw - 22px)"
    )
    assert split_sizes(sizes) == [
        ("(min-width: 82.5em)", "197px"),
        ("(min-width: 64em)", "calc((100vw - 524px) / 3)"),
        ("(min-width: 38em)", "min(50vw - 28px, 352px)"),
        ("", "calc(50vw - 22px)"),
    ]


def test_split_sizes_plain_and_compound_conditions():
    assert split_sizes("auto, (min-width: 38em) and (max-width: 60em) 300px, 240px") == [
        ("", "auto"),
        ("(min-width: 38em) and (max-width: 60em)", "300px"),
        ("", "240px"),
    ]


def test_auto_on_lazy_image_declares_nothing():
    assert sizes_to_resolve("auto, 300px", lazy=True) is None
    assert sizes_to_resolve("auto, 300px", lazy=False) == [("", "300px")]
    assert sizes_to_resolve(None, lazy=False) is None


# --- viewport_widths ---


def test_widths_bracket_each_breakpoint():
    scss = "$large-breakpoint: 38em;\n$other: 2em;\n$wide-breakpoint: 64em;\n"
    widths = viewport_widths(scss)
    assert {607, 608, 1023, 1024} <= set(widths)
    assert 32 not in widths
    assert widths == sorted(widths)


def test_real_stylesheet_has_breakpoints():
    widths = viewport_widths(VARIABLES_SCSS.read_text())
    assert {607, 608} <= set(widths)


# --- slot_key and sample_pages ---


def test_slot_key_prefers_id_then_class_then_ancestor():
    post = ("div", ["post"])
    plain = ("div", [])
    card = ("a", ["card-element", "card-image"])
    assert slot_key("lead-image", ["x"], [post]) == "#lead-image"
    assert slot_key(None, ["book-cover-lead"], [post]) == "img.book-cover-lead"
    assert slot_key(None, [], [plain, card]) == ".card-element.card-image img"
    assert slot_key(None, [], [plain] * 4 + [post]) == "img"


def test_slot_key_tells_figures_and_responsive_images_apart():
    ancestors = [("a", []), ("figure", []), ("div", ["post"])]
    assert slot_key(None, [], ancestors) == ".post figure img"
    assert slot_key(None, [], ancestors, responsive=True) == ".post figure img[srcset]"
    assert slot_key("lead-image", [], ancestors, responsive=True) == "#lead-image[srcset]"
    assert slot_key(None, ["cover"], ancestors, responsive=True) == "img.cover[srcset]"
    # A figure with a class names the slot by itself.
    assert slot_key(None, [], [("figure", ["quote"]), ("div", ["post"])]) == ".quote img"


def write_page(site: Path, path: str, body: str) -> None:
    page = site / path / "index.html"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(f"<!doctype html><html><body>{body}</body></html>")


def test_sample_pages_takes_a_few_pages_per_slot(tmp_path):
    card = '<div class="card"><img src="/a.png"><br></div>'
    for name in ("a", "b", "c"):
        write_page(tmp_path, name, card)
    write_page(tmp_path, ".", '<img id="lead-image" src="/b.png">')
    write_page(tmp_path, "empty", "<p>No images.</p>")

    assert sample_pages(tmp_path, per_slot=2) == {
        ".card img": ["/a/", "/b/"],
        "#lead-image": ["/"],
    }


def test_sample_paint_pages_takes_a_few_pages_per_directory_and_first_image(tmp_path):
    card = '<div class="card"><img src="/c.png"></div>'
    lead = '<img id="lead" src="/l.png">'
    for name in ("a", "b", "c"):
        write_page(tmp_path, f"books/{name}", lead + card)
    for name in ("x", "y", "z"):
        write_page(tmp_path, f"books/authors/{name}", card)
    write_page(tmp_path, "books/by-rating", card)
    write_page(tmp_path, "books/authors", "<p>No images.</p>")

    assert sample_paint_pages(tmp_path, per_group=2) == [
        "/books/a/",
        "/books/authors/x/",
        "/books/authors/y/",
        "/books/b/",
        "/books/by-rating/",
    ]


def test_sample_pages_adds_a_page_with_an_eager_image(tmp_path):
    lazy = '<div class="card"><img src="/a.png" loading="lazy"></div>'
    eager = '<div class="card"><img src="/a.png"></div>'
    write_page(tmp_path, "a", lazy)
    write_page(tmp_path, "b", lazy)
    write_page(tmp_path, "c", lazy)
    write_page(tmp_path, "d", eager + lazy)
    write_page(tmp_path, "e", eager)

    assert sample_pages(tmp_path, per_slot=2) == {".card img": ["/a/", "/b/", "/d/"]}


def test_sample_pages_finds_a_responsive_image_behind_others(tmp_path):
    # The pages that come first have only images without a srcset.
    plain = '<div class="post"><img src="/a.svg"></div>'
    both = '<div class="post"><img src="/a.svg"><img src="/b.jpg" srcset="/b-300.webp 300w"></div>'
    for name in ("a", "b", "c"):
        write_page(tmp_path, name, plain)
    write_page(tmp_path, "z", both)

    assert sample_pages(tmp_path, per_slot=2) == {
        ".post img": ["/a/", "/b/"],
        ".post img[srcset]": ["/z/"],
    }
