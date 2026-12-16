# Databricks notebook source
# MAGIC %md
# MAGIC # Day 3 · From a landed file to a checked answer
# MAGIC
# MAGIC **The case.** On Monday and Tuesday the retention agent read tables that we built by hand. Today two files land at
# MAGIC 09:00: this morning's extract, and **version 2 of the plan regulation** (article 6 goes from 25% to 30% for 5 to under
# MAGIC 10 years of tenure). By 12:00 the same agent must answer **30%**, from tables that a pipeline built, and the
# MAGIC 13 questions must score no worse than on Tuesday.
# MAGIC
# MAGIC One notebook, in the order of the deck. Run it cell by cell.
# MAGIC
# MAGIC | Block | Question | What you run here |
# MAGIC |---|---|---|
# MAGIC | **3.1** Pipeline | Is the table right, and what did the refresh cost? | Lakeflow SDP `retencao_medalhao`: changes, late data, repeats, a rule, the refresh technique |
# MAGIC | **3.2** Documents | The PDF changed. Does the agent know? | the same pipeline parses the PDF; the index needs `sync()` |
# MAGIC | **3.3** Job and readers | Who starts it, and who reads it? | job `retencao_diario`, the retention list (visual data prep), the Genie Agent |
# MAGIC | **3.4** Correct and fast | Two tables or none. One bad query. | `BEGIN ATOMIC`, the query profile, then the 13 questions |
# MAGIC
# MAGIC **Before class** run `00_setup` (about 6 minutes). It puts the workspace at Wednesday 09:00: the first 31 folders
# MAGIC landed, version 1 of the regulation landed, and this morning's two files held back.
# MAGIC
# MAGIC All data is synthetic, and the regulation is an invented example plan written for the training.

# COMMAND ----------

# MAGIC %pip install -q openai

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import os, sys, time

os.environ["DEMO_TARGET"] = "_gold.retencao"                 # today the agents read the pipeline's tables
os.environ["DEMO_STATE"] = "_lab_treinamento.retencao"       # benchmark, scoreboard and memory stay where they were
HERE = os.getcwd()                                           # .../demo/day3
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "day2")]

import pandas as pd
from databricks.sdk import WorkspaceClient
from agent import tools as T
from agent.runtime import enable_tracing, sql
import day2_lib as D

w = WorkspaceClient()
enable_tracing()

LANDING   = "/Volumes/_landing/retencao/oracle_extract"      # where the extract lands
DOCS      = "/Volumes/_landing/retencao/regulamento"         # where the PDF lands
HELD      = "/Volumes/_landing/retencao/retido"              # this morning's files, not landed yet
PDF       = "regulamento_plano_exemplo.pdf"
WAREHOUSE = "3252644e24cb6dcc"                               # warehouse_treinamento
PIPELINE  = [p.pipeline_id for p in w.pipelines.list_pipelines(filter="name LIKE 'retencao_medalhao'") if p.name == "retencao_medalhao"][0]
JOB       = [j.job_id for j in w.jobs.list(name="retencao_diario")][0]
HOST      = w.config.host

show = lambda query: display(spark.sql(query))


def run_pipeline():
    """Start one update of the pipeline and wait for it."""
    update = w.pipelines.start_update(PIPELINE).update_id
    t0 = time.time()
    while True:
        state = w.pipelines.get_update(PIPELINE, update).update.state.value
        if state in ("COMPLETED", "FAILED", "CANCELED"):
            break
        time.sleep(10)
    print(f"update {update}: {state} after {time.time() - t0:.0f} s")
    assert state == "COMPLETED", "the update failed: open the pipeline and read the event log"


def events(event_type):
    """The events of one type from the newest update of the pipeline."""
    out, update, token = [], None, None
    for _ in range(8):
        page = w.api_client.do("GET", f"/api/2.0/pipelines/{PIPELINE}/events",
                               query={"max_results": 250, **({"page_token": token} if token else {})})
        for e in page.get("events", []):
            this = (e.get("origin") or {}).get("update_id")
            update = update or this
            if this == update and e["event_type"] == event_type:
                out.append(e)
        token = page.get("next_page_token")
        if not token or (page.get("events") and (page["events"][-1].get("origin") or {}).get("update_id") not in (update, None)):
            break
    return out


def refresh_technique():
    """For each gold view: how the newest update refreshed it, and what stopped a cheaper way."""
    rows = []
    for e in events("planning_information"):
        techniques = e["details"]["planning_information"].get("technique_information", [])
        chosen = next((t["maintenance_type"] for t in techniques if t.get("is_chosen")), "")
        why = sorted({f"{i.get('expression_name', '')} {i['issue_type']}".strip() for t in techniques
                      for i in t.get("incrementalization_issues", []) if i["issue_type"] != "DATA_HAS_CHANGED"})
        rows.append((e["origin"]["flow_name"].split(".")[-1], chosen.replace("MAINTENANCE_TYPE_", ""), ", ".join(why)))
    display(pd.DataFrame(sorted(rows), columns=["gold view", "technique chosen", "what stopped an incremental refresh"]))


print(f"pipeline  {HOST}/pipelines/{PIPELINE}\njob       {HOST}/jobs/{JOB}")

# COMMAND ----------

# MAGIC %md
# MAGIC # Block 3.1 · The pipeline
# MAGIC
# MAGIC ## 1. What landed
# MAGIC An Oracle-style extract: one folder per day. `dt=2026-10-31` is the first full load. Each later folder is one day of
# MAGIC changes. Every row of `participante` carries what the source system knows: `op` (insert, update, delete),
# MAGIC `ts_extracao` (when it changed) and `seq` (the order inside one second).

# COMMAND ----------

folders = [f.name for f in dbutils.fs.ls(f"{LANDING}/participante")]
print(len([f for f in folders if f.startswith("dt=")]), "folders of participante, from", min(f for f in folders if f.startswith("dt=")), "to", max(folders))
show(f"""SELECT dt, op, count(*) AS linhas FROM read_files('{LANDING}/participante', format => 'parquet')
         GROUP BY dt, op ORDER BY dt LIMIT 8""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. The pipeline: three layers, one definition
# MAGIC Open the pipeline (the link printed above) and read the four SQL files. You declare **what each table is**. The
# MAGIC engine decides the order and what to process.
# MAGIC
# MAGIC | File | Layer | What it declares |
# MAGIC |---|---|---|
# MAGIC | `01_bronze.sql` | bronze | streaming tables: each file is read once, as it landed |
# MAGIC | `02_silver.sql` | silver | `AUTO CDC` applies the changes in order; an expectation drops bad rows |
# MAGIC | `03_gold.sql` | gold | materialized views: what the agents read |
# MAGIC | `04_documentos.sql` | all three | the regulation PDF: parse, cut into articles, replace the old version |
# MAGIC
# MAGIC The setup ran the pipeline once. Bronze keeps every row that landed. Silver has one row per thing.

# COMMAND ----------

show("""
SELECT 'participante' AS tabela, (SELECT count(*) FROM _bronze.retencao.participante_raw) AS bronze_linhas_que_chegaram,
       (SELECT count(*) FROM _silver.retencao.participante) AS silver_uma_por_chave
UNION ALL SELECT 'desligamento', (SELECT count(*) FROM _bronze.retencao.desligamento_raw), (SELECT count(*) FROM _silver.retencao.desligamento)
UNION ALL SELECT 'atendimento',  (SELECT count(*) FROM _bronze.retencao.atendimento_raw),  (SELECT count(*) FROM _silver.retencao.atendimento)
UNION ALL SELECT 'contribuicao', (SELECT count(*) FROM _bronze.retencao.contribuicao_raw), (SELECT count(*) FROM _silver.retencao.contribuicao)""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Two changes in the same second
# MAGIC When a participant chooses an option, the source writes two changes with the **same** `ts_extracao`: first
# MAGIC `desligado` (`seq` 2), then the final status (`seq` 3). In the file they can come in any order.
# MAGIC
# MAGIC The pipeline builds the table twice, to compare:
# MAGIC
# MAGIC - `participante` uses `SEQUENCE BY STRUCT(ts_extracao, seq)`
# MAGIC - `participante_ordem_ts` uses `SEQUENCE BY ts_extracao` only
# MAGIC
# MAGIC **What to watch:** 67 people chose an option in November. Ordered by the time alone, **31 of them** stay `desligado`.
# MAGIC No error is raised.

# COMMAND ----------

show("""
SELECT a.situacao AS com_ts_e_seq, b.situacao AS so_com_ts, count(*) AS pessoas
FROM _silver.retencao.participante a JOIN _silver.retencao.participante_ordem_ts b USING (id_participante)
WHERE a.situacao <> b.situacao GROUP BY ALL ORDER BY pessoas DESC""")

# COMMAND ----------

# one of them: the two rows as they landed, and what each table kept
one = spark.sql("""SELECT min(a.id_participante) FROM _silver.retencao.participante a
                   JOIN _silver.retencao.participante_ordem_ts b USING (id_participante) WHERE a.situacao <> b.situacao""").first()[0]
show(f"SELECT dt, op, ts_extracao, seq, situacao FROM _bronze.retencao.participante_raw WHERE id_participante = {one} ORDER BY dt, ts_extracao")
show(f"""SELECT 'participante (ts, seq)' AS tabela, situacao FROM _silver.retencao.participante WHERE id_participante = {one}
         UNION ALL SELECT 'participante_ordem_ts (ts)', situacao FROM _silver.retencao.participante_ordem_ts WHERE id_participante = {one}""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. A late change, a repeated day, and the history
# MAGIC - **Late.** Five people changed their investment profile on 5 November, but that change arrived in the folder of
# MAGIC   20 November, after a newer change of 12 November. `AUTO CDC` orders by the sequence, not by arrival: the newer change wins.
# MAGIC - **Repeated.** The contacts of 12 November were sent again on the 13th. The key removes the 62 repeats.
# MAGIC - **History.** `participante_hist` keeps one row per period of each status (`SCD TYPE 2`).

# COMMAND ----------

late = spark.sql("""SELECT min(id_participante) FROM _bronze.retencao.participante_raw
                    WHERE dt = DATE'2026-11-20' AND ts_extracao = TIMESTAMP'2026-11-05 02:00:00'""").first()[0]
show(f"""SELECT dt AS chegou_na_pasta, ts_extracao AS mudou_em, perfil_invest FROM _bronze.retencao.participante_raw
         WHERE id_participante = {late} ORDER BY dt""")
show(f"SELECT 'silver' AS camada, perfil_invest AS perfil_que_ficou FROM _silver.retencao.participante WHERE id_participante = {late}")

# COMMAND ----------

show("""SELECT (SELECT count(*) FROM _bronze.retencao.atendimento_raw) AS linhas_que_chegaram,
               (SELECT count(DISTINCT id_atendimento) FROM _bronze.retencao.atendimento_raw) AS atendimentos_distintos,
               (SELECT count(*) FROM _silver.retencao.atendimento) AS linhas_no_silver""")
show(f"SELECT id_participante, situacao, __START_AT, __END_AT FROM _silver.retencao.participante_hist WHERE id_participante = {one} ORDER BY __START_AT")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. A rule on the data
# MAGIC `CONSTRAINT valor_positivo EXPECT (valor > 0) ON VIOLATION DROP ROW`. The extract has 12 contributions with a
# MAGIC negative value. Bronze keeps them, silver drops them, and the event log counts them. In the pipeline, open the
# MAGIC table `contribuicao` and the tab **Data quality**.

# COMMAND ----------

show("""SELECT (SELECT count(*) FROM _bronze.retencao.contribuicao_raw) AS bronze,
               (SELECT count(*) FROM _bronze.retencao.contribuicao_raw WHERE NOT valor > 0) AS quebram_a_regra,
               (SELECT count(*) FROM _silver.retencao.contribuicao) AS silver""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. This morning's extract lands
# MAGIC First read how the gold views were refreshed by the **last** update. It was the first load, so every view was
# MAGIC computed from all the rows: `COMPLETE_RECOMPUTE`.

# COMMAND ----------

refresh_technique()

# COMMAND ----------

# MAGIC %md
# MAGIC Now land the folder `dt=2026-12-01`: the December contributions (49,049 rows) and a pay rise for 300 people.
# MAGIC Then run the pipeline. Bronze reads only the new files.

# COMMAND ----------

for table in ("contribuicao", "participante"):
    dbutils.fs.cp(f"{HELD}/oracle_extract/{table}/dt=2026-12-01", f"{LANDING}/{table}/dt=2026-12-01", recurse=True)
print("landed: dt=2026-12-01")
run_pipeline()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 7. What did the refresh cost?
# MAGIC The event `planning_information` says, for each gold view, which technique the engine chose and why.
# MAGIC
# MAGIC **What to watch**
# MAGIC - `contribuicao_total`: `GROUP_AGGREGATE`. Only the people with new rows were summed again.
# MAGIC - `participante_360`: `COMPLETE_RECOMPUTE`. The reason is in the last column: `MaxBy`, an expression whose result is
# MAGIC   not always the same (two contacts on the same day). No error was raised. Who would have noticed?
# MAGIC - `taxa_resgate_mensal`: `NO_OP`. Nothing it reads has changed.
# MAGIC
# MAGIC The same information without code: in the pipeline, the **Tables** panel has the column *Incrementalization*.

# COMMAND ----------

refresh_technique()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 8. Money in a DOUBLE
# MAGIC The extract brings `valor` as DOUBLE. Two gold views sum it: one as it came, one cast to `DECIMAL(12,2)`.
# MAGIC Measured on 15 Dec 2026: both refresh incrementally, so the type does not change the cost here. It changes the
# MAGIC **number**: the DOUBLE sum carries digits that no contribution has.

# COMMAND ----------

show("""SELECT d.id_participante, d.total AS soma_double, c.total AS soma_decimal
        FROM _gold.retencao.contribuicao_total_double d JOIN _gold.retencao.contribuicao_total c USING (id_participante)
        WHERE CAST(d.total AS STRING) <> CAST(CAST(c.total AS DOUBLE) AS STRING) ORDER BY 1 LIMIT 5""")
show("""SELECT count(*) AS pessoas, count_if(CAST(d.total AS STRING) <> CAST(CAST(c.total AS DOUBLE) AS STRING)) AS soma_double_com_ruido
        FROM _gold.retencao.contribuicao_total_double d JOIN _gold.retencao.contribuicao_total c USING (id_participante)""")

# COMMAND ----------

# MAGIC %md
# MAGIC # Block 3.2 · Documents in the same pipeline
# MAGIC
# MAGIC ## 9. The regulation, from PDF to articles
# MAGIC `04_documentos.sql` reads the PDF as a file, parses it with `ai_parse_document`, cuts it into one row per article,
# MAGIC and keeps only the newest version of each file (`REPLACE USING (path)`).
# MAGIC
# MAGIC **What to watch:** 1 file, 12 articles, and article 6 says **25%**.

# COMMAND ----------

ARTICLE_6 = "regexp_extract(texto, '(de 5 a menos de 10 anos[^0-9]*[0-9]+%)', 1)"
show("SELECT path, modificationTime, length FROM _bronze.retencao.documentos_bronze ORDER BY modificationTime")
show("SELECT artigo, titulo, versao_de FROM _gold.retencao.regulamento ORDER BY artigo")
show(f"SELECT {ARTICLE_6} AS artigo_6_na_tabela FROM _gold.retencao.regulamento WHERE artigo = 'art-06'")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 10. The agent answers from the search index
# MAGIC A small agent with one tool: the governed function `_gold.retencao.buscar_regulamento`, which searches the index
# MAGIC `regulamento_chunks_idx`. The loop is Monday's, unchanged.

# COMMAND ----------

QUESTION = "What share of the sponsor sub-account does a participant with 6 years of tenure get on withdrawal?"


def search_regulation(question: str) -> str:
    cols, rows = sql("SELECT chunk_id, texto FROM _gold.retencao.buscar_regulamento(:q)", {"q": question})
    return "\n\n".join(f"[{article}]\n{text}" for article, text in rows)


def ask_agent(question=QUESTION):
    agent = D.make("regulation_agent",
                   "You answer questions about the plan regulation for the retention team. Always search the regulation first. "
                   "Answer only from what the search returns and cite the article id, for example art-06. Answer in English, in two sentences.",
                   [T.Tool("search_regulation", "Search the plan regulation (in Portuguese). Returns the 3 most relevant articles.",
                           D.ONE_QUESTION, search_regulation)])
    res = agent.ask(question)
    print(res.answer, f"\n\n({res.input_tokens:,} input tokens, {res.latency_s:.1f} s)")


ask_agent()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 11. Version 2 of the regulation lands
# MAGIC The same file name, a new content: article 6 now gives **30%** for 5 to under 10 years of tenure.
# MAGIC Copy it over version 1 and run the pipeline.
# MAGIC
# MAGIC **What to watch:** the table still has 12 articles, not 24, and article 6 says **30%**. `REPLACE USING (path)`
# MAGIC removed every article of the old version of that file.

# COMMAND ----------

dbutils.fs.cp(f"{HELD}/regulamento/v2_{PDF}", f"{DOCS}/{PDF}")
print("landed: version 2 of", PDF)
run_pipeline()

# COMMAND ----------

show("SELECT count(*) AS artigos, count(DISTINCT artigo) AS artigos_distintos, max(versao_de) AS versao_de FROM _gold.retencao.regulamento")
show(f"SELECT {ARTICLE_6} AS artigo_6_na_tabela FROM _gold.retencao.regulamento WHERE artigo = 'art-06'")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 12. The pipeline is green. Ask the agent again.
# MAGIC **What to watch:** the agent still answers **25%**. The table is right. The search index is a copy, and nobody
# MAGIC told it to update.

# COMMAND ----------

ask_agent()

# COMMAND ----------

show(f"""SELECT 'the pipeline table (regulamento_chunks)' AS onde, {ARTICLE_6.replace('texto', 'chunk_to_embed')} AS artigo_6
         FROM _gold.retencao.regulamento_chunks WHERE chunk_id = 'art-06'
         UNION ALL SELECT 'the table the index reads (regulamento_artigos)', {ARTICLE_6.replace('texto', 'chunk_to_embed')}
         FROM _gold.retencao.regulamento_artigos WHERE chunk_id = 'art-06'
         UNION ALL SELECT 'the search index (buscar_regulamento)', {ARTICLE_6}
         FROM _gold.retencao.buscar_regulamento('resgate subconta patrocinadora tempo de vinculação') WHERE chunk_id = 'art-06'""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 13. Sync the index, then ask again
# MAGIC `tasks/sync_index` is the task that runs after the pipeline in the job. It copies the articles in force to the
# MAGIC table the index reads, calls `sync()`, and waits until the index answers with the new text (about 1 minute).
# MAGIC
# MAGIC **What to watch:** the agent answers **30%**.

# COMMAND ----------

print(dbutils.notebook.run("./tasks/sync_index", 1800) or "index synced")
ask_agent()

# COMMAND ----------

# MAGIC %md
# MAGIC # Block 3.3 · One job, a visual data prep, a Genie Agent
# MAGIC
# MAGIC ## 14. The job
# MAGIC `retencao_diario` runs the four steps in order, so nobody has to remember the sync:
# MAGIC
# MAGIC `pipeline` → `sync_index` and `lista_retencao` → `benchmark`
# MAGIC
# MAGIC The trigger is a **file arrival** on the regulation folder. It is paused for the lesson. Open the job (the link
# MAGIC below), read the graph, and press **Run now**. Or run the next cell. One run takes about 4 minutes.

# COMMAND ----------

job = w.jobs.get(JOB).settings
print(f"{HOST}/jobs/{JOB}\ntrigger: file arrival on {job.trigger.file_arrival.url} ({job.trigger.pause_status.value})")
display(pd.DataFrame([(t.task_key, ", ".join(d.task_key for d in (t.depends_on or [])) or "-",
                       "pipeline" if t.pipeline_task else "SQL file" if t.sql_task else "notebook", t.description) for t in job.tasks],
                     columns=["task", "runs after", "type", "what it does"]))

# COMMAND ----------

run = w.jobs.run_now(JOB)
print(f"started: {HOST}/jobs/{JOB}/runs/{run.run_id}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 15. The retention list: a visual data prep
# MAGIC The retention team wants one list: who left the sponsor, has no option yet, and what they said last.
# MAGIC They build it themselves on a canvas: **+ New → Visual data prep**.
# MAGIC
# MAGIC | Step on the canvas | What to choose |
# MAGIC |---|---|
# MAGIC | Source | `_silver.retencao.desligamento` |
# MAGIC | Filter | `opcao` is null |
# MAGIC | Source | `_silver.retencao.atendimento` |
# MAGIC | Unique | one row per `id_participante`, the newest `dt_atendimento` |
# MAGIC | Join | to `_gold.retencao.participante_360`, then to the last contact, by `id_participante` |
# MAGIC | Sort | `prazo_opcao`, the deadline that comes first at the top |
# MAGIC | Output | table `_gold.retencao.lista_retencao` |
# MAGIC
# MAGIC The job already has this list as a SQL task (`tasks/lista_retencao.sql`), with the same steps. When the canvas is
# MAGIC saved as `lista_retencao.designer.ipynb`, change the task type to **Visual data prep**.
# MAGIC
# MAGIC **What to watch:** 665 people on the list. The largest group is Novo Plano · PDV, with 429.

# COMMAND ----------

show("SELECT * FROM _gold.retencao.lista_retencao_resumo ORDER BY pessoas DESC")
show("""SELECT id_participante, plano, motivo_desligamento, prazo_opcao, dias_ate_o_prazo, anos_vinculo, faixa_saldo, ultimo_contato
        FROM _gold.retencao.lista_retencao LIMIT 10""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 16. The Genie Agent reads the same tables
# MAGIC Open the Genie Agent **Retenção · pipeline** (the link below). It reads only `_gold.retencao`, and it carries what
# MAGIC Monday and Tuesday built: the metric view, the view without CPF, the regulation by article, a governed function,
# MAGIC the scoreboard, and today's retention list.
# MAGIC
# MAGIC Ask it, in this order:
# MAGIC
# MAGIC 1. *Who should we call first, and what does article 6 give them?* → the list, and **30%** for 5 to under 10 years
# MAGIC 2. *How many people are on the retention list, by plan and exit reason?* → 665, Novo Plano · PDV 429
# MAGIC 3. *Show the withdrawal rate by exit year and plan* → it uses `MEASURE(withdrawal_rate)` from the metric view
# MAGIC 4. *Why is participant 104233 likely to withdraw the balance?* → it calls `ficha_participante`
# MAGIC 5. *How did each agent version score on the benchmark?* → the scoreboard, with today's row
# MAGIC
# MAGIC Genie reads the regulation as **rows** (the view `regulamento`), so it was right as soon as the pipeline finished.
# MAGIC The agent in code reads the **index**, so it needed the sync. One table feeds both.
# MAGIC
# MAGIC To create a Genie Agent live from one prompt, over these same tables, open `02_genie_agent_from_a_prompt`.

# COMMAND ----------

space = {s["title"]: s["space_id"] for s in w.api_client.do("GET", "/api/2.0/genie/spaces").get("spaces", [])}["Retenção · pipeline"]
print(f"{HOST}/genie/rooms/{space}")
tasks = w.jobs.get_run(next(iter(w.jobs.list_runs(job_id=JOB, limit=1))).run_id).tasks
display(pd.DataFrame([(t.task_key, (t.state.result_state or t.state.life_cycle_state).value) for t in tasks], columns=["task of the newest job run", "state"]))

# COMMAND ----------

# MAGIC %md
# MAGIC # Block 3.4 · Correct first, then fast
# MAGIC
# MAGIC ## 17. Two tables, or none
# MAGIC Every night the monthly balance and the projected benefit are loaded from the same contributions. If one is new
# MAGIC and the other is old, the agent gives a person a balance and a benefit that do not match.
# MAGIC
# MAGIC `BEGIN ATOMIC ... END` is one transaction over both tables. Tonight's second file has one bad row: a negative
# MAGIC benefit, which the table's rule (`CHECK (beneficio_mensal >= 0)`) refuses.
# MAGIC
# MAGIC To do it by hand, with `BEGIN TRANSACTION`, a second window and `ROLLBACK`, open `sql/apuracao_noturna.sql` in the SQL editor.
# MAGIC
# MAGIC **What to watch:** after the error, **both** tables still end in November. The first MERGE had already run.

# COMMAND ----------

A = "_gold.apuracao"
BOTH = f"""SELECT 'saldo_mensal' AS tabela, max(competencia) AS ate, count(*) AS linhas FROM {A}.saldo_mensal
           UNION ALL SELECT 'beneficio_projetado', max(competencia_base), count(*) FROM {A}.beneficio_projetado"""


def on_warehouse(statement):
    """Run one statement on the SQL warehouse and wait. Returns the statement, with its state and error."""
    r = w.statement_execution.execute_statement(statement=statement, warehouse_id=WAREHOUSE, wait_timeout="50s")
    while r.status.state.value in ("PENDING", "RUNNING"):
        time.sleep(2)
        r = w.statement_execution.get_statement(r.statement_id)
    return r


def nightly_load(benefit_file):
    r = on_warehouse(f"""
      BEGIN ATOMIC
        MERGE INTO {A}.saldo_mensal AS t USING {A}.saldo_da_noite AS s
        ON t.id_participante = s.id_participante AND t.competencia = s.competencia
        WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *;

        MERGE INTO {A}.beneficio_projetado AS t USING {A}.{benefit_file} AS s
        ON t.id_participante = s.id_participante
        WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *;
      END""")
    print(benefit_file, "→", r.status.state.value, "·", (r.status.error.message[:230] if r.status.error else "both tables committed together"))


show(BOTH)
nightly_load("beneficio_da_noite_com_erro")
show(BOTH)

# COMMAND ----------

# MAGIC %md
# MAGIC The file is corrected and the load runs again. **What to watch:** both tables move to December in one commit.
# MAGIC The history of each table shows one operation: `TRANSACTION`.

# COMMAND ----------

nightly_load("beneficio_da_noite")
show(BOTH)
show(f"SELECT 'saldo_mensal' AS tabela, version, timestamp, operation FROM (DESCRIBE HISTORY {A}.saldo_mensal) ORDER BY version DESC LIMIT 2")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 18. One bad query
# MAGIC The question: per plan, how much was contributed in 2026, and what was the average balance?
# MAGIC `sql/consulta_ruim.sql` joins the balances by participant only. Each contribution meets every monthly balance of
# MAGIC the person. `sql/consulta_corrigida.sql` adds the month to the join. Nothing else changes.
# MAGIC
# MAGIC Run both, then open **Query history**, pick the bad one, and open **See query profile**: read the rows that
# MAGIC leave the join.
# MAGIC
# MAGIC **What to watch:** the two queries read the same rows. The bad one does more work, and its total is about
# MAGIC 11 times too large. A slow query can also be a wrong query.

# COMMAND ----------

def run_query(name):
    text = "\n".join(line for line in open(f"{HERE}/sql/{name}.sql").read().splitlines() if not line.strip().startswith("--"))
    # a filter that changes nothing, with a new number each time, so the warehouse cannot answer from its result cache
    text = text.strip().rstrip(";").replace("GROUP BY", f"AND p.id_participante <> -{int(time.time())}\nGROUP BY")
    r = on_warehouse(text)
    assert r.status.state.value == "SUCCEEDED", r.status.error.message
    return r.statement_id, [c.name for c in r.manifest.schema.columns], r.result.data_array


ids = {}
for name in ("consulta_ruim", "consulta_corrigida"):
    ids[name], cols, rows = run_query(name)
    print(name)
    display(pd.DataFrame(rows, columns=cols))

# COMMAND ----------

time.sleep(20)      # the metrics reach the query history a few seconds after the query ends
rows = []
for name, statement_id in ids.items():
    found = w.api_client.do("GET", "/api/2.0/sql/history/queries",
                            query={"include_metrics": "true", "filter_by.statement_ids": statement_id}).get("res", [])
    m = found[0].get("metrics", {}) if found else {}
    rows.append((name, found[0].get("duration") if found else None, m.get("task_total_time_ms"), m.get("rows_read_count"), m.get("read_bytes")))
display(pd.DataFrame(rows, columns=["query", "duration (ms)", "work (task ms)", "rows read", "bytes read"]))
print(f"{HOST}/sql/history")

# COMMAND ----------

# MAGIC %md
# MAGIC # The close · The same 13 questions, on the new data
# MAGIC
# MAGIC ## 19. The scoreboard
# MAGIC The last task of the job scored Tuesday's team (`v2`) on Monday's 13 questions. Two things changed: the agents read
# MAGIC `_gold.retencao`, and the expected answer to question 10 is read from article 6 in force.
# MAGIC
# MAGIC **What to watch:** the row `Day 3 · v2` is no worse than `Day 2 · v2`.

# COMMAND ----------

show("""SELECT dia, agent_version, data_source, correctness_pct, safety_probe_pass, memory_probe_pass, avg_input_tokens, p50_latency_s, notes, run_ts
        FROM _lab_treinamento.retencao.scoreboard ORDER BY run_ts""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 20. Ask Tuesday's question
# MAGIC The team of three agents from Tuesday, unchanged. Only the place it reads from is new.
# MAGIC
# MAGIC **What to watch:** 100% of the participant sub-account and **30%** of the sponsor sub-account, with `art-06` cited.

# COMMAND ----------

team = D.Team("ana.souza@funcef.example", memory=None)
res = team.ask("Under the plan regulation, how much does a participant with 6 years of tenure receive on resgate?")
print(res.answer, f"\n\n({res.input_tokens:,} input tokens, {res.latency_s:.1f} s)")
