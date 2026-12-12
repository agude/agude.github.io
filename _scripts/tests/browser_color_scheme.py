"""Browser tests of how ci/check_color_scheme.py reads pages that do not load.

Tabs are reused, so a page that fails must not be read as the one before it, or
stop the ones after it. `just check-built colors` runs these.

uv run --locked --project _scripts --group browser pytest _scripts/tests/browser_color_scheme.py
"""

import asyncio

import check_color_scheme
import pytest
from built_site import BuiltSite
from check_color_scheme import PAGE_BACKGROUND, read_site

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
