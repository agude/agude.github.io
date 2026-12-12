#!/usr/bin/env bash
# Install _bin/pre-commit.sh as this repository's pre-commit hook.
#
# Git names the hooks directory: a linked worktree shares the main checkout's,
# and core.hooksPath can move it. A directory outside this repository is shared
# with other repositories, whose hook this one must not replace, so the script
# refuses to write there.
# Tests: _scripts/tests/test_install_hook.py.
set -euo pipefail

# Print a path with symbolic links resolved. Its last components may not
# exist yet.
canonical() {
  local path="$1" suffix=""
  while [[ ! -d "$path" ]]; do
    suffix="/$(basename "$path")$suffix"
    path="$(dirname "$path")"
  done
  printf '%s%s\n' "$(cd "$path" && pwd -P)" "$suffix"
}

top="$(canonical "$(git rev-parse --show-toplevel)")"
git_dir="$(canonical "$(git rev-parse --path-format=absolute --git-common-dir)")"
hooks_dir="$(canonical "$(git rev-parse --path-format=absolute --git-path hooks)")"

case "$hooks_dir/" in
  "$top/"* | "$git_dir/"*) ;;
  *)
    echo "ERROR: core.hooksPath puts hooks in $hooks_dir, outside this repository." >&2
    echo "Give this repository its own hooks directory, then try again:" >&2
    echo "  git config core.hooksPath '$git_dir/hooks'" >&2
    exit 1
    ;;
esac

mkdir -p "$hooks_dir"
cp "$top/_bin/pre-commit.sh" "$hooks_dir/pre-commit"
chmod +x "$hooks_dir/pre-commit"
echo "Pre-commit hook installed at $hooks_dir/pre-commit."
