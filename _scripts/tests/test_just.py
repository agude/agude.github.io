"""Tests for what the justfile and its small scripts add to the tools they run.

Recipes run in a scratch copy with stub `ruby`, `bundle`, `uv`, and `docker` commands
that record their arguments and JEKYLL_ENV. The tests run on the host, so they
cover macOS's Bash 3.2.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
STUB = f"""#!{sys.executable}
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
with open(os.environ["STUB_LOG"], "a") as log:
    command = [Path(sys.argv[0]).name, *args]
    log.write(json.dumps([command, os.environ.get("JEKYLL_ENV")]) + "\\n")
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
        (self.root / "_site").mkdir()
        (self.root / "_site" / "index.html").write_text("<!DOCTYPE html>\n")
        (self.root / ".jekyll-cache").mkdir()
        stubs = root / "stubs"
        stubs.mkdir()
        for name in ("ruby", "bundle", "uv", "docker"):
            (stubs / name).write_text(STUB)
            (stubs / name).chmod(0o755)
        self.env = {
            **{key: value for key, value in os.environ.items() if key != "JEKYLL_ENV"},
            "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}",
            "STUB_LOG": str(self.log),
        }

    def execute(self, command: list[str], fail: str, mode: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            command,
            cwd=self.root,
            env={**self.env, "RUBY_MODE": mode, "STUB_FAIL": fail},
            capture_output=True,
            text=True,
            check=False,
        )

    def just(
        self, *arguments: str, fail: str = "matches no command", mode: str = "native"
    ) -> subprocess.CompletedProcess:
        return self.execute(["just", *arguments], fail, mode)

    def calls(self, containing: str = "") -> list[tuple[list[str], str | None]]:
        """Return each command that ran, with its JEKYLL_ENV."""
        lines = self.log.read_text().splitlines() if self.log.exists() else []
        calls = [tuple(json.loads(line)) for line in lines]
        return [call for call in calls if containing in " ".join(call[0])]

    def commands(self, containing: str = "") -> list[list[str]]:
        return [command for command, _ in self.calls(containing)]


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


class TestBuild:
    def test_the_cache_is_prepared_before_jekyll_reads_its_settings(
        self, checkout: Checkout
    ) -> None:
        for recipe, mode in (("build", "production"), ("profile", "profile")):
            checkout.log.unlink(missing_ok=True)
            assert checkout.just(recipe, mode="docker").returncode == 0
            prepare, jekyll = checkout.commands("docker run")
            assert prepare[-2:] == ["_bin/prepare_build.rb", mode]
            assert f".jekyll-cache/{mode}.yml" in jekyll[jekyll.index("--config") + 1]

    def test_a_fixed_time_and_baseurl_reach_jekyll(self, checkout: Checkout) -> None:
        time = "2026-01-02T03:04:05Z"
        result = checkout.just("build", "--baseurl", "", "--site-time", time, mode="docker")

        assert result.returncode == 0, result.stderr
        _, jekyll = checkout.commands("docker run")
        overlays = jekyll[jekyll.index("--config") + 1].split(",")
        settings = {}
        for overlay in overlays[1:]:
            path = checkout.root / overlay
            settings.update(yaml.safe_load(path.read_text()) if path.exists() else {})
        assert settings == {"time": time}
        assert jekyll[jekyll.index("--baseurl") + 1] == ""

    def test_a_build_without_a_time_ignores_an_earlier_one(self, checkout: Checkout) -> None:
        checkout.just("build", "--site-time", "2026-01-02T03:04:05Z")
        checkout.log.unlink()
        checkout.just("build", mode="docker")
        _, jekyll = checkout.commands("docker run")
        assert "site_time" not in jekyll[jekyll.index("--config") + 1]

    def test_a_failed_preparation_stops_the_build(self, checkout: Checkout) -> None:
        assert checkout.just("build", fail="prepare_build", mode="docker").returncode != 0
        assert checkout.commands("jekyll build") == []


class TestWorkflow:
    """Run the recipes that jekyll.yml names and look at the tools they start."""

    JOBS = yaml.safe_load((REPO_ROOT / ".github/workflows/jekyll.yml").read_text())["jobs"]

    def run_job(self, checkout: Checkout, job: str) -> list[str]:
        for step in self.JOBS[job]["steps"]:
            command = step.get("run", "")
            if command.startswith("just "):
                for output in ("pages.outputs.base_path", "build-time.outputs.value"):
                    command = command.replace("${{ steps." + output + " }}", "2026-01-02T03:04:05Z")
                result = checkout.execute(["bash", "-e", "-c", command], "no failure", "native")
                assert result.returncode == 0, result.stderr
        return [" ".join(command) for command in checkout.commands()]

    def test_every_checker_runs(self, checkout: Checkout) -> None:
        # A checker that nothing runs looks like coverage and catches nothing.
        commands = [*self.run_job(checkout, "test"), *self.run_job(checkout, "build")]

        checkers = {path.name for path in (REPO_ROOT / "_bin").glob("check_*.rb")}
        checkers |= {
            "check_image_sizes.py",
            "check_color_scheme.py",
            "blog publish validate",
        }
        checkers |= {"rubocop", "ruff check", "ruff format --check", "run_tests.rb", "pytest"}
        unused = {name for name in checkers if not any(name in command for command in commands)}
        assert unused == set()

    def test_branch_ci_previews_the_publication_without_credentials(
        self, checkout: Checkout
    ) -> None:
        (step,) = [s for s in self.JOBS["test"]["steps"] if "preview" in s.get("run", "")]
        assert step["if"] == "github.ref != 'refs/heads/main'"
        assert not step.get("continue-on-error")
        assert "secrets" not in yaml.safe_dump(self.JOBS["test"])

        assert checkout.just("preview-publish").returncode == 0
        (command,) = checkout.commands("blog publish")
        assert command[-3:] == ["blog", "publish", "preview"]

    def test_no_recipe_can_publish(self, checkout: Checkout) -> None:
        summary = json.loads(checkout.just("--dump", "--dump-format", "json").stdout)
        bodies = [json.dumps(recipe["body"]) for recipe in summary["recipes"].values()]
        assert any("blog publish preview" in body for body in bodies)
        # `blog` has no command that writes; see TestPublicCommands.
        assert not any("atproto" in body for body in bodies)

    def test_the_monthly_link_audit_makes_a_production_build(self, checkout: Checkout) -> None:
        workflow = yaml.safe_load((REPO_ROOT / ".github/workflows/link-check.yml").read_text())
        steps = workflow["jobs"]["link-check"]["steps"]
        (build,) = [s["run"] for s in steps if s.get("run", "").startswith("just ")]
        command = ["bash", "-e", "-c", build]
        mode = workflow["env"]["RUBY_MODE"]

        assert checkout.execute(command, "no failure", mode).returncode == 0
        assert checkout.commands("docker") == []
        ((_, jekyll_env),) = checkout.calls("jekyll build")
        assert jekyll_env == "production"
        assert checkout.execute(command, "jekyll build", mode).returncode != 0

    def test_only_the_deploy_job_can_write(self) -> None:
        writers = {
            name for name, job in self.JOBS.items() if "write" in job["permissions"].values()
        }
        assert writers == {"deploy"}
