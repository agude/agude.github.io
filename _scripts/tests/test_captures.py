"""Tests for blog.content.captures and `blog content captures`."""

import pytest

from blog.cli import main
from blog.content.captures import find_unused_captures


class TestFindUnusedCaptures:
    def test_no_captures(self):
        assert find_unused_captures("Just some text.") == []

    def test_used_capture_in_output(self):
        content = "{% capture greeting %}Hello{% endcapture %}\n{{ greeting }}\n"
        assert find_unused_captures(content) == []

    def test_used_capture_as_param(self):
        content = (
            "{% capture book_slug %}hyperion{% endcapture %}\n{% book_link slug=book_slug %}\n"
        )
        assert find_unused_captures(content) == []

    def test_unused_capture_detected(self):
        content = (
            "{% capture unused_var %}some value{% endcapture %}\nNo reference to it anywhere.\n"
        )
        unused = find_unused_captures(content)
        assert len(unused) == 1
        assert unused[0][0] == "unused_var"

    def test_mixed_used_and_unused(self):
        content = (
            "{% capture used %}yes{% endcapture %}\n"
            "{% capture orphan %}no{% endcapture %}\n"
            "{{ used }}\n"
        )
        unused = find_unused_captures(content)
        assert len(unused) == 1
        assert unused[0][0] == "orphan"

    def test_multiline_capture(self):
        content = (
            "{% capture big_block %}\nline1\nline2\n{% endcapture %}\nNothing uses big_block.\n"
        )
        unused = find_unused_captures(content)
        assert len(unused) == 1
        assert unused[0][0] == "big_block"


class TestCaptureUsageForms:
    """Every Liquid form that reads a variable counts as a use."""

    @staticmethod
    def assert_used(usage):
        content = "{% capture x %}value{% endcapture %}\n" + usage + "\n"
        assert find_unused_captures(content) == []

    def test_filter_with_spaces(self):
        self.assert_used("{{ x | strip }}")

    def test_filter_without_spaces(self):
        self.assert_used("{{ x|strip }}")

    def test_whitespace_controlled_output(self):
        self.assert_used("{{- x -}}")

    def test_if(self):
        self.assert_used("{% if x %}yes{% endif %}")

    def test_unless(self):
        self.assert_used("{% unless x %}no{% endunless %}")

    def test_elsif(self):
        self.assert_used("{% if y %}a{% elsif x %}b{% endif %}")

    def test_case(self):
        self.assert_used("{% case x %}{% when 'a' %}A{% endcase %}")

    def test_for(self):
        self.assert_used("{% for i in x %}{{ i }}{% endfor %}")

    def test_assign(self):
        self.assert_used("{% assign y = x %}")

    def test_use_inside_another_capture_body(self):
        content = (
            "{% capture inner %}Dune{% endcapture %}\n"
            "{% capture outer %}See {{ inner }}.{% endcapture %}\n"
            "{{ outer }}\n"
        )
        assert find_unused_captures(content) == []

    def test_whitespace_controlled_definition(self):
        content = "{%- capture x -%}value{%- endcapture -%}\n{{ x }}\n"
        assert find_unused_captures(content) == []

    def test_whitespace_controlled_definition_unused(self):
        content = "{%- capture x -%}value{%- endcapture -%}\nprose\n"
        assert [name for name, _ in find_unused_captures(content)] == ["x"]

    def test_prose_mention_is_not_a_use(self):
        content = "{% capture x %}value{% endcapture %}\nThe letter x.\n"
        assert [name for name, _ in find_unused_captures(content)] == ["x"]

    def test_another_capture_definition_is_not_a_use(self):
        content = "{% capture x %}a{% endcapture %}\n{% capture x %}b{% endcapture %}\n"
        assert [name for name, _ in find_unused_captures(content)] == ["x", "x"]

    def test_longer_identifier_is_not_a_use(self):
        content = "{% capture x %}a{% endcapture %}\n{{ x_long }}\n"
        assert [name for name, _ in find_unused_captures(content)] == ["x"]

    def test_hyphenated_identifier_is_not_a_use(self):
        content = "{% capture x %}a{% endcapture %}\n{{ x-y }}\n"
        assert [name for name, _ in find_unused_captures(content)] == ["x"]


class TestWhitespaceControlUsage:
    """A whitespace-control hyphen next to a name is not part of the name."""

    @pytest.mark.parametrize(
        "usage",
        ["{{x-}}", "{{-x-}}", "{{- x -}}", "{% if x-%}y{% endif %}", "{%- if x -%}y{% endif %}"],
    )
    def test_whitespace_control_form_is_a_use(self, usage):
        content = "{% capture x %}value{% endcapture %}\n" + usage + "\n"
        assert find_unused_captures(content) == []


NESTED_OUTER_UNUSED = (
    "{% capture outer %}{% capture inner %}Dune{% endcapture %}{% endcapture %}\n{{ inner }}\n"
)
NESTED_INNER_UNUSED = (
    "{% capture outer %}{% capture inner %}Dune{% endcapture %}{% endcapture %}\n{{ outer }}\n"
)


class TestNestedCaptures:
    """Nested blocks cannot be paired by the block pattern, so they are refused."""

    @pytest.mark.parametrize("content", [NESTED_OUTER_UNUSED, NESTED_INNER_UNUSED])
    def test_nested_capture_is_refused(self, content):
        with pytest.raises(ValueError, match="nested"):
            find_unused_captures(content)

    @pytest.mark.parametrize("options", [["--write"], []])
    def test_the_command_names_the_file_and_leaves_it_unchanged(self, tmp_path, capsys, options):
        path = tmp_path / "post.md"
        path.write_text(NESTED_OUTER_UNUSED)
        assert main(["content", "captures", *options, str(path)]) == 1
        assert path.read_text() == NESTED_OUTER_UNUSED
        assert str(path) in capsys.readouterr().err


class TestWriting:
    @staticmethod
    def cleaned(tmp_path, content: str) -> str:
        path = tmp_path / "post.md"
        path.write_text(content)
        assert main(["content", "captures", "--write", str(path)]) == 0
        return path.read_text()

    def test_only_the_unused_block_is_removed(self, tmp_path):
        head = "---\ntitle: T\n---\n\n{% capture used %}keep{% endcapture %}\n"
        unused = "{% capture orphan %}\nline 1\n\n\nline 2\n{% endcapture %}\n"
        tail = "\n\n\nBody {{ used }}.\n\n\n\nEnd.\n"
        assert self.cleaned(tmp_path, head + unused + tail) == head + tail

    def test_removing_a_whole_group_leaves_one_blank_line(self, tmp_path):
        keep = "{% capture used %}keep{% endcapture %}\n\n"
        group = "{% capture a %}x{% endcapture %}\n{% capture b %}y{% endcapture %}\n\n"
        body = "Body {{ used }}.\n\n\n\nEnd.\n"
        assert self.cleaned(tmp_path, keep + group + body) == keep + body

    def test_crlf_line_endings_are_kept(self, tmp_path):
        path = tmp_path / "post.md"
        path.write_bytes(b"A\r\n\r\n{% capture x %}x{% endcapture %}\r\n\r\nB\r\n")
        assert main(["content", "captures", "--write", str(path)]) == 0
        assert path.read_bytes() == b"A\r\n\r\nB\r\n"

    def test_the_default_only_reports(self, tmp_path, capsys):
        path = tmp_path / "post.md"
        original = "Text.\n{% capture orphan %}x{% endcapture %}\n"
        path.write_text(original)
        assert main(["content", "captures", str(path)]) == 0
        assert path.read_text() == original
        assert f"{path}:2: orphan" in capsys.readouterr().out
