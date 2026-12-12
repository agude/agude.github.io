"""Tests for blog.filenames. These names set the site's URLs, so they must not change."""

import pytest

from blog.filenames import page_stem, review_stem


@pytest.mark.parametrize(
    ("title", "stem"),
    [
        ("Hyperion", "hyperion"),
        ("The Honor of the Queen", "the_honor_of_the_queen"),
        ("Ender's Game", "enders_game"),
        ("Ender\u2019s Game", "enders_game"),
        ("Star Wars: A New Hope", "star_wars_a_new_hope"),
        ("  The   Long    Way ", "the_long_way"),
        ("Tête-à-Tête", "tête_à_tête"),
        ("Jonathan Strange & Mr Norrell", "jonathan_strange_and_mr_norrell"),
    ],
)
def test_review_stem(title, stem):
    assert review_stem(title) == stem


@pytest.mark.parametrize(
    ("name", "stem"),
    [
        ("John Smith", "john_smith"),
        ("O'Brien", "o_brien"),
        ("Name-With-Hyphens", "name-with-hyphens"),
        ("Fafhrd & the Gray Mouser", "fafhrd_and_the_gray_mouser"),
        ("Strange\t&\u00a0Norrell", "strange_and_norrell"),
        ("__Name   With   Spaces_", "name_with_spaces"),
        ("José García", "josé_garcía"),
    ],
)
def test_page_stem(name, stem):
    assert page_stem(name) == stem


@pytest.mark.parametrize("function", [review_stem, page_stem])
@pytest.mark.parametrize(
    "name",
    ["S&N", "S &N", "S& N", "& N", "S &", "S && N", "S & & N", "S &amp; N", "", "?!"],
)
def test_names_without_a_clear_filename_are_refused(function, name):
    with pytest.raises(ValueError):
        function(name)
