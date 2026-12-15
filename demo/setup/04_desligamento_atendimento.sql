-- Day 0 · exits from the sponsor, the institute option each participant chose, and contact-centre notes.
-- Planted signals: resgate is more likely under 35, under 8 years of tenure, balance under BRL 60k,
-- PDV exits and a contact that mentions debt. It is less likely at 50+ and 20+ years of tenure.
CREATE OR REPLACE TABLE {{TARGET}}.desligamento AS
WITH ult AS (
  SELECT id_participante, max_by(saldo_conta, competencia) AS saldo_desligamento
  FROM {{TARGET}}.saldo_mensal GROUP BY 1
),
b AS (
  SELECT p.id_participante, p.dt_desligamento, p.motivo_desligamento AS motivo,
    CAST(floor(months_between(p.dt_desligamento, p.dt_nascimento) / 12) AS INT) AS idade_desligamento,
    CAST(floor(months_between(p.dt_desligamento, p.dt_admissao_patrocinadora) / 12) AS INT) AS anos_vinculo_desligamento,
    u.saldo_desligamento, p.flag_divida,
    pmod(xxhash64(p.id_participante, 41), 1000000) / 1e6 AS u_pend,
    pmod(xxhash64(p.id_participante, 42), 1000000) / 1e6 AS u_op,
    pmod(xxhash64(p.id_participante, 43), 1000000) / 1e6 AS u_op2,
    pmod(xxhash64(p.id_participante, 44), 1000000) / 1e6 AS u_dtop
  FROM {{TARGET}}.stg_participante p
  LEFT JOIN ult u USING (id_participante)
  WHERE p.dt_desligamento IS NOT NULL
),
s AS (
  SELECT *,
    1 / (1 + exp(-(
      -0.6
      + 1.3 * CAST(idade_desligamento < 35 AS INT)
      + 0.9 * CAST(anos_vinculo_desligamento < 8 AS INT)
      + 1.0 * CAST(saldo_desligamento < 60000 AS INT)
      + 0.9 * CAST(motivo = 'PDV' AS INT)
      + 1.2 * CAST(flag_divida AS INT)
      - 1.4 * CAST(idade_desligamento >= 50 AS INT)
      - 0.8 * CAST(anos_vinculo_desligamento >= 20 AS INT)
    ))) AS p_resgate,
    date_add(dt_desligamento, CAST(15 + floor(u_dtop * 75) AS INT)) AS dt_opcao_candidata
  FROM b
),
o AS (
  SELECT *,
    (id_participante IN (104233, 104871))
      OR (dt_desligamento >= DATE'2026-09-01' AND u_pend < 0.85)
      OR dt_opcao_candidata > DATE'2026-11-30' AS pendente
  FROM s
)
SELECT id_participante, dt_desligamento, motivo, idade_desligamento, anos_vinculo_desligamento, saldo_desligamento,
  CASE WHEN pendente THEN NULL ELSE dt_opcao_candidata END AS dt_opcao,
  CASE WHEN pendente THEN NULL
       WHEN u_op < p_resgate THEN 'resgate'
       WHEN u_op2 < 0.55 THEN 'bpd'
       WHEN u_op2 < 0.80 THEN 'autopatrocinio'
       ELSE 'portabilidade' END AS opcao
FROM o;

CREATE OR REPLACE TABLE {{TARGET}}.participante AS
SELECT p.id_participante, p.cpf, p.nome, p.dt_nascimento, p.sexo, p.uf, p.dt_admissao_patrocinadora, p.plano,
  p.perfil_invest, p.salario_participacao, p.aliquota_contribuicao,
  CASE WHEN p.status_base = 'assistido' THEN 'assistido'
       WHEN d.id_participante IS NULL THEN 'ativo'
       WHEN d.opcao IS NULL THEN 'desligado'
       WHEN d.opcao = 'resgate' THEN 'resgatado'
       WHEN d.opcao = 'bpd' THEN 'bpd'
       WHEN d.opcao = 'autopatrocinio' THEN 'autopatrocinado'
       ELSE 'portado' END AS situacao
FROM {{TARGET}}.stg_participante p
LEFT JOIN {{TARGET}}.desligamento d USING (id_participante);

CREATE OR REPLACE TABLE {{TARGET}}.atendimento AS
WITH desl AS (
  SELECT d.id_participante, d.dt_desligamento, p.flag_divida, n
  FROM {{TARGET}}.desligamento d
  JOIN {{TARGET}}.stg_participante p USING (id_participante)
  LATERAL VIEW explode(sequence(1, 1 + CAST(pmod(xxhash64(d.id_participante, 51), 3) AS INT))) AS n
  WHERE d.id_participante NOT IN (104233, 104871)
),
ativos AS (
  SELECT id_participante, flag_divida, 1 AS n
  FROM {{TARGET}}.stg_participante
  WHERE status_base = 'ativo' AND pmod(xxhash64(id_participante, 52), 1000) < 160
),
todos AS (
  SELECT id_participante, n,
    date_add(dt_desligamento, CAST(pmod(xxhash64(id_participante, n, 53), greatest(datediff(DATE'2026-11-30', dt_desligamento), 1)) AS INT)) AS dt_atendimento,
    CASE WHEN n = 1 AND flag_divida THEN 'resgate_divida'
         ELSE element_at(array('beneficio','portabilidade','prazo_opcao','simulacao','beneficio'), CAST(1 + pmod(xxhash64(id_participante, n, 54), 5) AS INT)) END AS assunto
  FROM desl
  UNION ALL
  SELECT id_participante, n,
    date_add(DATE'2025-01-01', CAST(pmod(xxhash64(id_participante, 55), 699) AS INT)) AS dt_atendimento,
    CASE WHEN flag_divida THEN 'emprestimo'
         ELSE element_at(array('cadastro','senha','extrato','perfil_invest','emprestimo'), CAST(1 + pmod(xxhash64(id_participante, 56), 5) AS INT)) END AS assunto
  FROM ativos
)
SELECT
  CAST(900000 + row_number() OVER (ORDER BY dt_atendimento, id_participante, n) AS BIGINT) AS id_atendimento,
  id_participante, dt_atendimento,
  element_at(array('telefone','chat','e-mail','presencial'), CAST(1 + pmod(xxhash64(id_participante, n, 57), 4) AS INT)) AS canal,
  assunto,
  element_at(CASE assunto
    WHEN 'resgate_divida' THEN array(
      'Fui desligado e preciso quitar uma dívida. Quero saber quanto consigo resgatar do plano e em quanto tempo o dinheiro cai na conta.',
      'Estou com o nome negativado e pensando em resgatar o saldo todo. Qual o valor líquido depois do imposto?',
      'Preciso do dinheiro para pagar o financiamento. Como faço para pedir o resgate?')
    WHEN 'beneficio' THEN array(
      'Quero entender como fica a renda mensal se eu mantiver o plano até a aposentadoria.',
      'Se eu optar pelo BPD, quando começo a receber o benefício e como ele é corrigido?',
      'Gostaria de uma simulação do benefício vitalício mantendo o saldo no plano.')
    WHEN 'portabilidade' THEN array(
      'Meu novo empregador tem previdência fechada. Como funciona a portabilidade do saldo?',
      'Posso levar o saldo para um plano de banco? Perco alguma parte?',
      'Quais documentos preciso para portar o saldo para outra entidade?')
    WHEN 'prazo_opcao' THEN array(
      'Até quando tenho para escolher entre resgate, BPD, portabilidade ou autopatrocínio?',
      'O que acontece se eu não fizer a opção dentro do prazo?',
      'Recebi o extrato de desligamento. Qual o prazo para decidir?')
    WHEN 'simulacao' THEN array(
      'Pedi uma simulação comparando resgate e BPD e ainda não recebi.',
      'A simulação mostra valores diferentes do extrato. Podem revisar?',
      'Quero comparar o valor do resgate com o da portabilidade.')
    WHEN 'cadastro' THEN array(
      'Preciso atualizar meu endereço e telefone.',
      'Mudei de estado civil, como atualizo meus dependentes?',
      'Meu e-mail cadastrado está errado.')
    WHEN 'senha' THEN array(
      'Não consigo acessar o autoatendimento.',
      'Esqueci minha senha do aplicativo.',
      'O token de acesso não chega no celular.')
    WHEN 'extrato' THEN array(
      'Quero o extrato de contribuições do último ano.',
      'O informe de rendimentos não apareceu no site.',
      'Minha contribuição de outubro não aparece no extrato.')
    WHEN 'perfil_invest' THEN array(
      'Quero mudar meu perfil de investimento para conservador.',
      'Qual foi a rentabilidade do perfil arrojado este ano?',
      'Quando posso trocar de perfil de investimento?')
    ELSE array(
      'Quero renegociar meu empréstimo, as parcelas estão pesando.',
      'Posso usar o saldo do plano para quitar o empréstimo?',
      'Estou com dívidas e queria saber se posso antecipar algum valor do plano.')
  END, CAST(1 + pmod(xxhash64(id_participante, n, 58), 3) AS INT)) AS texto
FROM todos
UNION ALL
SELECT * FROM VALUES
  (CAST(999001 AS BIGINT), CAST(104233 AS BIGINT), DATE'2026-10-20', 'telefone', 'resgate_divida',
   'Saí no PDV e preciso quitar a dívida do financiamento do carro. Quero saber quanto consigo resgatar e em quanto tempo o dinheiro cai na conta.'),
  (CAST(999002 AS BIGINT), CAST(104233 AS BIGINT), DATE'2026-11-05', 'chat', 'simulacao',
   'Pedi a simulação de resgate na semana passada. Quanto da parte da patrocinadora eu levo se resgatar agora?'),
  (CAST(999003 AS BIGINT), CAST(104871 AS BIGINT), DATE'2026-10-08', 'presencial', 'beneficio',
   'Saí depois de 28 anos de casa. Quero entender a renda mensal vitalícia se eu mantiver o plano e se compensa optar pelo BPD.')
  AS t(id_atendimento, id_participante, dt_atendimento, canal, assunto, texto);
