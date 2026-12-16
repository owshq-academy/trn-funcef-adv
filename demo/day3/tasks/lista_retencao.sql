-- Job task · The retention list
--
-- The retention team wants one list: who left the sponsor, has not chosen an option yet, and what they said last.
-- In block 3.3 the team builds these same steps on a canvas, as a visual data prep (lista_retencao.designer.ipynb).
-- This file is the same list in SQL, so the job has the task from the first day:
--
--   source desligamento → filter "no option yet" → source atendimento → unique (the last contact of each person)
--   → join → sort by the deadline → output lista_retencao → count by plan and exit reason
--
-- No CPF, no name, and the balance is a range. All data is synthetic.

CREATE OR REPLACE TABLE _gold.retencao.lista_retencao
COMMENT 'The retention list: one row per participant who left the sponsor and has no option yet, with the last contact. The deadline that comes first is at the top. No CPF, no name. Synthetic data.'
AS
WITH sem_opcao AS (                               -- filter: left the sponsor, no option yet
  SELECT id_participante, dt_desligamento, motivo
  FROM _silver.retencao.desligamento
  WHERE opcao IS NULL
),
ultimo_contato AS (                               -- unique: one row per person, the newest contact
  SELECT id_participante, dt_atendimento, canal, texto
  FROM _silver.retencao.atendimento
  QUALIFY row_number() OVER (PARTITION BY id_participante ORDER BY dt_atendimento DESC, id_atendimento DESC) = 1
)
SELECT s.id_participante, p.plano, s.motivo AS motivo_desligamento, s.dt_desligamento,
       p.prazo_opcao, datediff(p.prazo_opcao, DATE'2026-11-30') AS dias_ate_o_prazo,
       p.idade, p.anos_vinculo,
       CASE WHEN p.saldo_atual < 60000 THEN 'under R$ 60 thousand' WHEN p.saldo_atual < 300000 THEN 'R$ 60 to 300 thousand'
            WHEN p.saldo_atual < 1000000 THEN 'R$ 300 thousand to 1 million' ELSE 'over R$ 1 million' END AS faixa_saldo,
       c.dt_atendimento AS dt_ultimo_contato, c.canal AS canal_ultimo_contato, c.texto AS ultimo_contato
FROM sem_opcao s
JOIN _gold.retencao.participante_360 p USING (id_participante)
LEFT JOIN ultimo_contato c USING (id_participante)
ORDER BY p.prazo_opcao, s.id_participante;

CREATE OR REPLACE VIEW _gold.retencao.lista_retencao_resumo
COMMENT 'The retention list counted by plan and exit reason.'
AS SELECT plano, motivo_desligamento, count(*) AS pessoas, min(prazo_opcao) AS primeiro_prazo
FROM _gold.retencao.lista_retencao GROUP BY plano, motivo_desligamento;

SELECT * FROM _gold.retencao.lista_retencao_resumo ORDER BY pessoas DESC;
