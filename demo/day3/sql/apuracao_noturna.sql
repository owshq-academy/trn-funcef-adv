-- Day 3 · block 3.4 · The nightly load: two tables change, or neither does.
-- Run it in the SQL editor, on warehouse_treinamento, ONE STATEMENT AT A TIME.
--
-- The case. The monthly balance and the projected benefit are computed from the same contributions.
-- If one is new and the other is old, the agent gives a person a balance and a benefit that do not match.
--
-- Both tables have catalog commits turned on ('delta.feature.catalogManaged' = 'supported').
-- 00_setup (step "apuracao") puts them back to November. All data is synthetic.

USE CATALOG _gold;
USE SCHEMA apuracao;

-- 0 · before: both tables end in November
SELECT 'saldo_mensal' AS tabela, max(competencia) AS ate, count(*) AS linhas FROM saldo_mensal
UNION ALL
SELECT 'beneficio_projetado', max(competencia_base), count(*) FROM beneficio_projetado;

-- 1 · by hand, with tonight's files. The second file has one bad row: a negative benefit.
BEGIN TRANSACTION;

MERGE INTO saldo_mensal AS t
USING saldo_da_noite AS s
ON t.id_participante = s.id_participante AND t.competencia = s.competencia
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

-- Inside the transaction, saldo_mensal already ends in December.
-- Open a SECOND editor tab and run the SELECT of step 0 there: that reader still sees November.
SELECT max(competencia) AS ate_nesta_transacao FROM saldo_mensal;

MERGE INTO beneficio_projetado AS t
USING beneficio_da_noite_com_erro AS s          -- one row breaks the rule beneficio_mensal >= 0
ON t.id_participante = s.id_participante
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

ROLLBACK;

-- Run the SELECT of step 0 again: both tables still end in November. Old, but they agree.

-- 2 · in the job: one statement. It commits at the end, or rolls back by itself on an error.
BEGIN ATOMIC
  MERGE INTO saldo_mensal AS t
  USING saldo_da_noite AS s
  ON t.id_participante = s.id_participante AND t.competencia = s.competencia
  WHEN MATCHED THEN UPDATE SET *
  WHEN NOT MATCHED THEN INSERT *;

  MERGE INTO beneficio_projetado AS t
  USING beneficio_da_noite AS s                 -- the corrected file
  ON t.id_participante = s.id_participante
  WHEN MATCHED THEN UPDATE SET *
  WHEN NOT MATCHED THEN INSERT *;
END;

-- 3 · after: both tables end in December, and each history shows one TRANSACTION commit
SELECT 'saldo_mensal' AS tabela, max(competencia) AS ate, count(*) AS linhas FROM saldo_mensal
UNION ALL
SELECT 'beneficio_projetado', max(competencia_base), count(*) FROM beneficio_projetado;

SELECT version, timestamp, operation FROM (DESCRIBE HISTORY saldo_mensal) ORDER BY version DESC LIMIT 3;
