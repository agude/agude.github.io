"""Tests for the two fonts that the site modified and ships.

Both are finished assets. If a test asks for a character that the math font
lacks, restore the scripts that built them, which need each other:

    git checkout 5c57090a -- _scripts/fonts/

Then run subset_math_font.py, whose docstring says how.
"""

import base64
import re
import string
import unicodedata
from io import BytesIO
from pathlib import Path

import pytest
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

REPO_ROOT = Path(__file__).resolve().parents[2]
CONVERTER = REPO_ROOT / "_plugins/src/infrastructure/tex_to_mathml.rb"
RADICAL = "√"  # Drawn by <msqrt>; the converter does not name it.


@pytest.fixture(scope="module")
def math_font() -> TTFont:
    return TTFont(REPO_ROOT / "assets/fonts/gude-math-latin-modern-subset.woff2")


@pytest.fixture(scope="module")
def star_rule() -> str:
    return (REPO_ROOT / "_sass/_star_font.scss").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def star_font(star_rule: str) -> TTFont:
    (encoded,) = re.findall(r'url\("data:font/woff2;base64,([^"]+)"\)', star_rule)
    return TTFont(BytesIO(base64.b64decode(encoded)))


def math_italics(letters: set[str]) -> set[str]:
    """Return what browsers draw for a one-letter <mi>: the letter's math italic."""
    italics = {"\u210e"}  # Unicode has the italic h in another block.
    for code in range(0x1D400, 0x1D800):
        if unicodedata.name(chr(code), "").startswith("MATHEMATICAL ITALIC "):
            italics.add(chr(code))
    return {
        italic
        for italic in italics
        if chr(int(unicodedata.decomposition(italic).split()[1], 16)) in letters
    }


def test_math_font_has_every_character_that_math_can_use(math_font: TTFont):
    symbols = {char for char in CONVERTER.read_text(encoding="utf-8") if not char.isascii()}
    letters = {char for char in symbols if char.isalpha()} | set(string.ascii_letters)
    italics = math_italics(letters)
    assert symbols
    assert len(math_italics(set(string.ascii_letters))) == 52

    ascii_text = set(string.digits + string.ascii_letters + string.punctuation + " ")
    needed = symbols | italics | ascii_text | {RADICAL}
    missing = needed - {chr(code) for code in math_font.getBestCmap()}
    assert not missing, f"the math font lacks {sorted(missing)}"


def test_math_font_can_stretch_radicals_and_brackets(math_font: TTFont):
    stretchable = math_font["MATH"].table.MathVariants.VertGlyphCoverage.glyphs
    glyph_names = math_font.getBestCmap()
    assert {glyph_names[ord(char)] for char in f"{RADICAL}()[]{{}}|"} <= set(stretchable)


def test_star_font_has_two_stars_of_one_size(star_font: TTFont):
    glyph_names = star_font.getBestCmap()
    assert {chr(code) for code in glyph_names} == {"★", "☆"}

    sizes = set()
    for name in glyph_names.values():
        pen = BoundsPen(star_font.getGlyphSet())
        star_font.getGlyphSet()[name].draw(pen)
        left, bottom, right, top = pen.bounds
        sizes.add((right - left, top - bottom))
    assert len(sizes) == 1


def test_ratings_use_the_star_font(star_rule: str):
    assert 'font-family: "Gude Stars";' in star_rule
    assert "unicode-range: U+2605-2606;" in star_rule
    books = (REPO_ROOT / "_sass/_books.scss").read_text(encoding="utf-8")
    (ratings,) = re.findall(r"\.book_star\s*\{[^}]*\}", books)
    assert '"Gude Stars"' in ratings


@pytest.mark.parametrize(
    ("font", "family", "original", "copyright_holder", "license_name", "source"),
    [
        (
            "math_font",
            "Gude Math",
            "Latin Modern Math",
            "B. Jackowski",
            "GUST Font License",
            "https://ctan.org/pkg/lm-math",
        ),
        (
            "star_font",
            "Gude Stars",
            "STIX Two Math",
            "STIX Fonts Project Authors",
            "SIL Open Font License",
            "https://github.com/stipub/stixfonts",
        ),
    ],
)
def test_the_notices_that_the_license_requires(
    request, font, family, original, copyright_holder, license_name, source
):
    """A modified font must have its own name, keep its notices, and name its source."""
    shipped = request.getfixturevalue(font)
    names = shipped["name"]
    postscript_name = f"{family.replace(' ', '')}-Regular"

    assert names.getDebugName(1) == family
    assert names.getDebugName(6) == postscript_name
    assert shipped["CFF "].cff.fontNames == [postscript_name]
    assert copyright_holder in names.getDebugName(0)
    assert license_name in names.getDebugName(13)
    changes = names.getDebugName(10)
    assert changes.startswith(f"Modified version of {original}")
    assert source in changes


def test_math_font_disclaims_its_original_authors(math_font: TTFont):
    # Clause 6c of the LaTeX Project Public License.
    assert "do not support this version" in math_font["name"].getDebugName(10)
