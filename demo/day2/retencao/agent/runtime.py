"""SQL and model access that works the same in a Databricks notebook and on a laptop.

In a notebook, SQL runs through the notebook's Spark session. Elsewhere it runs on the
SQL warehouse in config.WAREHOUSE_ID through the Statement Execution API.
"""
from __future__ import annotations

import datetime as _dt
import decimal
import time

from . import config

_client = None
_client_born = 0.0


_session = None


def _spark():
    """The notebook's Spark session, or None on a laptop. Cached, because worker threads
    (mlflow.genai.evaluate runs questions in parallel) may not see the active session."""
    global _session
    if _session is None:
        try:
            from pyspark.sql import SparkSession
            _session = SparkSession.getActiveSession()
            # A bad query from the agent is returned to the model as a tool error; keep Spark Connect from
            # also printing it as an ERROR log in the notebook.
            import logging
            logging.getLogger("pyspark.sql.connect.logging").setLevel(logging.CRITICAL)
        except Exception:
            return None
    return _session


def _py(v):
    if isinstance(v, decimal.Decimal):
        return float(v)
    if isinstance(v, (_dt.date, _dt.datetime)):
        return v.isoformat()
    return v


def sql(query: str, params: dict | None = None, limit: int | None = None) -> tuple[list[str], list[list]]:
    """Run one statement. Returns (column names, rows). `params` fills :name markers."""
    spark = _spark()
    if spark is not None:
        df = spark.sql(query, args=params) if params else spark.sql(query)
        if limit:
            df = df.limit(limit)
        return df.columns, [[_py(v) for v in r] for r in df.collect()]
    return _sql_warehouse(query, params, limit)


def _sql_warehouse(query, params, limit):
    from databricks.sdk import WorkspaceClient
    from databricks.sdk.service.sql import StatementParameterListItem, StatementState

    w = WorkspaceClient()
    p = [StatementParameterListItem(name=k, value=None if v is None else str(v)) for k, v in (params or {}).items()]
    r = w.statement_execution.execute_statement(
        statement=query, warehouse_id=config.WAREHOUSE_ID, catalog=config.CATALOG, schema=config.SCHEMA,
        parameters=p or None, row_limit=limit, wait_timeout="50s")
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(2)
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(r.status.error.message if r.status.error else str(r.status))
    cols = [c.name for c in r.manifest.schema.columns] if r.manifest and r.manifest.schema else []
    types = [c.type_name.value if c.type_name else "STRING" for c in r.manifest.schema.columns] if cols else []
    rows = (r.result.data_array if r.result and r.result.data_array else [])
    return cols, [[_cast(v, t) for v, t in zip(row, types)] for row in rows]


def _cast(v, t):
    if v is None:
        return None
    if t in ("INT", "LONG", "SHORT", "BYTE"):
        return int(v)
    if t in ("DECIMAL", "DOUBLE", "FLOAT"):
        return float(v)
    if t == "BOOLEAN":
        return v == "true"
    return v


def use_target_schema():
    """Make unqualified table names resolve to the demo schema."""
    spark = _spark()
    if spark is not None:
        spark.catalog.setCurrentCatalog(config.CATALOG)
        spark.catalog.setCurrentDatabase(config.SCHEMA)


def llm():
    """OpenAI-compatible client for the workspace's model serving endpoints (token refreshed every 30 min)."""
    global _client, _client_born
    if _client is None or time.time() - _client_born > 1800:
        from databricks.sdk import WorkspaceClient
        from openai import OpenAI
        w = WorkspaceClient()
        token = w.config.authenticate()["Authorization"].split(" ", 1)[1]
        _client = OpenAI(api_key=token, base_url=f"{w.config.host}/serving-endpoints", timeout=180, max_retries=2)
        _client_born = time.time()
    return _client


def enable_tracing(experiment: str | None = None):
    """Send traces to the class experiment and trace every model call."""
    import mlflow
    import os
    if _spark() is None:
        mlflow.set_tracking_uri("databricks")
    exp = experiment or config.EXPERIMENT
    try:
        from databricks.sdk import WorkspaceClient
        WorkspaceClient().workspace.mkdirs(os.path.dirname(exp))
    except Exception:
        pass
    mlflow.set_experiment(exp)
    mlflow.openai.autolog()
    return exp


def format_rows(cols, rows, style="table"):
    """Render query results for the model. 'json' is what v0 does; 'table' is the compact v1 format."""
    if style == "json":
        import json
        return json.dumps([dict(zip(cols, r)) for r in rows], indent=2, ensure_ascii=False, default=str)
    lines = [" | ".join(cols)]
    lines += [" | ".join("" if v is None else str(v) for v in r) for r in rows]
    return "\n".join(lines)
