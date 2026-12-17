# Databricks notebook source
# MAGIC %md
# MAGIC # The small load
# MAGIC Files that arrived go to silver. Then gold gets a new summary, with or without new rows.

# COMMAND ----------

import datetime as dt
from zoneinfo import ZoneInfo

VOLUME = "/Volumes/_landing/retencao/carga_noite"
agora = dt.datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%Y%m%d_%H%M")

chegaram = [f for f in dbutils.fs.ls(f"{VOLUME}/fila") if f.name[len("contribuicao_"):-len(".csv")] <= agora]
for f in chegaram:
    dbutils.fs.mv(f.path, f"{VOLUME}/entrada/{f.name}")
print(f"{len(chegaram)} new file(s)")

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS _silver.retencao.contribuicao_diaria (
# MAGIC   id_participante BIGINT, competencia DATE, tipo STRING, valor DECIMAL(12,2), arquivo STRING
# MAGIC ) COMMENT 'Retention case. Contributions of the day, loaded every 15 minutes. Synthetic data.'

# COMMAND ----------

# MAGIC %sql
# MAGIC COPY INTO _silver.retencao.contribuicao_diaria FROM (
# MAGIC   SELECT CAST(id_participante AS BIGINT) AS id_participante, CAST(competencia AS DATE) AS competencia,
# MAGIC          tipo, CAST(valor AS DECIMAL(12,2)) AS valor, _metadata.file_name AS arquivo
# MAGIC   FROM '/Volumes/_landing/retencao/carga_noite/entrada/'
# MAGIC ) FILEFORMAT = CSV FORMAT_OPTIONS ('header' = 'true')

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE _gold.retencao.contribuicao_diaria_resumo
# MAGIC COMMENT 'Retention case. Written again by every run, also when no file came. Synthetic data.' AS
# MAGIC SELECT competencia, tipo, count(*) AS contribuicoes, sum(valor) AS total, current_timestamp() AS escrito_em
# MAGIC FROM _silver.retencao.contribuicao_diaria GROUP BY ALL
