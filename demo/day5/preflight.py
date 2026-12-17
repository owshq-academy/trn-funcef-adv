#!/usr/bin/env python3
"""Run this before class. It changes nothing. It checks that the four demos start from the right state."""
import datetime as dt
import json
import pathlib
import subprocess
import sys
import tempfile

PROFILE, WAREHOUSE = "development", "2991efb811d1a9b8"
HERE = pathlib.Path(__file__).parent
NOTEBOOKS = "/Workspace/Users/{}/funcef-adv-demo/demo/day5"
FAST, STANDARD = "96375855-a2ef-4a44-b483-61d3ddd91b51", "659d5aaf-e825-4211-8563-64326cc5c9be"
bad = False


def row(state, text, help=""):
    global bad
    bad |= state == "FAIL"
    print(f"  {state:<5} {text}" + (f"\n        {help}" if help and state != "ok" else ""))


def cli(*args):
    r = subprocess.run(["databricks", *args, "--profile", PROFILE], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def api(method, path, body=None):
    out = cli("api", method, path, *(["--json", json.dumps(body)] if body else []))
    return json.loads(out) if out and out.strip() else {}


def sql(text):
    r = api("post", "/api/2.0/sql/statements", {"warehouse_id": WAREHOUSE, "statement": text, "wait_timeout": "50s"})
    return (r.get("result", {}).get("data_array") or []) if r.get("status", {}).get("state") == "SUCCEEDED" else None


me = json.loads(cli("current-user", "me", "-o", "json") or "{}").get("userName")
row("ok" if me else "FAIL", "login to the prod workspace as you", "databricks auth login --profile development")
if not me:
    sys.exit("\nNot ready. Log in first.")

print("\nBlock 5.1")
policies, tags = sql("SHOW POLICIES ON CATALOG _gold"), sql("SELECT 1 FROM _gold.information_schema.column_tags WHERE schema_name = 'retencao'")
row("ok" if policies == [] and tags == [] else "FAIL", "no policy and no tag yet", "open 00_reset, Run all")
line = sql("SELECT cpf, saldo_atual FROM _gold.retencao.participante_360 WHERE id_participante = 104233")
row("ok" if line == [["453.593.837-71", "45834.32"]] else "FAIL", "the row of participant 104233", f"found: {line}")
group = sql("SELECT is_account_group_member('retencao_analistas')")
row("ok" if group == [["true"]] else "FAIL", "you are in the group retencao_analistas", "Settings > Identity and access > Groups")
secrets = api("get", "/api/2.0/secrets/list?scope=retencao-dia5").get("secrets", [])
row("ok" if any(s["key"] == "colega_secret" for s in secrets) else "FAIL", "the login of colega-sem-acesso is stored")

print("\nBlock 5.2")
jobs = {j["settings"]["name"]: j["job_id"] for n in ("retencao_diario", "carga_contribuicao", "hang_job")
        for j in api("get", f"/api/2.2/jobs/list?name={n}").get("jobs", [])}
row("ok" if len(jobs) == 3 else "FAIL", "the three jobs exist", f"found: {sorted(jobs)}")
age = sql("SELECT timestampdiff(MINUTE, max(timestamp), now()), count(*) FROM (DESCRIBE HISTORY _silver.retencao.contribuicao_diaria) WHERE operationMetrics.numOutputRows > 0")
minutes, loads = (int(x) for x in age[0]) if age else (0, 0)
row("ok" if minutes > 30 else "wait", f"the small load is {'late, as slide 27 needs' if minutes > 30 else 'still on time'}: {loads} loads, the last one {minutes} minutes ago", "slide 27 needs it late. The last file of the night comes at 06:45")
monitor = sql("SELECT status FROM system.data_quality_monitoring.table_results WHERE catalog_name = '_silver' AND schema_name = 'retencao' AND table_name = 'contribuicao_diaria' ORDER BY event_time DESC LIMIT 1")
row("ok" if monitor else "FAIL", f"the monitor has a result: {monitor[0][0] if monitor else 'none'}")
row("ok" if sql("SELECT idade FROM _gold.retencao.perfil_participante(104233)") else "FAIL", "the function of the agent answers", "open 00_reset, Run all")

print("\nBlock 5.3")
found = {r[0]: r[1] for r in sql(f"SELECT usage_metadata.dlt_update_id, round(sum(usage_quantity), 3) FROM system.billing.usage WHERE usage_date >= DATE'2026-12-17' AND billing_origin_product = 'DLT' AND usage_metadata.dlt_update_id IN ('{FAST}', '{STANDARD}') GROUP BY 1") or []}
row("ok" if len(found) == 2 else "wait", f"the bill has the two runs: fast {found.get(FAST, '-')} DBU, standard {found.get(STANDARD, '-')} DBU", "new lines can need 12 hours. Without them, step 3 shows only the seconds")
price = sql("SELECT count(*), count(cost_per_answer_usd) FROM _gold.retencao.scoreboard")
row("ok" if price == [["4", "0"]] else "FAIL", "the scoreboard has 4 lines and no price yet", "open 00_reset, Run all")

print("\nBlock 5.4")
active = api("get", f"/api/2.2/jobs/runs/list?job_id={jobs.get('hang_job', 0)}&active_only=true").get("runs", [])
row("ok" if not active else "FAIL", "hang_job is not running")
row("ok" if not (HERE / "folha_mensal").exists() else "FAIL", "no project folha_mensal from a rehearsal", "rm -r demo/day5/folha_mensal")
with tempfile.TemporaryDirectory() as tmp:
    answers = pathlib.Path(tmp) / "answers.json"
    answers.write_text(json.dumps({"project_name": "Folha Mensal", "owner_email": "folha@example.com"}))
    r = subprocess.run(["databricks", "bundle", "init", str(HERE / "padrao"), "--config-file", str(answers), "--output-dir", tmp, "--profile", PROFILE], capture_output=True, text=True)
    row("ok" if "Use small letters, numbers and _" in r.stderr else "FAIL", "the template refuses the name Folha Mensal", r.stderr[:200])

print("\nNotebooks")
there = {o["path"].rsplit("/", 1)[-1] for o in json.loads(cli("workspace", "list", NOTEBOOKS.format(me), "-o", "json") or "[]")}
missing = {"00_reset", "01_protect", "02_watch", "03_pay"} - there
row("ok" if not missing else "FAIL", "the four notebooks are in the workspace", f"missing: {sorted(missing)}")

print("\nNot ready. Fix the lines marked FAIL." if bad else f"\nReady for class. Checked at {dt.datetime.now():%H:%M}.")
sys.exit(bad)
