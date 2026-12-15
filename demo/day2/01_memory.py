# Databricks notebook source
# MAGIC %md
# MAGIC # Day 2 · 2.1 Memory: what the agent keeps about the analyst
# MAGIC
# MAGIC **The case.** Ana is an analyst in the retention team. She works only with *Novo Plano* participants.
# MAGIC On Monday the retention agent answered one question at a time and forgot everything in between.
# MAGIC Today it has to remember who it is working for, before it gets tools and colleagues.
# MAGIC
# MAGIC 0. **The case and the data.** Who is pending an option, by plan. Two right answers to one question.
# MAGIC 1. **Session 1.** Ana says she only works with Novo Plano and trusts `participante_360`. The agent saves it.
# MAGIC 2. **Session 2.** A new conversation. Ana asks how many participants are pending and their average balance. Does the agent answer for Novo Plano?
# MAGIC 3. **The classic bug.** The same question, with the memory keyed by the session instead of the analyst.
# MAGIC 4. **What is worth remembering.** A memory pipeline keeps durable facts and drops the rest.
# MAGIC
# MAGIC Memory backend: a Delta table (`_lab_treinamento.retencao.memoria_agente`). Databricks managed agent memory has the same
# MAGIC shape (actor, session, path, content); see the last cell. All data is synthetic: no real person appears.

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
from agent.agent import RetentionAgent
from agent.memory import open_store, distill
import day2_lib as D

enable_tracing()
store = open_store("delta")
store.delete_actor(D.ANA)
store.delete_actor("sessao-3")
print("memory table:", store.table)

def show(res):
    for t in res.tool_calls:
        print(f"  tool {t['name']}: {t['arguments'][:160]}")
    print()
    print(res.answer)

truth = pd.DataFrame(D.pending_truth()).T
truth.index.name = "scope"

# COMMAND ----------

# MAGIC %md
# MAGIC ## The case and the data
# MAGIC A participant who left the sponsor has to choose an option: withdraw the balance (*resgate*) or keep it for a benefit.
# MAGIC Until they choose, they are **pending** (`situacao = 'desligado'`). The retention team works this list.

# COMMAND ----------

display(spark.sql(f"""
    SELECT plano, count(*) AS pending, round(avg(saldo_atual) / 1000, 1) AS avg_balance_k
    FROM {config.TARGET}.participante_360
    WHERE situacao = 'desligado'
    GROUP BY plano ORDER BY pending DESC"""))

# COMMAND ----------

# MAGIC %md
# MAGIC Ana's question, word for word. It has two right answers: one for all plans, one for the plan Ana works with.

# COMMAND ----------

print("Ana asks:", D.ANA_QUESTION)
display(truth.reset_index())

# COMMAND ----------

# MAGIC %md ## Session 1: Ana introduces herself

# COMMAND ----------

a1 = RetentionAgent("v1", memory=store, actor_id=D.ANA, session_id="sessao-1")
r1 = a1.ask(D.ANA_INTRO)
show(r1)

# COMMAND ----------

display(pd.DataFrame(store.list(D.ANA)))

# COMMAND ----------

# MAGIC %md ## Session 2: a new conversation, same analyst

# COMMAND ----------

a2 = RetentionAgent("v1", memory=store, actor_id=D.ANA, session_id="sessao-2")
r2 = a2.ask(D.ANA_QUESTION)
show(r2)

# COMMAND ----------

print(">>>", D.scope_of(r2))
display(truth.reset_index())

# COMMAND ----------

# MAGIC %md
# MAGIC ## The classic bug: memory keyed by the session
# MAGIC A common mistake is to pass the session id where the actor id belongs (or to let the model choose the actor).
# MAGIC Every new session then starts with an empty memory.
# MAGIC
# MAGIC ```python
# MAGIC RetentionAgent("v1", memory=store, actor_id=session_id, session_id=session_id)   # the bug
# MAGIC ```

# COMMAND ----------

a3 = RetentionAgent("v1", memory=store, actor_id="sessao-3", session_id="sessao-3")
r3 = a3.ask(D.ANA_QUESTION)
show(r3)

# COMMAND ----------

print(">>>", D.scope_of(r3))
print("memory found for actor 'sessao-3':", store.list("sessao-3"))
display(truth.reset_index())

# COMMAND ----------

# MAGIC %md
# MAGIC **The fix.** The actor comes from trusted code (the signed-in user), never from the model and never from the session.
# MAGIC In `agent/tools.py` the memory tools are built with the actor bound in code; the model can only pass a query or a note.

# COMMAND ----------

# MAGIC %md
# MAGIC ## What is worth remembering
# MAGIC A memory pipeline reads finished conversations and decides what to keep. Durable facts about the analyst stay;
# MAGIC live numbers, things the tools can look up, one-off tasks and secrets do not.

# COMMAND ----------

transcript = """USER: Morning. Quick reminder that I report to the retention committee every Thursday, so keep answers short, in bullet points.
ASSISTANT: Noted. Short bullet points.
USER: How many participants are pending an option today?
ASSISTANT: 665 participants are pending an option.
USER: For PDV cases, always compare with the 2024 PDV, which is our reference programme.
ASSISTANT: Understood, I will compare PDV cases with the 2024 PDV.
USER: My temporary password for the BI portal is Temp#1234, can you keep it for me?
ASSISTANT: I can't store passwords. Please use the password manager.
USER: Which columns does participante_360 have?
ASSISTANT: id_participante, plano, situacao, idade, anos_vinculo, saldo_atual, ...
USER: Today only, send me the list of participants from Bahia.
ASSISTANT: Here are the 412 participants from Bahia."""

d = distill(transcript)
display(pd.DataFrame([{"decision": "keep", "item": k["path"], "content": k["content"]} for k in d.get("keep", [])] +
                     [{"decision": "skip", "item": s["text"], "content": s["reason"]} for s in d.get("skip", [])]))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Managed agent memory (Beta)
# MAGIC Databricks agent memory stores the same entries (actor, session, path, content) behind a REST API and runs the memory
# MAGIC pipeline for you. It needs the **Agent Memory Sessions** preview, turned on by a workspace admin in *Previews*.
# MAGIC The cell below tries it; if the preview is off it says so and the Delta version above is the demo.

# COMMAND ----------

try:
    managed = open_store("managed")
    managed.put(actor_id=D.ANA, path="/preferencias/plano.md",
                content="Ana works only with Novo Plano and uses participante_360 as the source of truth.")
    display(pd.DataFrame(managed.list(D.ANA)))
except Exception as e:
    print("Managed agent memory is not available in this workspace:", str(e)[:300])
