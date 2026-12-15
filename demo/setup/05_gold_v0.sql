-- Day 0 · gold v0: the hand-built prototype the agent starts on. Day 3 replaces it with a pipeline.
CREATE OR REPLACE TABLE {{TARGET}}.participante_360
COMMENT 'Gold v0 (prototype, built by CTAS). One row per participant with the latest balance, exit and option, and contact-centre signals. As-of date 2026-11-30.'
AS
WITH s AS (
  SELECT id_participante, max_by(saldo_conta, competencia) AS saldo_atual
  FROM {{TARGET}}.saldo_mensal GROUP BY 1
),
c AS (
  SELECT id_participante,
    sum(CASE WHEN tipo = 'participante' THEN valor END) AS total_contrib_participante,
    sum(CASE WHEN tipo = 'patrocinadora' THEN valor END) AS total_contrib_patrocinadora,
    sum(CASE WHEN tipo = 'extraordinaria' THEN valor END) AS total_contrib_extraordinaria
  FROM {{TARGET}}.contribuicao GROUP BY 1
),
a AS (
  SELECT id_participante, count(*) AS qtd_atendimentos, max(dt_atendimento) AS dt_ultimo_atendimento,
    max_by(texto, dt_atendimento) AS ultimo_atendimento,
    max(CASE WHEN texto RLIKE '(?i)resgat|d[ií]vida|quitar|negativad|financiamento' THEN 1 ELSE 0 END) = 1 AS mencionou_resgate_ou_divida
  FROM {{TARGET}}.atendimento GROUP BY 1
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
FROM {{TARGET}}.participante p
LEFT JOIN s USING (id_participante)
LEFT JOIN c USING (id_participante)
LEFT JOIN {{TARGET}}.desligamento d USING (id_participante)
LEFT JOIN a USING (id_participante);

CREATE OR REPLACE TABLE {{TARGET}}.taxa_resgate_mensal
COMMENT 'Gold v0 (prototype). Share of institute options that were resgate, by month of the option.'
AS
SELECT trunc(dt_opcao, 'MM') AS mes_opcao,
  count(*) AS opcoes,
  count_if(opcao = 'resgate') AS resgates,
  round(count_if(opcao = 'resgate') / count(*), 4) AS taxa_resgate
FROM {{TARGET}}.desligamento
WHERE opcao IS NOT NULL
GROUP BY 1;

DROP TABLE IF EXISTS {{TARGET}}.stg_espinha;
DROP TABLE IF EXISTS {{TARGET}}.stg_participante;
