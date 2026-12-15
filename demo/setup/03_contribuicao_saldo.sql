-- Day 0 · monthly contributions and account balances, Jan 2016 to Nov 2026.
-- One row per participant and month while they are linked to the sponsor (assistidos excluded).
CREATE OR REPLACE TABLE {{TARGET}}.stg_espinha AS
SELECT p.id_participante, m AS competencia, CAST(months_between(m, DATE'2016-01-01') AS INT) AS k
FROM {{TARGET}}.stg_participante p
LATERAL VIEW explode(sequence(
  greatest(trunc(p.dt_admissao_patrocinadora, 'MM'), DATE'2016-01-01'),
  least(coalesce(trunc(p.dt_desligamento, 'MM'), DATE'2026-11-01'), DATE'2026-11-01'),
  INTERVAL 1 MONTH)) AS m
WHERE p.status_base <> 'assistido';

CREATE OR REPLACE TABLE {{TARGET}}.contribuicao AS
WITH base AS (
  SELECT e.id_participante, e.competencia, e.k,
    CAST(round(p.salario_participacao * p.aliquota_contribuicao * pow(1.05, -(2026 - year(e.competencia))), 2) AS DECIMAL(12,2)) AS valor_normal
  FROM {{TARGET}}.stg_espinha e
  JOIN {{TARGET}}.stg_participante p USING (id_participante)
  WHERE p.aliquota_contribuicao > 0
)
SELECT id_participante, competencia, 'participante' AS tipo, valor_normal AS valor FROM base
UNION ALL
SELECT id_participante, competencia, 'patrocinadora' AS tipo, valor_normal AS valor FROM base
UNION ALL
SELECT id_participante, competencia, 'extraordinaria' AS tipo,
       CAST(500 + pmod(xxhash64(id_participante, k, 32), 4500) AS DECIMAL(12,2)) AS valor
FROM base
-- participant 104233 gets no extra contributions: the demo needs that balance clearly under BRL 60k
WHERE pmod(xxhash64(id_participante, k, 31), 1000) < 15
  AND id_participante <> 104233;

-- Balance = opening balance (contributions before 2016) + contributions, growing about 0.6% a month.
CREATE OR REPLACE TABLE {{TARGET}}.saldo_mensal AS
WITH c AS (
  SELECT id_participante, competencia, sum(valor) AS aporte
  FROM {{TARGET}}.contribuicao GROUP BY ALL
),
s AS (
  SELECT e.id_participante, e.competencia, e.k, coalesce(c.aporte, 0) AS aporte,
    CASE WHEN p.plano = 'REG/REPLAN Saldado'
      THEN p.salario_participacao * 0.55 * 0.08 * greatest(months_between(DATE'2016-01-01', p.dt_admissao_patrocinadora), 0) * 1.6
      ELSE p.salario_participacao * 0.55 * p.aliquota_contribuicao * 2 * greatest(months_between(DATE'2016-01-01', p.dt_admissao_patrocinadora), 0) * 0.8
    END AS saldo_ini
  FROM {{TARGET}}.stg_espinha e
  JOIN {{TARGET}}.stg_participante p USING (id_participante)
  LEFT JOIN c USING (id_participante, competencia)
),
v AS (
  SELECT id_participante, competencia, k,
    saldo_ini * pow(1.006, k + 1)
      + pow(1.006, k) * sum(aporte / pow(1.006, k)) OVER (PARTITION BY id_participante ORDER BY competencia ROWS UNBOUNDED PRECEDING) AS saldo
  FROM s
)
SELECT id_participante, competencia,
  CAST(round(saldo, 2) AS DECIMAL(14,2)) AS saldo_conta,
  CAST(round(saldo / (10 * pow(1.006, k)), 6) AS DECIMAL(18,6)) AS qtd_cotas
FROM v;
