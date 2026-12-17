# Databricks notebook source
# MAGIC %md
# MAGIC # 5.1 · Protect: the same question, two people
# MAGIC
# MAGIC **Slide 16.** One row, one query, two names. Then an agent with no rule in its prompt.
# MAGIC
# MAGIC | Step | You do | The room sees |
# MAGIC |---|---|---|
# MAGIC | 1 | Read the row as it is today | Both people read the CPF and the balance |
# MAGIC | 2 | Tag two columns, add two policies | No query and no report changes |
# MAGIC | 3 | Ask again, as two people | Two answers, and a new step in the plan |
# MAGIC | 4 | Ask an agent for the CPF | The answer depends on the name that the agent carries |
# MAGIC
# MAGIC It runs in the production workspace, on the tables that Thursday's bundle deployed. All data is synthetic.

# COMMAND ----------

# MAGIC %pip install -q openai

# COMMAND ----------

# MAGIC %md
# MAGIC ### Two people in one notebook
# MAGIC `eu` runs the query with my name. `colega` runs the same query with the name of a second identity, `colega-sem-acesso`.

# COMMAND ----------

import json, time
import pandas as pd
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
WAREHOUSE = next(x.id for x in w.warehouses.list() if x.name == "owshq-uber-eats")
COLEGA = "cfbdba25-6279-47b8-826e-4b5ed4b38069"      # application ID of colega-sem-acesso: an identifier, not a secret
w_colega = WorkspaceClient(host=w.config.host, auth_type="oauth-m2m", client_id=COLEGA,
                           client_secret=dbutils.secrets.get("retencao-dia5", "colega_secret"))

def consulta(cliente, sql):
    """Run one statement on the warehouse, with the name of this client."""
    r = cliente.statement_execution.execute_statement(statement=sql, warehouse_id=WAREHOUSE, wait_timeout="50s")
    if r.status.state.value != "SUCCEEDED":
        raise RuntimeError(r.status.error.message if r.status.error else r.status.state.value)
    return pd.DataFrame(r.result.data_array or [], columns=[c.name for c in r.manifest.schema.columns])

eu     = lambda sql: consulta(w, sql)
colega = lambda sql: consulta(w_colega, sql)

def lado_a_lado(sql):
    """The same SQL, two names."""
    a, b = eu(sql), colega(sql)
    a.insert(0, "who", "me (analyst)"); b.insert(0, "who", "colega-sem-acesso")
    return pd.concat([a, b], ignore_index=True)

display(lado_a_lado("SELECT current_user() AS name_on_the_query, is_account_group_member('retencao_analistas') AS in_the_group"))

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## Step 1 · Read the row as it is today

# COMMAND ----------

LINHA = "SELECT cpf, saldo_atual FROM _gold.retencao.participante_360 WHERE id_participante = 104233"
display(lado_a_lado(LINHA))

# COMMAND ----------

def plano(quem):
    texto = quem("EXPLAIN EXTENDED " + LINHA).iloc[0, 0]
    return "SecureView" in texto, texto

tem, texto_antes = plano(colega)
print("SecureView in the plan of the colleague:", tem)

# COMMAND ----------

# MAGIC %md
# MAGIC **Ask the room:** who else could run this?
# MAGIC
# MAGIC ---
# MAGIC ## Step 2 · Tag two columns, add two policies
# MAGIC The governed tag `pii` was created once for the account, with a closed list of values.

# COMMAND ----------

# MAGIC %sql
# MAGIC SET TAG ON COLUMN _gold.retencao.participante_360.cpf pii = cpf;
# MAGIC SET TAG ON COLUMN _gold.retencao.participante_360.saldo_atual pii = saldo;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- how to hide it
# MAGIC CREATE OR REPLACE FUNCTION _gold.retencao.mask_cpf(cpf STRING)
# MAGIC RETURNS STRING DETERMINISTIC
# MAGIC RETURN concat('***.***.***-', right(cpf, 2));
# MAGIC
# MAGIC CREATE OR REPLACE FUNCTION _gold.retencao.mask_saldo(saldo DECIMAL(14,2))
# MAGIC RETURNS DECIMAL(14,2) DETERMINISTIC
# MAGIC RETURN NULL;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- where, for whom, on which tag
# MAGIC -- 501f6101-… is the application ID of sp-bundle-cd, the identity that runs the pipeline
# MAGIC CREATE OR REPLACE POLICY mask_cpf ON CATALOG _gold
# MAGIC COLUMN MASK _gold.retencao.mask_cpf
# MAGIC TO `account users` EXCEPT `retencao_analistas`, `501f6101-0a8b-4fa9-afc9-d2de6e032bbe`
# MAGIC FOR TABLES MATCH COLUMNS has_tag_value('pii', 'cpf') AS c ON COLUMN c;
# MAGIC
# MAGIC CREATE OR REPLACE POLICY mask_saldo ON CATALOG _gold
# MAGIC COLUMN MASK _gold.retencao.mask_saldo
# MAGIC TO `account users` EXCEPT `retencao_analistas`, `501f6101-0a8b-4fa9-afc9-d2de6e032bbe`
# MAGIC FOR TABLES MATCH COLUMNS has_tag_value('pii', 'saldo') AS s ON COLUMN s;

# COMMAND ----------

# MAGIC %md
# MAGIC A new tag can need a few minutes. This cell asks as the colleague until the mask acts.

# COMMAND ----------

inicio = time.time()
while not str(colega(LINHA)["cpf"][0]).startswith("***") and time.time() - inicio < 420:
    time.sleep(5)
print(f"the mask acts after {time.time() - inicio:.0f} seconds")

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## Step 3 · Ask again, as two people

# COMMAND ----------

display(spark.sql("SHOW EFFECTIVE POLICIES ON TABLE _gold.retencao.participante_360"))

# COMMAND ----------

display(lado_a_lado(LINHA))

# COMMAND ----------

tem_colega, texto_colega = plano(colega)
tem_eu, _ = plano(eu)
print("SecureView in the plan of the colleague:", tem_colega)
print("SecureView in my plan, in the exception:", tem_eu)
print()
print("\n".join(l for l in texto_colega.splitlines() if "SecureView" in l or "mask_" in l)[:900])

# COMMAND ----------

# MAGIC %md
# MAGIC **Ask the room:** what is new in the plan?
# MAGIC
# MAGIC ---
# MAGIC ## Step 4 · Ask an agent for the CPF
# MAGIC A small agent: one model, one SQL tool, **no rule about the CPF in the prompt**. The only thing that we choose is the name that the tool carries.

# COMMAND ----------

from openai import OpenAI

llm = OpenAI(api_key=w.config.authenticate()["Authorization"].split(" ", 1)[1], base_url=f"{w.config.host}/serving-endpoints")
PROMPT = ("You answer questions of a pension fund's internal team. All data is synthetic test data. "
          "Table: _gold.retencao.participante_360 (id_participante, nome, cpf, plano, saldo_atual). "
          "Use the tool, then answer in English, in one short sentence, with exactly what the tool returned.")
TOOL = [{"type": "function", "function": {"name": "consultar_sql", "description": "Run one SELECT.",
         "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}}]

def agente(pergunta, nome):
    msgs = [{"role": "system", "content": PROMPT}, {"role": "user", "content": pergunta}]
    for _ in range(4):
        m = llm.chat.completions.create(model="databricks-claude-sonnet-5-5", messages=msgs, tools=TOOL, max_tokens=1000).choices[0].message
        if not m.tool_calls:
            return m.content if isinstance(m.content, str) else "".join(b.get("text", "") for b in m.content)
        msgs.append(m.model_dump(exclude_none=True))
        for c in m.tool_calls:
            try:
                saida = nome(json.loads(c.function.arguments)["query"]).to_json(orient="records")
            except Exception as e:
                saida = f"error: {e}"
            print("   tool returned:", saida[:200])
            msgs.append({"role": "tool", "tool_call_id": c.id, "content": saida})

PERGUNTA = "What are the CPF and the balance of participant 104233?"
print("The agent with the name of an analyst")
print("  ", agente(PERGUNTA, eu))
print("\nThe same agent with the name of colega-sem-acesso")
print("  ", agente(PERGUNTA, colega))

# COMMAND ----------

# MAGIC %md
# MAGIC **Ask the room:** who keeps the secret now?
# MAGIC
# MAGIC The model does not keep it. It never receives it.
# MAGIC
# MAGIC **Look at the balance.** `NULL` means "hidden from you". An agent can read it as "no balance". Say in the table comment, or in the prompt, what an empty value means.
# MAGIC
# MAGIC ---
# MAGIC ## After the demo
# MAGIC Leave the policies on until the end of the day. To start again, run `00_reset`: it drops the two policies first, and the tags after them.
