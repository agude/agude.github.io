"""Tests for how `make test` passes TEST to _bin/run_tests.rb.

The Ruby tests run the script directly, so they cannot see quoting mistakes in
the Makefile. A stub `docker` on PATH records the arguments Make gives it.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
# Files the Makefile reads or lists as image prerequisites.
MAKE_INPUTS = ("Makefile", "Dockerfile", "Gemfile", "Gemfile.lock", ".ruby-version", ".yardopts")


@pytest.fixture
def make_test(tmp_path: Path):
    """Run `make test` in a scratch directory; return its status and the files it selects."""
    for name in MAKE_INPUTS:
        shutil.copy(REPO_ROOT / name, tmp_path / name)
    log = tmp_path / "docker.log"
    docker = tmp_path / "bin" / "docker"
    docker.parent.mkdir()
    docker.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$DOCKER_LOG"\n')
    docker.chmod(0o755)
    env = {key: value for key, value in os.environ.items() if key not in ("TEST", "MAKEFLAGS")}
    env.update(PATH=f"{docker.parent}{os.pathsep}{env['PATH']}", DOCKER_LOG=str(log))

    def run(*arguments: str) -> tuple[int, list[list[str]]]:
        result = subprocess.run(
            ["make", "test", *arguments], cwd=tmp_path, env=env, capture_output=True, check=False
        )
        calls = log.read_text().splitlines() if log.exists() else []
        runs = [call.split("_bin/run_tests.rb")[1].split() for call in calls if "run_tests" in call]
        return result.returncode, runs

    return run


def test_no_selection_lets_the_script_find_every_test(make_test) -> None:
    assert make_test() == (0, [[]])


@pytest.mark.parametrize("separator", [" ", "\n"])
def test_every_selected_file_reaches_one_run(make_test, separator: str) -> None:
    # A quoted `$(find ...)` separates the files with newlines.
    files = ["_tests/test_a.rb", "_tests/test_b.rb", "_tests/test_c.rb"]
    assert make_test(f"TEST={separator.join(files)}") == (0, [files])


def test_an_empty_selection_fails_without_running(make_test) -> None:
    status, runs = make_test("TEST=")
    assert status != 0
    assert runs == []
