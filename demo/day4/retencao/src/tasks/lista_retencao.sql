-- Job task · The retention list
--
-- Who left the sponsor, has not chosen an option yet, and what they said last.
-- The names of the schemas arrive as task parameters (:silver and :gold), set in resources/job.yml.
-- No CPF, no name, and the balance is a range. All data is synthetic.

CREATE OR REPLACE TABLE IDENTIFIER(:gold || '.lista_retencao')
COMMENT 'The retention list: one row per participant who left the sponsor and has no option yet, with the last contact. The deadline that comes first is at the top. No CPF, no name. Synthetic data.'
AS
WITH sem_opcao AS (                               -- filter: left the sponsor, no option yet
  SELECT id_participante, dt_desligamento, motivo
  FROM IDENTIFIER(:silver || '.desligamento')
  WHERE opcao IS NULL
),
ultimo_contato AS (                               -- unique: one row per person, the newest contact
  SELECT id_participante, dt_atendimento, canal, texto
  FROM IDENTIFIER(:silver || '.atendimento')
  QUALIFY row_number() OVER (PARTITION BY id_participante ORDER BY dt_atendimento DESC, id_atendimento DESC) = 1
)
SELECT s.id_participante, p.plano, s.motivo AS motivo_desligamento, s.dt_desligamento,
       p.prazo_opcao, datediff(p.prazo_opcao, DATE'2026-11-30') AS dias_ate_o_prazo,
       p.idade, p.anos_vinculo,
       CASE WHEN p.saldo_atual < 60000 THEN 'under R$ 60 thousand' WHEN p.saldo_atual < 300000 THEN 'R$ 60 to 300 thousand'
            WHEN p.saldo_atual < 1000000 THEN 'R$ 300 thousand to 1 million' ELSE 'over R$ 1 million' END AS faixa_saldo,
       c.dt_atendimento AS dt_ultimo_contato, c.canal AS canal_ultimo_contato, c.texto AS ultimo_contato
FROM sem_opcao s
JOIN IDENTIFIER(:gold || '.participante_360') p USING (id_participante)
LEFT JOIN ultimo_contato c USING (id_participante)
ORDER BY p.prazo_opcao, s.id_participante;

SELECT plano, motivo_desligamento, count(*) AS pessoas, min(prazo_opcao) AS primeiro_prazo
FROM IDENTIFIER(:gold || '.lista_retencao')
GROUP BY plano, motivo_desligamento
ORDER BY pessoas DESC;
