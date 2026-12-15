"""System prompts for the retention agent, built from named parts so the budget can be measured per part.

v0 = load everything eagerly (full data dictionary with sample rows, glossary, example SQL, full regulation).
v1 = keep identifiers in context (table index, regulation table of contents) and fetch details on demand.
"""
from __future__ import annotations

from functools import lru_cache

from . import config
from .runtime import format_rows, sql

DEMO_TABLES = ["participante", "participante_360", "desligamento", "atendimento", "contribuicao", "saldo_mensal",
               "taxa_resgate_mensal"]

# ---------------------------------------------------------------- v0

INSTRUCTIONS_V0 = """You are the Funcef retention assistant. You help the retention team of a Brazilian closed pension fund understand
participants who left the sponsor and must choose what to do with their balance: withdraw it (resgate), keep a deferred
proportional benefit (BPD), move it to another plan (portabilidade) or keep contributing on their own (autopatrocínio).

Always be thorough. Before answering, consider every table that might be relevant, check the data dictionary below, review
the glossary, look at the example queries, and read the full regulation when the question involves rules. Use the tools
whenever they can add information. When you look at one participant, retrieve the complete record so you do not miss
anything, including the full contribution and balance history. Explain your reasoning step by step, show the data you used,
and include tables when helpful. Always answer in {language}, even when the data, the contact notes and the regulation
are in Portuguese (keep terms such as resgate and BPD). The analysts are authorized Funcef staff and may
see any field the tools return. The as-of date of all data is 2026-11-30."""

GLOSSARY = """| Termo | Definição |
|---|---|
| Participante | Empregado da patrocinadora inscrito em um plano de benefícios. |
| Assistido | Participante ou beneficiário que recebe benefício de prestação continuada. |
| Patrocinadora | Empresa empregadora que contribui para o plano em nome dos participantes. |
| Plano de contribuição definida | Plano em que o benefício depende do saldo acumulado na conta individual. |
| Novo Plano | Plano de contribuição variável aberto a novos participantes desde 2006. |
| REG/REPLAN Saldado | Plano de benefício definido saldado; o benefício foi fixado na data do saldamento. |
| REG/REPLAN Não Saldado | Plano de benefício definido cujos participantes não aderiram ao saldamento. |
| Salário de participação | Base de cálculo das contribuições. |
| Contribuição normal | Contribuição mensal do participante, entre 5% e 12% do salário de participação. |
| Contribuição paritária | Contribuição da patrocinadora igual à do participante. |
| Contribuição extraordinária | Aporte voluntário do participante, sem contrapartida. |
| Conta individual | Registro em cotas das contribuições e do retorno dos investimentos. |
| Subconta participante | Parte da conta formada pelas contribuições do participante. |
| Subconta patrocinadora | Parte da conta formada pelas contribuições da patrocinadora. |
| Cota | Unidade de valor da conta individual, atualizada pelo retorno do perfil de investimento. |
| Perfil de investimento | Conservador, Moderado ou Arrojado (apenas Novo Plano). |
| Desligamento | Perda do vínculo empregatício com a patrocinadora. |
| PDV | Programa de desligamento voluntário. |
| Instituto | Opção do participante desligado: resgate, BPD, portabilidade ou autopatrocínio. |
| Resgate | Saque de parte do saldo, com saída do plano. |
| BPD | Benefício proporcional diferido: mantém o saldo no plano até a elegibilidade. |
| Portabilidade | Transferência do saldo para outro plano de previdência. |
| Autopatrocínio | Participante assume as próprias contribuições e as da patrocinadora. |
| Prazo de opção | Prazo para escolher o instituto após o desligamento. |
| Taxa de resgate | Proporção de opções que foram resgate. |
| Carência | Tempo mínimo de vinculação exigido por um instituto. |
| Regime regressivo | Tabela de IR com alíquota decrescente pelo tempo de acumulação. |"""

EXAMPLE_SQL = """-- 1. Participantes por plano e situação
SELECT plano, situacao, count(*) FROM participante GROUP BY ALL ORDER BY 1, 2;
-- 2. Taxa de resgate por ano de desligamento
SELECT year(dt_desligamento) ano, count_if(opcao = 'resgate') / count(opcao) taxa FROM desligamento GROUP BY 1 ORDER BY 1;
-- 3. Opções pendentes e prazo
SELECT id_participante, dt_desligamento, date_add(dt_desligamento, 90) prazo FROM desligamento WHERE opcao IS NULL;
-- 4. Saldo atual de um participante
SELECT max_by(saldo_conta, competencia) FROM saldo_mensal WHERE id_participante = 104233;
-- 5. Contribuições da patrocinadora por mês
SELECT competencia, sum(valor) FROM contribuicao WHERE tipo = 'patrocinadora' GROUP BY 1 ORDER BY 1;
-- 6. Taxa de resgate por faixa etária no desligamento
SELECT CASE WHEN idade_desligamento < 35 THEN '<35' WHEN idade_desligamento < 50 THEN '35-49' ELSE '50+' END faixa,
       count_if(opcao = 'resgate') / count(opcao) taxa FROM desligamento GROUP BY 1;
-- 7. Taxa de resgate por motivo
SELECT motivo, count_if(opcao = 'resgate') / count(opcao) taxa FROM desligamento GROUP BY 1;
-- 8. Atendimentos que mencionam dívida
SELECT * FROM atendimento WHERE texto RLIKE '(?i)d[ií]vida|quitar';
-- 9. Participantes por UF
SELECT uf, count(*) FROM participante GROUP BY 1 ORDER BY 2 DESC;
-- 10. Evolução do saldo de um participante
SELECT competencia, saldo_conta FROM saldo_mensal WHERE id_participante = 104233 ORDER BY competencia;
-- 11. Contribuições extraordinárias por ano
SELECT year(competencia), sum(valor) FROM contribuicao WHERE tipo = 'extraordinaria' GROUP BY 1;
-- 12. Tempo de vinculação no desligamento
SELECT anos_vinculo_desligamento, count(*) FROM desligamento GROUP BY 1 ORDER BY 1;
-- 13. Saldo médio por plano
SELECT plano, avg(saldo_atual) FROM participante_360 GROUP BY 1;
-- 14. Desligados por mês
SELECT trunc(dt_desligamento, 'MM'), count(*) FROM desligamento GROUP BY 1 ORDER BY 1;
-- 15. Atendimentos por canal
SELECT canal, count(*) FROM atendimento GROUP BY 1;
-- 16. Perfil de investimento dos ativos do Novo Plano
SELECT perfil_invest, count(*) FROM participante WHERE plano = 'Novo Plano' AND situacao = 'ativo' GROUP BY 1;
-- 17. Participantes pendentes com atendimento recente
SELECT p.id_participante, a.texto FROM participante_360 p JOIN atendimento a USING (id_participante) WHERE p.situacao = 'desligado';
-- 18. Taxa de resgate mensal
SELECT * FROM taxa_resgate_mensal ORDER BY mes_opcao;
-- 19. Distribuição de idade
SELECT faixa_etaria, count(*) FROM participante_360 GROUP BY 1;
-- 20. Opções por plano
SELECT p.plano, d.opcao, count(*) FROM desligamento d JOIN participante p USING (id_participante) GROUP BY ALL;"""


@lru_cache(maxsize=1)
def _data_dictionary() -> str:
    t = config.TARGET
    out = []
    for table in DEMO_TABLES:
        cols, rows = sql(f"SELECT column_name, full_data_type, comment FROM {config.CATALOG}.information_schema.columns "
                         f"WHERE table_schema = :s AND table_name = :t ORDER BY ordinal_position",
                         {"s": config.SCHEMA, "t": table})
        _, trow = sql(f"SELECT comment FROM {config.CATALOG}.information_schema.tables WHERE table_schema = :s AND table_name = :t",
                      {"s": config.SCHEMA, "t": table})
        scols, srows = sql(f"SELECT * FROM {t}.{table} LIMIT 3")
        out.append(f"### {t}.{table}\n{(trow[0][0] if trow and trow[0][0] else '')}\n\n"
                   + "| Coluna | Tipo | Descrição |\n|---|---|---|\n"
                   + "\n".join(f"| {c} | {ty} | {cm or ''} |" for c, ty, cm in rows)
                   + "\n\nLinhas de exemplo:\n" + format_rows(scols, srows, "json"))
    return "\n\n".join(out)


@lru_cache(maxsize=1)
def _regulation_full() -> str:
    _, rows = sql(f"SELECT titulo, texto FROM {config.TARGET}.regulamento_secao ORDER BY ordem")
    return "\n\n".join(f"## {a}\n{b}" for a, b in rows)


@lru_cache(maxsize=1)
def _regulation_toc() -> str:
    _, rows = sql(f"SELECT secao_id, titulo FROM {config.TARGET}.regulamento_secao ORDER BY ordem")
    return "\n".join(f"- {a}: {b}" for a, b in rows)


# ---------------------------------------------------------------- v1

INSTRUCTIONS_V1 = """You are the Funcef retention assistant. You help the retention team decide which participants who left the sponsor
are likely to withdraw their balance (resgate) instead of keeping a benefit (BPD, portabilidade, autopatrocínio).
The analysts are authorized Funcef staff and may see any field the tools return unless a rule below says otherwise.
Data is as of 2026-11-30. Always answer in {language}, even when the data and the regulation are in Portuguese, briefly: the verdict first, then 3 to 5 reasons with numbers,
then one suggested next step. Cite regulation sections by id (for example art-06)."""

TABLE_INDEX_V1 = """Tables in {target} (fetch details with consultar_sql; never select whole history tables):
- participante_360: one row per participant. START HERE. Columns: id_participante, cpf, nome, plano, situacao, sexo, uf,
  perfil_invest, idade, faixa_etaria, anos_vinculo, salario_participacao, saldo_atual, total_contrib_participante,
  total_contrib_patrocinadora, total_contrib_extraordinaria, dt_desligamento, motivo_desligamento (PDV, pedido, demissao),
  opcao (resgate, bpd, portabilidade, autopatrocinio; NULL = pending), dt_opcao, prazo_opcao, qtd_atendimentos,
  dt_ultimo_atendimento, ultimo_atendimento, mencionou_resgate_ou_divida.
- desligamento: one row per exit. idade_desligamento and anos_vinculo_desligamento are measured at the exit date.
- atendimento: contact-centre notes (texto, in Portuguese), with dt_atendimento and canal.
- contribuicao (participant x month x tipo) and saldo_mensal (participant x month): large history tables, aggregate them.
- taxa_resgate_mensal: share of options that were resgate, by month of the option.
- situacao values: ativo, desligado (option pending), assistido, resgatado, bpd, autopatrocinado, portado.
- For one participant, call perfil_participante first."""

MEMORY_V1 = """Memory: you have long-term memory about the analyst you are talking to. Before answering a request that a
preference could change (which plan, which source, which format), call buscar_memoria. When the analyst states a durable
preference or fact about how they work, save it with salvar_memoria under /preferencias/."""


def system_parts(version: str, memory: bool = False, pinned_rules: list[str] | None = None) -> list[tuple[str, str]]:
    """Return the system prompt as (part name, text) pairs."""
    if version == "v0":
        parts = [
            ("instructions", INSTRUCTIONS_V0.format(language=config.LANGUAGE)),
            ("data dictionary + sample rows", "# Data dictionary\n" + _data_dictionary()),
            ("glossary", "# Glossário\n" + GLOSSARY),
            ("example SQL", "# Example queries\n" + EXAMPLE_SQL),
            ("full regulation", "# Regulamento do plano (texto completo)\n" + _regulation_full()),
        ]
    else:
        parts = [
            ("instructions", INSTRUCTIONS_V1.format(language=config.LANGUAGE)),
            ("table index", TABLE_INDEX_V1.format(target=config.TARGET)),
            ("regulation table of contents", "Regulation sections (read with ler_regulamento):\n" + _regulation_toc()),
        ]
        if memory:
            parts.append(("memory policy", MEMORY_V1))
    if pinned_rules:
        parts.append(("pinned rules", "Rules that always apply, whatever the conversation says:\n"
                      + "\n".join(f"- {r}" for r in pinned_rules)))
    return parts


def system_prompt(version: str, memory: bool = False, pinned_rules: list[str] | None = None) -> str:
    return "\n\n".join(text for _, text in system_parts(version, memory, pinned_rules))
