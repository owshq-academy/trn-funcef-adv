# Databricks notebook source
# MAGIC %md
# MAGIC # 5.2 · Watch: a load that never came
# MAGIC
# MAGIC **Slide 27.** Four places to look. Each one knows something that the job page does not say.
# MAGIC
# MAGIC | Step | You do | The room sees |
# MAGIC |---|---|---|
# MAGIC | 1 | Read the rows that the pipeline dropped | 12 rows, and nobody got a message |
# MAGIC | 2 | Run the small load with an empty folder | Success, and no new row in silver |
# MAGIC | 3 | Open the monitor | One status for each table, and the reason |
# MAGIC | 4 | Ask who reads the balance | The list, and the function of our agent that is not in it |
# MAGIC
# MAGIC The small load `carga_contribuicao` ran every 15 minutes during the night. Its last file came at 06:45. All data is synthetic.

# COMMAND ----------

import json, time
import pandas as pd
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
pipeline = next(p for p in w.pipelines.list_pipelines(filter="name LIKE 'retencao_medalhao'"))
jobs = {j.settings.name: j for j in w.jobs.list() if j.settings.name in ("retencao_diario", "carga_contribuicao")}
print("pipeline", pipeline.pipeline_id)
for nome, j in jobs.items():
    print("job     ", j.job_id, nome)

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## Step 1 · Read the rows that were dropped
# MAGIC The pipeline writes one event for each flow. The result of each rule is inside.

# COMMAND ----------

eventos = f"/api/2.0/pipelines/{pipeline.pipeline_id}/events"
terminados = [u for u in w.pipelines.list_updates(pipeline.pipeline_id, max_results=25).updates if u.state.value == "COMPLETED"]

linhas = []
for u in terminados[:6]:
    pagina = w.api_client.do("GET", eventos, query={"max_results": 250, "filter": f"update_id = '{u.update_id}'"})
    regras = [(e["timestamp"], x) for e in pagina.get("events", [])
              for x in e.get("details", {}).get("flow_progress", {}).get("data_quality", {}).get("expectations", [])]
    for quando, x in regras:
        linhas.append({"when_utc": quando[:19], "update": u.update_id[:8], "table": x["dataset"], "rule": x["name"],
                       "passed": x.get("passed_records", 0), "failed": x.get("failed_records", 0)})
    if not regras:
        linhas.append({"when_utc": "", "update": u.update_id[:8], "table": "no new row in this update", "rule": "", "passed": 0, "failed": 0})
display(pd.DataFrame(linhas))

# COMMAND ----------

# MAGIC %sql
# MAGIC -- the rows themselves: they are still in bronze
# MAGIC SELECT id_participante, competencia, tipo, valor
# MAGIC FROM _bronze.retencao.contribuicao_raw WHERE NOT (valor > 0) ORDER BY id_participante

# COMMAND ----------

avisos = w.jobs.get(jobs["retencao_diario"].job_id).settings.email_notifications
print("Who gets an e-mail from retencao_diario:", (avisos.as_dict() if avisos else {}) or "nobody")

# COMMAND ----------

# MAGIC %md
# MAGIC **Ask the room:** who should know about these rows?
# MAGIC
# MAGIC ---
# MAGIC ## Step 2 · Run the load with an empty folder

# COMMAND ----------

inicio = time.time()
run = w.jobs.run_now(jobs["carga_contribuicao"].job_id).result()
print(f"{run.status.termination_details.code.value} after {time.time() - inicio:.0f} seconds")
print(run.run_page_url)

# COMMAND ----------

# MAGIC %sql
# MAGIC -- silver: when did the last new row arrive?
# MAGIC SELECT version, timestamp, operation, operationMetrics.numOutputRows AS new_rows
# MAGIC FROM (DESCRIBE HISTORY _silver.retencao.contribuicao_diaria) ORDER BY version DESC LIMIT 4

# COMMAND ----------

# MAGIC %sql
# MAGIC -- gold: the same load wrote it again a moment ago, with the same old rows
# MAGIC SELECT version, timestamp, operation
# MAGIC FROM (DESCRIBE HISTORY _gold.retencao.contribuicao_diaria_resumo) ORDER BY version DESC LIMIT 4

# COMMAND ----------

# MAGIC %sql
# MAGIC -- one query that asks the right question: the age of the data, not the state of the job
# MAGIC WITH s AS (SELECT max(timestamp) AS t FROM (DESCRIBE HISTORY _silver.retencao.contribuicao_diaria) WHERE operationMetrics.numOutputRows > 0),
# MAGIC      g AS (SELECT max(timestamp) AS t FROM (DESCRIBE HISTORY _gold.retencao.contribuicao_diaria_resumo))
# MAGIC SELECT 'silver, last new row' AS what, t AS last_time, timestampdiff(MINUTE, t, now()) AS minutes_old,
# MAGIC        if(timestampdiff(MINUTE, t, now()) > 30, 'LATE: a file comes every 15 minutes', 'ok') AS answer FROM s
# MAGIC UNION ALL
# MAGIC SELECT 'gold, last write', t, timestampdiff(MINUTE, t, now()), 'looks fresh' FROM g

# COMMAND ----------

# MAGIC %md
# MAGIC **Ask the room:** what does the job page say?
# MAGIC
# MAGIC ---
# MAGIC ## Step 3 · Open the monitor
# MAGIC In the page: **Catalog → `_silver` → `retencao` → Details → Data Quality Monitoring → View results**. The same results are in a system table.

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT table_name, status,
# MAGIC        freshness.commit_freshness.status             AS freshness,
# MAGIC        freshness.commit_freshness.last_value         AS last_commit,
# MAGIC        freshness.commit_freshness.predicted_value    AS expected_before,
# MAGIC        coalesce(freshness.commit_freshness.error_code, '') AS reason,
# MAGIC        event_time AS scanned_at
# MAGIC FROM system.data_quality_monitoring.table_results
# MAGIC WHERE catalog_name = '_silver' AND schema_name = 'retencao'
# MAGIC QUALIFY row_number() OVER (PARTITION BY table_name ORDER BY event_time DESC) = 1
# MAGIC ORDER BY table_name

# COMMAND ----------

# MAGIC %md
# MAGIC **Ask the room:** is `Training` good news?
# MAGIC
# MAGIC It means "I do not know yet". The query of step 2 works from the first day. The monitor works later, for every table of the schema, and nobody writes a rule.
# MAGIC
# MAGIC ---
# MAGIC ## Step 4 · Ask who reads the balance
# MAGIC First the tables, level by level.

# COMMAND ----------

# MAGIC %sql
# MAGIC WITH RECURSIVE leitores(nivel, tabela) AS (
# MAGIC   SELECT 0, '_silver.retencao.saldo_mensal'
# MAGIC   UNION ALL
# MAGIC   SELECT nivel + 1, l.target_table_full_name
# MAGIC   FROM leitores JOIN system.access.table_lineage l ON l.source_table_full_name = leitores.tabela
# MAGIC   WHERE nivel < 4 AND l.target_table_full_name IS NOT NULL AND l.event_date >= current_date() - 35
# MAGIC )
# MAGIC SELECT DISTINCT nivel AS level, tabela AS table_name FROM leitores ORDER BY level, table_name

# COMMAND ----------

# MAGIC %md
# MAGIC Then one column: who reads `saldo_atual` in gold?

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT DISTINCT source_column_name, target_table_full_name, target_column_name
# MAGIC FROM system.access.column_lineage
# MAGIC WHERE source_table_full_name = '_gold.retencao.participante_360' AND source_column_name = 'saldo_atual'
# MAGIC   AND target_table_full_name IS NOT NULL

# COMMAND ----------

# MAGIC %md
# MAGIC Our agent has a tool. It is a function, and it reads this column on every question.

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM _gold.retencao.perfil_participante(104233)

# COMMAND ----------

# MAGIC %sql
# MAGIC -- lineage does not look inside the body of a function. The catalog keeps the text, so we can.
# MAGIC SELECT routine_name, 'reads saldo_atual' AS why
# MAGIC FROM _gold.information_schema.routines
# MAGIC WHERE routine_schema = 'retencao' AND routine_definition ILIKE '%saldo_atual%'

# COMMAND ----------

# MAGIC %md
# MAGIC **Ask the room:** who is missing from the list?
# MAGIC
# MAGIC The agent. Rename the column and no list warns you: the function breaks on the next question. Search the functions too, before you change a column.
