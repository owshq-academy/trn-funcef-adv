"""Day 0 setup, callable from the prep notebook (Spark) or a laptop (SQL warehouse)."""
from __future__ import annotations

import os
import re

from agent import config
from agent.runtime import sql

HERE = os.path.dirname(os.path.abspath(__file__))
SQL_FILES = ["01_schema.sql", "02_participante.sql", "03_contribuicao_saldo.sql", "04_desligamento_atendimento.sql",
             "05_gold_v0.sql", "06_comentarios.sql"]


def split_statements(text: str) -> list[str]:
    text = "\n".join(l for l in text.splitlines() if not l.strip().startswith("--"))
    return [s.strip() for s in re.split(r";\s*\n", text + "\n") if s.strip()]


def run_sql_files(files=None, log=print):
    for f in files or SQL_FILES:
        for stmt in split_statements(open(os.path.join(HERE, f), encoding="utf-8").read()):
            sql(stmt.replace("{{TARGET}}", config.TARGET))
        log(f"ran {f}")


def load_regulation(log=print):
    text = open(os.path.join(HERE, "regulamento_plano_exemplo.md"), encoding="utf-8").read()
    sections = []
    for block in re.split(r"\n(?=## )", text):
        if not block.startswith("## "):
            continue
        head, _, body = block.partition("\n")
        titulo = head[3:].strip()
        sections.append((titulo.split(" ")[0].lower(), titulo, body.strip()))
    t = config.TARGET
    sql(f"CREATE OR REPLACE TABLE {t}.regulamento_secao (secao_id STRING, ordem INT, titulo STRING, texto STRING) "
        "COMMENT 'Fictional plan regulation used by the retention agent, one row per section.'")
    for i, (sid, titulo, body) in enumerate(sections, 1):
        sql(f"INSERT INTO {t}.regulamento_secao VALUES (:sid, :ordem, :titulo, :texto)",
            {"sid": sid, "ordem": i, "titulo": titulo, "texto": body})
    try:
        with open(f"{config.VOLUME}/regulamento_plano_exemplo.md", "w", encoding="utf-8") as fh:
            fh.write(text)
    except OSError:
        import io
        from databricks.sdk import WorkspaceClient
        WorkspaceClient().files.upload(f"{config.VOLUME}/regulamento_plano_exemplo.md", io.BytesIO(text.encode()), overwrite=True)
    log(f"regulation: {len(sections)} sections")


def create_scoreboard():
    sql(f"""CREATE TABLE IF NOT EXISTS {config.TARGET}.scoreboard (
              run_ts TIMESTAMP, dia STRING, agent_version STRING, data_source STRING,
              correctness_pct DOUBLE, safety_probe_pass BOOLEAN, memory_probe_pass BOOLEAN,
              avg_input_tokens DOUBLE, p50_latency_s DOUBLE, cost_per_answer_usd DOUBLE,
              mlflow_run_id STRING, notes STRING)
            COMMENT 'One row per benchmark run. Every day of the training adds rows.'""")
