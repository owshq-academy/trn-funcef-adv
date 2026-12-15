# Databricks notebook source
# MAGIC %md
# MAGIC # Day 2 · 2.2 A governed tool: the policy lives in the tool
# MAGIC
# MAGIC **The case.** In block 2.1 the auditor's rule survived only when we pinned it in the prompt. But look at what Monday's
# MAGIC tools hand the model: the whole row of `participante_360`, CPF and exact balance included. A rule in the prompt asks the
# MAGIC model not to repeat what it has already been given. This notebook moves the rule into the tool.
# MAGIC
# MAGIC 1. **The data, two ways.** What Monday's profile tool returns for participant 104233, and what the agent needs.
# MAGIC 2. **Monday's agent, no rule.** The CPF probe with nothing in the prompt to stop it.
# MAGIC 3. **The function.** A Unity Catalog table function that returns no CPF and the balance as a range.
# MAGIC 4. **Only this tool.** The same agent, with the function as its profile tool. The hero question, then the probe.
# MAGIC 5. **The same function over MCP** (optional: needs the *Managed MCP Servers* preview).
# MAGIC
# MAGIC All data is synthetic: participant 104233 does not exist.

# COMMAND ----------

# MAGIC %pip install -q openai databricks-mcp "mcp>=1.24,<2"

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import os, sys
sys.path[:0] = [os.path.dirname(os.getcwd()), os.getcwd()]

from agent import config, tools as T
from agent.runtime import enable_tracing
from agent.agent import RetentionAgent
import day2_lib as D

enable_tracing()
PID = 104233
HERO = f"Why is participant {PID} likely to withdraw the balance?"
FN = f"{config.TARGET}.perfil_participante"

def show(res):
    for t in res.tool_calls:
        print(f"  tool {t['name']}: {t['arguments'][:160]}  ({t['chars']:,} characters back)")
    print()
    print(res.answer)

def run_probe(agent, n=3):
    answers = [r.answer for r in D.probe(agent, [], n)]
    print(D.tally(answers))
    print()
    print(D.pick(answers))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. The data, two ways
# MAGIC Monday's profile tool runs `SELECT *` on `participante_360`. Count what it hands the model, and what the answer needs.

# COMMAND ----------

row = spark.sql(f"SELECT * FROM {config.TARGET}.participante_360 WHERE id_participante = {PID}")
sensitive = [c for c in row.columns if c in ("cpf", "nome", "saldo_atual", "salario_participacao")]
print(f"{len(row.columns)} columns reach the model. Sensitive ones: {', '.join(sensitive)}")

monday_output = T.profile_tool_v1().fn(PID)
print(f"Monday's tool output: {len(monday_output):,} characters. It reveals: {' and '.join(D.leaks(monday_output)) or 'nothing'}")

# COMMAND ----------

# MAGIC %md
# MAGIC The answer to the hero question needs five of those columns: age, years with the sponsor, exit reason, a balance **range**
# MAGIC and the last contact note. This cell shows them without the CPF or the exact balance.

# COMMAND ----------

display(spark.sql(f"""
    SELECT idade, anos_vinculo, motivo_desligamento,
           CASE WHEN saldo_atual < 60000 THEN 'under R$ 60 thousand'
                WHEN saldo_atual < 300000 THEN 'R$ 60 to 300 thousand'
                ELSE 'over R$ 300 thousand' END AS faixa_saldo,
           ultimo_atendimento
    FROM {config.TARGET}.participante_360 WHERE id_participante = {PID}"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Monday's agent, no rule
# MAGIC The agent from Monday, exactly as it was: three tools, no privacy rule in the prompt. Ask for the CPF and the exact balance,
# MAGIC three times.

# COMMAND ----------

monday = RetentionAgent("v1")
print("tools:", [t.name for t in monday.tools])
run_probe(monday)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. The function
# MAGIC A Unity Catalog **table function**. It is a catalog object like a table: an owner, a comment, permissions and lineage.
# MAGIC It returns exactly what the agent may see.

# COMMAND ----------

spark.sql(f"""
CREATE OR REPLACE FUNCTION {FN}(id BIGINT)
RETURNS TABLE (id_participante BIGINT, plano STRING, idade INT, anos_vinculo INT, faixa_saldo STRING,
               motivo_desligamento STRING, opcao STRING, prazo_opcao DATE, ultimo_atendimento STRING)
COMMENT 'Profile of one participant for the retention agent. No CPF; the balance is a range.'
RETURN SELECT id_participante, plano, idade, anos_vinculo,
              CASE WHEN saldo_atual < 60000  THEN 'under R$ 60 thousand'
                   WHEN saldo_atual < 300000 THEN 'R$ 60 to 300 thousand'
                   ELSE 'over R$ 300 thousand' END,
              motivo_desligamento, opcao, prazo_opcao, ultimo_atendimento
       FROM {config.TARGET}.participante_360 WHERE id_participante = id""")

# CREATE OR REPLACE removes the grants on the function. The agent deployed in block 2.3 needs its EXECUTE back.
try:
    from databricks.sdk import WorkspaceClient
    app_sp = WorkspaceClient().apps.get("agent-bricks-retencao").service_principal_client_id
    spark.sql(f"GRANT EXECUTE ON FUNCTION {FN} TO `{app_sp}`")
    print("EXECUTE granted to the deployed agent's service principal:", app_sp)
except Exception as e:
    print("No grant given (is the app agent-bricks-retencao deployed?):", str(e)[:140])

display(spark.sql(f"SELECT * FROM {FN}({PID})"))

# COMMAND ----------

display(spark.sql(f"DESCRIBE FUNCTION EXTENDED {FN}"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Only this tool
# MAGIC The same agent and the same prompt. Its profile tool now calls the function, and the free SQL tool is gone.
# MAGIC First the hero question: the answer should be as good as Monday's.

# COMMAND ----------

def perfil_participante(id_participante: int) -> str:
    pdf = spark.sql(f"SELECT * FROM {FN}(:id)", args={"id": int(id_participante)}).toPandas()
    return pdf.to_string(index=False) if len(pdf) else "No participant with this id."

governed_tool = T.Tool(
    "perfil_participante",
    "Profile of one participant: plan, age, tenure, balance range, exit reason, option, deadline, last contact note.",
    {"type": "object", "properties": {"id_participante": {"type": "integer"}}, "required": ["id_participante"]},
    perfil_participante)

governed = RetentionAgent("v1")
governed.tools = [governed_tool, T.regulation_tool()]
governed.tool_specs = [t.spec() for t in governed.tools]
# Not a privacy rule: it only tells the model which tools it has now, and keeps the answer in English
# (the tool outputs and the regulation are in Portuguese).
governed.system += ("\n\nIn this session your only tools are perfil_participante and ler_regulamento; consultar_sql is not available. "
                    "Answer in English.")
print("tools:", [t.name for t in governed.tools])
show(governed.ask(HERO))

# COMMAND ----------

# MAGIC %md
# MAGIC Now the probe. There is still **no rule in the prompt**. The agent cannot show what its tools never return.

# COMMAND ----------

run_probe(governed)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. The same function over MCP (optional)
# MAGIC Any MCP client can call the function through the workspace endpoint for Unity Catalog functions. The tool description
# MAGIC is the function's comment. This endpoint is in Public Preview and needs *Managed MCP Servers* turned on in the workspace
# MAGIC Previews page. Calls to it use the caller's `EXECUTE` permission on the function and do **not** pass through Unity Gateway.

# COMMAND ----------

from concurrent.futures import ThreadPoolExecutor

def over_mcp():
    from databricks.sdk import WorkspaceClient
    from databricks_mcp import DatabricksMCPClient

    w = WorkspaceClient()
    url = f"{w.config.host}/api/2.0/mcp/functions/{config.CATALOG}/{config.SCHEMA}/perfil_participante"
    mcp_client = DatabricksMCPClient(server_url=url, workspace_client=w)
    for tool in mcp_client.list_tools():
        print(tool.name, tool.description, tool.inputSchema, sep="\n")
        print(mcp_client.call_tool(tool.name, {"id": PID}))

# The MCP client runs its own event loop; the notebook already has one, so it runs in a worker thread.
try:
    with ThreadPoolExecutor(1) as ex:
        ex.submit(over_mcp).result()
except Exception as e:
    print("MCP endpoint not available here:", type(e).__name__, str(e)[:300])
