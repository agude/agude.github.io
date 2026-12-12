"""Tests for what the justfile and its small scripts add to the tools they run.

Recipes run in a scratch copy with stub `bundle`, `uv`, and `docker` commands
that record their arguments. The tests run on the host, so they cover macOS's
Bash 3.2.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
STUB = f"""#!{sys.executable}
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
with open(os.environ["STUB_LOG"], "a") as log:
    log.write(json.dumps([Path(sys.argv[0]).name, *args]) + "\\n")
if os.environ["STUB_FAIL"] in " ".join(args):
    sys.exit(3)
if args[0] == "build":
    print("sha256:built")
"""


class Checkout:
    def __init__(self, root: Path):
        self.root = root / "checkout"
        self.log = root / "commands.log"
        shutil.copytree(
            REPO_ROOT / "_bin", self.root / "_bin", ignore=shutil.ignore_patterns("golden_edges")
        )
        for name in ("justfile", "Dockerfile", "Dockerfile.prettier", "Gemfile", "Gemfile.lock"):
            shutil.copy(REPO_ROOT / name, self.root)
        shutil.copy(REPO_ROOT / ".ruby-version", self.root)
        (self.root / "_scripts").mkdir()
        stubs = root / "stubs"
        stubs.mkdir()
        for name in ("bundle", "uv", "docker"):
            (stubs / name).write_text(STUB)
            (stubs / name).chmod(0o755)
        self.env = {
            **os.environ,
            "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}",
            "STUB_LOG": str(self.log),
        }

    def just(
        self, *arguments: str, fail: str = "matches no command", mode: str = "native"
    ) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["just", *arguments],
            cwd=self.root,
            env={**self.env, "RUBY_MODE": mode, "STUB_FAIL": fail},
            capture_output=True,
            text=True,
            check=False,
        )

    def commands(self, containing: str = "") -> list[list[str]]:
        lines = self.log.read_text().splitlines() if self.log.exists() else []
        return [command for command in map(json.loads, lines) if containing in " ".join(command)]


@pytest.fixture
def checkout(tmp_path: Path) -> Checkout:
    return Checkout(tmp_path)


def test_every_named_test_file_reaches_one_run(checkout: Checkout) -> None:
    files = ["_tests/test_a.rb", "_tests/test b.rb", "_tests/test_c.rb"]
    assert checkout.just("test-ruby", *files).returncode == 0

    (command,) = checkout.commands("run_tests.rb")
    assert command[command.index("_bin/run_tests.rb") + 1 :] == files


@pytest.mark.parametrize("failure", ["rubocop", "run_tests.rb", "check_strict.rb", "validate"])
def test_a_failed_source_check_fails_the_group(checkout: Checkout, failure: str) -> None:
    assert checkout.just("check-source").returncode == 0
    assert checkout.just("check-source", fail=failure).returncode != 0


def test_read_only_recipes_reject_a_stale_lock(checkout: Checkout) -> None:
    # `uv run` without --locked updates a stale uv.lock instead of failing.
    assert checkout.just("check-source").returncode == 0

    commands = [command for command in checkout.commands() if command[0] == "uv"]
    assert commands
    assert [command for command in commands if "--locked" not in command] == []


def test_serve_publishes_the_chosen_ports(checkout: Checkout) -> None:
    result = checkout.just(
        "serve", "--port", "4001", "--livereload-port", "35730", "--drafts", mode="docker"
    )

    assert result.returncode == 0, result.stderr
    prepare, serve = checkout.commands("docker run")
    assert prepare[-1] == "serve-drafts"
    assert {"4001:4000", "35730:35730", "--drafts", "--future"} <= set(serve)
    assert serve[serve.index("--livereload-port") + 1] == "35730"
    assert "serve-drafts.yml" in serve[serve.index("--config") + 1]


@pytest.mark.parametrize("arguments", [["--port"], ["--port", "http"], ["--bogus"]])
def test_serve_rejects_bad_options(checkout: Checkout, arguments: list[str]) -> None:
    assert checkout.just("serve", *arguments, mode="docker").returncode != 0
    assert checkout.commands() == []


class TestFormat:
    def test_each_named_file_reaches_only_its_formatter(self, checkout: Checkout) -> None:
        for name in ("a.rb", "b c.py", "d.md"):
            (checkout.root / name).write_text("")
        assert checkout.just("format", "a.rb", "b c.py", "d.md").returncode == 0

        (rubocop,) = checkout.commands("rubocop")
        assert rubocop[-1] == "a.rb"
        assert [command[-1] for command in checkout.commands("ruff")] == [
            str(checkout.root.resolve() / "b c.py")
        ] * 2
        (prettier,) = checkout.commands("prettier --write")
        assert prettier[-1] == "d.md"

    def test_markdown_is_left_alone_unless_named(self, checkout: Checkout) -> None:
        assert checkout.just("format").returncode == 0
        assert len(checkout.commands("rubocop")) == 1
        assert len(checkout.commands("ruff")) == 2
        assert checkout.commands("prettier") == []

    @pytest.mark.parametrize("name", ["absent.rb", "data.json"])
    def test_a_file_it_cannot_format_stops_it(self, checkout: Checkout, name: str) -> None:
        (checkout.root / "data.json").write_text("{}")
        (checkout.root / "a.rb").write_text("")
        assert checkout.just("format", "a.rb", name).returncode != 0
        assert checkout.commands() == []

    def test_one_failed_formatter_fails_the_recipe(self, checkout: Checkout) -> None:
        assert checkout.just("format", fail="rubocop").returncode != 0
        # The others still run.
        assert len(checkout.commands("ruff")) == 2
