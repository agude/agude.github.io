"""Tests for the `blog` command line, with Wikidata served from a fixed graph."""

import pytest
import yaml
from wikidata_fake import BOOK_GRAPH, serve

from blog.cli import main

CANDIDATES = [
    {"id": "Q1", "label": "Hyperion", "description": "a novel", "aliases": ["The Cantos"]},
    {"id": "Q2", "label": "Hyperion", "description": "a moon"},
]


@pytest.fixture
def requests_for(monkeypatch):
    """Serve BOOK_GRAPH and CANDIDATES; return the count of requests for each entity."""
    return serve(monkeypatch, BOOK_GRAPH, search=CANDIDATES)


@pytest.fixture
def review(tmp_path):
    path = tmp_path / "a review.md"
    path.write_text("---\ntitle: Hyperion\n---\nText.\n", encoding="utf-8")
    return path


@pytest.mark.parametrize("command", [["book", "metadata"], ["author", "metadata"]])
def test_metadata_goes_to_stdout(requests_for, capsys, command):
    assert main([*command, "Q1"]) == 0
    assert yaml.safe_load(capsys.readouterr().out)["wikidata_qid"] == "Q1"


def test_editions_go_to_stdout(requests_for, capsys):
    assert main(["book", "editions", "Q1"]) == 0
    assert "Q11" in capsys.readouterr().out


@pytest.mark.parametrize(
    "command", [["book", "metadata"], ["book", "editions"], ["author", "metadata"]]
)
def test_a_name_lists_candidates_and_chooses_none(requests_for, capsys, command):
    assert main([*command, "Hyperion", "Cantos"]) == 0

    output = capsys.readouterr()
    assert output.out == ""
    for detail in ("Q1", "Q2", "a novel", "The Cantos", "a moon"):
        assert detail in output.err
    assert not requests_for


def test_update_writes_the_review(requests_for, review):
    assert main(["book", "update", str(review), "--qid", "Q1", "--only", "isbn,wikidata_qid"]) == 0
    assert review.read_text(encoding="utf-8") == (
        '---\ntitle: Hyperion\nwikidata_qid: Q1\nisbn: "978-0-000-00000-0"\n---\nText.\n'
    )


def test_update_keeps_the_line_endings_of_the_body(requests_for, review):
    review.write_bytes(b"---\ntitle: T\n---\nOne\r\nTwo\rThree")
    assert main(["book", "update", str(review), "--qid", "Q1", "--only", "wikidata_qid"]) == 0
    assert review.read_bytes() == b"---\ntitle: T\nwikidata_qid: Q1\n---\nOne\r\nTwo\rThree"


def test_update_keeps_crlf_line_endings(requests_for, review):
    review.write_bytes(b"---\r\nisbn:\r\n  mine\r\ntitle: T\r\n---\r\nText\r\n")
    assert main(["book", "update", str(review), "--qid", "Q1", "--only", "isbn,awards"]) == 0
    assert review.read_bytes() == (
        b'---\r\ntitle: T\r\nisbn: "978-0-000-00000-0"\r\nawards:\r\n  - hugo\r\n---\r\nText\r\n'
    )


def test_update_uses_the_qid_in_the_review(requests_for, review):
    review.write_text("---\nwikidata_qid: Q1\nisbn: mine\n---\n", encoding="utf-8")
    assert main(["book", "update", str(review)]) == 0
    assert "Fixture_Novel" in review.read_text(encoding="utf-8")


def test_update_leaves_an_up_to_date_review_alone(requests_for, review):
    command = ["book", "update", str(review), "--qid", "Q1", "--force"]
    assert main(command) == 0
    review.chmod(0o444)
    assert main(command) == 0


# A blank wikidata_qid is absent, not the text of the next line.
@pytest.mark.parametrize("fields", ["", "book_authors:\n  - Dan Simmons\n", "wikidata_qid:\n"])
def test_update_without_a_qid_lists_candidates_and_writes_nothing(
    requests_for, review, capsys, fields
):
    content = f"---\ntitle: Hyperion\n{fields}---\nText.\n"
    review.write_text(content, encoding="utf-8")

    assert main(["book", "update", str(review)]) == 1

    assert "Q2" in capsys.readouterr().err
    assert not requests_for
    assert review.read_text(encoding="utf-8") == content


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(b"No front matter.\n", id="absent"),
        pytest.param(b"---\ntitle: X\n", id="unclosed"),
        pytest.param(b"---\n[bad\n---\n", id="invalid YAML"),
        pytest.param(b"---\n- a\n---\n", id="not a mapping"),
        pytest.param(b"---\ntitle: \xff\n---\n", id="not UTF-8"),
        pytest.param(b'---\n"isbn": a\n---\n', id="cannot be edited"),
    ],
)
def test_a_review_it_cannot_edit_is_named_and_unchanged(requests_for, review, capsys, content):
    review.write_bytes(content)
    assert main(["book", "update", str(review), "--qid", "Q1", "--force"]) == 1
    assert str(review) in capsys.readouterr().err
    assert review.read_bytes() == content


@pytest.mark.parametrize(
    "options",
    [
        ["--qid", "Q404"],
        ["--qid", "nope"],
        ["--qid", "Q1", "--only", "bogus"],
        ["--qid", "Q1", "--only", ""],
    ],
)
def test_a_failed_update_leaves_the_review_unchanged(requests_for, review, capsys, options):
    before = review.read_bytes()
    assert main(["book", "update", str(review), *options]) == 1
    assert "ERROR" in capsys.readouterr().err
    assert review.read_bytes() == before


def test_an_unknown_field_is_refused_before_a_search(requests_for, review, capsys):
    assert main(["book", "update", str(review), "--only", "bogus"]) == 1
    output = capsys.readouterr().err
    assert "bogus" in output
    assert "Q2" not in output


def test_a_review_that_cannot_be_written_is_named(requests_for, review, capsys):
    review.chmod(0o444)
    assert main(["book", "update", str(review), "--qid", "Q1"]) == 1
    assert str(review) in capsys.readouterr().err


def test_a_missing_review_is_an_error(requests_for, tmp_path, capsys):
    assert main(["book", "update", str(tmp_path / "absent.md"), "--qid", "Q1"]) == 1
    assert "absent.md" in capsys.readouterr().err


@pytest.mark.parametrize("command", [[], ["book"], ["book", "update"], ["nope"]])
def test_an_incomplete_command_is_a_usage_error(command):
    with pytest.raises(SystemExit) as exit_info:
        main(command)
    assert exit_info.value.code == 2
