"""Tests for metadata/format_isbn.py."""

import sys
from pathlib import Path

import pytest
from format_isbn import format_isbn, main


class TestFormatIsbn:
    def test_formats_isbn13_without_hyphens(self):
        result = format_isbn("9780316769488")
        assert result == "978-0-316-76948-8"

    def test_formats_isbn13_with_wrong_hyphens(self):
        result = format_isbn("978-031-676-9488")
        assert result == "978-0-316-76948-8"

    def test_converts_isbn10_to_isbn13(self):
        result = format_isbn("0316769487")
        assert result.startswith("978-")
        assert len(result) == 17  # ISBN-13 with hyphens

    def test_invalid_isbn_returns_none(self):
        assert format_isbn("1234567890") is None
        assert format_isbn("notanisbn") is None
        assert format_isbn("") is None

    def test_already_formatted_unchanged(self):
        isbn = "978-0-316-76948-8"
        result = format_isbn(isbn)
        assert result == isbn


class TestCommandLine:
    # The body repeats the isbn line, and has trailing spaces and non-ASCII
    # text, so a rewrite that strays outside the front matter shows up.
    ORIGINAL = (
        "---\n"
        'title: "The Catcher in the Rye"\n'
        "isbn: 0316769487\n"
        "rating: 4\n"
        "---\n"
        "The body repeats the line:\n"
        "isbn: 0316769487\n"
        "Trailing spaces stay.   \n"
        "Unicode stays: café — “quoted”\n"
    )

    def run(self, monkeypatch, *args: str) -> None:
        monkeypatch.setattr(sys, "argv", ["format_isbn.py", *args])
        main()

    def test_rewrites_only_the_front_matter_isbn(self, tmp_path: Path, monkeypatch, capsys):
        path = tmp_path / "book.md"
        path.write_bytes(self.ORIGINAL.encode())

        self.run(monkeypatch, str(path))

        expected = self.ORIGINAL.replace(
            "isbn: 0316769487\nrating", "isbn: 978-0-316-76948-8\nrating", 1
        )
        assert path.read_bytes() == expected.encode()
        assert "1/1 files changed." in capsys.readouterr().out

    def test_dry_run_leaves_file_unchanged(self, tmp_path: Path, monkeypatch, capsys):
        path = tmp_path / "book.md"
        path.write_bytes(self.ORIGINAL.encode())

        self.run(monkeypatch, "--dry-run", str(path))

        assert path.read_bytes() == self.ORIGINAL.encode()
        out = capsys.readouterr().out
        assert "isbn: 0316769487 -> isbn: 978-0-316-76948-8" in out
        assert "1/1 files would change." in out

    def test_octal_looking_isbn10_is_formatted(self, tmp_path: Path, monkeypatch, capsys):
        # YAML 1.1 reads an unquoted 0306406152 as octal, so the digits must
        # come from the raw front matter text.
        path = tmp_path / "book.md"
        path.write_bytes(b"---\ntitle: T\nisbn: 0306406152\n---\nBody\n")

        self.run(monkeypatch, str(path))

        assert path.read_bytes() == b"---\ntitle: T\nisbn: 978-0-306-40615-7\n---\nBody\n"
        assert "1/1 files changed." in capsys.readouterr().out

    def test_unquoted_integer_isbn13_is_formatted(self, tmp_path: Path, monkeypatch, capsys):
        path = tmp_path / "book.md"
        path.write_bytes(b"---\ntitle: T\nisbn: 9780306406157\n---\nBody\n")

        self.run(monkeypatch, str(path))

        assert path.read_bytes() == b"---\ntitle: T\nisbn: 978-0-306-40615-7\n---\nBody\n"


class TestUnsafeFiles:
    """Files that a careless rewrite would damage."""

    def run(self, monkeypatch, *paths: Path) -> int:
        monkeypatch.setattr(sys, "argv", ["format_isbn.py", *map(str, paths)])
        try:
            main()
        except SystemExit as error:
            return error.code
        return 0

    @pytest.mark.parametrize(
        "field",
        [
            pytest.param("isbn: 9780306406157\nbad: [1", id="invalid YAML"),
            pytest.param("isbn: |\n  9780306406157", id="block scalar"),
            pytest.param("isbn: >-\n  9780306406157", id="folded scalar"),
            pytest.param('isbn: "978030\\\n  6406157"', id="quoted over two lines"),
            pytest.param("isbn:\n  - 9780306406157", id="list"),
            pytest.param("isbn: &x 9780306406157\nother: *x", id="anchor"),
            pytest.param("isbn: 9780306406157\nisbn: 0316769487", id="two fields"),
        ],
    )
    def test_a_file_it_cannot_edit_is_unchanged_and_fails_the_run(
        self, tmp_path: Path, monkeypatch, capsys, field: str
    ):
        bad = tmp_path / "bad.md"
        bad.write_text(f"---\ntitle: T\n{field}\n---\nBody\n")
        before = bad.read_bytes()
        good = tmp_path / "good.md"
        good.write_text("---\nisbn: 9780306406157\n---\n")

        assert self.run(monkeypatch, bad, good) == 1

        assert bad.read_bytes() == before
        assert "bad.md" in capsys.readouterr().err
        # The other files are still processed.
        assert good.read_text() == "---\nisbn: 978-0-306-40615-7\n---\n"

    def test_an_unclosed_block_fails_the_run(self, tmp_path: Path, monkeypatch, capsys):
        path = tmp_path / "book.md"
        path.write_text("---\nisbn: 9780306406157\nBody\n")
        assert self.run(monkeypatch, path) == 1
        assert path.read_text() == "---\nisbn: 9780306406157\nBody\n"

    @pytest.mark.parametrize(
        ("before", "after"),
        [
            ("isbn:   0306406152  # first edition", "isbn:   978-0-306-40615-7  # first edition"),
            ('"isbn": 9780306406157', '"isbn": 978-0-306-40615-7'),
            ('isbn: "9780306406157" # x', 'isbn: "978-0-306-40615-7" # x'),
            ("isbn: '0-306-40615-2'", "isbn: '978-0-306-40615-7'"),
            ('isbn: "978-0-306-40615-7"', 'isbn: "978-0-306-40615-7"'),
            ("isbn:", "isbn:"),
            ("isbn: null # none", "isbn: null # none"),
        ],
    )
    def test_only_the_number_changes(self, tmp_path: Path, monkeypatch, before: str, after: str):
        path = tmp_path / "book.md"
        rest = "notes: |+\n  isbn: 9780306406157\n\n\n"
        path.write_text(f"---\ntitle: 'T'  # é\n{before}\n{rest}---\nBody\n")

        assert self.run(monkeypatch, path) == 0

        assert path.read_text() == f"---\ntitle: 'T'  # é\n{after}\n{rest}---\nBody\n"


def test_without_arguments_it_formats_every_review_but_the_template(tmp_path, monkeypatch):
    for name in ("a.md", "family/review.md", "_template/book_template.md"):
        path = tmp_path / "_books" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\nisbn: 9780306406157\n---\n")
    template = tmp_path / "_books/_template/book_template.md"
    template.write_text("---\n<!-- FRONT_MATTER -->\n---\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["format_isbn.py"])

    main()

    for name in ("a.md", "family/review.md"):
        assert "978-0-306-40615-7" in (tmp_path / "_books" / name).read_text()
    assert template.read_text() == "---\n<!-- FRONT_MATTER -->\n---\n"
