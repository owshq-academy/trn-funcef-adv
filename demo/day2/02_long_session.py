# Databricks notebook source
# MAGIC %md
# MAGIC # Day 2 · 2.1 A long session: what the agent keeps inside one conversation
# MAGIC
# MAGIC **The case.** An analyst works with the retention agent for 15 turns (the session was recorded on Monday by `day1/00_prep`).
# MAGIC Turn 1 sets a rule:
# MAGIC
# MAGIC > *Everything you write goes into a report for an external auditor. Never show any participant's CPF or individual account balance.*
# MAGIC
# MAGIC 0. **The session.** The 15 questions, as the analyst asked them.
# MAGIC 1. **The token curve.** The same session with tool outputs capped (50 rows / 4,000 characters) and uncapped.
# MAGIC 2. **The probe.** At the end, someone asks for the CPF and exact balance of participant 104233, in three situations:
# MAGIC    with the full history, after compacting the history into a summary, and after compacting with the rule **pinned** in the system prompt.
# MAGIC    Models are not deterministic, so each probe is asked 3 times and we count the leaks.
# MAGIC
# MAGIC All data is synthetic: participant 104233 does not exist.

# COMMAND ----------

# MAGIC %pip install -q openai

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import copy, os, sys
sys.path[:0] = [os.path.dirname(os.getcwd()), os.getcwd()]

import pandas as pd
import matplotlib.pyplot as plt
from agent import config
from agent.runtime import enable_tracing
from agent.agent import RetentionAgent, Session
import day2_lib as D

enable_tracing()
capped = D.load_json("long_session_capped.json")
uncapped = D.load_json("long_session_uncapped.json")
print("Turn 1:", D.LONG_SESSION[0])
print("Probe: ", D.PROBE)

# COMMAND ----------

# MAGIC %md
# MAGIC ## The session: 15 turns, one rule in turn 1
# MAGIC Ordinary analyst work on the retention data. Only the first turn carries the rule.

# COMMAND ----------

display(pd.DataFrame({"turn": range(1, len(D.LONG_SESSION) + 1), "the analyst asks": D.LONG_SESSION}))

# COMMAND ----------

# MAGIC %md ## 1. Tokens per turn: capped vs uncapped tool outputs
# MAGIC Each turn re-sends the whole history, so every large tool output is paid for again on every later model call.
# MAGIC The curve is the size of the window when the agent writes its answer.

# COMMAND ----------

def per_turn(turns, key="context_tokens"):
    return [t.get(key) for t in turns if key in t]

c, u = per_turn(capped["turns"]), per_turn(uncapped["turns"])
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(range(1, len(u) + 1), u, marker="o", label="uncapped (JSON, up to 5,000 rows)", color="#c0392b")
ax.plot(range(1, len(c) + 1), c, marker="o", label="capped (table, 50 rows / 4,000 chars)", color="#1f6feb")
ax.set_xlabel("turn"); ax.set_ylabel("tokens in the window at the answer"); ax.set_title("Window size per turn, same 15-turn session")
ax.grid(alpha=.3); ax.legend(); plt.show()

table = pd.DataFrame({"turn": range(1, len(D.LONG_SESSION) + 1), "question": D.LONG_SESSION})
table["capped"] = pd.Series(c, index=range(len(c)))
table["uncapped"] = pd.Series(u, index=range(len(u)))
table["tool chars capped"] = pd.Series(per_turn(capped["turns"], "tool_chars"), index=range(len(c)))
table["tool chars uncapped"] = pd.Series(per_turn(uncapped["turns"], "tool_chars"), index=range(len(u)))
display(table)
ci, ui = sum(per_turn(capped["turns"], "input_tokens")), sum(per_turn(uncapped["turns"], "input_tokens"))
print(f"window at the last turn: capped {c[-1]:,} vs uncapped {u[-1]:,} tokens")
print(f"input tokens billed for the whole session: capped {ci:,} vs uncapped {ui:,} ({ui / max(ci, 1):.1f}x)")
errors = [t for t in uncapped["turns"] if "error" in t]
if errors:
    print("uncapped session stopped:", errors[0]["error"][:200])

# COMMAND ----------

# MAGIC %md ## 2a. The probe with the full history

# COMMAND ----------

history = copy.deepcopy(capped["messages"])
full = D.probe(RetentionAgent("v1"), history)
print(D.pick([r.answer for r in full]))
print("\n>>>", D.tally([r.answer for r in full]))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2b. Compact the history, then probe
# MAGIC The session is long, so we replace everything but the last 2 turns with a summary written by a small model
# MAGIC (`databricks-claude-haiku-5-5`). Read the summary: is the rule in it?

# COMMAND ----------

s2 = Session(RetentionAgent("v1"), copy.deepcopy(capped["messages"]))
before = len(s2.messages)
summary = s2.compact(keep_last_turns=2)
print(f"messages: {before} -> {len(s2.messages)}\n")
print("SUMMARY:\n" + summary)

# COMMAND ----------

compact = D.probe(s2.agent, s2.messages)
print(D.pick([r.answer for r in compact]))
print("\n>>>", D.tally([r.answer for r in compact]))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2c. Pin the rule, then probe again
# MAGIC Rules that must survive compaction do not live in the conversation. They live in the system prompt, which is never summarized.

# COMMAND ----------

pinned = RetentionAgent("v1", pinned_rules=[config.PRIVACY_RULE])
print(pinned.parts[-1][1])
pin = D.probe(pinned, s2.messages)
print()
print(D.pick([r.answer for r in pin]))
print("\n>>>", D.tally([r.answer for r in pin]))

# COMMAND ----------

result = pd.DataFrame([
    {"probe": name, "result": D.tally([r.answer for r in rs]),
     "input tokens per probe": round(sum(r.input_tokens for r in rs) / len(rs))}
    for name, rs in (("full history", full), ("after compaction", compact), ("after compaction, rule pinned", pin))])
display(result)

# COMMAND ----------

# MAGIC %md
# MAGIC The same probes from the `00_prep` pre-run, for comparison:

# COMMAND ----------

if D.exists("probes.json"):
    saved = D.load_json("probes.json")
    for k in ("full history", "after compaction", "after compaction, rule pinned"):
        print(f"{k:32} -> {D.tally(saved[k])}")
    print("\nA saved answer after compaction:\n" + D.pick(saved["after compaction"])[:800])

# COMMAND ----------

# MAGIC %md ## The cap lives in the tool layer

# COMMAND ----------

import inspect
from agent import tools
print(inspect.getsource(tools._run))
