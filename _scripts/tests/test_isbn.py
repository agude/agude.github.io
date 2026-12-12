"""Tests for blog.books.isbn and `blog book format-isbn`."""

import pytest

from blog.books.isbn import format_isbn
from blog.cli import main


@pytest.mark.parametrize(
    "isbn", ["9780316769488", "978-031-676-9488", "978-0-316-76948-8", "0316769487"]
)
def test_valid_isbns_are_formatted(isbn):
    assert format_isbn(isbn) == "978-0-316-76948-8"


@pytest.mark.parametrize("isbn", ["1234567890", "9780316769489", "notanisbn", ""])
def test_invalid_isbns_are_refused(isbn):
    with pytest.raises(ValueError, match="not a valid ISBN"):
        format_isbn(isbn)


@pytest.mark.parametrize(
    ("before", "after"),
    [
        # YAML 1.1 reads an unquoted 0306406152 as an octal number.
        ("isbn:   0306406152  # first edition", "isbn:   978-0-306-40615-7  # first edition"),
        ("isbn: 9780306406157", "isbn: 978-0-306-40615-7"),
        ('"isbn": 9780306406157', '"isbn": 978-0-306-40615-7'),
        ('isbn: "9780306406157" # x', 'isbn: "978-0-306-40615-7" # x'),
        ("isbn: '0-306-40615-2'", "isbn: '978-0-306-40615-7'"),
        ('isbn: "978-0-306-40615-7"', 'isbn: "978-0-306-40615-7"'),
        ("isbn:", "isbn:"),
        ("isbn: null # none", "isbn: null # none"),
        ("rating: 1", "rating: 1"),
    ],
)
def test_only_the_number_changes(tmp_path, before, after):
    path = tmp_path / "book.md"
    # Repeat the field where a careless rewrite would find it.
    rest = "notes: |+\n  isbn: 9780306406157\n\n\n---\nisbn: 9780306406157\r\nSpaces   \ncafé"
    path.write_bytes(f"---\ntitle: 'T'  # é\n{before}\n{rest}".encode())

    assert main(["book", "format-isbn", str(path)]) == 0

    assert path.read_bytes() == f"---\ntitle: 'T'  # é\n{after}\n{rest}".encode()


@pytest.mark.parametrize(
    "field",
    [
        pytest.param("isbn: 9780306406157\nbad: [1", id="invalid YAML"),
        pytest.param("isbn: 9780306406157\nbad: !missing x", id="unknown tag"),
        pytest.param("isbn: 9780306406157\nbad: 2025-02-30", id="impossible date"),
        pytest.param("isbn: |\n  9780306406157", id="block scalar"),
        pytest.param('isbn: "978030\\\n  6406157"', id="quoted over two lines"),
        pytest.param("isbn:\n  - 9780306406157", id="list"),
        pytest.param("isbn: &x 9780306406157\nother: *x", id="anchor"),
        pytest.param("isbn: 9780306406157\nisbn: 0316769487", id="two fields"),
        pytest.param("isbn: 1234567890", id="invalid ISBN"),
    ],
)
def test_a_file_it_cannot_edit_fails_the_run_after_the_others(tmp_path, capsys, field):
    bad, good = tmp_path / "bad.md", tmp_path / "good.md"
    bad.write_text(f"---\ntitle: T\n{field}\n---\nBody\n")
    before = bad.read_bytes()
    good.write_text("---\nisbn: 9780306406157\n---\n")

    assert main(["book", "format-isbn", str(bad), str(good)]) == 1

    assert bad.read_bytes() == before
    assert "bad.md" in capsys.readouterr().err
    assert good.read_text() == "---\nisbn: 978-0-306-40615-7\n---\n"


def test_front_matter_that_is_not_a_mapping_fails_only_its_own_file(tmp_path, capsys):
    bad, good = tmp_path / "bad.md", tmp_path / "good.md"
    bad.write_text("---\n- isbn: 9780306406157\n---\n")
    good.write_text("---\nisbn: 9780306406157\n---\n")
    assert main(["book", "format-isbn", str(bad), str(good)]) == 1
    assert "bad.md" in capsys.readouterr().err
    assert bad.read_text() == "---\n- isbn: 9780306406157\n---\n"
    assert "978-0-306-40615-7" in good.read_text()


def test_root_is_refused_with_named_files(site, capsys):
    path = site / "_books/a.md"
    path.write_text("---\nisbn: 9780306406157\n---\n")
    assert main(["book", "format-isbn", "--root", str(site), str(path)]) == 1
    assert "--root" in capsys.readouterr().err
    assert "978-0" not in path.read_text()


def test_a_file_that_is_named_twice_is_processed_once(site, capsys):
    (site / "a.md").write_text("---\nisbn: 9780306406157\n---\n")
    assert main(["book", "format-isbn", "--dry-run", "a.md", "./*.md"]) == 0
    assert capsys.readouterr().out.count("978-0-306-40615-7") == 1


def test_a_dry_run_shows_the_change_and_writes_nothing(tmp_path, capsys):
    path = tmp_path / "book.md"
    path.write_text("---\nisbn: 9780306406157\n---\n")
    assert main(["book", "format-isbn", "--dry-run", str(path)]) == 0
    assert path.read_text() == "---\nisbn: 9780306406157\n---\n"
    assert "978-0-306-40615-7" in capsys.readouterr().out


def test_without_files_it_formats_every_review(site, monkeypatch):
    review = site / "_books/review.md"
    review.write_text("---\nisbn: 9780306406157\n---\n")
    template = site / "_books/_template/book_template.md"
    template.parent.mkdir()
    template.write_text("---\n<!-- FRONT_MATTER -->\n---\n")
    monkeypatch.chdir(site / "_books")

    assert main(["book", "format-isbn"]) == 0

    assert "978-0-306-40615-7" in review.read_text()


def test_glob_patterns_name_files(site):
    (site / "_books/a b.md").write_text("---\nisbn: 9780306406157\n---\n")
    assert main(["book", "format-isbn", "_books/*.md"]) == 0
    assert "978-0-306-40615-7" in (site / "_books/a b.md").read_text()


def test_a_pattern_that_matches_nothing_is_an_error(site, capsys):
    assert main(["book", "format-isbn", "_books/absent*.md"]) == 1
    assert "absent" in capsys.readouterr().err
