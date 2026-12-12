"""Tests for _bin/check_built.sh, which runs the checks on a built site.

The script runs in a scratch checkout with stub `ruby` and `uv` commands that
record their arguments, so these tests cover what the script adds: which
checks run, what they are given, and how failures are reported. Each check has
its own tests. They run on the host so that they cover macOS's Bash 3.2.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "_bin" / "check_built.sh"
# A command that runs one check -> the check's name.
COMMANDS = {
    "publish.py": "publication",
    "check_html_structure.rb": "html",
    "check_feeds.rb": "feeds",
    "check_links.rb": "links",
    "check_image_sizes.py": "images",
    "check_color_scheme.py": "colors",
}
STUB = """#!/bin/sh
echo "$(basename "$0") $*" >> "$STUB_LOG"
case "$*" in *"$STUB_FAIL"*) exit 1 ;; esac
"""


class Checkout:
    def __init__(self, root: Path):
        self.root = root / "checkout"
        self.log = root / "commands.log"
        (self.root / "_bin").mkdir(parents=True)
        (self.root / "_scripts").mkdir()
        shutil.copy(SCRIPT, self.root / "_bin")
        self.add_site("_site")
        stubs = root / "stubs"
        stubs.mkdir()
        for name in ("ruby", "uv"):
            (stubs / name).write_text(STUB)
            (stubs / name).chmod(0o755)
        self.env = {key: value for key, value in os.environ.items() if key != "CI"}
        self.env.update(
            PATH=f"{stubs}{os.pathsep}{os.environ['PATH']}",
            RUBY_RUN="ruby -W0",
            STUB_LOG=str(self.log),
        )

    def add_site(self, name: str) -> Path:
        site = self.root / name
        site.mkdir()
        (site / "index.html").write_text("<!DOCTYPE html>\n")
        return site

    def run(self, *arguments: str, fail: str = "no command matches this", **env: str):
        return subprocess.run(
            ["bash", str(self.root / "_bin" / "check_built.sh"), *arguments],
            env={**self.env, "STUB_FAIL": fail, **env},
            capture_output=True,
            text=True,
            check=False,
        )

    def commands(self) -> list[str]:
        return self.log.read_text().splitlines() if self.log.exists() else []

    def checks_run(self) -> list[str]:
        return [
            check
            for command in self.commands()
            for script, check in COMMANDS.items()
            if script in command
        ]


@pytest.fixture
def checkout(tmp_path: Path) -> Checkout:
    return Checkout(tmp_path)


def test_runs_every_check_and_installs_the_browser_once(checkout: Checkout) -> None:
    result = checkout.run()

    assert result.returncode == 0, result.stderr
    assert checkout.checks_run() == list(COMMANDS.values())
    assert sum("playwright install" in command for command in checkout.commands()) == 1


def test_named_checks_run_alone(checkout: Checkout) -> None:
    result = checkout.run("links", "html")

    assert result.returncode == 0, result.stderr
    assert checkout.checks_run() == ["links", "html"]
    assert not any("playwright" in command for command in checkout.commands())


@pytest.mark.parametrize(("script", "check"), COMMANDS.items())
def test_one_failure_fails_the_group_and_is_named(
    checkout: Checkout, script: str, check: str
) -> None:
    result = checkout.run(fail=script)

    assert result.returncode == 1
    assert result.stderr.splitlines()[-1] == f"FAILED built-site checks: {check}"
    # The other checks still run.
    assert checkout.checks_run() == list(COMMANDS.values())


def test_a_failed_browser_install_fails_both_browser_checks(checkout: Checkout) -> None:
    result = checkout.run(fail="playwright install")

    assert result.returncode == 1
    assert result.stderr.splitlines()[-1] == "FAILED built-site checks: images colors"


def test_every_check_gets_the_requested_site(checkout: Checkout) -> None:
    site = checkout.add_site("other_site")

    result = checkout.run(
        "--site-dir", "other_site", "--baseurl", "/preview", "--site-time", "2026-01-02T03:04:05Z"
    )

    assert result.returncode == 0, result.stderr
    commands = [command for command in checkout.commands() if "playwright" not in command]
    assert len(commands) == len(COMMANDS)
    for command in commands:
        assert "other_site" in command
        assert "_site" not in command.replace("other_site", "")
    (publication,) = [command for command in commands if "publish.py validate" in command]
    assert f"--site-dir {site.resolve()}" in publication
    assert publication.endswith("--site-time 2026-01-02T03:04:05Z")
    browser = [command for command in commands if "--group browser" in command]
    assert [command.split("--baseurl ")[1] for command in browser] == ["/preview", "/preview"]


def test_ci_installs_browser_system_libraries(checkout: Checkout) -> None:
    checkout.run("colors", CI="true")

    assert "--with-deps" in checkout.commands()[0]


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["--site-dir", "absent"], "absent is not a built site"),
        (["lnks"], "unknown check 'lnks'"),
        (["--site-dir"], "--site-dir needs a value"),
    ],
)
def test_bad_input_runs_nothing(checkout: Checkout, arguments: list[str], message: str) -> None:
    result = checkout.run(*arguments)

    assert result.returncode == 2
    assert message in result.stderr
    assert checkout.commands() == []
