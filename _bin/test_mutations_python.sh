#!/usr/bin/env bash
# Mutation-test the AT Protocol publisher (_scripts/src/blog/atproto/) with
# mutmut, then compare the survivors with the accepted ones in
# _scripts/tests/mutation_dispositions.yml.
#
#   _bin/test_mutations_python.sh
#   _bin/test_mutations_python.sh 'blog.atproto.publish.x_sync_documents*'
set -euo pipefail
cd "$(dirname "$0")/../_scripts"

# mutmut keeps a mutant's old result while its function's source is unchanged,
# even after the tests change, so stale results would be judged without this.
rm -rf mutants

# The publisher and the workflow tests find these from the mutants/ copy.
[ -L _config.yml ] || ln -s ../_config.yml _config.yml
[ -L .github ] || ln -s ../.github .github

ATPROTO_HYPOTHESIS_PROFILE=quick uv run --locked --group mutation mutmut run "$@"
uv run --locked --group mutation mutmut results --all true |
  uv run --locked --group mutation python ci/check_mutation_dispositions.py \
    --mutated-source mutants/src --dispositions tests/mutation_dispositions.yml
