"""Build the package, install the wheel elsewhere, and run its command.

The other tests import an editable install, which finds every file in the source
tree. This catches a module or dependency that only that tree provides.
"""

import os
import subprocess
from pathlib import Path

import pytest

from blog.books.stubs import TEMPLATE

PROJECT = Path(__file__).resolve().parents[1]


def run(*command, cwd: Path) -> str:
    environment = {
        name: value
        for name, value in os.environ.items()
        if name not in {"PYTHONPATH", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT"}
    }
    result = subprocess.run(command, cwd=cwd, env=environment, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result.stdout


@pytest.fixture(scope="module")
def installed(tmp_path_factory) -> Path:
    """Install the wheel with its locked dependencies; return the bin directory."""
    scratch = tmp_path_factory.mktemp("installed")
    requirements = scratch / "requirements.txt"
    environment = scratch / "environment"
    export = ("uv", "export", "--quiet", "--locked", "--no-dev", "--no-emit-project")
    run(*export, "--output-file", str(requirements), cwd=PROJECT)
    run("uv", "build", "--quiet", "--wheel", "--out-dir", str(scratch), cwd=PROJECT)
    run("uv", "venv", "--quiet", str(environment), cwd=scratch)
    (wheel,) = scratch.glob("*.whl")
    install = ("uv", "pip", "install", "--quiet", "--python", str(environment / "bin/python"))
    run(*install, "--requirements", str(requirements), cwd=scratch)
    run(*install, "--no-deps", str(wheel), cwd=scratch)
    return environment / "bin"


def test_the_installed_command_edits_a_review(installed, tmp_path):
    review = tmp_path / "a review.md"
    review.write_text("---\ntitle: T\n---\nText.\n", encoding="utf-8")

    # A Q-ID alone needs no request.
    command = ("book", "update", review.name, "--qid", "Q1", "--only", "wikidata_qid")
    run(str(installed / "blog"), *command, cwd=tmp_path)

    expected = "---\ntitle: T\nwikidata_qid: Q1\n---\nText.\n"
    assert review.read_text(encoding="utf-8") == expected


def test_the_installed_command_finds_the_site_by_its_root(installed, site, tmp_path):
    (site / "_books/a.md").write_text("---\nbook_authors: Jane Doe\n---\n", encoding="utf-8")
    run(str(installed / "blog"), "content", "pages", "--root", str(site), cwd=tmp_path)
    assert (site / "books/authors/jane_doe.md").exists()


def test_the_installed_command_creates_a_book(installed, site, tmp_path):
    template = PROJECT.parent / TEMPLATE
    (site / TEMPLATE).parent.mkdir()
    (site / TEMPLATE).write_text(template.read_text(encoding="utf-8"), encoding="utf-8")
    # Run the installed code in its own process, against the fixed Wikidata.
    script = tmp_path / "offline.py"
    script.write_text(
        f"import sys\nfrom types import SimpleNamespace\nsys.path.append({str(PROJECT / 'tests')!r})\n"
        "from wikidata_fake import BOOK_GRAPH, serve\nfrom blog.cli import main\n"
        "serve(SimpleNamespace(setattr=setattr), BOOK_GRAPH)\nsys.exit(main())\n"
    )
    options = ("--title", "A Novel", "--author", "X", "--qid", "Q1", "--author-qid", "Q2")
    command = ("book", "new", "--root", str(site), "--series", "S", *options)
    run(str(installed / "python"), str(script), *command, cwd=tmp_path)

    created = {str(path.relative_to(site)) for path in site.glob("*/**/*.md")}
    new = {"_books/a_novel.md", "books/authors/x.md", "books/series/s.md"}
    assert created == new | {TEMPLATE}
    assert "978-0-000-00000-0" in (site / "_books/a_novel.md").read_text(encoding="utf-8")


def test_the_installed_package_is_not_the_source_tree(installed, tmp_path):
    location = run(
        str(installed / "python"), "-c", "import blog; print(blog.__file__)", cwd=tmp_path
    )
    assert PROJECT not in Path(location.strip()).parents


def test_installed_calculator_opens_the_ranked_books(installed, site, tmp_path, monkeypatch):
    (site / "_books/one.md").write_text("---\ntitle: One Book\nrating: 4\n---\n")
    (site / "books").mkdir()
    (site / "books/by_rating.md").write_text("---\nranked_list:\n  # 4 Stars\n  - One Book\n---\n")
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.setenv("BROWSER", "echo %s")
    output = run(str(installed / "blog"), "ranking", "calculate", "--root", str(site), cwd=tmp_path)
    (page,) = tmp_path.glob("*.html")
    assert page.as_uri() in output
    assert "One Book" in page.read_text(encoding="utf-8")
