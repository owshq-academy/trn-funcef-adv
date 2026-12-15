# Databricks notebook source
# MAGIC %md
# MAGIC # Day 1 · 1.1 The window
# MAGIC
# MAGIC **The question.** An analyst asks the retention agent: *"Why is participant 104233 likely to withdraw the balance?"*
# MAGIC
# MAGIC **Agent v0** works. It also loads everything into the context window: the instructions, a data dictionary
# MAGIC with sample rows, a glossary, 20 example queries, the full plan regulation, and 14 tools (12 of them it never needs).
# MAGIC
# MAGIC **Agent v1** carries a table index, the regulation's table of contents, and 3 tools. It fetches the rest when it needs it.
# MAGIC
# MAGIC We ask both the same question and read the bill: input tokens, model calls, latency, and the answer.

# COMMAND ----------

# MAGIC %pip install -q openai

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import os, sys
sys.path[:0] = [os.path.dirname(os.getcwd()), os.getcwd()]

import pandas as pd
from agent import config
from agent.runtime import enable_tracing
from agent.agent import RetentionAgent, Result, measure_budget
import day1_lib as D

enable_tracing()
print("Question:", D.HERO_QUESTION)

def ask(agent, saved_key):
    """Ask live. If the endpoint is slow or down, fall back to the 00_prep pre-run."""
    try:
        return agent.ask(D.HERO_QUESTION)
    except Exception as e:
        print(f"live call failed ({str(e)[:120]}); using the pre-run from 00_prep")
        d = D.load_json("hero.json")[saved_key]
        return Result(answer=d["answer"], input_tokens=d["input_tokens"], output_tokens=d["output_tokens"],
                      llm_calls=d["llm_calls"], latency_s=d["latency_s"], calls=d["calls"])

# COMMAND ----------

# MAGIC %md ## v0: everything in the window
# MAGIC Open the trace below the cell: the AGENT span, then each model call. Look at the input tokens of each call.

# COMMAND ----------

v0 = RetentionAgent("v0")
r0 = ask(v0, "v0")
print(r0.answer)
print()
print(r0.summary())

# COMMAND ----------

# MAGIC %md ### Where the v0 tokens go
# MAGIC Each part of the fixed context is measured with the model's own tokenizer (one 1-token call per part).
# MAGIC The fixed context is sent again on **every** model call of the run.

# COMMAND ----------

budget0 = pd.DataFrame(measure_budget(v0, r0))
display(budget0)

# COMMAND ----------

print("v0 tools:", [t.name for t in v0.tools])

# COMMAND ----------

# MAGIC %md ## v1: a budget for the window
# MAGIC - Instructions that say *what* to do, not everything that might help
# MAGIC - A table index (names and one line each), not a data dictionary with sample rows
# MAGIC - The regulation's table of contents; the agent reads one section by id when it needs it
# MAGIC - 3 tools, with outputs capped at 50 rows / 4,000 characters
# MAGIC
# MAGIC This is the whole v1 system prompt:

# COMMAND ----------

v1 = RetentionAgent("v1")
print(v1.system)
print()
print("v1 tools:", [t.name for t in v1.tools])

# COMMAND ----------

r1 = ask(v1, "v1")
print(r1.answer)
print()
print(r1.summary())

# COMMAND ----------

budget1 = pd.DataFrame(measure_budget(v1, r1))
display(budget1)

# COMMAND ----------

# MAGIC %md ## Side by side

# COMMAND ----------

def row(name, agent, r):
    return {"agent": name, "input tokens": r.input_tokens, "output tokens": r.output_tokens, "model calls": r.llm_calls,
            "tools available": len(agent.tools), "tool calls": len(r.tool_calls), "latency (s)": round(r.latency_s, 1),
            "fixed context per call": int(budget_fixed(agent))}

def budget_fixed(agent):
    b = budget0 if agent is v0 else budget1
    return b[~b.component.str.startswith(("fixed context x", "tool outputs", "TOTAL"))].tokens.sum()

cmp = pd.DataFrame([row("v0", v0, r0), row("v1", v1, r1)])
display(cmp)
print(f"v1 sends {r0.input_tokens / max(r1.input_tokens, 1):.1f}x fewer input tokens than v0 for the same question.")
