-- Day 3 · block 3.1 · GOLD: what the agent reads. A materialized view is always equal to its query.
-- Nobody writes the order of the steps: the pipeline reads it from the queries.

-- The table Monday built by hand with CREATE OR REPLACE TABLE, now declared.
CREATE OR REFRESH MATERIALIZED VIEW _gold.retencao.participante_360
COMMENT 'Gold. One row per participant with the latest balance, exit and option, and contact-centre signals. As-of date 2026-11-30. Synthetic data.'
AS
WITH s AS (
  SELECT id_participante, max_by(saldo_conta, competencia) AS saldo_atual
  FROM _silver.retencao.saldo_mensal WHERE competencia <= DATE'2026-11-30' GROUP BY 1
),
c AS (
  SELECT id_participante,
    sum(CASE WHEN tipo = 'participante'   THEN CAST(valor AS DECIMAL(12,2)) END) AS total_contrib_participante,
    sum(CASE WHEN tipo = 'patrocinadora'  THEN CAST(valor AS DECIMAL(12,2)) END) AS total_contrib_patrocinadora,
    sum(CASE WHEN tipo = 'extraordinaria' THEN CAST(valor AS DECIMAL(12,2)) END) AS total_contrib_extraordinaria
  FROM _silver.retencao.contribuicao WHERE competencia <= DATE'2026-11-30' GROUP BY 1
),
a AS (
  SELECT id_participante, count(*) AS qtd_atendimentos, max(dt_atendimento) AS dt_ultimo_atendimento,
    max_by(texto, dt_atendimento) AS ultimo_atendimento,
    max(CASE WHEN texto RLIKE '(?i)resgat|d[ií]vida|quitar|negativad|financiamento' THEN 1 ELSE 0 END) = 1 AS mencionou_resgate_ou_divida
  FROM _silver.retencao.atendimento GROUP BY 1
)
SELECT
  p.id_participante, p.cpf, p.nome, p.plano, p.situacao, p.sexo, p.uf, p.perfil_invest,
  CAST(floor(months_between(DATE'2026-11-30', p.dt_nascimento) / 12) AS INT) AS idade,
  CASE WHEN floor(months_between(DATE'2026-11-30', p.dt_nascimento) / 12) < 35 THEN 'até 34'
       WHEN floor(months_between(DATE'2026-11-30', p.dt_nascimento) / 12) < 50 THEN '35 a 49'
       ELSE '50 ou mais' END AS faixa_etaria,
  CAST(floor(months_between(coalesce(d.dt_desligamento, DATE'2026-11-30'), p.dt_admissao_patrocinadora) / 12) AS INT) AS anos_vinculo,
  p.salario_participacao,
  s.saldo_atual,
  c.total_contrib_participante, c.total_contrib_patrocinadora, c.total_contrib_extraordinaria,
  d.dt_desligamento, d.motivo AS motivo_desligamento, d.opcao, d.dt_opcao,
  CASE WHEN d.id_participante IS NOT NULL AND d.opcao IS NULL THEN date_add(d.dt_desligamento, 90) END AS prazo_opcao,
  coalesce(a.qtd_atendimentos, 0) AS qtd_atendimentos,
  a.dt_ultimo_atendimento, a.ultimo_atendimento,
  coalesce(a.mencionou_resgate_ou_divida, false) AS mencionou_resgate_ou_divida
FROM _silver.retencao.participante p
LEFT JOIN s USING (id_participante)
LEFT JOIN c USING (id_participante)
LEFT JOIN _silver.retencao.desligamento d USING (id_participante)
LEFT JOIN a USING (id_participante);

CREATE OR REFRESH MATERIALIZED VIEW _gold.retencao.taxa_resgate_mensal
COMMENT 'Gold. Share of options that were resgate, by month of the option. Synthetic data.'
AS SELECT trunc(dt_opcao, 'MM') AS mes_opcao,
  count(*) AS opcoes,
  count_if(opcao = 'resgate') AS resgates,
  round(count_if(opcao = 'resgate') / count(*), 4) AS taxa_resgate
FROM _silver.retencao.desligamento
WHERE opcao IS NOT NULL
GROUP BY 1;

-- THE PLANTED DEFECT (steps 3 and 4 of the demo). Two views, one cast apart.
-- This one sums the DOUBLE as it landed. Read its planning_information event after each update.
CREATE OR REFRESH MATERIALIZED VIEW _gold.retencao.contribuicao_total_double
COMMENT 'Demo only. Total contributions per participant, summed over a DOUBLE. Compare its refresh with contribuicao_total.'
AS SELECT id_participante, SUM(valor) AS total
FROM _silver.retencao.contribuicao GROUP BY id_participante;

-- The fix: an exact sum. The source has row tracking (see 02_silver.sql).
CREATE OR REFRESH MATERIALIZED VIEW _gold.retencao.contribuicao_total
COMMENT 'Gold. Total contributions per participant, as an exact DECIMAL sum. Synthetic data.'
AS SELECT id_participante, SUM(CAST(valor AS DECIMAL(12,2))) AS total        -- was SUM(valor), a DOUBLE
FROM _silver.retencao.contribuicao GROUP BY id_participante;
