"""Tests for blog.front_matter."""

import pytest
import yaml

from blog.front_matter import FRONT_MATTER_ERRORS, parse_front_matter, split_front_matter

# (file content, YAML text, body). Jekyll 4.4.1 reads the same block from each.
BLOCKS = {
    "plain": ("---\ntitle: X\nrating: 5\n---\n\nBody.\n", "title: X\nrating: 5\n", "\nBody.\n"),
    "dashes in a value": ("---\ntitle: A---B\n---\nBody.\n", "title: A---B\n", "Body.\n"),
    "indented dashes in a block scalar": (
        "---\ntext: |\n  Before\n  ---\n  After\nrating: 5\n---\nBody.\n",
        "text: |\n  Before\n  ---\n  After\nrating: 5\n",
        "Body.\n",
    ),
    "four dashes": ("---\na: 1\n# x\n----\n---\nBody.\n", "a: 1\n# x\n----\n", "Body.\n"),
    "a word after the dashes": ("---\na: 1\n---b: 2\n---\nBody.\n", "a: 1\n---b: 2\n", "Body.\n"),
    "dashes in the body": ("---\na: 1\n---\nb\n---\nc\n", "a: 1\n", "b\n---\nc\n"),
    "trailing spaces": ("---  \na: 1\n--- \t\nBody.\n", "a: 1\n", "Body.\n"),
    "closed by dots": ("---\na: 1\n...\nBody.\n", "a: 1\n", "Body.\n"),
    "ends at the closing line": ("---\na: 1\n---", "a: 1\n", ""),
    "CRLF line endings": ("---\r\na: 1\r\n--- \r\nBody\r\n", "a: 1\r\n", "Body\r\n"),
    "empty with CRLF": ("---\r\n---\r\nBody", "", "Body"),
    "empty": ("---\n---\nBody\n---\nTail\n", "", "Body\n---\nTail\n"),
}
NO_BLOCK = {
    "no front matter": "No front matter.\n---\n",
    "delimiter on the second line": "\n---\ntitle: X\n---\n",
    "text after the opening dashes": "---x\ntitle: X\n---\n",
}
UNCLOSED = {
    "never closed": "---\ntitle: X\n\nBody.\n",
    "text after the closing dashes": "---\ntitle: X\n---B\n",
    "only an opening line": "---\n",
}


def cases(table: dict) -> list:
    return [pytest.param(value, id=name) for name, value in table.items()]


class TestSplitFrontMatter:
    @pytest.mark.parametrize("case", cases(BLOCKS))
    def test_finds_the_block(self, case):
        content, text, body = case
        parts = split_front_matter(content)
        assert (parts.text, parts.body) == (text, body)

    @pytest.mark.parametrize("case", cases(BLOCKS))
    def test_putting_the_text_back_restores_every_byte(self, case):
        content = case[0]
        parts = split_front_matter(content)
        assert "".join(parts) == content
        assert parts.with_text(parts.text) == content

    @pytest.mark.parametrize("content", cases(NO_BLOCK))
    def test_returns_none_without_a_block(self, content):
        assert split_front_matter(content) is None

    @pytest.mark.parametrize("content", cases(UNCLOSED))
    def test_an_unclosed_block_is_an_error(self, content):
        with pytest.raises(ValueError, match="no closing"):
            split_front_matter(content)

    def test_new_text_keeps_the_delimiters_and_body(self):
        parts = split_front_matter("--- \nold: 1\n--- \n\n  Body\n")
        assert parts.with_text("new: 2") == "--- \nnew: 2\n--- \n\n  Body\n"
        assert parts.with_text("") == "--- \n--- \n\n  Body\n"
        assert split_front_matter("---\r\n---\r\n").with_text("a: 1") == "---\r\na: 1\r\n---\r\n"

    def test_new_body_keeps_the_front_matter(self):
        parts = split_front_matter("--- \na:   1\n---\nOld\n")
        assert parts.with_body("New") == "--- \na:   1\n---\nNew"


class TestScalars:
    @staticmethod
    def parts(text: str):
        return split_front_matter(f"---\n{text}\n---\nn: 0123\n")

    @pytest.mark.parametrize(
        ("text", "value", "edited"),
        [
            ("n:  0123  # why", "0123", "n:  9-9  # why"),
            ("a: é\nn: 'x y'\nb: 1", "x y", "a: é\nn: '9-9'\nb: 1"),
            ('"n" : "x" # "n"', "x", '"n" : "9-9" # "n"'),
            ("{a: 1, n: x}", "x", "{a: 1, n: 9-9}"),
            ("b: |\n  n: 1\nn: 2026-01-02\r", "2026-01-02", "b: |\n  n: 1\nn: 9-9\r"),
            # Anchors elsewhere do not matter.
            ("a: &x 1\nb: *x\nn: 1", "1", "a: &x 1\nb: *x\nn: 9-9"),
        ],
    )
    def test_a_value_is_read_and_replaced_as_it_is_written(self, text, value, edited):
        parts = self.parts(text)
        assert parts.scalar("n") == value
        assert parts.with_scalar("n", "9-9") == f"---\n{edited}\n---\nn: 0123\n"

    @pytest.mark.parametrize("text", ["a: 1", "n:", "n: null", "n: ~ # none", "# n: 1"])
    def test_an_absent_value(self, text):
        assert self.parts(text).scalar("n") is None
        with pytest.raises(ValueError, match="there is no n"):
            self.parts(text).with_scalar("n", "1")

    @pytest.mark.parametrize(
        "text",
        [
            pytest.param("n: &x 1", id="anchor"),
            pytest.param("n: !!str 1", id="tag"),
            pytest.param("a: &x 1\nn: *x", id="alias"),
            pytest.param("n: &x 1\na: *x", id="anchor in use"),
            pytest.param("n: [1]", id="list"),
            pytest.param("n: {a: 1}", id="mapping"),
            pytest.param("n: |\n  1", id="block"),
            pytest.param("n: 'a\n  b'", id="two lines"),
            pytest.param("n: 1\nn: 2", id="written twice"),
            pytest.param("- n", id="not a mapping"),
            pytest.param("n: 1\na: [", id="invalid YAML"),
            pytest.param("n: 1\na: !missing x", id="unknown tag"),
            pytest.param("n: 1\na: 2025-02-30", id="impossible date"),
        ],
    )
    def test_anything_else_is_refused(self, text):
        for use in (lambda p: p.scalar("n"), lambda p: p.with_scalar("n", "9")):
            with pytest.raises(FRONT_MATTER_ERRORS):
                use(self.parts(text))

    @pytest.mark.parametrize("value", ["1 # x", "1\na: 2", "a: b", "*x", "", "null", "'1'"])
    def test_a_new_value_that_needs_quotes_is_refused(self, value):
        with pytest.raises(FRONT_MATTER_ERRORS):
            self.parts("n: 1\na: 1").with_scalar("n", value)


class TestParseFrontMatter:
    def test_returns_the_mapping(self):
        content = '---\ntitle: "A: B"\nauthors:\n- X\n- Y\nnumber: 4.5\nseries:\n---\nBody.\n'
        assert parse_front_matter(content) == {
            "title": "A: B",
            "authors": ["X", "Y"],
            "number": 4.5,
            "series": None,
        }

    @pytest.mark.parametrize("content", cases(NO_BLOCK))
    def test_an_absent_block_is_empty(self, content):
        assert parse_front_matter(content) == {}

    @pytest.mark.parametrize("content", ["---\n---\nBody.\n", "---\n# comment\n---\n"])
    def test_a_block_without_fields_is_empty(self, content):
        assert parse_front_matter(content) == {}

    @pytest.mark.parametrize("content", cases(UNCLOSED))
    def test_an_unclosed_block_is_an_error(self, content):
        with pytest.raises(ValueError, match="no closing"):
            parse_front_matter(content)

    @pytest.mark.parametrize("text", ["just a string", "- a\n- b", "5", "false"])
    def test_a_block_that_is_not_a_mapping_is_an_error(self, text):
        with pytest.raises(ValueError, match="not a YAML mapping"):
            parse_front_matter(f"---\n{text}\n---\n")

    def test_invalid_yaml_is_an_error(self):
        with pytest.raises(yaml.YAMLError):
            parse_front_matter("---\n: bad: yaml: [\n---\n")
