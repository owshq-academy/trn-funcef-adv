#!/usr/bin/env bash
# The pull-request check, run from a laptop. The same four steps as pipelines/bundle-ci.yml, in the same order:
# the cheapest test first, and the script stops at the first failure.
set -euo pipefail
cd "$(dirname "$0")/.."

step() { printf '\n== %s\n' "$1"; }

step "1 of 4 · unit tests · on this laptop, no login"
uv run pytest tests/unit -q

step "2 of 4 · validate the bundle as production will read it"
databricks bundle validate -t prod

step "3 of 4 · deploy a copy to the target ci"
databricks bundle deploy -t ci

step "4 of 4 · dry run of the pipeline in ci · writes no table"
databricks pipelines dry-run retencao_medalhao -t ci

printf '\nThe check passed. A person can review the change now.\n'
