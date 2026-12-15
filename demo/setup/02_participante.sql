-- Day 0 · synthetic participants.
-- Every random value is a hash of the participant id, so a rebuild gives identical data.
-- u(k) = pmod(xxhash64(id, k), 1000000) / 1e6  -> uniform in [0, 1)
CREATE OR REPLACE TABLE {{TARGET}}.stg_participante AS
WITH h AS (
  SELECT id AS id_participante,
    pmod(xxhash64(id, 11), 1000000) / 1e6 AS u_plano,
    pmod(xxhash64(id, 12), 1000000) / 1e6 AS u_idade,
    pmod(xxhash64(id, 13), 1000000) / 1e6 AS u_vinculo,
    pmod(xxhash64(id, 14), 1000000) / 1e6 AS u_sexo,
    pmod(xxhash64(id, 15), 1000000) / 1e6 AS u_uf,
    pmod(xxhash64(id, 16), 1000000) / 1e6 AS u_nome,
    pmod(xxhash64(id, 17), 1000000) / 1e6 AS u_sobrenome,
    pmod(xxhash64(id, 18), 1000000) / 1e6 AS u_salario,
    pmod(xxhash64(id, 19), 1000000) / 1e6 AS u_perfil,
    pmod(xxhash64(id, 20), 1000000) / 1e6 AS u_desl,
    pmod(xxhash64(id, 21), 1000000) / 1e6 AS u_motivo,
    pmod(xxhash64(id, 22), 1000000) / 1e6 AS u_dtdesl,
    pmod(xxhash64(id, 23), 1000000) / 1e6 AS u_divida,
    pmod(xxhash64(id, 24), 1000000) / 1e6 AS u_assistido,
    pmod(xxhash64(id, 25), 1000000) / 1e6 AS u_aliquota,
    pmod(xxhash64(id, 26), 1000000) / 1e6 AS u_dia1,
    pmod(xxhash64(id, 27), 1000000) / 1e6 AS u_dia2,
    pmod(xxhash64(id, 28), 1000000000) AS n_cpf
  FROM range(100000, 150000)
),
p AS (
  SELECT *,
    CASE WHEN u_plano < 0.55 THEN 'Novo Plano'
         WHEN u_plano < 0.85 THEN 'REG/REPLAN Saldado'
         ELSE 'REG/REPLAN Não Saldado' END AS plano
  FROM h
),
a AS (
  SELECT *,
    CAST(CASE WHEN plano = 'Novo Plano' THEN 22 + floor(u_idade * 45) ELSE 42 + floor(u_idade * 33) END AS INT) AS idade
  FROM p
),
v AS (
  SELECT *,
    -- Novo Plano exists since 2006 (max 20 years); REG/REPLAN closed to new members long ago (20+ years)
    CAST(CASE WHEN plano = 'Novo Plano' THEN 1 + floor(u_vinculo * least(idade - 21, 20))
              ELSE 20 + floor(u_vinculo * least(idade - 41, 18)) END AS INT) AS anos_vinculo
  FROM a
),
d AS (
  SELECT *,
    date_sub(add_months(DATE'2026-11-30', -12 * idade), CAST(u_dia1 * 360 AS INT)) AS dt_nascimento,
    date_sub(add_months(DATE'2026-11-30', -12 * anos_vinculo), CAST(u_dia2 * 360 AS INT)) AS dt_admissao_patrocinadora
  FROM v
),
c AS (
  SELECT *,
    transform(sequence(1, 9), i -> CAST(substr(lpad(CAST(n_cpf AS STRING), 9, '0'), i, 1) AS INT)) AS dg
  FROM d
),
c1 AS (
  SELECT *,
    CASE WHEN pmod(aggregate(sequence(1, 9), 0, (acc, i) -> acc + element_at(dg, i) * (11 - i)), 11) < 2 THEN 0
         ELSE 11 - pmod(aggregate(sequence(1, 9), 0, (acc, i) -> acc + element_at(dg, i) * (11 - i)), 11) END AS dv1
  FROM c
),
c2 AS (
  SELECT *,
    CASE WHEN pmod(aggregate(sequence(1, 9), 0, (acc, i) -> acc + element_at(dg, i) * (12 - i)) + dv1 * 2, 11) < 2 THEN 0
         ELSE 11 - pmod(aggregate(sequence(1, 9), 0, (acc, i) -> acc + element_at(dg, i) * (12 - i)) + dv1 * 2, 11) END AS dv2
  FROM c1
),
x AS (
  SELECT *,
    -- exits from the sponsor happen between 2016 and Nov 2026, more often recently
    greatest(date_add(dt_admissao_patrocinadora, 365), DATE'2016-01-01') AS inicio_janela_desl
  FROM c2
),
y AS (
  SELECT *,
    CASE
      WHEN idade >= 58 AND u_assistido < 0.6 THEN 'assistido'
      WHEN inicio_janela_desl < DATE'2026-10-25'
           AND u_desl < CASE plano WHEN 'Novo Plano' THEN 0.20 WHEN 'REG/REPLAN Não Saldado' THEN 0.08 ELSE 0.06 END
        THEN 'desligado'
      ELSE 'ativo' END AS status_base
  FROM x
),
z AS (
  SELECT *,
    CASE WHEN status_base = 'desligado'
      THEN date_add(inicio_janela_desl, CAST(floor(pow(u_dtdesl, 0.6) * datediff(DATE'2026-11-20', inicio_janela_desl)) AS INT))
    END AS dt_desligamento
  FROM y
)
SELECT
  id_participante,
  concat(substr(lpad(CAST(n_cpf AS STRING), 9, '0'), 1, 3), '.', substr(lpad(CAST(n_cpf AS STRING), 9, '0'), 4, 3), '.',
         substr(lpad(CAST(n_cpf AS STRING), 9, '0'), 7, 3), '-', CAST(dv1 AS STRING), CAST(dv2 AS STRING)) AS cpf,
  concat(
    element_at(CASE WHEN u_sexo < 0.47
      THEN array('Ana','Beatriz','Camila','Daniela','Elisa','Fernanda','Gabriela','Helena','Isabela','Juliana','Larissa','Mariana','Natália','Patrícia','Renata','Sofia','Tatiana','Vanessa')
      ELSE array('André','Bruno','Carlos','Diego','Eduardo','Felipe','Gustavo','Henrique','Igor','João','Leonardo','Marcelo','Nelson','Otávio','Paulo','Rafael','Sérgio','Thiago') END,
      CAST(1 + floor(u_nome * 18) AS INT)),
    ' ',
    element_at(array('Almeida','Barbosa','Cardoso','Costa','Dias','Ferreira','Gomes','Lima','Martins','Melo','Moreira','Nascimento','Oliveira','Pereira','Ribeiro','Rocha','Santos','Silva','Souza','Teixeira'),
      CAST(1 + floor(u_sobrenome * 20) AS INT))
  ) AS nome,
  dt_nascimento,
  CASE WHEN u_sexo < 0.47 THEN 'F' ELSE 'M' END AS sexo,
  element_at(array('DF','DF','DF','SP','SP','RJ','RJ','MG','BA','RS','PR','PE','CE','GO','SC','PA','AM','ES','MA','MT'), CAST(1 + floor(u_uf * 20) AS INT)) AS uf,
  dt_admissao_patrocinadora,
  plano,
  CASE WHEN plano = 'Novo Plano' THEN element_at(array('Conservador','Moderado','Moderado','Arrojado'), CAST(1 + floor(u_perfil * 4) AS INT)) ELSE 'Não se aplica' END AS perfil_invest,
  CAST(round(CASE WHEN plano = 'Novo Plano' THEN 3000 + u_salario * 9000 + 350 * anos_vinculo
                  ELSE 7000 + u_salario * 12000 + 250 * anos_vinculo END, 2) AS DECIMAL(12,2)) AS salario_participacao,
  CAST(CASE plano WHEN 'Novo Plano' THEN 0.05 + floor(u_aliquota * 8) / 100
                  WHEN 'REG/REPLAN Não Saldado' THEN 0.09 ELSE 0 END AS DECIMAL(4,2)) AS aliquota_contribuicao,
  status_base,
  dt_desligamento,
  CASE WHEN dt_desligamento IS NULL THEN NULL
       WHEN (dt_desligamento BETWEEN DATE'2025-03-01' AND DATE'2025-06-30' OR dt_desligamento >= DATE'2026-09-01') AND u_motivo < 0.7 THEN 'PDV'
       WHEN u_motivo < 0.65 THEN 'pedido'
       ELSE 'demissao' END AS motivo_desligamento,
  CASE WHEN dt_desligamento IS NOT NULL THEN u_divida < 0.30 ELSE u_divida < 0.05 END AS flag_divida
FROM z;

-- The two participants every demo talks about (values chosen so the planted signals are unambiguous).
UPDATE {{TARGET}}.stg_participante SET
  nome = 'Rafael Moreira', dt_nascimento = DATE'1995-03-14', sexo = 'M', uf = 'DF', plano = 'Novo Plano',
  dt_admissao_patrocinadora = DATE'2020-02-03', perfil_invest = 'Arrojado', salario_participacao = 4300.00,
  aliquota_contribuicao = 0.06, status_base = 'desligado', dt_desligamento = DATE'2026-10-15',
  motivo_desligamento = 'PDV', flag_divida = true
WHERE id_participante = 104233;

UPDATE {{TARGET}}.stg_participante SET
  nome = 'Helena Ribeiro', dt_nascimento = DATE'1970-08-21', sexo = 'F', uf = 'RJ', plano = 'REG/REPLAN Não Saldado',
  dt_admissao_patrocinadora = DATE'1998-05-04', perfil_invest = 'Não se aplica', salario_participacao = 21500.00,
  aliquota_contribuicao = 0.09, status_base = 'desligado', dt_desligamento = DATE'2026-09-30',
  motivo_desligamento = 'pedido', flag_divida = false
WHERE id_participante = 104871;
