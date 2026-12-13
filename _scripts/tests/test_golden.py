"""Tests for _bin/golden.sh with a stub `docker` that copies page.html as the site."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
COPIED = (
    "_bin/golden.sh",
    "_bin/build_image.sh",
    "_bin/ruby_versions.sh",
    "Dockerfile",
    "Gemfile",
    "Gemfile.lock",
    ".ruby-version",
)
STUB = f"""#!{sys.executable}
import shutil, sys
from pathlib import Path
args = sys.argv[1:]
if args[0] == "build":
    print("sha256:built")
if args[0] == "run":
    mounts = dict(reversed(arg.removesuffix(":ro").split(":")) for arg in args if ":/workspace" in arg)
    site = Path(mounts["/workspace/.jekyll-cache"]) / "site"
    site.mkdir()
    shutil.copy(Path(mounts["/workspace"]) / "page.html", site / "index.html")
"""
# Run the installed package instead of preparing the fixture's own uv project.
UV_STUB = f"""#!/bin/sh
while [ "$1" != python ]; do shift; done
shift
exec "{sys.executable}" "$@"
"""
PAGE = "<html><body><h1>Same title</h1><p class=before>One two three</p></body></html>"


class Checkout:
    def __init__(self, root: Path):
        self.root = root / "checkout"
        for name in COPIED:
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO_ROOT / name, self.root / name)
        (self.root / "page.html").write_text(PAGE)
        stubs = root / "stubs"
        stubs.mkdir()
        for name, body in {"docker": STUB, "uv": UV_STUB}.items():
            (stubs / name).write_text(body)
            (stubs / name).chmod(0o755)
        git_variables = {key for key in os.environ if key.startswith("GIT_")}
        self.env = {key: value for key, value in os.environ.items() if key not in git_variables}
        self.env["PATH"] = f"{stubs}{os.pathsep}{os.environ['PATH']}"
        identity = ("-c", "user.name=Test", "-c", "user.email=test@example.com")
        for command in (
            ("init", "--quiet"),
            ("add", "."),
            (*identity, "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Base"),
        ):
            subprocess.run(["git", *command], cwd=self.root, env=self.env, check=True)

    def golden(self) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", "_bin/golden.sh", "HEAD"],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )


@pytest.fixture
def checkout(tmp_path: Path) -> Checkout:
    return Checkout(tmp_path)


def test_identical_output_passes_without_a_diff(checkout: Checkout) -> None:
    result = checkout.golden()

    assert (result.returncode, result.stdout) == (0, ""), result.stderr
    assert "Word diff:" not in result.stderr


def test_changed_output_fails_and_saves_a_readable_diff(checkout: Checkout) -> None:
    (checkout.root / "page.html").write_text(PAGE.replace("two", "2"))

    result = checkout.golden()

    assert (result.returncode, result.stdout) == (1, "changed index.html\n"), result.stderr
    saved = Path(re.search(r"^Word diff: (/tmp/\S+)$", result.stderr, re.M)[1])
    try:
        # A line of its own, not the whole page.
        assert "<p class=before>One [-two-]{+2+} three" in saved.read_text().splitlines()
    finally:
        saved.unlink()
    assert not list((checkout.root / ".jekyll-cache").iterdir())


def test_a_comparison_that_cannot_run_fails_without_a_diff(checkout: Checkout) -> None:
    uv = Path(checkout.env["PATH"].split(os.pathsep)[0]) / "uv"
    uv.write_text("#!/bin/sh\necho 'error: the lockfile is stale' >&2\nexit 2\n")

    result = checkout.golden()

    assert result.returncode == 2
    assert "the lockfile is stale" in result.stderr
    assert "Word diff" not in result.stderr


def test_a_diff_that_cannot_be_written_does_not_hide_the_result(checkout: Checkout) -> None:
    (checkout.root / "page.html").write_text(PAGE.replace("two", "2"))
    mktemp = Path(checkout.env["PATH"].split(os.pathsep)[0]) / "mktemp"
    mktemp.write_text(
        f'#!/bin/sh\ncase "$*" in /tmp/*) exit 1 ;; esac\nexec {shutil.which("mktemp")} "$@"\n'
    )
    mktemp.chmod(0o755)

    result = checkout.golden()

    assert (result.returncode, result.stdout) == (1, "changed index.html\n")
    assert "Word diff:" not in result.stderr
    assert "could not save the word diff" in result.stderr
