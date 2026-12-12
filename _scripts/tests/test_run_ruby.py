"""Tests for _bin/run_ruby.sh and _bin/build_image.sh with a stub `docker`.

They run on the host, so they cover macOS's Bash 3.2. The stub records each
call's arguments and the files in a build context.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
IMAGE_INPUTS = ("Dockerfile", "Gemfile", "Gemfile.lock", ".ruby-version", "Dockerfile.prettier")
STUB = f"""#!{sys.executable}
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
call = {{"args": args, "env": dict(os.environ)}}
if args[0] == "build":
    call["context"] = sorted(path.name for path in Path(args[-1]).iterdir())
with open(os.environ["STUB_LOG"], "a") as log:
    log.write(json.dumps(call) + "\\n")
if args[0] == os.environ.get("STUB_FAIL"):
    sys.exit("docker: simulated failure")
if args[0] == "build":
    print("sha256:built")
"""


class Checkout:
    def __init__(self, root: Path):
        self.root = root / "a checkout"
        self.log = root / "docker.log"
        (self.root / "_bin").mkdir(parents=True)
        for name in ("run_ruby.sh", "build_image.sh", "ruby_versions.sh"):
            shutil.copy(REPO_ROOT / "_bin" / name, self.root / "_bin")
        for name in IMAGE_INPUTS:
            shutil.copy(REPO_ROOT / name, self.root)
        (self.root / "large.bin").write_text("not an image input")
        stubs = root / "stubs"
        stubs.mkdir()
        (stubs / "docker").write_text(STUB)
        (stubs / "docker").chmod(0o755)
        dropped = ("RUBY_MODE", "JEKYLL_ENV", "COVERAGE", "RAISE_EVENTS_FILE")
        self.env = {key: value for key, value in os.environ.items() if key not in dropped}
        self.env.update(PATH=f"{stubs}{os.pathsep}{os.environ['PATH']}", STUB_LOG=str(self.log))

    def run(self, script: str, *arguments: str, **env: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", str(self.root / "_bin" / script), *arguments],
            cwd=self.root.parent,
            env={**self.env, **env},
            capture_output=True,
            text=True,
            check=False,
        )

    def calls(self, command: str) -> list[dict]:
        lines = self.log.read_text().splitlines() if self.log.exists() else []
        return [call for call in map(json.loads, lines) if call["args"][0] == command]


@pytest.fixture
def checkout(tmp_path: Path) -> Checkout:
    return Checkout(tmp_path)


AWKWARD = ["bundle", "exec", "ruby", "two words", "$HOME", "it's", "*", ""]


def test_docker_mode_runs_the_command_in_the_image_it_just_built(checkout: Checkout) -> None:
    result = checkout.run("run_ruby.sh", *AWKWARD)

    assert result.returncode == 0, result.stderr
    (build,), (run,) = checkout.calls("build"), checkout.calls("run")
    assert build["context"] == sorted(IMAGE_INPUTS[:4])
    image = run["args"].index("sha256:built")
    assert run["args"][image + 1 :] == AWKWARD
    options = run["args"][:image]
    assert f"{checkout.root.resolve()}:/workspace" in options
    assert f"{os.getuid()}:{os.getgid()}" in options


def test_native_mode_runs_the_command_in_the_checkout_without_docker(checkout: Checkout) -> None:
    script = "import json, os, sys; print(json.dumps([os.getcwd(), sys.argv[1:]]))"
    result = checkout.run("run_ruby.sh", sys.executable, "-c", script, *AWKWARD, RUBY_MODE="native")

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [str(checkout.root.resolve()), AWKWARD]
    assert not checkout.log.exists()


def test_native_mode_passes_on_the_exit_status(checkout: Checkout) -> None:
    assert checkout.run("run_ruby.sh", "sh", "-c", "exit 7", RUBY_MODE="native").returncode == 7


def test_docker_mode_forwards_only_the_listed_variables(checkout: Checkout) -> None:
    checkout.run("run_ruby.sh", "true", JEKYLL_ENV="production", BSKY_APP_PASSWORD="secret")

    (run,) = checkout.calls("run")
    # `--env NAME` copies the value from the environment of the docker client.
    assert run["env"]["JEKYLL_ENV"] == "production"
    assert "JEKYLL_ENV" in run["args"]
    assert not any("BSKY" in argument or "secret" in argument for argument in run["args"])


def test_docker_options_come_before_the_image(checkout: Checkout) -> None:
    checkout.run("run_ruby.sh", "--publish", "4001:4000", "--tty", "bash", "--login")

    (run,) = checkout.calls("run")
    image = run["args"].index("sha256:built")
    assert {"4001:4000", "--tty"} <= set(run["args"][:image])
    assert run["args"][image + 1 :] == ["bash", "--login"]


@pytest.mark.parametrize(
    ("arguments", "mode"),
    [
        (["true"], "podman"),
        ([], "docker"),
        (["--bogus", "true"], "docker"),
        (["--publish", "4000:4000", "true"], "native"),
    ],
)
def test_bad_input_runs_nothing(checkout: Checkout, arguments: list[str], mode: str) -> None:
    result = checkout.run("run_ruby.sh", *arguments, RUBY_MODE=mode)
    assert result.returncode == 2
    assert checkout.calls("run") == []


def test_a_failed_image_build_stops_the_command_and_explains(checkout: Checkout) -> None:
    result = checkout.run("run_ruby.sh", "true", STUB_FAIL="build")

    assert result.returncode != 0
    assert "simulated failure" in result.stderr
    assert checkout.calls("run") == []


def test_the_image_gets_the_pinned_versions(checkout: Checkout) -> None:
    (checkout.root / ".ruby-version").write_text("# comment\n9.8\n")
    (checkout.root / "Gemfile.lock").write_text("GEM\n\nBUNDLED WITH\n   7.6.5\n")
    checkout.run("build_image.sh", "ruby")

    (build,) = checkout.calls("build")
    assert {"RUBY_VERSION=9.8", "BUNDLER_VERSION=7.6.5"} <= set(build["args"])


def test_another_tree_is_built_whole_and_never_tagged(checkout: Checkout, tmp_path: Path) -> None:
    other = tmp_path / "other"
    shutil.copytree(checkout.root, other)
    (other / ".ruby-version").write_text("1.2\n")
    result = checkout.run("build_image.sh", "--source", str(other), "ruby")

    assert result.stdout == "sha256:built\n"
    (build,) = checkout.calls("build")
    assert "large.bin" in build["context"]
    assert "RUBY_VERSION=1.2" in build["args"]
    assert "--tag" not in build["args"]


def test_prettier_needs_only_its_dockerfile(checkout: Checkout) -> None:
    checkout.run("build_image.sh", "--no-cache", "prettier")

    (build,) = checkout.calls("build")
    assert build["context"] == ["Dockerfile.prettier"]
    assert "--no-cache" in build["args"]


@pytest.mark.parametrize("arguments", [[], ["python"], ["ruby", "prettier"], ["--source"]])
def test_build_image_rejects_bad_arguments(checkout: Checkout, arguments: list[str]) -> None:
    assert checkout.run("build_image.sh", *arguments).returncode == 2
    assert checkout.calls("build") == []
