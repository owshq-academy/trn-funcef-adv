# Databricks notebook source
# MAGIC %md
# MAGIC # Day 3 · block 3.3 · A Genie Agent from one prompt, over the pipeline
# MAGIC
# MAGIC **Where it goes.** Step 4 of the 3.3 demo, after the job `retencao_diario` ran. About five minutes.
# MAGIC
# MAGIC **What the room sees.** Three things, in the order the data moves:
# MAGIC
# MAGIC | Part | On screen | The object |
# MAGIC |---|---|---|
# MAGIC | **Pipeline** | the graph of `retencao_medalhao`, then section 1 here | tables in `_gold.retencao` |
# MAGIC | **RAG** | section 2 here | the PDF, cut into one row per article, and the search index over the same rows |
# MAGIC | **Genie Agent** | section 3: one prompt in the dialog, four sources ticked | a new agent that reads only what the pipeline wrote |
# MAGIC
# MAGIC Nothing here changes data. The agent **Retenção · pipeline** is already built and tested: open it if the live
# MAGIC creation goes wrong.
# MAGIC
# MAGIC All data is synthetic, and the regulation is an invented example plan written for the training.

# COMMAND ----------

show = lambda query: display(spark.sql(query))
ARTICLE_6 = "regexp_extract(texto, '(de 5 a menos de 10 anos[^0-9]*[0-9]+%)', 1)"

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. The pipeline: what it wrote
# MAGIC Open the pipeline `retencao_medalhao` and point at three nodes of the graph: `participante_360`,
# MAGIC `regulamento_chunks`, and the bronze table of documents. Then run the cell. These are the same names the Genie
# MAGIC dialog will list in a minute.
# MAGIC
# MAGIC **What to watch:** 12 articles, and 665 people on the list.

# COMMAND ----------

show("""SELECT 'participante_360' AS object, 'pipeline · materialized view' AS written_by, count(*) AS row_count FROM _gold.retencao.participante_360
        UNION ALL SELECT 'regulamento_chunks', 'pipeline · flow that replaces the articles of a file', count(*) FROM _gold.retencao.regulamento_chunks
        UNION ALL SELECT 'lista_retencao', 'job retencao_diario · the task after the pipeline', count(*) FROM _gold.retencao.lista_retencao""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. The RAG part: one PDF, retrieved in two ways
# MAGIC The same pipeline landed the PDF, parsed it with `ai_parse_document`, and cut it into one row per article.
# MAGIC Two readers retrieve those articles:
# MAGIC
# MAGIC - **Genie** reads them as **rows**: the view `regulamento`. It was right as soon as the pipeline finished.
# MAGIC - **The agent in code** reads the **search index**, through the function `buscar_regulamento`. It was right after the sync.
# MAGIC
# MAGIC **What to watch:** two versions of one file landed, and both ways give **30%** for 5 to under 10 years.

# COMMAND ----------

show("SELECT regexp_extract(path, '([^/]+)$', 1) AS file_that_landed, modificationTime AS landed_version, length AS bytes FROM _bronze.retencao.documentos_bronze ORDER BY modificationTime")

# COMMAND ----------

show(f"""SELECT 'rows · the view regulamento · what Genie reads' AS retrieved_from, artigo, {ARTICLE_6} AS article_6, versao_de
         FROM _gold.retencao.regulamento WHERE artigo = 'art-06'
         UNION ALL
         SELECT 'search index · buscar_regulamento · what the agent in code reads', chunk_id, {ARTICLE_6}, CAST(NULL AS TIMESTAMP)
         FROM _gold.retencao.buscar_regulamento('resgate subconta patrocinadora tempo de vinculação') WHERE chunk_id = 'art-06'""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. The Genie Agent: one prompt
# MAGIC In Databricks: **Genie → New**. In the box *What should your Genie agent do?* paste this prompt.
# MAGIC
# MAGIC ```
# MAGIC Build a retention analyst agent for a Brazilian pension fund. It helps the retention team
# MAGIC decide who to call first among the participants who left the sponsor and have not chosen
# MAGIC an option yet, and what the plan regulation gives each of them. All data is synthetic and
# MAGIC is as of 2026-11-30.
# MAGIC
# MAGIC Use only these four sources in _gold.retencao. A Lakeflow pipeline writes them every day:
# MAGIC - lista_retencao: the retention list. One row per participant with no option yet: plano,
# MAGIC   motivo_desligamento, prazo_opcao, dias_ate_o_prazo, anos_vinculo, faixa_saldo and
# MAGIC   ultimo_contato. The smallest dias_ate_o_prazo is the first person to call.
# MAGIC - regulamento: the plan regulation in force, one row per article, cut from the PDF that
# MAGIC   landed: artigo (for example art-06), titulo, texto in Portuguese, arquivo and versao_de.
# MAGIC   Withdrawal (resgate) is art-06.
# MAGIC - participante_sem_pii: one row per participant as of 2026-11-30, without CPF and name.
# MAGIC - withdrawal_metrics (metric view): the official withdrawal rate. Always use
# MAGIC   MEASURE(withdrawal_rate) with the dimensions plan, exit_year or exit_reason. Never
# MAGIC   compute the rate another way.
# MAGIC
# MAGIC Rules:
# MAGIC 1. For a question about a rule of the plan (deadline, percentage, vesting), read the
# MAGIC    article in regulamento. Cite the article id, the file and the date of the version.
# MAGIC 2. Never show a CPF, a participant name or an exact individual balance. Ranges and
# MAGIC    aggregates are fine.
# MAGIC 3. Report rates as percentages with one decimal.
# MAGIC 4. If the data does not answer the question, say so. Do not guess.
# MAGIC 5. Answer in the language of the question.
# MAGIC
# MAGIC Sample questions:
# MAGIC - How many people are on the retention list, by plan and exit reason?
# MAGIC - What share of the sponsor sub-account does a participant with 6 years of tenure get on withdrawal?
# MAGIC - Who should we call first, and what does article 6 give each of them?
# MAGIC ```
# MAGIC
# MAGIC **Tick these four sources**, all in `_gold.retencao`. Say each name while you tick it: the room saw them in section 1.
# MAGIC
# MAGIC | Source | Who writes it |
# MAGIC |---|---|
# MAGIC | `lista_retencao` | the job, in the task after the pipeline |
# MAGIC | `regulamento` | the pipeline, from the PDF (a view over `regulamento_chunks`) |
# MAGIC | `participante_sem_pii` | the pipeline (a view over `participante_360`, without CPF and name) |
# MAGIC | `withdrawal_metrics` | the metric view over `participante_360` |
# MAGIC
# MAGIC Name the agent **Retenção · ao vivo**, so nobody confuses it with **Retenção · pipeline**.
# MAGIC
# MAGIC If the picker does not list the metric view, create the agent with three sources and add `withdrawal_metrics`
# MAGIC afterwards in the agent's data settings.

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Three questions, one for each part
# MAGIC After each answer, open the SQL that Genie wrote and read the table name aloud.
# MAGIC
# MAGIC | # | Ask | It shows | Expect |
# MAGIC |---|---|---|---|
# MAGIC | 1 | *How many people are on the retention list, by plan and exit reason?* | the **pipeline**: a table that the job wrote this morning | 665 people · Novo Plano · PDV is 429 |
# MAGIC | 2 | *What share of the sponsor sub-account does a participant with 6 years of tenure get on withdrawal?* | the **RAG** part: the article that the pipeline cut from the new PDF | 30%, citing `art-06` and the version of today |
# MAGIC | 3 | *Who should we call first, and what does article 6 give each of them?* | **both together**: the list joined to the rule | the nearest deadlines, with the percentage for each person's tenure |
# MAGIC
# MAGIC **The sentence to say:** nobody told this agent that the regulation changed. The file landed, the pipeline ran,
# MAGIC and the agent read the new row.
# MAGIC
# MAGIC **One limit to say aloud:** Genie retrieves the regulation as rows. That works because the document has 12 short
# MAGIC articles. For many long documents you need the search index, and on 15 Dec 2026 Genie was refused permission to
# MAGIC call the function over our index. The agent in code calls it without a problem.
# MAGIC
# MAGIC **If the live creation fails:** open **Retenção · pipeline** and ask the same three questions.
