-- Day 3 · block 3.1 · SILVER: types, keys and order.
-- You do not write the MERGE. You name the key, the order, and what a delete looks like.

-- One current row per participant (type 1).
CREATE OR REFRESH STREAMING TABLE _silver.retencao.participante
COMMENT 'Silver. One current row per participant. Changes applied in order by AUTO CDC. Synthetic data.'
TBLPROPERTIES ('delta.enableRowTracking' = 'true', 'delta.enableDeletionVectors' = 'true');

CREATE FLOW participante_cdc AS AUTO CDC INTO _silver.retencao.participante
FROM STREAM(participante_raw)
KEYS (id_participante)
APPLY AS DELETE WHEN op = 'D'
SEQUENCE BY STRUCT(ts_extracao, seq)                       -- seq breaks the tie when two changes share one timestamp
COLUMNS * EXCEPT (op, ts_extracao, seq, arquivo, dt, _rescued_data)
STORED AS SCD TYPE 1;

-- The same changes, kept as history of situacao (type 2).
CREATE OR REFRESH STREAMING TABLE _silver.retencao.participante_hist
COMMENT 'Silver. History of situacao per participant: __START_AT and __END_AT. Synthetic data.';

CREATE FLOW participante_hist_cdc AS AUTO CDC INTO _silver.retencao.participante_hist
FROM STREAM(participante_raw)
KEYS (id_participante)
APPLY AS DELETE WHEN op = 'D'
SEQUENCE BY STRUCT(ts_extracao, seq)
COLUMNS id_participante, plano, situacao
STORED AS SCD TYPE 2
TRACK HISTORY ON (situacao);

-- THE COMMON MISTAKE, kept on purpose for step 2 of the demo: the order is the timestamp alone.
CREATE OR REFRESH STREAMING TABLE _silver.retencao.participante_ordem_ts
COMMENT 'Demo only. The same flow as participante, ordered by ts_extracao alone. Compare it with participante.';

CREATE FLOW participante_ordem_ts_cdc AS AUTO CDC INTO _silver.retencao.participante_ordem_ts
FROM STREAM(participante_raw)
KEYS (id_participante)
APPLY AS DELETE WHEN op = 'D'
SEQUENCE BY ts_extracao                                    -- two changes at 02:00:00: nothing says which one is last
COLUMNS id_participante, plano, situacao
STORED AS SCD TYPE 1;

-- One row per exit from the sponsor. The option arrives later, as an update.
CREATE OR REFRESH STREAMING TABLE _silver.retencao.desligamento
COMMENT 'Silver. One row per participant who left the sponsor. opcao is NULL while the option is pending. Synthetic data.'
TBLPROPERTIES ('delta.enableRowTracking' = 'true', 'delta.enableDeletionVectors' = 'true');

CREATE FLOW desligamento_cdc AS AUTO CDC INTO _silver.retencao.desligamento
FROM STREAM(desligamento_raw)
KEYS (id_participante)
APPLY AS DELETE WHEN op = 'D'
SEQUENCE BY STRUCT(ts_extracao, seq)
COLUMNS * EXCEPT (op, ts_extracao, seq, arquivo, dt, _rescued_data)
STORED AS SCD TYPE 1;

-- The same row can arrive twice (a batch that was sent again). The key removes the repeat.
CREATE OR REFRESH STREAMING TABLE _silver.retencao.atendimento
COMMENT 'Silver. One row per contact-centre note. A batch sent twice is kept once. Synthetic data.'
TBLPROPERTIES ('delta.enableRowTracking' = 'true', 'delta.enableDeletionVectors' = 'true');

CREATE FLOW atendimento_cdc AS AUTO CDC INTO _silver.retencao.atendimento
FROM STREAM(atendimento_raw)
KEYS (id_atendimento)
SEQUENCE BY ts_extracao
COLUMNS * EXCEPT (ts_extracao, arquivo, dt, _rescued_data)
STORED AS SCD TYPE 1;

-- New rows, never changed: an append flow, with a rule on what a good row is.
CREATE OR REFRESH STREAMING TABLE _silver.retencao.contribuicao (
  CONSTRAINT valor_positivo EXPECT (valor > 0) ON VIOLATION DROP ROW,
  CONSTRAINT tipo_conhecido EXPECT (tipo IN ('participante', 'patrocinadora', 'extraordinaria'))
)
COMMENT 'Silver. One row per participant, month and type. valor is still the DOUBLE that landed. Synthetic data.'
TBLPROPERTIES ('delta.enableRowTracking' = 'true', 'delta.enableDeletionVectors' = 'true')
AS SELECT id_participante, competencia, tipo, valor
FROM STREAM(contribuicao_raw);

CREATE OR REFRESH STREAMING TABLE _silver.retencao.saldo_mensal
COMMENT 'Silver. Account balance per participant and month. Synthetic data.'
TBLPROPERTIES ('delta.enableRowTracking' = 'true', 'delta.enableDeletionVectors' = 'true')
AS SELECT id_participante, competencia, saldo_conta, qtd_cotas
FROM STREAM(saldo_mensal_raw);
