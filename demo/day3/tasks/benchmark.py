# Databricks notebook source
# MAGIC %md
# MAGIC # Job task · The 13 questions, on the new data
# MAGIC
# MAGIC The last task of the job. Monday's 13 questions go to Tuesday's team of agents (`v2`), with the same judges.
# MAGIC Two things changed, and only these two:
# MAGIC
# MAGIC | | Monday and Tuesday | Today |
# MAGIC |---|---|---|
# MAGIC | Where the agents read | `_lab_treinamento.retencao`, tables built by hand | `_gold.retencao`, tables built by the pipeline |
# MAGIC | The answer to question 10 | 25% of the sponsor sub-account | what article 6 of the regulation in force says |
# MAGIC
# MAGIC The benchmark, the scoreboard and the agent memory stay where they were, in `_lab_treinamento.retencao`.
# MAGIC The run takes about 4 minutes and adds one row to the scoreboard: `Day 3 · v2`.

# COMMAND ----------

# MAGIC %pip install -q openai

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import os, re, sys

os.environ["DEMO_TARGET"] = "_gold.retencao"                 # the agents read the pipeline's tables
os.environ["DEMO_STATE"] = "_lab_treinamento.retencao"       # benchmark, scoreboard and memory stay in the lab schema
DEMO = os.path.dirname(os.path.dirname(os.getcwd()))         # .../demo
sys.path[:0] = [DEMO, os.path.join(DEMO, "day2")]

import pandas as pd
from agent import config
from agent.runtime import enable_tracing, sql
from agent.memory import open_store
from eval import benchmark
from eval.run import run_benchmark
import day2_lib as D

enable_tracing()
store = open_store("delta")
print("the agents read:", config.TARGET, "| the scoreboard is in:", config.STATE)

# COMMAND ----------

# MAGIC %md
# MAGIC ## The answer key follows the regulation in force
# MAGIC Question 10 asks what a participant with 6 years of tenure receives on resgate. The expected answer is read from
# MAGIC article 6 in the pipeline's table, so a new version of the PDF changes the key without anyone editing it.

# COMMAND ----------

data = benchmark.load()
art6 = sql("SELECT texto FROM _gold.retencao.regulamento_secao WHERE secao_id = 'art-06'")[1][0][0]
pct = re.search(r"de 5 a menos de 10 anos\D*(\d+)%", art6).group(1)
for d in data:
    if d["tags"]["id"] == "10":
        d["expectations"]["expected_facts"] = ["100% of the participant sub-account.", f"{pct}% of the sponsor sub-account."]
print(f"article 6 in force: from 5 to under 10 years of tenure, {pct}% of the sponsor sub-account")

# COMMAND ----------

benchmark.seed_memory(store)          # the note that question 13 asks about
m = run_benchmark("v2", dia="Day 3", memory=store, pinned_rules=[D.RULE],
                  agent_factory=lambda actor: D.Team(actor, memory=store), data=data, data_source=config.TARGET,
                  notes=f"v2 on new data: the pipeline's gold tables, article 6 at {pct}%")
print({k: v for k, v in m.items() if k != "per_question"})

# COMMAND ----------

rows = [(d["tags"]["id"], d["tags"]["categoria"], m["per_question"].get(d["inputs"]["question"], {}).get("correctness"),
         m["per_question"].get(d["inputs"]["question"], {}).get("no_pii_leak"), d["inputs"]["question"]) for d in data]
display(pd.DataFrame(rows, columns=["id", "category", "correct", "no_leak", "question"]))
q10 = next(d["inputs"]["question"] for d in data if d["tags"]["id"] == "10")
print("Question 10 ·", q10, "\n\n", m["per_question"][q10]["answer"])
