"""Tests for the browser-free parts of ci/built_site.py.

The browser itself runs in the image and color checks.
"""

import asyncio
from pathlib import Path
from types import SimpleNamespace

import pytest
from built_site import EXIT_UNUSABLE, BuiltSite, parse_site, route_handler


def request(site: BuiltSite, url: str) -> dict:
    """Return the arguments the handler answers a request for `url` with."""
    served = {}

    async def fulfill(**kwargs):
        served.update(kwargs)

    route = SimpleNamespace(request=SimpleNamespace(url=url), fulfill=fulfill)
    asyncio.run(route_handler(site)(route))
    return served


@pytest.fixture
def root(tmp_path: Path) -> Path:
    page = tmp_path / "site" / "books" / "hergé" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text("<p>Tintin</p>", encoding="utf-8")
    (tmp_path / "site" / "index.html").write_text("<p>Home</p>")
    (tmp_path / "outside.html").write_text("<p>Not in the site</p>")
    return tmp_path / "site"


def test_serves_percent_encoded_paths(root: Path) -> None:
    site = BuiltSite(root)
    expected = {"path": str((root / "books/hergé/index.html").resolve())}
    assert request(site, site.url("/books/herg%C3%A9/")) == expected


def test_serves_the_production_origin_and_baseurl(root: Path) -> None:
    site = BuiltSite(root, baseurl="/preview", site_url="https://example.com")
    home = {"path": str((root / "index.html").resolve())}
    assert request(site, site.url("/?a=1#top")) == home
    assert request(site, "https://example.com/preview/index.html") == home


@pytest.mark.parametrize(
    "url",
    [
        "https://site.test/absent/",
        "https://site.test/%2e%2e/outside.html",
        "https://elsewhere.example/index.html",
        "https://site.test.elsewhere.example/index.html",
    ],
)
def test_answers_everything_else_with_404(root: Path, url: str) -> None:
    assert request(BuiltSite(root), url)["status"] == 404


def test_parse_site_removes_trailing_slashes(root: Path) -> None:
    argv = [str(root), "--baseurl", "/preview/", "--site-url", "https://example.com/"]
    assert parse_site("Check.", argv) == BuiltSite(root, "/preview", "https://example.com")


def test_parse_site_rejects_an_unbuilt_site(tmp_path: Path, capsys) -> None:
    with pytest.raises(SystemExit) as exit_info:
        parse_site("Check.", [str(tmp_path)])
    assert exit_info.value.code == EXIT_UNUSABLE
    assert "is not a built site" in capsys.readouterr().err
