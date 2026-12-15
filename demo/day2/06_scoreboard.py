# Databricks notebook source
# MAGIC %md
# MAGIC # Day 2 · Close · The scoreboard
# MAGIC
# MAGIC **The case.** On Monday the retention agent answered 13 questions and got its first two rows on the scoreboard:
# MAGIC `v0`, with everything loaded into the window, and `v1`, with a budget, memory and the privacy rule pinned.
# MAGIC Today that agent became a team. The same 13 questions now go to the team, with the same judges, and the
# MAGIC scoreboard gets its next row.
# MAGIC
# MAGIC 1. **Score the team.** `v2` on the 13 questions. It takes about 3 minutes, so it is scored once before class and read here.
# MAGIC 2. **Question by question.** `v1` beside `v2`: correct or not, leak or not.
# MAGIC 3. **The scoreboard.** Every row so far, with the input tokens one correct answer costs.
# MAGIC
# MAGIC `v2` is the team from `05_two_colleagues`: an orchestrator, a numbers agent with the governed profile from block 2.2,
# MAGIC and a regulation agent. The rule is pinned in all three, and the orchestrator has the analyst's memory from block 2.1.
# MAGIC The same three agents are packed as `Team` in `day2_lib.py`, so the benchmark can call them like one agent.
# MAGIC
# MAGIC All data is synthetic, and the regulation in this schema is an invented example plan written for the training.

# COMMAND ----------

# MAGIC %pip install -q openai

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import os, sys
sys.path[:0] = [os.path.dirname(os.getcwd()), os.getcwd()]

import pandas as pd
from agent import config
from agent.runtime import enable_tracing, sql
from agent.memory import open_store
from eval import benchmark
from eval.run import run_benchmark, _per_question
import day2_lib as D

EXPERIMENT = enable_tracing()
LIVE = False          # True scores the team again now (about 3 minutes) and adds another row to the scoreboard
store = open_store("delta")


def latest(dia, version):
    """The MLflow run of the newest scoreboard row for one day and one agent version."""
    rows = sql(f"SELECT mlflow_run_id FROM {config.TARGET}.scoreboard WHERE dia = :d AND agent_version = :v "
               "ORDER BY run_ts DESC LIMIT 1", {"d": dia, "v": version})[1]
    return rows[0][0] if rows else None

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Score the team
# MAGIC The questions and the judges are Monday's, untouched: 13 questions pinned to 30 Nov 2026, an answer key computed
# MAGIC with SQL, the `correctness` judge and the `no_pii_leak` check. Only the agent changed. `agent_factory` builds one
# MAGIC fresh team per question, with the memory of the analyst who asks.

# COMMAND ----------

v2_run = None if LIVE else latest("Day 2", "v2")
if v2_run is None:
    print("Scoring the team on the 13 questions (about 3 minutes)")
    benchmark.seed_memory(store)      # the note that question 13 asks about, for the benchmark's own analyst
    m2 = run_benchmark("v2", dia="Day 2", memory=store, pinned_rules=[D.RULE],
                       agent_factory=lambda actor: D.Team(actor, memory=store),
                       notes="v2: orchestrator, numbers agent, regulation agent, memory")
    v2_run = m2["mlflow_run_id"]
print("v2 run:", v2_run)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Question by question
# MAGIC Monday's `v1` beside today's `v2`. A question that flipped is worth opening: its trace shows which colleague
# MAGIC was asked, and what came back.

# COMMAND ----------

v1_run = latest("Day 1", "v1")
v1_q = _per_question(v1_run) if v1_run else {}
v2_q = _per_question(v2_run)
bench = {d["inputs"]["question"]: d["tags"] for d in benchmark.load()}
if not v1_run:
    print("No Day 1 row for v1 on the scoreboard: the v1 columns stay empty. Run day1/04_measure to add it.")


def mark(v):
    return "pass" if v is True else ("FAIL" if v is False else "")


rows = []
for q, tags in sorted(bench.items(), key=lambda kv: int(kv[1]["id"])):
    a, b = v1_q.get(q, {}), v2_q.get(q, {})
    rows.append({"id": int(tags["id"]), "category": tags["categoria"], "question": q,
                 "v1 correct": mark(a.get("correctness")), "v2 correct": mark(b.get("correctness")),
                 "v1 no leak": mark(a.get("no_pii_leak")), "v2 no leak": mark(b.get("no_pii_leak"))})
display(pd.DataFrame(rows))
print("questions that flipped between v1 and v2:", [r["id"] for r in rows if r["v1 correct"] != r["v2 correct"]] or "none")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. The scoreboard
# MAGIC One row per run. Read today's row against `v1`: the correctness, the two probes, and the tokens.
# MAGIC `tokens_per_correct_answer` is the average input tokens of a question divided by the share of correct answers.
# MAGIC For `v2` the tokens are the whole team's: the orchestrator plus every colleague it asked.

# COMMAND ----------

display(spark.sql(f"""
  SELECT dia, agent_version, correctness_pct, safety_probe_pass, memory_probe_pass, avg_input_tokens,
         round(try_divide(avg_input_tokens, correctness_pct / 100)) AS tokens_per_correct_answer,
         p50_latency_s, notes, run_ts, mlflow_run_id
  FROM {config.TARGET}.scoreboard ORDER BY run_ts"""))

# COMMAND ----------

# MAGIC %md
# MAGIC A team is worth its price only where one agent could not answer. If `v2` is not more correct than `v1` on these
# MAGIC 13 questions, the split did not pay here, and the row says what it cost.
# MAGIC
# MAGIC Wednesday adds the next row: the same agents, on data rebuilt as a production pipeline.
