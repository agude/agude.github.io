"""Tests for _bin/check_built.sh, which runs the checks on a built site.

The script runs in a scratch checkout with stub `bundle` and `uv` commands that
record their arguments, so these tests cover what the script adds: which
checks run, what they are given, and how failures are reported. Each check has
its own tests. They run on the host so that they cover macOS's Bash 3.2.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "_bin" / "check_built.sh"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "jekyll.yml"
# A command that runs one check -> the check's name.
COMMANDS = {
    "blog.atproto.publish validate": "publication",
    "blog ranking validate": "ranking",
    "check_html_structure.rb": "html",
    "check_feeds.rb": "feeds",
    "check_links.rb": "links",
    "check_image_sizes.py": "images",
    "check_color_scheme.py": "colors",
    "browser_calculator.py": "calculator",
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
        for name in (SCRIPT.name, "run_ruby.sh"):
            shutil.copy(SCRIPT.with_name(name), self.root / "_bin")
        shutil.copy(REPO_ROOT / "justfile", self.root)
        self.add_site("_site")
        stubs = root / "stubs"
        stubs.mkdir()
        for name in ("bundle", "uv"):
            (stubs / name).write_text(STUB)
            (stubs / name).chmod(0o755)
        self.env = {key: value for key, value in os.environ.items() if key != "CI"}
        self.env.update(
            PATH=f"{stubs}{os.pathsep}{os.environ['PATH']}",
            RUBY_MODE="native",
            STUB_LOG=str(self.log),
        )

    def add_site(self, name: str) -> Path:
        site = self.root / name
        site.mkdir()
        (site / "index.html").write_text("<!DOCTYPE html>\n")
        return site

    def run(self, *arguments: str, fail: str = "no command matches this", **env: str):
        script = str(self.root / "_bin" / "check_built.sh")
        return self.execute(["bash", script, *arguments], fail, **env)

    def execute(self, command: list[str], fail: str = "no command matches this", **env: str):
        return subprocess.run(
            command,
            cwd=self.root,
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


def test_a_failed_browser_install_fails_all_browser_checks(checkout: Checkout) -> None:
    result = checkout.run(fail="playwright install")

    assert result.returncode == 1
    assert result.stderr.splitlines()[-1] == "FAILED built-site checks: images colors calculator"


def test_every_check_gets_the_requested_site(checkout: Checkout) -> None:
    site = checkout.add_site("other_site")

    result = checkout.run(
        "--site-dir", "other_site", "--baseurl", "/preview", "--site-time", "2026-01-02T03:04:05Z"
    )

    assert result.returncode == 0, result.stderr
    commands = [command for command in checkout.commands() if "playwright" not in command]
    # The browser tests run on fixtures and need no built artifact.
    commands = [command for command in commands if "tests/browser_" not in command]
    assert len(commands) == len(COMMANDS) - 1
    for command in commands:
        assert "other_site" in command
        assert "_site" not in command.replace("other_site", "")
    (publication,) = [command for command in commands if "blog.atproto.publish validate" in command]
    assert f"--site-dir {site.resolve()}" in publication
    assert publication.endswith("--site-time 2026-01-02T03:04:05Z")
    browser = [command for command in commands if "--group browser" in command]
    assert [command.split("--baseurl ")[1] for command in browser] == ["/preview", "/preview"]


def test_an_absolute_site_directory_reaches_ruby_relative_to_the_checkout(
    checkout: Checkout,
) -> None:
    # Ruby runs in a container that mounts the checkout at another path.
    result = checkout.run("--site-dir", str(checkout.root / "_site"), "html", "feeds", "links")

    assert result.returncode == 0, result.stderr
    assert [command.split()[-1] for command in checkout.commands()] == ["_site"] * 3


@pytest.mark.parametrize("through_symlink", [False, True])
def test_a_site_outside_the_checkout_is_rejected(
    checkout: Checkout, tmp_path: Path, through_symlink: bool
) -> None:
    # The name shares the checkout's prefix, so a plain prefix match accepts it.
    outside = tmp_path / "checkout_site"
    outside.mkdir()
    (outside / "index.html").write_text("<!DOCTYPE html>\n")
    site = outside
    if through_symlink:
        site = checkout.root / "linked_site"
        site.symlink_to(outside)

    result = checkout.run("--site-dir", str(site))

    assert result.returncode == 2
    assert "outside this checkout" in result.stderr
    assert checkout.commands() == []


def test_ci_checks_both_builds_around_the_publish_step(checkout: Checkout) -> None:
    """Run the workflow's own commands and look at the checks that result."""
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["build"]["steps"]
    values = {
        "${{ steps.pages.outputs.base_path }}": "/base",
        "${{ steps.build-time.outputs.value }}": "2026-01-02T03:04:05Z",
    }
    runs = []
    for index, step in enumerate(steps):
        command = step.get("run", "")
        if "just check-built" not in command:
            continue
        for expression, value in values.items():
            command = command.replace(expression, value)
        checkout.log.unlink(missing_ok=True)
        assert checkout.execute(["bash", "-e", "-c", command]).returncode == 0
        (publication,) = [c for c in checkout.commands() if "blog.atproto.publish validate" in c]
        assert "--site-time 2026-01-02T03:04:05Z" in publication
        runs.append((index, checkout.checks_run(), checkout.commands()))

    (first, first_checks, commands), (final, final_checks, _) = runs
    assert set(first_checks) == set(COMMANDS.values())
    assert sum("--baseurl /base" in command for command in commands) == 2
    assert {"publication", "html", "feeds", "links"} <= set(final_checks)
    (publish,) = [
        i for i, step in enumerate(steps) if "blog.atproto.publish publish" in step.get("run", "")
    ]
    assert first < publish < final
    # Records cannot be withdrawn automatically: nothing may skip the first run.
    assert "if" not in steps[first]
    assert not steps[first].get("continue-on-error")


def test_ci_installs_browser_system_libraries(checkout: Checkout) -> None:
    checkout.run("colors", CI="true")

    assert "--with-deps" in checkout.commands()[0]


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["--site-dir", "absent"], "absent is not a built site"),
        (["lnks"], "unknown check 'lnks'"),
        (["html feeds"], "unknown check 'html feeds'"),
        ([""], "unknown check ''"),
        (["--site-dir"], "--site-dir needs a value"),
    ],
)
def test_bad_input_runs_nothing(checkout: Checkout, arguments: list[str], message: str) -> None:
    result = checkout.run(*arguments)

    assert result.returncode == 2
    assert message in result.stderr
    assert checkout.commands() == []
