"""Tests that run recipes with the real uv, pytest, and Ruby.

test_just.py uses stubs to check what a recipe passes on. These tests check
results that only the real tool can show.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def just(checkout: Path, *arguments: str, **env: str) -> subprocess.CompletedProcess:
    dropped = ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")
    clean = {key: value for key, value in os.environ.items() if key not in dropped}
    clean = {key: value for key, value in clean.items() if not key.startswith("PROPERTY_")}
    return subprocess.run(
        ["just", *arguments],
        cwd=checkout,
        env={**clean, **env},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )


def copy_runner(checkout: Path) -> None:
    ignored = shutil.ignore_patterns("golden_edges")
    shutil.copytree(REPO_ROOT / "_bin", checkout / "_bin", ignore=ignored)
    shutil.copy(REPO_ROOT / "justfile", checkout)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A checkout whose uv project needs no packages, with a current lockfile."""
    checkout = tmp_path / "checkout"
    copy_runner(checkout)
    scripts = checkout / "_scripts"
    scripts.mkdir()
    (scripts / "pyproject.toml").write_text(
        '[project]\nname = "fixture"\nversion = "0"\nrequires-python = ">=3.12"\n'
        "[dependency-groups]\nbrowser = []\n"
    )
    subprocess.run(["uv", "lock", "--offline", "--quiet"], cwd=scripts, check=True)
    site = checkout / "_site"
    site.mkdir()
    (site / "index.html").write_text("<!DOCTYPE html>\n")
    return checkout


@pytest.mark.parametrize(
    "recipe",
    [
        ["lint-python"],
        ["test-python"],
        ["check-publish"],
        ["preview-publish"],
        ["check-built", "publication"],
        ["check-built", "images"],
        ["check-built", "colors"],
    ],
    ids=" ".join,
)
def test_a_stale_lockfile_fails_and_is_left_alone(project: Path, recipe: list[str]) -> None:
    pyproject = project / "_scripts" / "pyproject.toml"
    pyproject.write_text(pyproject.read_text().replace(">=3.12", ">=3.11"))
    lock = project / "_scripts" / "uv.lock"
    before = lock.read_bytes()

    result = just(project, *recipe, UV_OFFLINE="1")

    assert result.returncode != 0
    assert "lockfile" in result.stdout
    assert lock.read_bytes() == before


class TestPythonSelection:
    @pytest.fixture
    def suites(self, project: Path) -> Path:
        """Two test directories, with pytest supplied by a stub `uv`.

        The stub drops uv's own arguments, so pytest is the one running now.
        """
        for directory in ("_scripts/tests", ".agents/skills/parse-book-notes/tests"):
            (project / directory).mkdir(parents=True)
            name = f"test_{'skill' if 'skills' in directory else 'script'}.py"
            (project / directory / name).write_text("def test_behavior():\n    pass\n")
        stub = project / "stubs" / "uv"
        stub.parent.mkdir()
        stub.write_text(
            "#!/bin/bash\n"
            'while [ "$1" != pytest ]; do shift; done\n'
            f'shift; exec "{shutil.which("python3")}" -m pytest -p no:cacheprovider "$@"\n'
        )
        stub.chmod(0o755)
        return project

    def run(self, suites: Path, *arguments: str) -> tuple[int, int]:
        """Return the exit status and the number of tests that passed."""
        path = f"{suites / 'stubs'}{os.pathsep}{os.environ['PATH']}"
        result = just(suites, "test-python", *arguments, PATH=path)
        passed = re.search(r"(\d+) passed", result.stdout)
        return result.returncode, int(passed[1]) if passed else 0

    def test_no_selection_runs_both_suites(self, suites: Path) -> None:
        assert self.run(suites) == (0, 2)
        assert self.run(suites, "-k", "behavior") == (0, 2)

    def test_a_named_file_runs_alone(self, suites: Path) -> None:
        assert self.run(suites, "_scripts/tests/test_script.py") == (0, 1)
        assert self.run(suites, "_scripts/tests/test_script.py::test_behavior") == (0, 1)

    @pytest.mark.parametrize(
        "arguments", [[""], ["", "-q"], ["_scripts/tests/test_absent.py"], ["-k", "absent"]]
    )
    def test_an_empty_selection_fails(self, suites: Path, arguments: list[str]) -> None:
        status, passed = self.run(suites, *arguments)
        assert status != 0
        assert passed == 0


FAILING_PROPERTY = """\
require 'minitest/autorun'
require_relative 'support/property_test'

class TestFixture < Minitest::Test
  include PropertyTestSupport

  def test_small_numbers
    check_property(PropCheck::Generators.choose(0..1000), seed: 1) do |number|
      assert_operator number, :<, 950
    end
  end
end
"""


def test_the_printed_replay_command_reproduces_a_property_failure() -> None:
    """Run the whole command that a failing property prints, as a person would.

    Ruby runs as RUBY_MODE says: in Docker on a developer's machine, which
    mounts only directories like this checkout, and natively in CI.
    """
    cache = REPO_ROOT / ".jekyll-cache"
    cache.mkdir(exist_ok=True)
    checkout = cache / f"replay-test-{os.getpid()}"
    try:
        copy_runner(checkout)
        for name in ("Dockerfile", "Gemfile", "Gemfile.lock", ".ruby-version"):
            shutil.copy(REPO_ROOT / name, checkout)
        support = checkout / "_tests" / "support"
        support.mkdir(parents=True)
        shutil.copy(REPO_ROOT / "_tests/support/property_test.rb", support)
        suites = (REPO_ROOT / "_tests/support/property_test_suites.rb").read_text()
        fixture = "SUITES = {\n 'fixture' => { 'test_fixture' => { 'TestFixture' => [] } },"
        (support / "property_test_suites.rb").write_text(suites.replace("SUITES = {", fixture, 1))
        (checkout / "_tests" / "test_fixture.rb").write_text(FAILING_PROPERTY)
        # CI installs the gems where the repository's own Bundler settings say.
        bundler = {"BUNDLE_APP_CONFIG": str(REPO_ROOT / ".bundle")}

        first = just(checkout, "test-properties", "fixture", **bundler)
        (command,) = re.findall(r"^just test-properties .+$", first.stdout, re.MULTILINE)
        replay = just(checkout, *command.split()[1:], **bundler)

        failure = re.compile(r"Expected \d+ to be < 950")
        assert first.returncode != 0
        assert replay.returncode != 0
        assert failure.search(replay.stdout)[0] == failure.search(first.stdout)[0]
        assert command in replay.stdout
    finally:
        shutil.rmtree(checkout, ignore_errors=True)
