"""Tests for fonts/subset_star_font.py and the star font it embedded in Sass.

The rating stars must come from one font with matched ★ and ☆ outlines; a
platform fallback can draw them at different sizes. These tests read the
committed Sass partial, so they check the font the site actually ships.
"""

import base64
import re
from io import BytesIO
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont
from subset_star_font import (
    EMPTY_STAR,
    FAMILY,
    FULL_STAR,
    OUTPUT,
    POSTSCRIPT_NAME,
    REPO_ROOT,
    SOURCE_URL,
    description,
    font_face_scss,
    star_size_mismatch,
)

DATA_URI = re.compile(r'url\("data:font/woff2;base64,([A-Za-z0-9+/=]+)"\)')


def embedded_font(scss: str) -> TTFont:
    match = DATA_URI.search(scss)
    assert match, "no WOFF2 data URI in the @font-face rule"
    return TTFont(BytesIO(base64.b64decode(match.group(1))))


@pytest.fixture(scope="module")
def scss() -> str:
    return OUTPUT.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def font(scss) -> TTFont:
    return embedded_font(scss)


def test_font_maps_exactly_the_two_stars(font):
    assert set(font.getBestCmap()) == {FULL_STAR, EMPTY_STAR}


def test_embedded_stars_have_the_same_size(font):
    assert star_size_mismatch(font) is None


def test_rule_limits_the_font_to_the_stars(scss):
    assert f'font-family: "{FAMILY}";' in scss
    assert "unicode-range: U+2605-2606;" in scss


def test_star_spans_use_the_font():
    books_scss = (REPO_ROOT / "_sass" / "_books.scss").read_text(encoding="utf-8")
    star_rule = re.search(r"\.book_star\s*\{[^}]*\}", books_scss)

    assert star_rule, "_books.scss has no .book_star rule"
    assert f'"{FAMILY}"' in star_rule.group(0)


def test_font_is_renamed(font):
    names = font["name"]

    assert names.getDebugName(1) == FAMILY
    assert names.getDebugName(6) == POSTSCRIPT_NAME
    assert font["CFF "].cff.fontNames == [POSTSCRIPT_NAME]
    assert "STIX Two Math" in names.getDebugName(5)


def test_font_keeps_ofl_notices(font):
    # OFL 1.1 condition 2: a modified version carries the copyright and license.
    names = font["name"]

    assert "STIX Fonts Project Authors" in names.getDebugName(0)
    assert "SIL Open Font License" in names.getDebugName(13)
    assert SOURCE_URL in names.getDebugName(10)
    assert names.getDebugName(10) == description(names.getDebugName(5).split()[1].rstrip(";"))


def test_font_face_scss_round_trips_the_bytes(font, tmp_path: Path):
    woff2_path = tmp_path / "stars.woff2"
    font.save(woff2_path)
    woff2 = woff2_path.read_bytes()

    scss = font_face_scss(woff2, "9.99")

    assert base64.b64decode(DATA_URI.search(scss).group(1)) == woff2
    assert "STIX Two Math 9.99" in scss
