-- Day 3 · block 3.1 · BRONZE: the extract files, as they landed.
-- A streaming table over read_files reads each file once. Nothing is fixed here.
-- The tables here have no catalog and no schema in their names: they go to the default ones of the pipeline,
-- set in resources/pipeline.yml. The other layers use the parameters silver, gold and landing, set in the same file.

CREATE OR REFRESH STREAMING TABLE participante_raw
COMMENT 'Bronze. One row per change to a participant, as landed: op (I, U, D), ts_extracao, seq. Synthetic data.'
AS SELECT *, _metadata.file_name AS arquivo
FROM STREAM read_files('${landing}/oracle_extract/participante/', format => 'parquet');

CREATE OR REFRESH STREAMING TABLE desligamento_raw
COMMENT 'Bronze. One row per change to an exit from the sponsor, as landed. Synthetic data.'
AS SELECT *, _metadata.file_name AS arquivo
FROM STREAM read_files('${landing}/oracle_extract/desligamento/', format => 'parquet');

CREATE OR REFRESH STREAMING TABLE atendimento_raw
COMMENT 'Bronze. Contact-centre notes as landed. One batch was sent twice, so some rows are repeated. Synthetic data.'
AS SELECT *, _metadata.file_name AS arquivo
FROM STREAM read_files('${landing}/oracle_extract/atendimento/', format => 'parquet');

CREATE OR REFRESH STREAMING TABLE contribuicao_raw
COMMENT 'Bronze. Contributions as landed: new rows only. valor arrives as DOUBLE. Synthetic data.'
AS SELECT *, _metadata.file_name AS arquivo
FROM STREAM read_files('${landing}/oracle_extract/contribuicao/', format => 'parquet');

CREATE OR REFRESH STREAMING TABLE saldo_mensal_raw
COMMENT 'Bronze. Monthly balances as landed: new rows only. Synthetic data.'
AS SELECT *, _metadata.file_name AS arquivo
FROM STREAM read_files('${landing}/oracle_extract/saldo_mensal/', format => 'parquet');
