"""Tests for `blog content backdate`, on real Git repositories."""

import os
import subprocess
from pathlib import Path

import pytest

from blog.cli import main

PATH = "_books/test book.md"


def book(rating: str, body: str = "Review text.\n") -> str:
    return f"---\ntitle: Test Book\ndate: 2024-01-01\nrating: {rating}\n---\n{body}"


class Repository:
    """A temporary Git repository whose commits carry fixed author dates."""

    def __init__(self, root: Path):
        self.root = root
        self.env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        self.env.update(
            GIT_AUTHOR_NAME="Test",
            GIT_AUTHOR_EMAIL="test@example.com",
            GIT_COMMITTER_NAME="Test",
            GIT_COMMITTER_EMAIL="test@example.com",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_SYSTEM=os.devnull,
        )
        (root / "_books").mkdir()
        self.git("init", "-q", "-b", "main")

    def git(self, *args: str, date: str | None = None) -> str:
        env = self.env if date is None else {**self.env, "GIT_AUTHOR_DATE": date}
        result = subprocess.run(
            ["git", *args],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()

    def commit(self, name: str, content: str, date: str) -> str:
        """Write and commit one file; return the commit hash."""
        (self.root / name).write_text(content)
        self.git("add", name)
        self.git("commit", "-q", "-m", f"Edit {name}", date=date)
        return self.git("rev-parse", "HEAD")


@pytest.fixture
def repository(tmp_path, monkeypatch) -> Repository:
    for name in list(os.environ):
        if name.startswith("GIT_"):
            monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)
    return Repository(tmp_path)


@pytest.fixture
def rated(repository) -> Repository:
    """A review whose rating goes from null to 4 to 5, and then an edit that keeps 5."""
    repository.commit(PATH, book("null"), "2024-01-10T09:00:00+00:00")
    repository.commit(PATH, book("4"), "2024-02-15T12:30:00-08:00")
    repository.commit(PATH, book("5"), "2024-05-20T08:00:00+02:00")
    repository.commit(PATH, book("5", "Edited text.\n"), "2024-07-04T10:00:00+00:00")
    return repository


def backdate(*options: str, path: str = PATH) -> str:
    """Run the command, and return the review."""
    assert main(["content", "backdate", *options, path]) == 0
    return Path(path).read_text()


@pytest.mark.parametrize(
    ("options", "date"),
    [([], "2024-02-15 12:30:00 -0800"), (["--latest"], "2024-05-20 08:00:00 +0200")],
)
def test_the_date_is_when_the_rating_was_committed(rated, options, date):
    expected = book("5", "Edited text.\n").replace("2024-01-01", date)
    assert backdate(*options) == expected


def test_it_works_from_another_directory(rated, monkeypatch):
    monkeypatch.chdir(rated.root / "_books")
    assert "2024-02-15" in backdate(path="test book.md")


def test_a_dry_run_shows_the_date_and_writes_nothing(rated, capsys):
    before = Path(PATH).read_text()
    assert backdate("--dry-run") == before
    assert "2024-02-15 12:30:00 -0800" in capsys.readouterr().out


def test_a_date_with_a_time_is_replaced_only_with_force(rated):
    timed = book("5").replace("2024-01-01", "2024-01-01 10:00:00 -0800")
    Path(PATH).write_text(timed)
    assert backdate() == timed
    assert "2024-02-15 12:30:00 -0800" in backdate("--force")


def test_history_before_a_rename_counts(repository):
    old, new = "_books/old name.md", "_books/new name.md"
    repository.commit(old, book("3"), "2023-03-03T03:03:03+00:00")
    repository.git("mv", old, new)
    repository.git("commit", "-q", "-m", "Rename", date="2023-09-09T09:09:09+00:00")
    for options in ([], ["--latest", "--force"]):
        assert "date: 2023-03-03 03:03:03 +0000\n" in backdate(*options, path=new)


def test_a_review_that_was_never_rated_is_left_alone(repository):
    repository.commit(PATH, book("null"), "2024-01-10T09:00:00+00:00")
    assert backdate() == book("null")


@pytest.mark.parametrize("value", ["false", "true", "0", "6", "3.5", "good", "[4]"])
def test_a_value_that_is_not_a_rating_does_not_count(repository, value):
    repository.commit(PATH, book(value), "2024-01-10T09:00:00+00:00")
    repository.commit(PATH, book("4"), "2024-02-15T12:30:00-08:00")
    assert "2024-02-15 12:30:00 -0800" in backdate()


def test_a_quoted_rating_counts(repository):
    repository.commit(PATH, book("'4'"), "2024-01-10T09:00:00+00:00")
    repository.commit(PATH, book("4"), "2024-02-15T12:30:00-08:00")
    assert "2024-01-10" in backdate("--latest")


def test_only_the_front_matter_is_read(repository):
    text = "rating: 2\ndate: 2020-01-01\n"
    repository.commit(PATH, book("null", text), "2024-01-10T09:00:00+00:00")
    repository.commit(PATH, book("4", text), "2024-02-15T12:30:00-08:00")
    assert backdate() == book("4", text).replace("2024-01-01", "2024-02-15 12:30:00 -0800")


def test_a_file_outside_a_repository_is_an_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    path = tmp_path / "book.md"
    path.write_text(book("4"))
    assert main(["content", "backdate", str(path)]) == 1
    assert "git" in capsys.readouterr().err
