-- Day 3 · block 3.4 · The same question, with one fix: the join also uses the month.
-- The data did not change, and the warehouse did not change. Only the query did.
-- Compare with consulta_ruim.sql in the query profile: the rows that leave the join, the time, and the total.

SELECT p.plano,
       round(sum(c.valor) / 1e6, 1) AS contribuido_2026_milhoes,
       round(avg(s.saldo_conta) / 1e3, 1) AS saldo_medio_mil
FROM _silver.retencao.participante p
JOIN _silver.retencao.contribuicao c ON c.id_participante = p.id_participante
JOIN _silver.retencao.saldo_mensal s ON s.id_participante = c.id_participante
                                    AND s.competencia = c.competencia          -- the fix
WHERE c.competencia >= DATE'2026-01-01' AND c.competencia < DATE'2026-12-01'
GROUP BY p.plano
ORDER BY p.plano;
