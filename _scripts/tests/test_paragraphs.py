"""Tests for blog.content.paragraphs and `blog content wrap`."""

import pytest

from blog.cli import main
from blog.content.paragraphs import wrap_first_paragraph

LONG = "word " * 30


@pytest.mark.parametrize("blank", ["", "\n", "\n  \n\n"])
@pytest.mark.parametrize("rest", ["", "\nSecond   paragraph " + LONG + "\n"])
def test_only_the_first_paragraph_is_wrapped(blank, rest):
    wrapped = wrap_first_paragraph(f"{blank}{LONG}\n  continued\n{rest}")

    assert wrapped.startswith(blank + "word")
    assert wrapped.endswith("continued\n" + rest)
    paragraph = wrapped[len(blank) : len(wrapped) - len(rest)]
    assert max(len(line) for line in paragraph.splitlines()) <= 78
    assert paragraph.split() == [*LONG.split(), "continued"]


def test_crlf_line_endings_are_kept():
    wrapped = wrap_first_paragraph(f"\r\n{LONG}\r\nmore\r\n\r\nNext.\r\n")
    lines = wrapped.split("\r\n")
    assert "\n" not in "".join(lines)
    assert max(map(len, lines)) <= 78
    assert lines[0] == ""
    assert lines[-4:][1:] == ["", "Next.", ""]


def test_a_long_word_is_not_broken():
    assert wrap_first_paragraph(f"a-{'b' * 100}\n") == f"a-{'b' * 100}\n"


@pytest.mark.parametrize(
    "content",
    [
        # An indented `---` does not end the front matter.
        f"---\ntext: |\n  ---\n  {LONG}\n---\nShort.\n",
        f"{LONG}\n\nNo front matter.\n",
        "---\ntitle: X\n---\n",
        "---\ntitle: X\n---",
    ],
)
def test_everything_else_is_left_alone(tmp_path, content):
    path = tmp_path / "post.md"
    path.write_text(content)
    assert main(["content", "wrap", str(path)]) == 0
    assert path.read_text() == content


def test_a_file_it_cannot_read_fails_the_run_after_the_others(tmp_path, capsys):
    unclosed, good = tmp_path / "a.md", tmp_path / "b.md"
    unclosed.write_text(f"---\ntitle: X\n\n{LONG}\n")
    good.write_text(f"---\ntitle: X\n---\n{LONG}\n")
    before = unclosed.read_text()

    assert main(["content", "wrap", str(unclosed), str(tmp_path / "absent.md"), str(good)]) == 1

    errors = capsys.readouterr().err
    assert "a.md" in errors
    assert "absent.md" in errors
    assert unclosed.read_text() == before
    assert max(len(line) for line in good.read_text().splitlines()) <= 78
