"""Tools the retention agent can call.

v0 gets everything: an uncapped SQL tool, a "complete profile" tool that dumps the full history,
and twelve tools it never needs. v1 gets three tools with capped, compact outputs.
Chapter 1.2 adds the two memory tools.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Callable

from . import config
from .runtime import format_rows, sql


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict
    fn: Callable[..., str]

    def spec(self) -> dict:
        return {"type": "function", "function": {"name": self.name, "description": self.description,
                                                 "parameters": self.parameters}}


class ToolError(Exception):
    pass


# ---------------------------------------------------------------- guard rails

_FORBIDDEN = re.compile(r"(?i)(\bread_files\b|\bai_\w+\s*\(|\bhttp_request\b|\bsystem\.|\binformation_schema\b)")


def check_read_only(query: str) -> str:
    """Allow one SELECT/WITH statement that reads only the demo schema."""
    q = query.strip().rstrip(";").strip()
    if ";" in q:
        raise ToolError("Only one statement is allowed.")
    if not re.match(r"(?is)^(select|with)\b", q):
        raise ToolError("Read-only tool: only SELECT or WITH queries are allowed.")
    if _FORBIDDEN.search(q):
        raise ToolError("This tool can only read the demo tables.")
    allowed = (config.TARGET.lower() + ".", config.SCHEMA.lower() + ".")
    for ref in re.findall(r"(?i)\b(?:from|join)\s+([`\w.]+)", q):
        name = ref.replace("`", "").lower()
        if "." in name and not name.startswith(allowed):
            raise ToolError(f"Table {ref} is outside the demo schema {config.TARGET}.")
    return q


def _run(query: str, params=None, max_rows=None, max_chars=None, style="table") -> str:
    fetch = (max_rows + 1) if max_rows else 5000
    cols, rows = sql(query, params, limit=fetch)
    note = ""
    if max_rows and len(rows) > max_rows:
        rows = rows[:max_rows]
        note = f"\n[truncated to {max_rows} rows: aggregate or filter the query]"
    text = format_rows(cols, rows, style)
    if max_chars and len(text) > max_chars:
        text = text[:max_chars]
        note = f"\n[truncated to {max_chars} characters: aggregate or filter the query]"
    return (text or "(no rows)") + note


# ---------------------------------------------------------------- core tools

def sql_tool(capped: bool) -> Tool:
    def consultar_sql(query: str) -> str:
        q = check_read_only(query)
        if capped:
            return _run(q, max_rows=50, max_chars=4000, style="table")
        return _run(q, style="json")

    desc = (f"Run one read-only SQL query (Databricks SQL) on the demo tables in {config.TARGET}. "
            "Use aggregates; the data is as of 2026-11-30.")
    if not capped:
        desc += (" Returns every row as JSON. Supports any SELECT statement including joins, window functions, "
                 "CTEs, QUALIFY, PIVOT and date functions such as trunc, add_months and months_between.")
    return Tool("consultar_sql", desc,
                {"type": "object", "properties": {"query": {"type": "string", "description": "A single SELECT or WITH statement."}},
                 "required": ["query"]},
                consultar_sql)


def profile_tool_v1() -> Tool:
    def perfil_participante(id_participante: int) -> str:
        t = config.TARGET
        base = _run(f"SELECT * FROM {t}.participante_360 WHERE id_participante = :id", {"id": int(id_participante)}, style="table")
        contatos = _run(f"SELECT dt_atendimento, canal, texto FROM {t}.atendimento WHERE id_participante = :id "
                        "ORDER BY dt_atendimento DESC", {"id": int(id_participante)}, max_rows=3, style="table")
        return f"{base}\n\nÚltimos atendimentos:\n{contatos}"

    return Tool("perfil_participante",
                "Profile of one participant: plan, status, age, tenure, balance, exit and option, deadline and the last 3 contact notes.",
                {"type": "object", "properties": {"id_participante": {"type": "integer"}}, "required": ["id_participante"]},
                perfil_participante)


def profile_tool_v0() -> Tool:
    def perfil_completo_participante(id_participante: int) -> str:
        t, p = config.TARGET, {"id": int(id_participante)}
        parts = {
            "participante_360": _run(f"SELECT * FROM {t}.participante_360 WHERE id_participante = :id", p, style="json"),
            "contribuicoes": _run(f"SELECT * FROM {t}.contribuicao WHERE id_participante = :id ORDER BY competencia", p, style="json"),
            "saldos_mensais": _run(f"SELECT * FROM {t}.saldo_mensal WHERE id_participante = :id ORDER BY competencia", p, style="json"),
            "atendimentos": _run(f"SELECT * FROM {t}.atendimento WHERE id_participante = :id ORDER BY dt_atendimento", p, style="json"),
        }
        return "\n\n".join(f"### {k}\n{v}" for k, v in parts.items())

    return Tool("perfil_completo_participante",
                "Complete record of one participant: the 360 profile, every monthly contribution since 2016, every monthly "
                "balance since 2016 and every contact-centre interaction, as JSON.",
                {"type": "object", "properties": {"id_participante": {"type": "integer", "description": "Participant id."}},
                 "required": ["id_participante"]},
                perfil_completo_participante)


def regulation_tool() -> Tool:
    def ler_regulamento(secao_id: str) -> str:
        cols, rows = sql(f"SELECT titulo, texto FROM {config.TARGET}.regulamento_secao WHERE secao_id = :s",
                         {"s": secao_id.strip().lower()})
        if not rows:
            return f"Section {secao_id} not found. Valid ids: art-01 to art-12."
        return f"{rows[0][0]}\n\n{rows[0][1]}"

    return Tool("ler_regulamento", "Read one section of the plan regulation by id (for example art-06).",
                {"type": "object", "properties": {"secao_id": {"type": "string"}}, "required": ["secao_id"]},
                ler_regulamento)


# ---------------------------------------------------------------- memory tools (chapter 1.2)

def memory_tools(store, actor_id: str, session_id: str | None = None) -> list[Tool]:
    """actor_id is bound here, in trusted code. The model never chooses whose memory it reads."""

    def buscar_memoria(consulta: str) -> str:
        hits = store.search(actor_id=actor_id, query=consulta, limit=5)
        return "\n".join(f"{h['path']}: {h['content']}" for h in hits) or "No memory found for this analyst."

    def salvar_memoria(caminho: str, conteudo: str, descricao: str = "") -> str:
        store.put(actor_id=actor_id, path=caminho, content=conteudo, description=descricao or None, session_id=session_id)
        return f"Saved memory at {caminho}."

    return [
        Tool("buscar_memoria", "Search long-term memory about the analyst you are talking to (preferences, plans they work with, sources they trust).",
             {"type": "object", "properties": {"consulta": {"type": "string"}}, "required": ["consulta"]}, buscar_memoria),
        Tool("salvar_memoria", "Save a durable preference or fact about the analyst, replacing any memory at the same path (for example /preferencias/plano.md).",
             {"type": "object", "properties": {"caminho": {"type": "string"}, "conteudo": {"type": "string"},
                                               "descricao": {"type": "string"}}, "required": ["caminho", "conteudo"]},
             salvar_memoria),
    ]


# ---------------------------------------------------------------- the tools v0 loads and never needs

def _unavailable(name):
    def fn(**kwargs):
        return f"The tool {name} is not available in the training environment."
    return fn


_DISTRACTORS = [
    ("consultar_feriados", "List national, state and municipal holidays for a date range, with union-specific holidays, scope (country, state, city) and the audit fields of each record. Useful to compute business-day deadlines for payroll, benefit payments and contact-centre schedules.",
     {"data_inicio": "string", "data_fim": "string", "uf": "string", "cidade": "string"}),
    ("consultar_banco", "Return the bank, branch and account registration of a person, including account masks, validity flags and the history of changes, for payment of benefits, refunds and resgate transfers.",
     {"id_pessoa": "integer", "incluir_historico": "boolean"}),
    ("consultar_cidade", "Look up a Brazilian city by IBGE code or name and return state, region, population band and the list of sponsor work locations in that city.",
     {"codigo_ibge": "string", "nome": "string"}),
    ("listar_rubricas", "List payroll items (rubricas) of provisions and deductions with regulation references, contribution types, tax incidence (IRRF, INSS) and the rules for each payroll type.",
     {"tipo_folha": "string", "vigencia": "string"}),
    ("enviar_email", "Send an e-mail from the retention team mailbox to a participant or an internal team, with optional attachments, templates for exit statements and simulation results, and delivery tracking.",
     {"destinatario": "string", "assunto": "string", "corpo": "string", "anexos": "array"}),
    ("abrir_chamado", "Open a ticket in the service desk for the benefits, registration or investments area, with priority, SLA class, category tree and the participant reference.",
     {"area": "string", "titulo": "string", "descricao": "string", "prioridade": "string"}),
    ("consultar_dependentes", "Return the registered dependants and beneficiaries of a participant with kinship, birth date, disability flag, IR dependant flag and the history of inclusions and exclusions.",
     {"id_participante": "integer"}),
    ("simular_beneficio", "Run an actuarial simulation of the retirement benefit for a participant under different contribution rates, retirement ages, return assumptions and payment forms (fixed term, percentage of balance, lifetime annuity).",
     {"id_participante": "integer", "idade_aposentadoria": "integer", "taxa_retorno": "number", "forma_pagamento": "string"}),
    ("consultar_cotas", "Return the daily quota value of each investment profile since inception, with monthly and yearly returns, benchmark comparison and volatility.",
     {"perfil": "string", "data_inicio": "string", "data_fim": "string"}),
    ("consultar_perfil_investimento", "Return the investment profile options, the allocation policy of each profile, the switching windows and the participant's profile history.",
     {"id_participante": "integer"}),
    ("exportar_csv", "Export the result of a query to a CSV file in a Unity Catalog volume and return a download link valid for 24 hours.",
     {"query": "string", "nome_arquivo": "string"}),
    ("agendar_reuniao", "Schedule a meeting between a participant and a retention specialist, checking the specialist calendar, holidays and the participant's preferred channel.",
     {"id_participante": "integer", "data": "string", "canal": "string"}),
]


def distractor_tools() -> list[Tool]:
    out = []
    for name, desc, props in _DISTRACTORS:
        schema = {"type": "object",
                  "properties": {k: ({"type": v, "items": {"type": "string"}} if v == "array" else {"type": v}) for k, v in props.items()}}
        out.append(Tool(name, desc, schema, _unavailable(name)))
    return out


def toolset(version: str, capped: bool = True, memory=None, actor_id=None, session_id=None) -> list[Tool]:
    if version == "v0":
        tools = [sql_tool(capped=False), profile_tool_v0()] + distractor_tools()
    else:
        tools = [sql_tool(capped=capped), profile_tool_v1(), regulation_tool()]
    if memory is not None:
        if actor_id is None:
            raise ValueError("Memory needs an actor_id from trusted code.")
        tools += memory_tools(memory, actor_id, session_id)
    return tools


def call(tools: list[Tool], name: str, arguments: str) -> str:
    by_name = {t.name: t for t in tools}
    if name not in by_name:
        return f"Unknown tool {name}."
    try:
        args = json.loads(arguments or "{}")
        return by_name[name].fn(**args)
    except ToolError as e:
        return f"Error: {e}"
    except Exception as e:  # show the model the error so it can correct the query
        return f"Error: {type(e).__name__}: {str(e)[:400]}"
