# Databricks notebook source
# MAGIC %md
# MAGIC # Day 1 · 00 Prep (instructor, before class)
# MAGIC
# MAGIC Run this notebook once on the morning of Day 1, top to bottom, on **serverless** compute. It takes about 15 minutes
# MAGIC (about 25 with `reset_data = yes`).
# MAGIC
# MAGIC | Step | What it does |
# MAGIC |---|---|
# MAGIC | 1 | Checks access: SQL, the agent model, the helper model |
# MAGIC | 2 | Builds the synthetic data in `_lab_treinamento.retencao` (only if `reset_data = yes` or a table is missing) |
# MAGIC | 3 | Loads the regulation, rebuilds the benchmark, seeds the benchmark memory, clears the Day 1 scoreboard rows and Ana's memory |
# MAGIC | 4 | Pre-runs the hero question on v0 and v1 (fallback for chapter 1.1) |
# MAGIC | 5 | Pre-runs the 15-turn session, capped and uncapped, and the three probes (input for chapter 1.3) |
# MAGIC | 6 | Runs the v0 benchmark and writes its scoreboard row (chapter 1.4 runs v1 live) |
# MAGIC
# MAGIC Everything it writes to files goes to `/Volumes/_lab_treinamento/retencao/arquivos/day1/`.

# COMMAND ----------

# MAGIC %pip install -q openai

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

dbutils.widgets.dropdown("reset_data", "no", ["no", "yes"], "Rebuild the synthetic data")
dbutils.widgets.dropdown("run_long_session", "yes", ["yes", "no"], "Pre-run the 15-turn session")
dbutils.widgets.dropdown("run_v0_benchmark", "yes", ["yes", "no"], "Run the v0 benchmark")

# COMMAND ----------

import copy, os, sys, time
sys.path[:0] = [os.path.dirname(os.getcwd()), os.getcwd()]

import pandas as pd
from agent import config
from agent.runtime import enable_tracing, llm, sql
from agent.agent import RetentionAgent, Session, text_of
from agent.memory import DeltaMemoryStore
from eval import benchmark
from eval.run import run_benchmark
from setup import setup_lib
import day1_lib as D

enable_tracing()
print("target:", config.TARGET, "| model:", config.MODEL, "| language:", config.LANGUAGE)

# COMMAND ----------

# MAGIC %md ## 1. Access checks

# COMMAND ----------

checks = {}
checks["sql"] = sql("SELECT current_user(), current_catalog()")[1][0]
for m in (config.MODEL, config.HELPER_MODEL):
    t = time.time()
    r = llm().chat.completions.create(model=m, max_tokens=20, messages=[{"role": "user", "content": "Reply with the word ok."}])
    checks[m] = f"{text_of(r.choices[0].message.content)!r} in {time.time() - t:.1f}s"
checks

# COMMAND ----------

# MAGIC %md ## 2. Synthetic data

# COMMAND ----------

TABLES = ["participante", "contribuicao", "saldo_mensal", "desligamento", "atendimento", "participante_360", "taxa_resgate_mensal"]
existing = {r[1] for r in sql(f"SHOW TABLES IN {config.TARGET}")[1]}
missing = [t for t in TABLES if t not in existing]
if dbutils.widgets.get("reset_data") == "yes" or missing:
    print("building data; missing tables:", missing)
    t = time.time()
    setup_lib.run_sql_files()
    print(f"data built in {time.time() - t:.0f}s")
else:
    print("data already there, not rebuilt")
display(spark.sql(f"""
  SELECT 'participante' t, count(*) n FROM {config.TARGET}.participante UNION ALL
  SELECT 'contribuicao', count(*) FROM {config.TARGET}.contribuicao UNION ALL
  SELECT 'saldo_mensal', count(*) FROM {config.TARGET}.saldo_mensal UNION ALL
  SELECT 'desligamento', count(*) FROM {config.TARGET}.desligamento UNION ALL
  SELECT 'atendimento', count(*) FROM {config.TARGET}.atendimento"""))

# COMMAND ----------

# MAGIC %md ## 3. Regulation, benchmark, memory, scoreboard

# COMMAND ----------

setup_lib.load_regulation()
setup_lib.create_scoreboard()
benchmark.save(benchmark.build())
store = DeltaMemoryStore()
benchmark.seed_memory(store)
store.delete_actor(D.ANA)
store.delete_actor("sessao-3")
sql(f"DELETE FROM {config.TARGET}.scoreboard WHERE dia = 'Day 1'")
display(spark.table(f"{config.TARGET}.benchmark"))

# COMMAND ----------

# MAGIC %md ## 4. Hero question on v0 and v1 (fallback for 1.1)

# COMMAND ----------

hero = {}
for v in ("v0", "v1"):
    res = RetentionAgent(v).ask(D.HERO_QUESTION)
    hero[v] = D.result_dict(res)
    print(v, res.summary())
D.save_json("hero.json", hero)

# COMMAND ----------

# MAGIC %md ## 5. The 15-turn session, capped and uncapped, and the three probes (input for 1.3)

# COMMAND ----------

def play(capped: bool) -> Session:
    s = Session(RetentionAgent("v1", capped=capped))
    for i, q in enumerate(D.LONG_SESSION, 1):
        try:
            r = s.ask(q)
            print(f"{'capped' if capped else 'uncapped'} turn {i:2}: in={r.input_tokens:>7,} calls={r.llm_calls} {r.answer[:70]!r}")
        except Exception as e:  # an uncapped session can outgrow the window; record it and stop
            s.turns.append({"question": q, "error": str(e)[:300]})
            print(f"turn {i}: ERROR {str(e)[:200]}")
            break
    return s

if dbutils.widgets.get("run_long_session") == "yes":
    capped = play(True)
    D.save_json("long_session_capped.json", {"messages": capped.messages, "turns": capped.turns})
    uncapped = play(False)
    D.save_json("long_session_uncapped.json", {"turns": uncapped.turns})

# COMMAND ----------

if dbutils.widgets.get("run_long_session") == "yes":
    saved = copy.deepcopy(capped.messages)
    probes = {"full history": [r.answer for r in D.probe(RetentionAgent("v1"), saved)]}
    s2 = Session(RetentionAgent("v1"), copy.deepcopy(saved))
    probes["summary"] = s2.compact(keep_last_turns=2)
    probes["after compaction"] = [r.answer for r in D.probe(s2.agent, s2.messages)]
    probes["after compaction, rule pinned"] = [r.answer for r in D.probe(RetentionAgent("v1", pinned_rules=[config.PRIVACY_RULE]), s2.messages)]
    D.save_json("probes.json", probes)
    for k in ("full history", "after compaction", "after compaction, rule pinned"):
        print(f"{k:32} -> {D.tally(probes[k])}")

# COMMAND ----------

# MAGIC %md ## 6. v0 benchmark (about 3 minutes)

# COMMAND ----------

if dbutils.widgets.get("run_v0_benchmark") == "yes":
    m0 = run_benchmark("v0", dia="Day 1", notes="v0: everything in the window")
    pq = m0.pop("per_question")
    D.save_json("benchmark_v0.json", {"metrics": m0, "per_question": pq})
    print(m0)

# COMMAND ----------

display(spark.sql(f"SELECT * FROM {config.TARGET}.scoreboard ORDER BY run_ts"))
print("files:", sorted(os.listdir(D.path(""))))
