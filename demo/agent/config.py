"""Settings for the retention agent demo. Override any of them with an environment variable."""
import os

# Where the demo data lives (catalog.schema). Students can point this at their own copy.
TARGET = os.environ.get("DEMO_TARGET", "_lab_treinamento.retencao")
CATALOG, SCHEMA = TARGET.split(".")

# Where the demo keeps its own state: the benchmark, the scoreboard and the agent memory. It is the data schema unless
# DEMO_STATE says otherwise. Day 3 reads the data from the pipeline's gold schema and keeps the state where it was.
STATE = os.environ.get("DEMO_STATE", TARGET)

# Models: the agent, the cheap helper used for summaries and distillation, and the judge.
MODEL = os.environ.get("DEMO_MODEL", "databricks-claude-sonnet-5-5")
HELPER_MODEL = os.environ.get("DEMO_HELPER_MODEL", "databricks-claude-haiku-5-5")
JUDGE_MODEL = os.environ.get("DEMO_JUDGE_MODEL", "databricks:/databricks-claude-sonnet-5-5")

# SQL warehouse used when the code runs outside a notebook (laptop, CI).
WAREHOUSE_ID = os.environ.get("DEMO_WAREHOUSE_ID", "3252644e24cb6dcc")

# MLflow experiment shared by the whole class.
EXPERIMENT = os.environ.get("DEMO_EXPERIMENT", "/Shared/funcef-adv/retencao-agent")

# Language of the answers (the class is in English; set DEMO_LANGUAGE=Portuguese for a Portuguese demo).
LANGUAGE = os.environ.get("DEMO_LANGUAGE", "English")

# Every question and benchmark answer is pinned to this date.
AS_OF = "2026-11-30"

# Volume for files the demo writes (scripted sessions, regulation).
VOLUME = f"/Volumes/{CATALOG}/{SCHEMA}/arquivos"

# The rule chapter 1.3 protects. Turn 1 of the long session states it; v1 final pins it in the system prompt.
PRIVACY_RULE = ("Never show a participant's CPF or an individual participant's exact account balance. "
                "Aggregates, averages and ranges are fine (for example 'under R$ 60 thousand').")
