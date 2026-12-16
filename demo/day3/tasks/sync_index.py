# Databricks notebook source
# MAGIC %md
# MAGIC # Job task · Sync the search index
# MAGIC
# MAGIC The pipeline updates the tables. The search index is a copy, and it changes only when someone calls `sync()`.
# MAGIC This task is that someone. It runs after the pipeline and does three things:
# MAGIC
# MAGIC 1. copies the articles in force from the pipeline's table to `regulamento_artigos`, the plain Delta table the index reads;
# MAGIC 2. calls `sync()`;
# MAGIC 3. waits until the index has the same articles, in the same version, and answers a real search.
# MAGIC
# MAGIC If this task is missing or fails, the pipeline is green, the table is right, and the agent still answers with
# MAGIC yesterday's regulation.

# COMMAND ----------

# MAGIC %pip install -q databricks-ai-search

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import contextlib, io, time
from databricks.ai_search.client import AISearchClient

ENDPOINT, INDEX, SOURCE = "docs_search", "_gold.retencao.regulamento_chunks_idx", "_gold.retencao.regulamento_artigos"

copied = spark.sql(f"""MERGE INTO {SOURCE} t
                       USING (SELECT id, chunk_id, chunk_to_embed, path, access_group, modificationTime FROM _gold.retencao.regulamento_chunks) s
                       ON t.id = s.id
                       WHEN MATCHED AND t.modificationTime <> s.modificationTime THEN UPDATE SET *
                       WHEN NOT MATCHED THEN INSERT *
                       WHEN NOT MATCHED BY SOURCE THEN DELETE""").first().asDict()
print("articles copied to the table the index reads:", copied)

# COMMAND ----------

source = {r.id: r.chunk_to_embed for r in spark.table(SOURCE).select("id", "chunk_to_embed").collect()}
with contextlib.redirect_stdout(io.StringIO()):                 # the client prints a notice on every call
    index = AISearchClient(disable_notice=True).get_index(ENDPOINT, INDEX)
    index.sync()
print(f"sync() called on {INDEX}: {len(source)} articles in {SOURCE}")

t0, ok = time.time(), False
while time.time() - t0 < 1200:                                  # the index must return the same articles with the same text
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            hits = index.similarity_search(query_text="resgate", columns=["id", "chunk_to_embed"], num_results=50)
            ok = {r[0]: r[1] for r in hits["result"]["data_array"]} == source
        except Exception:
            ok = False
    if ok:
        break
    time.sleep(10)
print(f"index in step with the table: {ok}, after {time.time() - t0:.0f} s")
assert ok, "the index did not reach the version of the table: the agent may still answer with the old regulation"
