-- Day 3 · block 3.4 · One bad query. Run it on warehouse_treinamento.
-- Then open Query history → this query → See query profile, and read the join before you change anything.
--
-- The question: per plan, how much was contributed in 2026, and what was the average balance in 2026?
-- What is wrong: the join to saldo_mensal uses only the participant. Each contribution of a person meets
-- every monthly balance of that person, so the join returns far more rows than it reads.
-- It is slower, and the total is also wrong: every contribution is counted once per month of balance.

SELECT p.plano,
       round(sum(c.valor) / 1e6, 1) AS contribuido_2026_milhoes,
       round(avg(s.saldo_conta) / 1e3, 1) AS saldo_medio_mil
FROM _silver.retencao.participante p
JOIN _silver.retencao.contribuicao c ON c.id_participante = p.id_participante
JOIN _silver.retencao.saldo_mensal s ON s.id_participante = c.id_participante
WHERE c.competencia >= DATE'2026-01-01' AND c.competencia < DATE'2026-12-01'
  AND s.competencia >= DATE'2026-01-01' AND s.competencia < DATE'2026-12-01'
GROUP BY p.plano
ORDER BY p.plano;
