"""Tests for diagnostics/compare_publication_builds.py, run as CI runs it."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "_scripts" / "diagnostics" / "compare_publication_builds.py"

URI = "at://did:plc:abc123/site.standard.document/3kdune"
LINK = f'<link rel="site.standard.document" href="{URI}">'
# The <head> as _includes/head.html and the HTML compressor render it.
PUBLICATION = '<link rel="site.standard.publication" href="at://did:plc:abc123/x/y">'
PAGE = (
    f"<!DOCTYPE html><html><head><title>Dune</title> {PUBLICATION} <!-- JSON-LD --></head>"
    "<body><p>Review</p></body></html>\n"
)
PUBLISHED_PAGE = PAGE.replace(f"{PUBLICATION} ", f"{PUBLICATION} {LINK} ")
DUNE = "books/dune/index.html"


class Builds:
    """The checked build, its rebuild with one published page, and the map."""

    def __init__(self, root: Path):
        self.before = root / "before"
        self.after = root / "after"
        self.map = root / "standard_site.json"
        files = {
            "index.html": PAGE,
            DUNE: PAGE,
            "books/emma/index.html": PAGE,
            "feed.xml": "<feed/>\n",
            ".well-known/site.standard.publication": "at://did:plc:abc123/x/y",
        }
        for name, content in files.items():
            path = self.before / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        shutil.copytree(self.before, self.after)
        self.write(DUNE, PUBLISHED_PAGE)
        self.publish({"/books/dune/": URI})

    def write(self, name: str, content: str) -> None:
        path = self.after / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def publish(self, published: object) -> None:
        self.map.write_text(json.dumps(published))

    def compare(self, *source: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                str(self.before),
                str(self.after),
                *(source or ("--map", str(self.map))),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def failures(self, *source: str) -> list[str]:
        """Return the file that each reported failure names."""
        result = self.compare(*source)
        failed = [line for line in result.stdout.splitlines() if line.startswith("FAIL ")]
        assert result.returncode == (1 if failed else 0), result.stdout + result.stderr
        return [line.removeprefix("FAIL ").partition(":")[0] for line in failed]


@pytest.fixture
def builds(tmp_path: Path) -> Builds:
    return Builds(tmp_path)


def test_accepts_the_expected_link(builds: Builds) -> None:
    assert builds.failures() == []


def test_accepts_other_whitespace_around_the_link(builds: Builds) -> None:
    # An uncompressed template puts the link on its own line.
    builds.write(DUNE, PAGE.replace(f"{PUBLICATION} ", f"{PUBLICATION}\n  \n  {LINK}\n  "))
    assert builds.failures() == []


@pytest.mark.parametrize(
    "page",
    [
        pytest.param(PAGE, id="no link"),
        pytest.param(PUBLISHED_PAGE.replace(LINK, f"{LINK} {LINK}"), id="two links"),
        pytest.param(PUBLISHED_PAGE.replace(URI, f"{URI}x"), id="another document"),
        pytest.param(PAGE.replace("<body>", f"<body>{LINK}"), id="link in the body"),
        pytest.param(PAGE.replace("<!-- JSON-LD", f"<!-- {LINK} JSON-LD"), id="link in a comment"),
        pytest.param(PAGE.replace("Dune", f"Dune {LINK}"), id="link in the title"),
        pytest.param(PUBLISHED_PAGE.replace("Review", "Revlew"), id="changed text"),
        pytest.param(PUBLISHED_PAGE.replace("<p>", " <p>"), id="changed whitespace"),
        pytest.param(PUBLISHED_PAGE.replace(LINK, f"{LINK}x"), id="text after the link"),
        pytest.param(PUBLISHED_PAGE.replace(PUBLICATION, ""), id="lost publication link"),
        pytest.param(PUBLISHED_PAGE + "x", id="text after the page"),
    ],
)
def test_rejects_any_other_change_to_a_published_page(builds: Builds, page: str) -> None:
    builds.write(DUNE, page)
    assert builds.failures() == [DUNE]


def test_rejects_a_page_that_was_linked_before_publication(builds: Builds) -> None:
    (builds.before / DUNE).write_text(PUBLISHED_PAGE)
    assert builds.failures() == [DUNE]


def test_accepts_a_page_that_mentions_the_link(builds: Builds) -> None:
    # A post can show the markup as an example without linking to anything.
    example = f"<!-- {LINK} --><p>Review</p>"
    (builds.before / DUNE).write_text(PAGE.replace("<p>Review</p>", example))
    builds.write(DUNE, PUBLISHED_PAGE.replace("<p>Review</p>", example))
    assert builds.failures() == []


@pytest.mark.parametrize(
    "name", ["books/emma/index.html", "feed.xml", ".well-known/site.standard.publication"]
)
def test_rejects_a_change_to_a_file_the_map_does_not_name(builds: Builds, name: str) -> None:
    builds.write(name, (builds.after / name).read_text() + "x")
    assert builds.failures() == [name]


def test_rejects_a_link_on_a_page_the_map_does_not_name(builds: Builds) -> None:
    builds.publish({})
    assert builds.failures() == [DUNE]


def test_rejects_added_and_missing_files(builds: Builds) -> None:
    builds.write("extra.txt", "extra")
    (builds.after / "feed.xml").unlink()
    assert builds.failures() == ["feed.xml", "extra.txt"]


def test_rejects_a_published_page_that_was_not_built(builds: Builds) -> None:
    builds.publish({"/books/dune/": URI, "/books/absent/": URI})
    assert builds.failures() == ["books/absent/index.html"]


@pytest.mark.parametrize("skipped", [False, True])
def test_identical_builds_pass_without_published_pages(builds: Builds, skipped: bool) -> None:
    builds.write(DUNE, PAGE)
    builds.publish({})
    assert builds.failures(*(["--publication-skipped"] if skipped else [])) == []


def test_a_skipped_publication_allows_no_links(builds: Builds) -> None:
    assert builds.failures("--publication-skipped") == [DUNE]


@pytest.mark.parametrize(
    ("published", "message"),
    [
        (None, "cannot read the publication map"),
        (["/books/dune/"], "is not a JSON object"),
        ({"/books/dune/": "https://example.com"}, "malformed URI"),
        ({"/books/dune/": f'{URI}"><script>'}, "malformed URI"),
        ({"/books/dune": URI}, "not a page path"),
        ({"/../before/books/dune/": URI}, "not a page path"),
    ],
)
def test_an_unusable_map_is_an_error(builds: Builds, published: object, message: str) -> None:
    if published is None:
        builds.map.unlink()
    else:
        builds.publish(published)
    result = builds.compare()
    assert result.returncode == 2
    assert message in result.stderr


def test_a_missing_build_is_an_error(builds: Builds) -> None:
    (builds.before / "index.html").unlink()
    result = builds.compare()
    assert result.returncode == 2
    assert "is not a built site" in result.stderr


class TestWorkflow:
    """Run the workflow's own save and compare commands on fixture builds.

    GitHub stops a job at the first failed step, so a failure in either one
    prevents the upload as long as the steps stay in this order.
    """

    STEPS = yaml.safe_load((REPO_ROOT / ".github/workflows/jekyll.yml").read_text())["jobs"][
        "build"
    ]["steps"]

    def step(self, name: str) -> dict:
        (step,) = [step for step in self.STEPS if step.get("name") == name]
        return step

    def execute(self, builds: Builds, published: object, skip: str) -> int:
        """Save the checked build, "publish" and rebuild, then compare."""
        checkout = builds.before.parent / "checkout"
        shutil.copytree(builds.before, checkout / "_site")
        (checkout / "_scripts").symlink_to(REPO_ROOT / "_scripts")
        (checkout / "_data").mkdir()
        runner_temp = builds.before.parent / "runner-temp"
        runner_temp.mkdir()
        env = {**os.environ, "RUNNER_TEMP": str(runner_temp), "SKIP_PUBLISH": skip}

        def run(name: str) -> int:
            command = ["bash", "-e", "-c", self.step(name)["run"]]
            return subprocess.run(command, cwd=checkout, env=env, check=False).returncode

        assert run("Save the checked build") == 0
        shutil.copytree(builds.after, checkout / "_site", dirs_exist_ok=True)
        if published is not None:
            (checkout / "_data" / "standard_site.json").write_text(json.dumps(published))
        return run("Compare with the checked build")

    # `skip` is empty on a push, where the dispatch input does not exist.
    @pytest.mark.parametrize("skip", ["", "false"])
    def test_published_links_are_accepted(self, builds: Builds, skip: str) -> None:
        assert self.execute(builds, {"/books/dune/": URI}, skip) == 0

    def test_an_unexpected_change_fails(self, builds: Builds) -> None:
        builds.write("feed.xml", "<feed>changed</feed>\n")
        assert self.execute(builds, {"/books/dune/": URI}, "") == 1

    @pytest.mark.parametrize(("skip", "status"), [("", 2), ("true", 0)])
    def test_only_a_skipped_publication_may_lack_a_map(
        self, builds: Builds, skip: str, status: int
    ) -> None:
        builds.write(DUNE, PAGE)
        assert self.execute(builds, None, skip) == status

    def test_steps_guard_the_records_and_the_upload(self) -> None:
        names = [step.get("name") for step in self.STEPS]
        order = [
            "Check built site",
            "Save the checked build",
            "Publish standard.site records",
            "Rebuild with document link tags",
            "Compare with the checked build",
            "Upload artifact",
        ]
        assert sorted(order, key=names.index) == order
        for name in order:
            assert not self.step(name).get("continue-on-error"), name
        # The packaging step drops .well-known/ without this.
        assert self.step("Upload artifact")["with"]["include-hidden-files"] is True
        # The comparison's own choice depends on the input that skips the publisher.
        env = self.step("Compare with the checked build")["env"]
        assert env["SKIP_PUBLISH"] == "${{ inputs.skip_publish }}"
