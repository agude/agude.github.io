"""Tests for blog.site."""

from pathlib import Path

import pytest

from blog.errors import BlogError
from blog.site import find_root, review_paths


@pytest.mark.parametrize("start", [".", "_books", "books/authors"])
def test_the_root_is_found_from_inside_the_checkout(site, monkeypatch, start):
    directory = site / start
    directory.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(directory)
    assert find_root().resolve() == site.resolve()


def test_an_explicit_root_wins(site, tmp_path):
    other = tmp_path / "other"
    (other / "_books").mkdir(parents=True)
    (other / "_config.yml").touch()
    assert find_root(other) == other


@pytest.mark.parametrize("missing", ["_config.yml", "_books"])
def test_a_directory_that_is_not_the_site_is_refused(site, missing):
    path = site / missing
    path.rmdir() if path.is_dir() else path.unlink()
    with pytest.raises(BlogError):
        find_root(site)
    with pytest.raises(BlogError, match="--root"):
        find_root()


def test_reviews_are_found_in_directories_but_templates_are_not(site):
    for name in ("b.md", "hyperion/a.md", "_template/t.md", "_templates/u.md", "notes.txt"):
        path = site / "_books" / name
        path.parent.mkdir(exist_ok=True)
        path.touch()
    found = {path.relative_to("_books") for path in review_paths(Path())}
    assert found == {Path("b.md"), Path("hyperion/a.md")}
