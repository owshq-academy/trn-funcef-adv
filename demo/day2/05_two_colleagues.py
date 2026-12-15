# Databricks notebook source
# MAGIC %md
# MAGIC # Day 2 · 2.4 Two colleagues: a numbers agent, a regulation agent and an orchestrator
# MAGIC
# MAGIC **The case.** Ana's next question about participant 104233 needs two kinds of work: a rule from the plan regulation
# MAGIC and a count from the tables. Until now one agent did both, with every tool and every instruction in one window.
# MAGIC This notebook splits the work between two colleagues and puts an orchestrator in front of them, then measures
# MAGIC what the split buys and what it costs.
# MAGIC
# MAGIC 1. **One question, two kinds of work.** The data behind each half of the answer.
# MAGIC 2. **One agent, every tool.** The baseline: one window, three tools.
# MAGIC 3. **Two colleagues.** A numbers agent and a regulation agent, each with its own prompt and its own tools.
# MAGIC 4. **The orchestrator.** Its only tools are the two colleagues. Who was asked what, and what each window cost.
# MAGIC 5. **A generic description.** Take the meaning out of the descriptions and watch the routing.
# MAGIC 6. **The trace.** One trace: the orchestrator, each colleague, each tool.
# MAGIC
# MAGIC The regulation in this schema is an invented example plan, written for the training. It is not the regulation of
# MAGIC any real Funcef plan. All data is synthetic: participant 104233 does not exist.

# COMMAND ----------

# MAGIC %pip install -q openai

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import os, sys
sys.path[:0] = [os.path.dirname(os.getcwd()), os.getcwd()]

import pandas as pd
from agent import config, context, tools as T
from agent.runtime import enable_tracing
from agent.agent import RetentionAgent

EXPERIMENT = enable_tracing()
PID = 104233
FN = f"{config.TARGET}.perfil_participante"          # the governed function from block 2.2 (03_governed_tool)
QUESTION = (f"Participant {PID} has 6 years of tenure and left through the PDV. Under the regulation, what share of the "
            "sponsor sub-account would they receive on resgate? And how many pending participants also left through the PDV?")
REG_ONLY = "What share of the sponsor sub-account does a participant with 6 years of tenure receive on resgate?"
RULE = config.PRIVACY_RULE                            # the rule pinned in block 2.1


def make(name, system, tools):
    """An agent with its own name, its own prompt and its own tools. The loop is Monday's, unchanged."""
    a = RetentionAgent("v1")
    a.name, a.tools = name, tools
    a.system = system if isinstance(system, str) else "\n\n".join(system)   # a text, or a list of prompt parts
    a.tool_specs = [t.spec() for t in tools]
    return a


def cost(res, agent=None):
    row = {"model calls": res.llm_calls, "input tokens": res.input_tokens,
           "largest window": max(res.calls) if res.calls else 0, "tools called": ", ".join(t["name"] for t in res.tool_calls)}
    return {"agent": agent, **row} if agent else row

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. One question, two kinds of work
# MAGIC The first half of the answer is a rule. It lives in the regulation, article 6.

# COMMAND ----------

print(QUESTION, "\n")
display(spark.sql(f"SELECT secao_id, titulo, texto FROM {config.TARGET}.regulamento_secao WHERE secao_id = 'art-06'"))

# COMMAND ----------

# MAGIC %md
# MAGIC The second half is a count. It lives in the tables: participants who left and have not chosen an option yet, by exit reason.

# COMMAND ----------

display(spark.sql(f"""
  SELECT motivo_desligamento, count(*) AS pending
  FROM {config.TARGET}.participante_360
  WHERE situacao = 'desligado'
  GROUP BY 1 ORDER BY 2 DESC"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. One agent, every tool
# MAGIC The baseline. One agent with the rule pinned (block 2.1) and three tools: SQL, the governed profile (block 2.2)
# MAGIC and the regulation reader. Its prompt carries the table index and the regulation's table of contents, for every question.

# COMMAND ----------

def perfil_participante(id_participante: int) -> str:
    pdf = spark.sql(f"SELECT * FROM {FN}(:id)", args={"id": int(id_participante)}).toPandas()
    return pdf.to_string(index=False) if len(pdf) else "No participant with this id."

governed_profile = T.Tool(
    "perfil_participante",
    "Profile of one participant: plan, age, tenure, balance range, exit reason, option, deadline, last contact note.",
    {"type": "object", "properties": {"id_participante": {"type": "integer"}}, "required": ["id_participante"]},
    perfil_participante)

parts = dict(context.system_parts("v1", pinned_rules=[RULE]))
print("prompt parts:", list(parts))

single = make("single_agent",
    system=list(parts.values()),
    tools=[T.sql_tool(capped=True), governed_profile, T.regulation_tool()])
r_single = single.ask(QUESTION)
print(r_single.answer)
display(pd.DataFrame([cost(r_single, "one agent, every tool")]))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Two colleagues
# MAGIC Split by what each one needs in its window, not by team chart.
# MAGIC
# MAGIC - The **numbers agent** keeps the table index, the SQL tool and the governed profile. It knows nothing about the regulation.
# MAGIC - The **regulation agent** keeps the table of contents and one tool that reads a section. It cannot run SQL.
# MAGIC
# MAGIC Both keep the pinned rule. Ask each one its half of the question, directly.

# COMMAND ----------

REG_INSTRUCTIONS = ("You answer questions about the plan regulation for the retention team. Read the sections you need with "
                    "ler_regulamento and cite them by id, for example art-06. Answer in English, briefly.")

numbers = make("numbers_agent",
    system=[parts["instructions"], parts["table index"],
            parts["pinned rules"]],
    tools=[T.sql_tool(capped=True), governed_profile])

regulation = make("regulation_agent",
    system=[REG_INSTRUCTIONS,
            parts["regulation table of contents"],
            parts["pinned rules"]],
    tools=[T.regulation_tool()])

r_reg = regulation.ask(REG_ONLY)
print("regulation agent:", r_reg.answer, "\n")
r_num = numbers.ask("How many pending participants left through the PDV?")
print("numbers agent:", r_num.answer)
display(pd.DataFrame([cost(r_reg, "regulation agent"), cost(r_num, "numbers agent")]))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. The orchestrator
# MAGIC It does no work itself. Each colleague is a tool with a name, a description and one parameter: the question.
# MAGIC A colleague does not see the conversation, so the orchestrator has to put everything it needs into that question.

# COMMAND ----------

asked = []   # who was asked what, and what it cost
ONE_QUESTION = {"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"]}


def colleague(name, description, agent):
    def ask(question: str) -> str:
        res = agent.ask(question)                      # a fresh window: it holds only this question
        asked.append({"colleague": agent.name, "question": question, **cost(res)})
        print(f"  [{agent.name}] {question[:110]}")
        return res.answer                              # only the answer goes back
    return T.Tool(name, description, ONE_QUESTION, ask)


ORCH_SYSTEM = ("You coordinate two colleagues for the retention team of a pension fund. Split the request, ask each colleague "
               "the part it knows, then answer in English, briefly, and keep the regulation section ids your colleague cites. "
               "A colleague does not see this conversation: put every fact it needs into the question you send. "
               + RULE)
NUMBERS_DESC = "Ask the numbers agent: counts, rates, balances as ranges, and the profile of one participant."
REGULATION_DESC = "Ask the regulation agent: rules, deadlines and percentages of the plan, cited by section id."

orchestrator = make("orchestrator", ORCH_SYSTEM, [
    colleague("ask_numbers", NUMBERS_DESC, numbers),
    colleague("ask_regulation", REGULATION_DESC, regulation)])

asked.clear()
r_orch = orchestrator.ask(QUESTION)
print()
print(r_orch.answer)

# COMMAND ----------

# MAGIC %md
# MAGIC What each window cost. The orchestrator's own window holds the question and two short answers: not the SQL
# MAGIC result, not the article. The total is the price of the split.

# COMMAND ----------

rows = [cost(r_single, "one agent, every tool"), cost(r_orch, "orchestrator")]
rows += [{"agent": a["colleague"], **{k: a[k] for k in ("model calls", "input tokens", "largest window", "tools called")}} for a in asked]
team_total = r_orch.input_tokens + sum(a["input tokens"] for a in asked)
display(pd.DataFrame(rows))
print(f"team total: {team_total:,} input tokens · one agent: {r_single.input_tokens:,} input tokens")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. A generic description
# MAGIC The orchestrator picks a colleague from its name, its description and the orchestrator's own instructions.
# MAGIC Take the meaning out of all three and ask the regulation question three times.

# COMMAND ----------

GENERIC = "Helps with questions from the retention team."
vague = make("orchestrator_vague",
             "You coordinate two colleagues for the retention team of a pension fund. Ask a colleague, then answer in English, briefly.",
             [colleague("colleague_a", GENERIC, numbers), colleague("colleague_b", GENERIC, regulation)])

routes = []
for i in range(3):
    asked.clear()
    res = vague.ask(REG_ONLY)
    routes.append({"run": i + 1, "asked": " → ".join(a["colleague"] for a in asked) or "nobody",
                   "colleague calls": len(asked), "answer has 25%": "25%" in res.answer or "25 %" in res.answer})
display(pd.DataFrame(routes))

# COMMAND ----------

# MAGIC %md
# MAGIC The same question with the real descriptions, for comparison.

# COMMAND ----------

routes = []
for i in range(3):
    asked.clear()
    res = orchestrator.ask(REG_ONLY)
    routes.append({"run": i + 1, "asked": " → ".join(a["colleague"] for a in asked) or "nobody",
                   "colleague calls": len(asked), "answer has 25%": "25%" in res.answer or "25 %" in res.answer})
display(pd.DataFrame(routes))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. The trace
# MAGIC Every run above is one trace: the orchestrator's span, a span for each colleague it asked, and inside it the
# MAGIC colleague's own model calls and tools. Open the last run of section 4 and read the routing from top to bottom.

# COMMAND ----------

import mlflow
from databricks.sdk import WorkspaceClient

exp = mlflow.get_experiment_by_name(EXPERIMENT)
host = WorkspaceClient().config.host
print(f"{host}/ml/experiments/{exp.experiment_id}/traces" if exp else f"experiment {EXPERIMENT} not found")
print("trace of the orchestrator run in section 4:", r_orch.trace_id)
