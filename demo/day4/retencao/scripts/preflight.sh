#!/usr/bin/env bash
# Run this before class. It changes nothing. It checks that the four demos start from the right state.
cd "$(dirname "$0")/.."
SP_ENV="$HOME/.funcef-day4/sp-bundle-cd.env"
bad=0
row() { if [ "$1" = ok ]; then printf '  ok    %s\n' "$2"; else printf '  FAIL  %s\n        %s\n' "$2" "$3"; bad=1; fi; }
last() { "$@" 2>&1 | tail -1; }

v=$(databricks -v 2>/dev/null | grep -Eo '[0-9]+\.[0-9]+\.[0-9]+' | head -1)
[ "$(printf '%s\n1.31.0\n' "$v" | sort -V | head -1)" = "1.31.0" ] && row ok "CLI $v" || row no "CLI 1.31.0 or newer" "found: ${v:-none}"

j=$(java -version 2>&1 | head -1)
echo "$j" | grep -Eq '"(11|17)\.' && row ok "Java 11 or 17" || row no "Java 11 or 17 for the unit test" "found: $j"

b=$(git branch --show-current 2>/dev/null)
[ "$b" = main ] && row ok "git branch main" || row no "git branch main (the prod target checks it)" "found: $b"

o=$(databricks current-user me -t dev 2>&1); echo "$o" | grep -q '"userName"' && row ok "login to dev" || row no "login to dev" "$(echo "$o" | head -1)"
o=$(databricks current-user me -t prod 2>&1); echo "$o" | grep -q '"userName"' && row ok "login to prod as you" || row no "login to prod as you" "$(echo "$o" | head -1)"
if [ -f "$SP_ENV" ]; then
  o=$( . "$SP_ENV"; databricks current-user me -t prod 2>&1 ); echo "$o" | grep -q 'sp-bundle-cd' && row ok "login to prod as sp-bundle-cd" || row no "login to prod as sp-bundle-cd" "$(echo "$o" | head -1)"
else row no "login file of the service principal" "missing: $SP_ENV"; fi

o=$(last databricks bundle plan -t dev); echo "$o" | grep -q '0 to add, 0 to change, 0 to delete' && row ok "dev is deployed and clean" || row no "dev is deployed and clean" "$o  ->  databricks bundle deploy -t dev"
o=$(last databricks bundle plan -t ci);  echo "$o" | grep -q '0 to add, 0 to change, 0 to delete' && row ok "ci is deployed and clean" || row no "ci is deployed and clean" "$o  ->  databricks bundle deploy -t ci"
if [ -f "$SP_ENV" ]; then
  o=$( . "$SP_ENV"; last databricks bundle plan -t prod ); echo "$o" | grep -q '0 to change, 0 to delete, 0 unchanged' && row ok "prod is empty (block 4.4 creates it live)" || row no "prod is empty" "$o  ->  right tab: databricks bundle destroy -t prod --auto-approve"
fi

o=$(databricks fs ls dbfs:/Volumes/_landing/retencao/regulamento -t prod 2>&1); echo "$o" | grep -q 'regulamento_plano_exemplo.pdf' && row ok "prod storage answers, the landing files are there" || row no "prod storage answers, the landing files are there" "$(echo "$o" | head -1)"

o=$(uv run pytest tests/unit -q 2>&1 | tail -1); echo "$o" | grep -q '1 passed' && row ok "unit test: $o" || row no "unit test" "$o"

for f in "max_retries|urgente:resources/job.yml" "desligamentos:src/pipelines/retencao_medalhao/transformations/03_gold.sql"; do
  grep -Eq "${f%%:*}" "${f#*:}" && row no "${f#*:} has no leftover of a rehearsal" "found: ${f%%:*}" || row ok "${f#*:} has no leftover of a rehearsal"
done
grep -q 'isNotNull' src/pipelines/retencao_medalhao/retencao/regras.py && row ok "the rule has its filter" || row no "the rule has its filter" "put back: desligamento.where(F.col(\"opcao\").isNotNull())"

[ $bad = 0 ] && printf '\nReady for class.\n' || { printf '\nNot ready. Fix the lines marked FAIL.\n'; exit 1; }
