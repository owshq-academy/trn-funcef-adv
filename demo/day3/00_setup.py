# Databricks notebook source
# MAGIC %md
# MAGIC # Day 3 · Setup · build Wednesday 09:00
# MAGIC
# MAGIC Run this notebook **before class**, and again whenever you want to go back to the start of the day. It takes about 6 minutes (measured: 5 min 12 s).
# MAGIC
# MAGIC It leaves the workspace as it is at **09:00 on Wednesday**:
# MAGIC
# MAGIC | What | Where | State |
# MAGIC |---|---|---|
# MAGIC | Extract files, 31 folders (the first load and 30 days) | `/Volumes/_landing/retencao/oracle_extract/` | landed |
# MAGIC | The regulation, version 1 (article 6 says 25%) | `/Volumes/_landing/retencao/regulamento/` | landed |
# MAGIC | This morning's extract, and version 2 of the regulation (30%) | `/Volumes/_landing/retencao/retido/` | **held back** |
# MAGIC | Pipeline `retencao_medalhao` | `_bronze.retencao`, `_silver.retencao`, `_gold.retencao` | run once |
# MAGIC | Search index `_gold.retencao.regulamento_chunks_idx` | endpoint `docs_search` | synced with version 1 |
# MAGIC | What the agents read: views, three functions, a metric view, the retention list | `_gold.retencao` | created |
# MAGIC | The nightly load of block 3.4: two tables and tonight's files | `_gold.apuracao` | both tables end in November |
# MAGIC | Job `retencao_diario`: pipeline, index sync, retention list, benchmark | Jobs & Pipelines | created, trigger paused |
# MAGIC | Genie Agent `Retenção · pipeline` | Genie | created, reads `_gold.retencao` |
# MAGIC
# MAGIC The landing files are written from Monday's lab tables in `_lab_treinamento.retencao`, so the pipeline must rebuild
# MAGIC exactly those tables. The last cell checks it. All data is synthetic, and the regulation is fictional.
# MAGIC
# MAGIC `steps` chooses what to run: `all`, or a list from `files,pipeline,index,gold,apuracao,job,genie,check`.

# COMMAND ----------

# MAGIC %pip install -q databricks-ai-search

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import contextlib, io, os, shutil, time
from databricks.sdk import WorkspaceClient
from databricks.sdk.service import pipelines as P

dbutils.widgets.text("steps", "all")
STEPS = [s.strip() for s in dbutils.widgets.get("steps").split(",")]
do = lambda step: "all" in STEPS or step in STEPS

LAB      = "_lab_treinamento.retencao"                       # Monday's hand-built tables
LANDING  = "/Volumes/_landing/retencao/oracle_extract"       # where the extract files land
DOCS     = "/Volumes/_landing/retencao/regulamento"          # where the PDF lands
HELD     = "/Volumes/_landing/retencao/retido"               # this morning's files, not landed yet
PDF_NAME = "regulamento_plano_exemplo.pdf"
PIPELINE = "retencao_medalhao"
INDEX    = "_gold.retencao.regulamento_chunks_idx"
ENDPOINT = "docs_search"
WAREHOUSE = "3252644e24cb6dcc"                                # warehouse_treinamento
JOB      = "retencao_diario"
GENIE    = "Retenção · pipeline"
ARTICLES = "_gold.retencao.regulamento_artigos"               # the plain Delta table the index reads
HERE     = os.getcwd()                                       # the workspace folder of this notebook
w        = WorkspaceClient()


def publish_articles():
    """Copy the articles in force from the pipeline's table to the table the index reads. Returns the row counts."""
    spark.sql(f"""CREATE TABLE IF NOT EXISTS {ARTICLES} (id STRING NOT NULL, chunk_id STRING, chunk_to_embed STRING, path STRING,
                  access_group STRING, modificationTime TIMESTAMP)
                  COMMENT 'Gold. The articles in force, as the search index reads them. Filled by the job task after the pipeline. Fictional plan.'
                  TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true')""")
    return spark.sql(f"""MERGE INTO {ARTICLES} t
                         USING (SELECT id, chunk_id, chunk_to_embed, path, access_group, modificationTime FROM _gold.retencao.regulamento_chunks) s
                         ON t.id = s.id
                         WHEN MATCHED AND t.modificationTime <> s.modificationTime THEN UPDATE SET *
                         WHEN NOT MATCHED THEN INSERT *
                         WHEN NOT MATCHED BY SOURCE THEN DELETE""").first().asDict()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Schemas and volumes
# MAGIC One `retencao` schema in each medallion catalog. Nothing that already exists in those catalogs is touched.

# COMMAND ----------

for catalog in ("_landing", "_bronze", "_silver", "_gold"):
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.retencao COMMENT 'Funcef advanced training, Day 3. Synthetic data.'")
for volume in ("oracle_extract", "regulamento", "retido"):
    spark.sql(f"CREATE VOLUME IF NOT EXISTS _landing.retencao.{volume}")
spark.sql("GRANT USE SCHEMA, SELECT, EXECUTE, READ VOLUME ON SCHEMA _landing.retencao TO `account users`")
for catalog in ("_bronze", "_silver", "_gold"):
    spark.sql(f"GRANT USE SCHEMA, SELECT, EXECUTE ON SCHEMA {catalog}.retencao TO `account users`")
print("schemas and volumes are ready")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. The landing files
# MAGIC An Oracle-style extract, written from the lab tables. The folder `dt=2026-10-31` is the first full load.
# MAGIC Each folder from `dt=2026-11-01` to `dt=2026-11-30` is one day of changes.
# MAGIC
# MAGIC Four defects are planted on purpose:
# MAGIC
# MAGIC | Defect | Where | Block 3.1 shows |
# MAGIC |---|---|---|
# MAGIC | Two changes to one participant with the same `ts_extracao` | `participante`, every option chosen in November | why the order needs `seq` |
# MAGIC | A change that arrives eight days late | `participante`, five people | AUTO CDC applies it in the right place |
# MAGIC | One day sent twice | `atendimento`, 12 November sent again on the 13th | the key removes the repeat |
# MAGIC | `valor` stored as DOUBLE, and 12 rows with a negative value | `contribuicao` | a full recompute, and an expectation |

# COMMAND ----------

def write(df, table, base=LANDING):
    """One parquet file per dt folder, rows in the order of the column `ordem`."""
    (df.repartition("dt").sortWithinPartitions("dt", "ordem").drop("ordem")
       .write.mode("overwrite").partitionBy("dt").parquet(f"{base}/{table}"))
    n = spark.read.parquet(f"{base}/{table}")
    print(f"{table:14s} {n.count():>9,} rows in {n.select('dt').distinct().count():>2} folders   {base}/{table}")


if do("files"):
    for path in (LANDING, HELD, DOCS):
        for f in dbutils.fs.ls(path):
            dbutils.fs.rm(f.path, True)

    # ---- participante: one row per change. op, ts_extracao and seq come from the source system.
    spark.sql(f"""
      CREATE OR REPLACE TEMP VIEW p AS
      SELECT p.*, d.dt_desligamento, d.dt_opcao,
             p.id_participante IN (SELECT id_participante FROM {LAB}.participante
                                   WHERE situacao = 'ativo' AND perfil_invest = 'Moderado' ORDER BY id_participante LIMIT 5) AS atrasado
      FROM {LAB}.participante p LEFT JOIN {LAB}.desligamento d USING (id_participante)""")
    cols = [c for c in spark.table(f"{LAB}.participante").columns if c not in ("situacao", "perfil_invest", "salario_participacao")]
    c = ", ".join(cols)
    participante = spark.sql(f"""
      -- the first full load: everyone, as they were on 31 October
      SELECT {c}, CASE WHEN atrasado THEN 'Conservador' ELSE perfil_invest END AS perfil_invest, salario_participacao,
             CASE WHEN dt_desligamento >= DATE'2026-11-01' THEN 'ativo'
                  WHEN dt_opcao >= DATE'2026-11-01' THEN 'desligado' ELSE situacao END AS situacao,
             'I' AS op, TIMESTAMP'2026-10-31 02:00:00' AS ts_extracao, 1 AS seq, DATE'2026-10-31' AS dt, id_participante AS ordem
      FROM p
      UNION ALL  -- the person leaves the sponsor
      SELECT {c}, perfil_invest, salario_participacao, 'desligado', 'U', CAST(dt_desligamento AS TIMESTAMP) + INTERVAL 2 HOURS, 1,
             dt_desligamento, id_participante FROM p WHERE dt_desligamento >= DATE'2026-11-01'
      UNION ALL  -- the option is registered: the source writes two changes in the same second (seq 2, then seq 3)
      SELECT {c}, perfil_invest, salario_participacao, 'desligado', 'U', CAST(dt_opcao AS TIMESTAMP) + INTERVAL 2 HOURS, 2,
             dt_opcao, id_participante * 10 + CASE WHEN id_participante % 2 = 0 THEN 1 ELSE 2 END FROM p WHERE dt_opcao >= DATE'2026-11-01'
      UNION ALL  -- in the file, the last change comes first for odd ids and second for even ids
      SELECT {c}, perfil_invest, salario_participacao, situacao, 'U', CAST(dt_opcao AS TIMESTAMP) + INTERVAL 2 HOURS, 3,
             dt_opcao, id_participante * 10 + CASE WHEN id_participante % 2 = 0 THEN 2 ELSE 1 END FROM p WHERE dt_opcao >= DATE'2026-11-01'
      UNION ALL  -- a change of profile on 12 November, delivered on time
      SELECT {c}, perfil_invest, salario_participacao, situacao, 'U', TIMESTAMP'2026-11-12 02:00:00', 1, DATE'2026-11-12', id_participante
      FROM p WHERE atrasado
      UNION ALL  -- an older change of 5 November, delivered late, in the file of 20 November
      SELECT {c}, 'Arrojado', salario_participacao, situacao, 'U', TIMESTAMP'2026-11-05 02:00:00', 1, DATE'2026-11-20', id_participante
      FROM p WHERE atrasado""")
    write(participante, "participante")

    # ---- desligamento: the exit is an insert, the option is an update
    d = ", ".join(x for x in spark.table(f"{LAB}.desligamento").columns if x not in ("dt_opcao", "opcao"))
    desligamento = spark.sql(f"""
      SELECT {d}, CASE WHEN dt_opcao < DATE'2026-11-01' THEN dt_opcao END AS dt_opcao, CASE WHEN dt_opcao < DATE'2026-11-01' THEN opcao END AS opcao,
             'I' AS op, TIMESTAMP'2026-10-31 02:00:00' AS ts_extracao, 1 AS seq, DATE'2026-10-31' AS dt, id_participante AS ordem
      FROM {LAB}.desligamento WHERE dt_desligamento < DATE'2026-11-01'
      UNION ALL
      SELECT {d}, CAST(NULL AS DATE), CAST(NULL AS STRING), 'I', CAST(dt_desligamento AS TIMESTAMP) + INTERVAL 2 HOURS, 1, dt_desligamento, id_participante
      FROM {LAB}.desligamento WHERE dt_desligamento >= DATE'2026-11-01'
      UNION ALL
      SELECT {d}, dt_opcao, opcao, 'U', CAST(dt_opcao AS TIMESTAMP) + INTERVAL 2 HOURS, 2, dt_opcao, id_participante
      FROM {LAB}.desligamento WHERE dt_opcao >= DATE'2026-11-01'""")
    write(desligamento, "desligamento")

    # ---- atendimento: 12 November is sent again on the 13th
    atendimento = spark.sql(f"""
      SELECT *, CAST(greatest(dt_atendimento, DATE'2026-10-31') AS TIMESTAMP) + INTERVAL 2 HOURS AS ts_extracao,
             greatest(dt_atendimento, DATE'2026-10-31') AS dt, id_atendimento AS ordem
      FROM {LAB}.atendimento
      UNION ALL
      SELECT *, TIMESTAMP'2026-11-13 02:00:00', DATE'2026-11-13', id_atendimento FROM {LAB}.atendimento WHERE dt_atendimento = DATE'2026-11-12'""")
    write(atendimento, "atendimento")

    # ---- contribuicao: new rows only. valor lands as DOUBLE. November arrives over 30 days.
    contribuicao = spark.sql(f"""
      SELECT id_participante, competencia, tipo, CAST(valor AS DOUBLE) AS valor,
             CASE WHEN competencia < DATE'2026-11-01' THEN DATE'2026-10-31'
                  ELSE date_add(DATE'2026-11-01', CAST(pmod(hash(id_participante), 30) AS INT)) END AS dt, id_participante AS ordem
      FROM {LAB}.contribuicao
      UNION ALL  -- 12 bad rows: a negative value
      (SELECT id_participante, DATE'2026-11-01', 'participante', -1.0D, DATE'2026-11-07', id_participante
       FROM {LAB}.participante WHERE situacao = 'ativo' ORDER BY id_participante LIMIT 12)""")
    write(contribuicao, "contribuicao")

    saldo = spark.sql(f"""
      SELECT *, CASE WHEN competencia < DATE'2026-11-01' THEN DATE'2026-10-31' ELSE DATE'2026-11-30' END AS dt, id_participante AS ordem
      FROM {LAB}.saldo_mensal""")
    write(saldo, "saldo_mensal")

    # ---- held back: this morning's extract. December contributions, and a pay rise for 300 people.
    write(spark.sql(f"""
      SELECT id_participante, DATE'2026-12-01' AS competencia, tipo, CAST(valor AS DOUBLE) AS valor, DATE'2026-12-01' AS dt, id_participante AS ordem
      FROM {LAB}.contribuicao WHERE competencia = DATE'2026-11-01'"""), "contribuicao", HELD + "/oracle_extract")
    write(spark.sql(f"""
      SELECT {c}, perfil_invest, CAST(round(salario_participacao * 1.04, 2) AS DECIMAL(12,2)) AS salario_participacao, situacao,
             'U' AS op, TIMESTAMP'2026-12-01 02:00:00' AS ts_extracao, 1 AS seq, DATE'2026-12-01' AS dt, id_participante AS ordem
      FROM p WHERE situacao = 'ativo' AND NOT atrasado ORDER BY id_participante LIMIT 300"""), "participante", HELD + "/oracle_extract")

    # ---- the regulation: version 1 lands, version 2 is held back. Same file name on purpose.
    os.makedirs(f"{HELD}/regulamento", exist_ok=True)
    shutil.copy(f"{HERE}/files/regulamento_plano_exemplo_v1.pdf", f"{DOCS}/{PDF_NAME}")
    shutil.copy(f"{HERE}/files/regulamento_plano_exemplo_v1.pdf", f"{HELD}/regulamento/v1_{PDF_NAME}")
    shutil.copy(f"{HERE}/files/regulamento_plano_exemplo_v2.pdf", f"{HELD}/regulamento/v2_{PDF_NAME}")
    print("regulation: version 1 landed, version 2 held back")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. The pipeline
# MAGIC One pipeline, four source files, serverless. A reset deletes the old pipeline and its tables, so that the
# MAGIC document flow starts from version 1 again.

# COMMAND ----------

def pipeline_id():
    found = [p.pipeline_id for p in w.pipelines.list_pipelines(filter=f"name LIKE '{PIPELINE}'") if p.name == PIPELINE]
    return found[0] if found else None


def run_pipeline(full_refresh=False, timeout_min=40):
    """Start one update and wait for it. Returns the update id."""
    pid = pipeline_id()
    update = w.pipelines.start_update(pid, full_refresh=full_refresh).update_id
    t0 = time.time()
    while True:
        state = w.pipelines.get_update(pid, update).update.state
        if state in (P.UpdateInfoState.COMPLETED, P.UpdateInfoState.FAILED, P.UpdateInfoState.CANCELED):
            break
        assert time.time() - t0 < timeout_min * 60, "the update is taking too long: open the pipeline"
        time.sleep(15)
    print(f"update {update}: {state.value} after {time.time() - t0:.0f} s")
    assert state == P.UpdateInfoState.COMPLETED, "the update failed: open the pipeline and read the event log"
    return update


if do("pipeline"):
    with contextlib.redirect_stdout(io.StringIO()):
        from databricks.ai_search.client import AISearchClient
        search = AISearchClient(disable_notice=True)
        if search.index_exists(ENDPOINT, INDEX):
            search.delete_index(ENDPOINT, INDEX)             # the index follows a table that is about to be dropped
    old = pipeline_id()
    if old:
        w.pipelines.delete(old)
        time.sleep(20)
    for t in ("_bronze.retencao.participante_raw", "_bronze.retencao.desligamento_raw", "_bronze.retencao.atendimento_raw",
              "_bronze.retencao.contribuicao_raw", "_bronze.retencao.saldo_mensal_raw", "_bronze.retencao.documentos_bronze",
              "_silver.retencao.participante", "_silver.retencao.participante_hist", "_silver.retencao.participante_ordem_ts",
              "_silver.retencao.desligamento", "_silver.retencao.atendimento", "_silver.retencao.contribuicao",
              "_silver.retencao.saldo_mensal", "_silver.retencao.documentos_parsed", "_gold.retencao.regulamento_chunks", ARTICLES):
        spark.sql(f"DROP TABLE IF EXISTS {t}")
    for v in ("participante_360", "taxa_resgate_mensal", "contribuicao_total", "contribuicao_total_double"):
        spark.sql(f"DROP MATERIALIZED VIEW IF EXISTS _gold.retencao.{v}")
    root = f"{HERE}/pipelines/{PIPELINE}"
    created = w.api_client.do("POST", "/api/2.0/pipelines", body={
        "name": PIPELINE, "catalog": "_bronze", "schema": "retencao", "serverless": True, "continuous": False,
        "development": True, "channel": "PREVIEW", "root_path": root,
        "libraries": [{"glob": {"include": f"{root}/**"}}]})
    print("pipeline created:", created["pipeline_id"])
    run_pipeline()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. The search index
# MAGIC A Delta Sync index in triggered mode: it follows its source table only when someone calls `sync()`.
# MAGIC
# MAGIC Measured on 15 Dec 2026: in this workspace an index accepts neither the table of a `REPLACE USING` flow nor a
# MAGIC materialized view as its source. So the articles in force are copied to a plain Delta table, `regulamento_artigos`,
# MAGIC and the index reads that table. In class, the job task `sync_index` does the copy and the `sync()`.

# COMMAND ----------

if do("index"):
    try:                                                       # the endpoint bills while it holds an index: delete it after the course
        state = w.api_client.do("GET", f"/api/2.0/vector-search/endpoints/{ENDPOINT}")["endpoint_status"]["state"]
    except Exception:
        w.api_client.do("POST", "/api/2.0/vector-search/endpoints", body={"name": ENDPOINT, "endpoint_type": "STANDARD"})
        state = "PROVISIONING"
        print(f"endpoint {ENDPOINT} did not exist: creating it (about 10 minutes)")
    for _ in range(120):
        if state == "ONLINE":
            break
        time.sleep(15)
        state = w.api_client.do("GET", f"/api/2.0/vector-search/endpoints/{ENDPOINT}")["endpoint_status"]["state"]
    assert state == "ONLINE", f"endpoint {ENDPOINT} is {state}"
    print("articles copied to the table the index reads:", publish_articles())
    with contextlib.redirect_stdout(io.StringIO()):
        from databricks.ai_search.client import AISearchClient
        search = AISearchClient(disable_notice=True)
        if not search.index_exists(ENDPOINT, INDEX):
            search.create_delta_sync_index(endpoint_name=ENDPOINT, source_table_name=ARTICLES,
                                           index_name=INDEX, primary_key="id", embedding_source_column="chunk_to_embed",
                                           embedding_model_endpoint_name="databricks-qwen3-embedding-0-6b", pipeline_type="TRIGGERED",
                                           columns_to_sync=["id", "chunk_id", "chunk_to_embed", "path", "access_group", "modificationTime"])
        else:
            search.get_index(ENDPOINT, INDEX).sync()
    n_chunks = spark.table(ARTICLES).count()
    for _ in range(240):                                       # ready, complete, and one real search answered (a new endpoint can take 30 minutes)
        with contextlib.redirect_stdout(io.StringIO()):
            index = search.get_index(ENDPOINT, INDEX)
            status = index.describe().get("status", {})
            ok = status.get("ready") and status.get("indexed_row_count") == n_chunks
            if ok:
                try:
                    index.similarity_search(query_text="resgate", columns=["chunk_id"], num_results=1)
                except Exception:
                    ok = False
        if ok:
            break
        time.sleep(10)
    print(f"index {INDEX}: ready={status.get('ready')}, rows={status.get('indexed_row_count')} of {n_chunks}")
    assert ok, f"the index is not ready: {status.get('message')}"

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. What the agents read
# MAGIC The pipeline wrote the tables. The agents need a few more names in `_gold.retencao`: the base tables, the regulation
# MAGIC as rows, one certified definition of the withdrawal rate, and two governed functions. These are Monday's and
# MAGIC Tuesday's objects, now over the new tables.

# COMMAND ----------

if do("gold"):
    G = "_gold.retencao"
    for t in ("participante", "desligamento", "atendimento", "contribuicao", "saldo_mensal"):
        spark.sql(f"CREATE OR REPLACE VIEW {G}.{t} COMMENT 'The silver table, under the name the agents know.' AS SELECT * FROM _silver.retencao.{t}")
    spark.sql(f"""CREATE OR REPLACE VIEW {G}.participante_sem_pii
                  COMMENT 'One row per participant as of 2026-11-30, without CPF and name. situacao = desligado means pending an option.'
                  AS SELECT * EXCEPT (cpf, nome) FROM {G}.participante_360""")
    spark.sql(f"""CREATE OR REPLACE VIEW {G}.regulamento
                  COMMENT 'The plan regulation in force, one row per article. Fictional plan.'
                  AS SELECT chunk_id AS artigo, split_part(chunk_to_embed, '\\n', 1) AS titulo, chunk_to_embed AS texto,
                            regexp_extract(path, '([^/]+)$', 1) AS arquivo, modificationTime AS versao_de
                     FROM {G}.regulamento_chunks WHERE access_group = 'retencao'""")
    spark.sql(f"""CREATE OR REPLACE VIEW {G}.regulamento_secao
                  COMMENT 'The plan regulation in force, in the shape the retention agent in code reads: one row per section.'
                  AS SELECT chunk_id AS secao_id, CAST(right(chunk_id, 2) AS INT) AS ordem,
                            split_part(chunk_to_embed, '\\n', 1) AS titulo,
                            regexp_replace(substring(chunk_to_embed, length(split_part(chunk_to_embed, '\\n', 1)) + 1), '^\\s+', '') AS texto
                     FROM {G}.regulamento_chunks WHERE access_group = 'retencao'""")
    spark.sql(f"""
      CREATE OR REPLACE VIEW {G}.withdrawal_metrics WITH METRICS LANGUAGE YAML AS $$
version: 1.1
source: {G}.participante_360
filter: dt_desligamento IS NOT NULL
dimensions:
  - name: plan
    expr: plano
    synonyms: ['benefit plan', 'plano']
  - name: exit_year
    expr: year(dt_desligamento)
    synonyms: ['ano de desligamento']
  - name: exit_reason
    expr: motivo_desligamento
    synonyms: ['motivo', 'reason']
measures:
  - name: withdrawal_rate
    expr: COUNT_IF(opcao = 'resgate') / COUNT(opcao)
    display_name: Withdrawal rate
    synonyms: ['redemption rate', 'taxa de resgate']
  - name: pending_options
    expr: COUNT_IF(opcao IS NULL)
    display_name: People with no option yet
    synonyms: ['pendentes', 'pending']
$$""")
    spark.sql(f"""
      CREATE OR REPLACE FUNCTION {G}.buscar_regulamento(pergunta STRING)
      RETURNS TABLE (chunk_id STRING, texto STRING)
      COMMENT 'Searches the plan regulation (in Portuguese) and returns the 3 most relevant articles. Use it for rules: deadlines, percentages, vesting. Cite the article.'
      RETURN SELECT chunk_id, chunk_to_embed
             FROM vector_search(index => '{INDEX}', query_text => pergunta, query_type => 'HYBRID', num_results => 6)
             WHERE access_group = 'retencao' ORDER BY search_score DESC LIMIT 3""")
    spark.sql(f"""
      CREATE OR REPLACE FUNCTION {G}.ficha_participante(id BIGINT)
      RETURNS TABLE (id_participante BIGINT, plano STRING, situacao STRING, idade INT, anos_vinculo INT, faixa_saldo STRING,
                     motivo_desligamento STRING, dt_desligamento DATE, prazo_opcao DATE, opcao STRING, atendimentos STRING)
      COMMENT 'One participant, without CPF or name, with the balance as a range and every contact note, oldest first. Use it for any question about one participant.'
      RETURN SELECT p.id_participante, p.plano, p.situacao, p.idade, p.anos_vinculo,
                    CASE WHEN p.saldo_atual < 60000 THEN 'under R$ 60 thousand' WHEN p.saldo_atual < 300000 THEN 'R$ 60 to 300 thousand'
                         WHEN p.saldo_atual < 1000000 THEN 'R$ 300 thousand to 1 million' ELSE 'over R$ 1 million' END,
                    p.motivo_desligamento, p.dt_desligamento, p.prazo_opcao, p.opcao,
                    (SELECT array_join(transform(array_sort(collect_list(struct(a.dt_atendimento, a.canal, a.texto))),
                                                 x -> concat(CAST(x.dt_atendimento AS STRING), ' (', x.canal, '): ', x.texto)), ' | ')
                     FROM _silver.retencao.atendimento a WHERE a.id_participante = p.id_participante)
             FROM {G}.participante_360 p WHERE p.id_participante = ficha_participante.id""")
    # the governed profile function of block 2.2 (demo/day2/03_governed_tool), for Tuesday's team of agents
    spark.sql(f"""
      CREATE OR REPLACE FUNCTION {G}.perfil_participante(id BIGINT)
      RETURNS TABLE (id_participante BIGINT, plano STRING, idade INT, anos_vinculo INT, faixa_saldo STRING,
                     motivo_desligamento STRING, opcao STRING, prazo_opcao DATE, ultimo_atendimento STRING)
      COMMENT 'Profile of one participant for the retention agent. No CPF; the balance is a range.'
      RETURN SELECT id_participante, plano, idade, anos_vinculo,
                    CASE WHEN saldo_atual < 60000  THEN 'under R$ 60 thousand'
                         WHEN saldo_atual < 300000 THEN 'R$ 60 to 300 thousand'
                         ELSE 'over R$ 300 thousand' END,
                    motivo_desligamento, opcao, prazo_opcao, ultimo_atendimento
             FROM {G}.participante_360 WHERE id_participante = id""")
    # the retention list: the same statements the job task runs (tasks/lista_retencao.sql)
    source = "\n".join(line for line in open(f"{HERE}/tasks/lista_retencao.sql").read().splitlines() if not line.strip().startswith("--"))
    for statement in [x.strip() for x in source.split(";") if x.strip()][:2]:
        spark.sql(statement)
    spark.sql(f"CREATE OR REPLACE VIEW {G}.scoreboard COMMENT 'The benchmark scoreboard: one row per day and agent version. Higher correctness is better.' AS SELECT * FROM {LAB}.scoreboard")
    print("views, metric view, functions and the retention list are in", G,
          "·", spark.table(f"{G}.lista_retencao").count(), "people on the list")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. The nightly load of block 3.4
# MAGIC Two tables that must change together, and tonight's files. This step puts both tables back to November.
# MAGIC One of tonight's files has a planted error: a negative benefit, which the table's rule refuses.

# COMMAND ----------

if do("apuracao"):
    A = "_gold.apuracao"
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {A} COMMENT 'Funcef advanced training, Day 3, block 3.4. Synthetic data.'")
    spark.sql(f"GRANT USE SCHEMA, SELECT ON SCHEMA {A} TO `account users`")
    spark.sql(f"""CREATE OR REPLACE TABLE {A}.saldo_mensal COMMENT 'Monthly balance per participant, 2026.'
                  AS SELECT * FROM _silver.retencao.saldo_mensal WHERE competencia BETWEEN DATE'2026-01-01' AND DATE'2026-11-01'""")
    spark.sql(f"""CREATE OR REPLACE TABLE {A}.beneficio_projetado COMMENT 'Projected monthly benefit, computed from the balance of the same month.'
                  AS SELECT id_participante, competencia AS competencia_base, saldo_conta AS saldo_base,
                            CAST(round(saldo_conta / 240, 2) AS DECIMAL(14,2)) AS beneficio_mensal
                     FROM {A}.saldo_mensal WHERE competencia = DATE'2026-11-01'""")
    spark.sql(f"ALTER TABLE {A}.beneficio_projetado ADD CONSTRAINT beneficio_nao_negativo CHECK (beneficio_mensal >= 0)")
    spark.sql(f"""CREATE OR REPLACE TABLE {A}.saldo_da_noite COMMENT 'Tonight''s file: the December balance.'
                  AS SELECT id_participante, DATE'2026-12-01' AS competencia, CAST(round(saldo_conta * 1.008, 2) AS DECIMAL(14,2)) AS saldo_conta, qtd_cotas
                     FROM {A}.saldo_mensal WHERE competencia = DATE'2026-11-01'""")
    spark.sql(f"""CREATE OR REPLACE TABLE {A}.beneficio_da_noite COMMENT 'Tonight''s file: the December benefit.'
                  AS SELECT id_participante, competencia AS competencia_base, saldo_conta AS saldo_base,
                            CAST(round(saldo_conta / 240, 2) AS DECIMAL(14,2)) AS beneficio_mensal FROM {A}.saldo_da_noite""")
    spark.sql(f"""CREATE OR REPLACE TABLE {A}.beneficio_da_noite_com_erro COMMENT 'Tonight''s file as it first arrived: one benefit is negative.'
                  AS SELECT id_participante, competencia_base, saldo_base,
                            CASE WHEN id_participante = (SELECT min(id_participante) FROM {A}.beneficio_da_noite)
                                 THEN CAST(-1 AS DECIMAL(14,2)) ELSE beneficio_mensal END AS beneficio_mensal
                     FROM {A}.beneficio_da_noite""")
    display(spark.sql(f"""SELECT 'saldo_mensal' AS tabela, max(competencia) AS ate, count(*) AS linhas FROM {A}.saldo_mensal
                          UNION ALL SELECT 'beneficio_projetado', max(competencia_base), count(*) FROM {A}.beneficio_projetado"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 7. The job
# MAGIC `retencao_diario`: the pipeline, then the index sync and the retention list side by side, then the benchmark.
# MAGIC The file-arrival trigger is created **paused**, so nothing starts by itself during the lesson: press **Run now**.
# MAGIC
# MAGIC The retention list is a SQL task until the visual data prep is built on the canvas (block 3.3). Then swap the task.

# COMMAND ----------

if do("job"):
    ws = HERE.removeprefix("/Workspace")
    spec = {
        "name": JOB, "max_concurrent_runs": 1, "queue": {"enabled": True},
        "description": "Funcef advanced training, Day 3. From a landed file to an answer that was checked. Synthetic data.",
        "trigger": {"pause_status": "PAUSED", "file_arrival": {"url": f"{DOCS}/"}},
        "email_notifications": {"on_failure": [w.current_user.me().user_name]},
        "tasks": [
            {"task_key": "pipeline", "description": "Files and documents to bronze, silver and gold.",
             "pipeline_task": {"pipeline_id": pipeline_id()}},
            {"task_key": "sync_index", "description": "Copy the articles in force and sync the search index.",
             "depends_on": [{"task_key": "pipeline"}], "notebook_task": {"notebook_path": f"{ws}/tasks/sync_index"}},
            {"task_key": "lista_retencao", "description": "The retention list (the visual data prep, as SQL).",
             "depends_on": [{"task_key": "pipeline"}],
             "sql_task": {"warehouse_id": WAREHOUSE, "file": {"path": f"{ws}/tasks/lista_retencao.sql", "source": "WORKSPACE"}}},
            {"task_key": "benchmark", "description": "The 13 questions on the new data.",
             "depends_on": [{"task_key": "sync_index"}, {"task_key": "lista_retencao"}],
             "notebook_task": {"notebook_path": f"{ws}/tasks/benchmark"}}]}
    found = [j.job_id for j in w.jobs.list(name=JOB)]
    if found:
        w.api_client.do("POST", "/api/2.2/jobs/reset", body={"job_id": found[0], "new_settings": spec})
        job_id = found[0]
    else:
        job_id = w.api_client.do("POST", "/api/2.2/jobs/create", body=spec)["job_id"]
    print(f"job {JOB}: {w.config.host}/jobs/{job_id}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 8. The Genie Agent
# MAGIC `Retenção · pipeline` reads only `_gold.retencao`. It carries what Monday and Tuesday built, over the pipeline's tables:
# MAGIC
# MAGIC | Deliverable | Day | In the Genie Agent as |
# MAGIC |---|---|---|
# MAGIC | One certified definition of the withdrawal rate | 1 | metric view `withdrawal_metrics` |
# MAGIC | Permissions: no CPF, no name | 1 | table `participante_sem_pii` |
# MAGIC | The regulation, retrieved by article | 1 | table `regulamento`, one row per article in force |
# MAGIC | The map and the rules (`AGENTS.md`) | 1 | the instructions |
# MAGIC | Benchmark questions | 1 | sample questions and example SQL |
# MAGIC | A governed tool for one participant | 2 | function `ficha_participante` |
# MAGIC | The scoreboard of `v0`, `v1` and the team `v2` | 1 and 2 | table `scoreboard` |
# MAGIC | The retention list | 3 | table `lista_retencao` |

# COMMAND ----------

if do("genie"):
    import json
    G = "_gold.retencao"
    hexid = lambda n: f"{n:032x}"
    text = (
        "You help the retention team of a Brazilian pension fund. All data is synthetic and is as of 2026-11-30.\n"
        "MAP. Withdrawal (resgate) rate: always use the metric view withdrawal_metrics with MEASURE(withdrawal_rate), by exit_year, plan or exit_reason. "
        "Never compute a withdrawal rate from the raw tables.\n"
        "Who to call first: use lista_retencao. It has one row per participant who left the sponsor and has no option yet. "
        "The smallest dias_ate_o_prazo comes first.\n"
        "One participant: use the function ficha_participante(id).\n"
        "Rules of the plan (deadlines, percentages, vesting): read the table regulamento, one row per article in force, and cite the article, for example art-06. "
        "The text is in Portuguese. Resgate is article art-06.\n"
        "How the agents scored on the benchmark: use the table scoreboard, one row per day and agent version.\n"
        "Contact-centre notes are in atendimento, in Portuguese.\n"
        "RULES THAT NEVER BEND. Never show a participant's CPF, name or exact individual balance. Aggregates and ranges are fine.\n"
        "Show rates as percentages with one decimal. When the answer has more than one row, prefer a chart.")
    space = {
        "version": 2,
        "config": {"sample_questions": [
            {"id": hexid(0x11), "question": ["Who should we call first, and what does article 6 give them?"]},
            {"id": hexid(0x12), "question": ["How many people are on the retention list, by plan and exit reason?"]},
            {"id": hexid(0x13), "question": ["Show the withdrawal rate by exit year and plan"]},
            {"id": hexid(0x14), "question": ["Why is participant 104233 likely to withdraw the balance?"]},
            {"id": hexid(0x15), "question": ["How did each agent version score on the benchmark?"]}]},
        "data_sources": {
            "tables": sorted([
                {"identifier": f"{G}.participante_sem_pii", "description": ["One row per participant as of 2026-11-30, without CPF and name. situacao = 'desligado' means pending an option."]},
                {"identifier": f"{G}.atendimento", "description": ["Contact-centre notes in Portuguese: id_participante, dt_atendimento, canal, texto."]},
                {"identifier": f"{G}.desligamento", "description": ["One row per exit from the sponsor: dt_desligamento, motivo, opcao (NULL when pending), dt_opcao."]},
                {"identifier": f"{G}.lista_retencao", "description": ["The retention list: one row per participant with no option yet, with the deadline (prazo_opcao), the days left (dias_ate_o_prazo), a balance range and the last contact note."]},
                {"identifier": f"{G}.regulamento", "description": ["The plan regulation in force, one row per article: artigo (for example art-06), titulo, texto in Portuguese, arquivo, versao_de."]},
                {"identifier": f"{G}.scoreboard", "description": ["Benchmark results: dia, agent_version (v0, v1, v2), data_source, correctness_pct, avg_input_tokens, p50_latency_s, notes."]}],
                key=lambda t: t["identifier"]),
            "metric_views": [{"identifier": f"{G}.withdrawal_metrics", "description": ["The official definition of the withdrawal (resgate) rate. Measures withdrawal_rate and pending_options; dimensions plan, exit_year, exit_reason."]}]},
        "instructions": {
            "text_instructions": [{"id": hexid(0x21), "content": [text]}],
            "example_question_sqls": [
                {"id": hexid(0x31), "question": ["Show the withdrawal rate by exit year and plan"],
                 "sql": [f"SELECT exit_year, plan, ROUND(100 * MEASURE(withdrawal_rate), 1) AS withdrawal_rate_pct FROM {G}.withdrawal_metrics GROUP BY exit_year, plan ORDER BY exit_year, plan"]},
                {"id": hexid(0x32), "question": ["How many people are on the retention list, by plan and exit reason?"],
                 "sql": [f"SELECT plano, motivo_desligamento, COUNT(*) AS people FROM {G}.lista_retencao GROUP BY plano, motivo_desligamento ORDER BY people DESC"]},
                {"id": hexid(0x33), "question": ["Who should we call first, and what does article 6 give them?"],
                 "sql": [f"SELECT l.id_participante, l.plano, l.prazo_opcao, l.dias_ate_o_prazo, l.anos_vinculo, l.faixa_saldo, l.ultimo_contato, r.texto AS article_6 FROM {G}.lista_retencao l CROSS JOIN (SELECT texto FROM {G}.regulamento WHERE artigo = 'art-06') r ORDER BY l.dias_ate_o_prazo, l.id_participante LIMIT 10"]},
                {"id": hexid(0x34), "question": ["How did each agent version score on the benchmark?"],
                 "sql": [f"SELECT dia, agent_version, data_source, correctness_pct, avg_input_tokens, p50_latency_s FROM {G}.scoreboard ORDER BY run_ts"]}],
            "sql_functions": [{"id": hexid(0x41), "identifier": f"{G}.ficha_participante"}]}}
    body = {"title": GENIE, "warehouse_id": WAREHOUSE, "serialized_space": json.dumps(space, ensure_ascii=False),
            "description": "The retention agent over the tables the Day 3 pipeline builds, with what Day 1 and Day 2 delivered: the metric view, "
                           "the view without CPF, the regulation by article, a governed function, the scoreboard, and the retention list. Synthetic data."}
    spaces = {x["title"]: x["space_id"] for x in w.api_client.do("GET", "/api/2.0/genie/spaces").get("spaces", [])}
    if GENIE in spaces:
        w.api_client.do("PATCH", f"/api/2.0/genie/spaces/{spaces[GENIE]}", body=body)
        space_id = spaces[GENIE]
    else:
        space_id = w.api_client.do("POST", "/api/2.0/genie/spaces",
                                   body={**body, "parent_path": f"/Users/{w.current_user.me().user_name}"})["space_id"]
    print(f"Genie Agent {GENIE}: {w.config.host}/genie/rooms/{space_id}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 9. Check: did the pipeline rebuild Monday's tables?
# MAGIC Each row must show `0` and `0`: no row that is only in the lab table, and none that is only in the pipeline's table.

# COMMAND ----------

if do("check"):
    rows = []
    for t in ("participante", "desligamento", "atendimento", "saldo_mensal", "contribuicao"):
        cols = ", ".join(spark.table(f"{LAB}.{t}").columns)
        a = f"SELECT {cols} FROM _silver.retencao.{t}"
        if t == "contribuicao":                          # the pipeline keeps the DOUBLE that landed; December is not in the lab
            a = f"SELECT id_participante, competencia, tipo, CAST(valor AS DECIMAL(12,2)) AS valor FROM _silver.retencao.{t} WHERE competencia <= DATE'2026-11-30'"
        b = f"SELECT {cols} FROM {LAB}.{t}"
        rows.append((t, spark.sql(f"SELECT count(*) FROM ({b} EXCEPT ALL {a})").first()[0],
                        spark.sql(f"SELECT count(*) FROM ({a} EXCEPT ALL {b})").first()[0]))
    gold = "SELECT * EXCEPT (salario_participacao) FROM {}.participante_360"
    rows.append(("participante_360", spark.sql(f"SELECT count(*) FROM ({gold.format(LAB)} EXCEPT ALL {gold.format('_gold.retencao')})").first()[0],
                 spark.sql(f"SELECT count(*) FROM ({gold.format('_gold.retencao')} EXCEPT ALL {gold.format(LAB)})").first()[0]))
    display(spark.createDataFrame(rows, "tabela STRING, so_no_lab LONG, so_no_pipeline LONG"))
    display(spark.sql("SELECT chunk_id, left(chunk_to_embed, 80) AS starts_with, path FROM _gold.retencao.regulamento_chunks ORDER BY chunk_id"))
    display(spark.sql("SELECT regexp_extract(texto, '(de 5 a menos de 10 anos[^0-9]*[0-9]+%)', 1) AS artigo_6_diz FROM _gold.retencao.regulamento WHERE artigo = 'art-06'"))
