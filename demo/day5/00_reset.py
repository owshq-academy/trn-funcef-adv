# Databricks notebook source
# MAGIC %md
# MAGIC # Day 5 · Back to the state of 09:00
# MAGIC Run it before class and after each rehearsal. The order matters: the policies go first, the tags after them.

# COMMAND ----------

for politica in ("mask_cpf", "mask_saldo"):
    try:
        spark.sql(f"DROP POLICY {politica} ON CATALOG _gold")
        print(politica, "· policy dropped")
    except Exception as e:
        print(politica, "·", str(e).splitlines()[0][:160])

# COMMAND ----------

for coluna in ("cpf", "saldo_atual"):
    try:
        spark.sql(f"UNSET TAG ON COLUMN _gold.retencao.participante_360.{coluna} pii")
        print(coluna, "· tag removed")
    except Exception as e:
        print(coluna, "·", str(e).splitlines()[0][:160])

# COMMAND ----------

display(spark.sql("SHOW POLICIES ON CATALOG _gold"))
display(spark.sql("SELECT cpf, saldo_atual FROM _gold.retencao.participante_360 WHERE id_participante = 104233"))

# COMMAND ----------

# MAGIC %md
# MAGIC ### The tool of Tuesday's agent
# MAGIC The same function as on Tuesday, over the production table. Block 5.2 looks for it in the lineage.

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE FUNCTION _gold.retencao.perfil_participante(id BIGINT)
# MAGIC RETURNS TABLE (id_participante BIGINT, plano STRING, idade INT, anos_vinculo INT, faixa_saldo STRING,
# MAGIC                motivo_desligamento STRING, opcao STRING, prazo_opcao DATE, ultimo_atendimento STRING)
# MAGIC COMMENT 'Retention case. The profile of one participant, with no name and no CPF. Synthetic data.'
# MAGIC RETURN SELECT id_participante, plano, idade, anos_vinculo,
# MAGIC               CASE WHEN saldo_atual < 60000  THEN 'under R$ 60 thousand'
# MAGIC                    WHEN saldo_atual < 300000 THEN 'R$ 60 to 300 thousand'
# MAGIC                    ELSE 'over R$ 300 thousand' END,
# MAGIC               motivo_desligamento, opcao, prazo_opcao, ultimo_atendimento
# MAGIC        FROM _gold.retencao.participante_360 WHERE participante_360.id_participante = id

# COMMAND ----------

# MAGIC %md
# MAGIC ### The scoreboard, with the price column empty
# MAGIC A copy of the final lines of `_lab_treinamento.retencao.scoreboard`, from the training workspace. Block 5.3 fills the last column.

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE _gold.retencao.scoreboard
# MAGIC COMMENT 'Retention case. Copy of the final lines of the training scoreboard, 14 to 16 December 2026.' AS
# MAGIC SELECT dia, agent_version, CAST(correctness_pct AS DOUBLE) AS correctness_pct, CAST(avg_input_tokens AS DOUBLE) AS avg_input_tokens,
# MAGIC        CAST(NULL AS DOUBLE) AS cost_per_answer_usd
# MAGIC FROM VALUES ('Day 1', 'v0', 84.6, 29574), ('Day 1', 'v1', 100.0, 6979), ('Day 2', 'v2', 84.6, 9396), ('Day 3', 'v2', 84.6, 9676)
# MAGIC      AS t(dia, agent_version, correctness_pct, avg_input_tokens)
