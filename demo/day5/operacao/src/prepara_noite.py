# Databricks notebook source
# MAGIC %md
# MAGIC # The files of one night
# MAGIC One small file for each quarter of an hour, until 06:45. Each name carries the time when the file arrives.
# MAGIC All rows are synthetic.

# COMMAND ----------

import datetime as dt
import random
from zoneinfo import ZoneInfo

VOLUME = "/Volumes/_landing/retencao/carga_noite"
FUSO = ZoneInfo("America/Sao_Paulo")

agora = dt.datetime.now(FUSO).replace(tzinfo=None)
primeiro = agora.replace(minute=agora.minute // 15 * 15, second=0, microsecond=0)
fim = (agora if agora.hour < 7 else agora + dt.timedelta(days=1)).replace(hour=6, minute=45, second=0, microsecond=0)

for pasta in ("fila", "entrada"):
    dbutils.fs.mkdirs(f"{VOLUME}/{pasta}")

hora, arquivos = primeiro, 0
while hora <= fim:
    linhas = ["id_participante,competencia,tipo,valor"]
    for _ in range(random.randint(480, 520)):
        linhas.append(f"{random.randint(100001, 150000)},2026-12-01,participante,{random.uniform(150, 900):.2f}")
    dbutils.fs.put(f"{VOLUME}/fila/contribuicao_{hora:%Y%m%d_%H%M}.csv", "\n".join(linhas), overwrite=True)
    hora, arquivos = hora + dt.timedelta(minutes=15), arquivos + 1

print(f"{arquivos} files in the queue, from {primeiro:%d/%m %H:%M} to {fim:%d/%m %H:%M}")
