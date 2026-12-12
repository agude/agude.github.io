"""Browser tests of how ci/check_color_scheme.py reads pages.

Tabs are reused, so a page that fails must not be read as the one before it, or
stop the ones after it. `just check-built colors` runs these.

uv run --locked --project _scripts --group browser pytest _scripts/tests/browser_color_scheme.py
"""

import asyncio

import check_color_scheme
import pytest
from built_site import BuiltSite
from check_color_scheme import PAGE_BACKGROUND, contrast_failures, failures, read_site

PAGE = "<!DOCTYPE html><style>:root{{color-scheme:light dark}}body{{background:light-dark({})}}</style>"
EXPECTED = {"light": "white", "dark": "black"}


@pytest.fixture
def site(tmp_path, monkeypatch) -> BuiltSite:
    # One tab for every page, so each load follows another in the same tab.
    monkeypatch.setattr(check_color_scheme, "TABS", 1)
    for name, colors in {"first": "white, black", "last": "red, blue"}.items():
        (tmp_path / name).mkdir()
        (tmp_path / name / "index.html").write_text(PAGE.format(colors), encoding="utf-8")
    return BuiltSite(tmp_path)


def test_each_page_is_read_with_its_own_colors(site):
    readings, background, errors = asyncio.run(read_site(site, ["/first/", "/last/"], EXPECTED))

    assert errors == []
    assert {(r.page, r.light, r.dark) for r in readings if r.probe == PAGE_BACKGROUND} == {
        ("/first/", "rgb(255, 255, 255)", "rgb(0, 0, 0)"),
        ("/last/", "rgb(255, 0, 0)", "rgb(0, 0, 255)"),
    }
    assert background == {"light": "rgb(255, 255, 255)", "dark": "rgb(0, 0, 0)"}


@pytest.mark.parametrize(
    ("broken", "reason"),
    [
        pytest.param("/absent/", "404", id="missing page"),
        # Chromium refuses the address, so there is no response at all.
        pytest.param(":bad/", "invalid URL", id="failed navigation"),
    ],
)
def test_every_page_that_does_not_load_is_named(site, broken, reason):
    pages = [broken, "/first/", "/gone/", "/last/"]
    readings, _, errors = asyncio.run(read_site(site, pages, EXPECTED))

    assert readings == []
    assert len(errors) == 4
    for scheme in ("light", "dark"):
        assert any(broken in e and reason in e and scheme in e for e in errors)
        assert f"/gone/: 404 in {scheme}" in errors


def read_main(site: BuiltSite, content: str):
    """Return the readings and the errors of one page whose links are fine by default."""
    (site.root / "page").mkdir()
    (site.root / "page/index.html").write_text(
        PAGE.format("white, black")
        + "<style>a{color:light-dark(rgb(0, 0, 200), rgb(150, 190, 255))}</style>"
        + f"<main><p><a>first</a> {content}</p></main>",
        encoding="utf-8",
    )
    readings, background, errors = asyncio.run(read_site(site, ["/page/"], EXPECTED))
    links = tuple({r.probe for r in readings if r.probe.name == "content link"})
    found = failures(readings, background, links) + contrast_failures(readings)
    return [error for error in found if "content link`" in error], errors


@pytest.mark.parametrize(
    ("content", "problem"),
    [
        pytest.param("<a>second</a>", None, id="nothing wrong"),
        pytest.param('<a style="color-scheme:light">x</a>', "in both schemes", id="pinned"),
        pytest.param('<b style="background:white"><a>x</a></b>', "dark: rgb(150", id="box behind"),
        pytest.param(
            '<b style="background:linear-gradient(red, blue)"><a>x</a></b>', "gradient", id="image"
        ),
        pytest.param(
            '<span class="footnote-preview" hidden><a style="color:gray">x</a></span>',
            "in both schemes",
            id="hidden until hovered",
        ),
    ],
)
def test_a_problem_after_the_first_match_is_found(site, content, problem):
    found, errors = read_main(site, content)
    assert errors == []
    if problem is None:
        assert found == []
    else:
        assert any(problem in error for error in found)
        assert all("1 elements" in error for error in found)


def test_a_page_that_differs_between_schemes_is_an_error(site):
    script = "if (matchMedia('(prefers-color-scheme: dark)').matches) document.write('<a>x</a>')"
    _, errors = read_main(site, f"<script>{script}</script>")
    assert errors == ["/page/: `content link` matched 1 elements in light, 2 in dark"]
