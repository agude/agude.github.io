"""Fixtures that several test files use."""

from pathlib import Path

import pytest


@pytest.fixture
def site(tmp_path, monkeypatch) -> Path:
    """An empty checkout of the site, as the working directory."""
    root = tmp_path / "the site"
    (root / "_books").mkdir(parents=True)
    (root / "_config.yml").touch()
    monkeypatch.chdir(root)
    return root
