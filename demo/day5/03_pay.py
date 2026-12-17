# Databricks notebook source
# MAGIC %md
# MAGIC # 5.3 · Pay: the price of one answer
# MAGIC
# MAGIC **Slide 39.** Four questions to the bill. Only the resources of our case, at list price.
# MAGIC
# MAGIC | Step | You do | The room sees |
# MAGIC |---|---|---|
# MAGIC | 1 | Read the bill of the case by product | The warehouse is the first line, and it was waiting |
# MAGIC | 2 | Look for the nightly job, by job id and by pipeline id | No line, then the lines |
# MAGIC | 3 | Compare the same load in the fast and in the standard mode | Two starts, two amounts of DBU |
# MAGIC | 4 | Give one answer a price | v0, v1 and v2 in cents |
# MAGIC
# MAGIC It reads `system.billing.usage` and `system.billing.list_prices`. The table with the dollars already calculated, `system.billing.cost`, is in Beta and closed in this account. New lines of the bill can need 12 hours.

# COMMAND ----------

# MAGIC %sql
# MAGIC -- the lines that belong to the case, with the price. Every step below reads this view.
# MAGIC CREATE OR REPLACE TEMPORARY VIEW conta AS
# MAGIC WITH nossas_pipelines AS (
# MAGIC   SELECT DISTINCT pipeline_id FROM system.lakeflow.pipelines
# MAGIC   WHERE name = 'retencao_medalhao' AND workspace_id = '2090585310411504'
# MAGIC )
# MAGIC SELECT u.usage_start_time, u.billing_origin_product AS product, u.usage_metadata, u.product_features, u.custom_tags, u.identity_metadata,
# MAGIC        u.record_id, u.usage_quantity AS dbu, u.usage_quantity * p.pricing.effective_list.default AS usd
# MAGIC FROM system.billing.usage u
# MAGIC JOIN system.billing.list_prices p
# MAGIC   ON p.sku_name = u.sku_name AND p.cloud = u.cloud AND p.usage_unit = u.usage_unit
# MAGIC  AND u.usage_end_time >= p.price_start_time AND (p.price_end_time IS NULL OR u.usage_end_time < p.price_end_time)
# MAGIC WHERE u.usage_date >= DATE'2026-12-16' AND u.workspace_id = '2090585310411504'
# MAGIC   AND (u.usage_metadata.dlt_pipeline_id IN (SELECT pipeline_id FROM nossas_pipelines)
# MAGIC     OR u.usage_metadata.warehouse_id = '2991efb811d1a9b8'
# MAGIC     OR u.usage_metadata.job_name IN ('retencao_diario', 'carga_contribuicao')
# MAGIC     OR u.usage_metadata.endpoint_name = 'databricks-claude-sonnet-5-5')

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## Step 1 · Read the bill of the case
# MAGIC **Ask the room first:** which product do you expect at the top?

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT product, round(sum(dbu), 3) AS dbu, round(sum(usd), 2) AS usd,
# MAGIC        round(100 * sum(usd) / sum(sum(usd)) OVER (), 1) AS percent_of_the_bill
# MAGIC FROM conta GROUP BY product ORDER BY usd DESC

# COMMAND ----------

# MAGIC %md
# MAGIC The warehouse is at the top. Did it work, or did it wait? The history has the seconds of every query.

# COMMAND ----------

# MAGIC %sql
# MAGIC WITH pago AS (SELECT date_trunc('HOUR', usage_start_time) AS hora, sum(dbu) AS dbu, sum(usd) AS usd
# MAGIC               FROM conta WHERE product = 'SQL' GROUP BY 1),
# MAGIC      trabalho AS (SELECT date_trunc('HOUR', start_time) AS hora, count(*) AS consultas, sum(execution_duration_ms) / 1000 AS segundos
# MAGIC                   FROM system.query.history WHERE compute.warehouse_id = '2991efb811d1a9b8' GROUP BY 1)
# MAGIC SELECT hora AS hour_utc, round(usd, 2) AS usd,
# MAGIC        round(dbu / 6 * 60, 0)  AS minutes_paid,         -- an X-Small warehouse uses 6 DBU in one hour
# MAGIC        coalesce(consultas, 0)  AS queries,
# MAGIC        round(coalesce(segundos, 0) / 60, 1) AS minutes_of_queries
# MAGIC FROM pago LEFT JOIN trabalho USING (hora) ORDER BY hora

# COMMAND ----------

from databricks.sdk import WorkspaceClient
w = WorkspaceClient()
print("auto stop of this warehouse, in minutes:", w.warehouses.get("2991efb811d1a9b8").auto_stop_mins)

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## Step 2 · Look for our job
# MAGIC First by the id of the job `retencao_diario`. Then by the id of the pipeline that it starts.

# COMMAND ----------

job = next(j for j in w.jobs.list(name="retencao_diario"))
pipeline = next(p for p in w.pipelines.list_pipelines(filter="name LIKE 'retencao_medalhao'"))
runs = [r for r in w.jobs.list_runs(job_id=job.job_id)]
print(f"retencao_diario: {len(runs)} runs, {sum(r.state.result_state is not None and r.state.result_state.value == 'SUCCESS' for r in runs)} with success")

display(spark.sql(f"SELECT 'lines with the id of the job' AS question, count(*) AS lines FROM system.billing.usage "
                  f"WHERE usage_date >= DATE'2026-12-16' AND usage_metadata.job_id = '{job.job_id}'"))

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT product, usage_metadata.dlt_pipeline_id AS pipeline_id, count(*) AS lines, round(sum(dbu), 3) AS dbu, round(sum(usd), 3) AS usd,
# MAGIC        max(size(custom_tags)) AS tags
# MAGIC FROM conta WHERE usage_metadata.dlt_pipeline_id IS NOT NULL
# MAGIC GROUP BY ALL ORDER BY pipeline_id, product

# COMMAND ----------

# MAGIC %md
# MAGIC `DLT` is the pipeline. `AI_FUNCTIONS` is the function that reads the PDF. And `tags` is zero: no line knows the name of our project.
# MAGIC
# MAGIC ---
# MAGIC ## Step 3 · The same load, in two modes
# MAGIC On Thursday evening the job wrote the same 17 tables twice: first in the fast mode, then in the standard mode.

# COMMAND ----------

import pandas as pd
from datetime import datetime

MODOS = {"fast": "96375855-a2ef-4a44-b483-61d3ddd91b51", "standard": "659d5aaf-e825-4211-8563-64326cc5c9be"}
hora = lambda t: datetime.fromisoformat(t.replace("Z", "+00:00"))

linhas = []
for modo, update in MODOS.items():
    ev = w.api_client.do("GET", f"/api/2.0/pipelines/{pipeline.pipeline_id}/events",
                         query={"max_results": 250, "filter": f"update_id = '{update}'"})["events"]
    quando = {p: hora(e["timestamp"]) for e in ev for p in ("WAITING_FOR_RESOURCES", "INITIALIZING", "COMPLETED")
              if e["event_type"] == "update_progress" and p in e["message"]}
    dbu = spark.sql(f"SELECT sum(dbu) AS dbu, sum(usd) AS usd FROM conta WHERE product = 'DLT' AND usage_metadata.dlt_update_id = '{update}'").first()
    linhas.append({"mode": modo, "update": update[:8],
                   "seconds_waiting_for_compute": round((quando["INITIALIZING"] - quando["WAITING_FOR_RESOURCES"]).total_seconds()),
                   "seconds_of_work": round((quando["COMPLETED"] - quando["INITIALIZING"]).total_seconds()),
                   "dbu": float(dbu.dbu) if dbu.dbu is not None else None, "usd": float(dbu.usd) if dbu.usd is not None else None})
comparacao = pd.DataFrame(linhas)
display(comparacao)
if comparacao["dbu"].isna().any():
    print("The bill does not have these runs yet. New lines can need 12 hours.")
else:
    f, s = comparacao["dbu"]
    print(f"standard used {100 * (1 - s / f):.0f}% fewer DBU than fast")

# COMMAND ----------

# MAGIC %md
# MAGIC **Ask the room:** is the difference worth the wait? One run in each mode is an example, not a benchmark.
# MAGIC
# MAGIC ---
# MAGIC ## Step 4 · Give the answer a price
# MAGIC These are the final lines of our scoreboard, from Monday to Wednesday. The last column was empty.

# COMMAND ----------

# MAGIC %sql
# MAGIC -- list price of the model: $2 for one million input tokens
# MAGIC MERGE INTO _gold.retencao.scoreboard s
# MAGIC USING (SELECT dia, agent_version, avg_input_tokens * 2 / 1000000 AS preco FROM _gold.retencao.scoreboard) p
# MAGIC ON s.dia = p.dia AND s.agent_version = p.agent_version
# MAGIC WHEN MATCHED THEN UPDATE SET cost_per_answer_usd = p.preco

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT dia, agent_version, avg_input_tokens, correctness_pct,
# MAGIC        round(100 * cost_per_answer_usd, 1)                           AS cents_per_answer,
# MAGIC        round(100 * cost_per_answer_usd / (correctness_pct / 100), 1) AS cents_per_correct_answer,
# MAGIC        round(1000 * cost_per_answer_usd, 2)                          AS usd_per_1000_answers
# MAGIC FROM _gold.retencao.scoreboard ORDER BY dia, agent_version

# COMMAND ----------

# MAGIC %md
# MAGIC **Ask the room:** is v2 worth more than v1?
# MAGIC
# MAGIC Only input tokens are in this price. The output tokens, the warehouse and the search endpoint are not.
