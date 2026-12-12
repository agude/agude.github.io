"""Tests for _bin/install_hook.sh, run in temporary Git repositories."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

BIN = Path(__file__).resolve().parents[2] / "_bin"


def run(*command: str, cwd: Path) -> subprocess.CompletedProcess:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(
        GIT_AUTHOR_NAME="Test",
        GIT_AUTHOR_EMAIL="test@example.com",
        GIT_COMMITTER_NAME="Test",
        GIT_COMMITTER_EMAIL="test@example.com",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_SYSTEM=os.devnull,
    )
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=False)


def install(checkout: Path) -> subprocess.CompletedProcess:
    return run("bash", "_bin/install_hook.sh", cwd=checkout)


def assert_installed(hook: Path) -> None:
    assert hook.read_bytes() == (BIN / "pre-commit.sh").read_bytes()
    assert os.access(hook, os.X_OK)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "_bin").mkdir(parents=True)
    for name in ("install_hook.sh", "pre-commit.sh"):
        shutil.copy(BIN / name, root / "_bin" / name)
    for command in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "initial"]):
        assert run("git", *command, cwd=root).returncode == 0
    return root


def test_creates_the_hooks_directory_and_replaces_an_old_copy(repo: Path) -> None:
    shutil.rmtree(repo / ".git" / "hooks", ignore_errors=True)
    assert install(repo).returncode == 0
    hook = repo / ".git" / "hooks" / "pre-commit"
    assert_installed(hook)

    hook.write_text("old copy\n")
    assert install(repo).returncode == 0
    assert_installed(hook)


def test_a_linked_worktree_installs_the_shared_hook(repo: Path, tmp_path: Path) -> None:
    worktree = tmp_path / "worktree"
    assert run("git", "worktree", "add", "-q", str(worktree), cwd=repo).returncode == 0

    result = install(worktree)

    assert result.returncode == 0, result.stderr
    assert_installed(repo / ".git" / "hooks" / "pre-commit")


def test_a_hooks_path_inside_the_repository_is_used(repo: Path) -> None:
    run("git", "config", "core.hooksPath", ".githooks", cwd=repo)

    assert install(repo).returncode == 0
    assert_installed(repo / ".githooks" / "pre-commit")


@pytest.mark.parametrize("through_symlink", [False, True])
def test_a_shared_hooks_directory_is_left_alone(
    repo: Path, tmp_path: Path, through_symlink: bool
) -> None:
    shared = tmp_path / "shared-hooks"
    shared.mkdir()
    (shared / "pre-commit").write_text("another project's hook\n")
    hooks_path = shared
    if through_symlink:
        hooks_path = repo / "hooks-link"
        hooks_path.symlink_to(shared)
    run("git", "config", "core.hooksPath", str(hooks_path), cwd=repo)

    result = install(repo)

    assert result.returncode == 1
    assert "outside this repository" in result.stderr
    assert (shared / "pre-commit").read_text() == "another project's hook\n"


def test_the_suggested_command_fixes_a_shared_hooks_path(repo: Path, tmp_path: Path) -> None:
    run("git", "config", "core.hooksPath", str(tmp_path / "absent"), cwd=repo)
    result = install(repo)
    assert result.returncode == 1
    assert not (tmp_path / "absent").exists()

    (suggestion,) = [line for line in result.stderr.splitlines() if "git config" in line]
    assert run("sh", "-c", suggestion, cwd=repo).returncode == 0
    assert install(repo).returncode == 0
    assert_installed(repo / ".git" / "hooks" / "pre-commit")
