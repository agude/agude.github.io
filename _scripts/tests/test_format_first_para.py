"""Tests for content/format_first_para.py pure functions."""

import pytest
from format_first_para import format_first_paragraph, wrap_paragraph


class TestWrapParagraph:
    def test_short_line_unchanged(self):
        result = wrap_paragraph(["Short line."])
        assert result == "Short line."

    def test_joins_multiple_lines(self):
        result = wrap_paragraph(["First part", "second part."])
        assert "First part second part." in result

    def test_wraps_long_text(self):
        words = ["word"] * 30
        result = wrap_paragraph(words)
        lines = result.split("\n")
        assert all(len(line) <= 78 for line in lines)

    def test_does_not_break_long_words(self):
        long_word = "a" * 100
        result = wrap_paragraph([long_word])
        assert long_word in result


class TestFormatFirstParagraph:
    LONG = "word " * 30

    @pytest.mark.parametrize("blank", ["", "\n", "\n  \n\n"])
    @pytest.mark.parametrize("rest", ["", "\nSecond   paragraph " + LONG + "\n"])
    def test_wraps_only_the_first_paragraph(self, tmp_path, blank, rest):
        front = "---\ntitle: X\n---\n"
        path = tmp_path / "post.md"
        path.write_text(f"{front}{blank}{self.LONG}\n  continued\n{rest}")

        format_first_paragraph(path)

        content = path.read_text()
        assert content.startswith(front + blank + "word")
        assert content.endswith("continued\n" + rest)
        paragraph = content[len(front + blank) : len(content) - len(rest)]
        assert max(len(line) for line in paragraph.splitlines()) <= 78
        assert paragraph.split() == [*self.LONG.split(), "continued"]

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
    def test_leaves_everything_else_alone(self, tmp_path, content):
        path = tmp_path / "post.md"
        path.write_text(content)
        format_first_paragraph(path)
        assert path.read_text() == content
