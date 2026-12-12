#!/usr/bin/env bash
# Run pytest on the repository's Python tests.
#
#   _bin/test_python.sh                  # every test
#   _bin/test_python.sh FILE... [ARG]    # named files, and pytest arguments
#
# Paths are relative to the root of the checkout. pytest exits nonzero when it
# collects no tests. An empty argument, for example from a search that matched
# nothing, is an error: pytest would run whatever the directory holds.
set -euo pipefail
cd "$(dirname "$0")/.."

named=false
for argument in "$@"; do
  if [ -z "$argument" ]; then
    echo "ERROR: a test selection is empty." >&2
    exit 2
  fi
  # A test can be named as FILE::test, so look at the part before "::".
  if [ -e "${argument%%::*}" ]; then named=true; fi
done
if [ "$named" = false ]; then
  set -- _scripts/tests .agents/skills/parse-book-notes/tests "$@"
fi
exec uv run --locked --project _scripts pytest "$@"
