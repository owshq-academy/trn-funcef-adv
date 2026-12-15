"""The agent behind the server: Monday's RetentionAgent, with Tuesday's rule and governed tool.

Conversations are kept in this process, one list of messages per session id. That is enough for
a demo on one instance, and it is lost when the worker restarts: the Runtime Store keeps the
run, not the conversation. A managed session store is the production answer (Beta).
"""
from __future__ import annotations

import asyncio
import os
import threading

MAX_ATTEMPTS = 3

_lock = threading.Lock()
_agent = None
_sessions: dict[str, list[dict]] = {}


def question_of(value) -> str:
    """Accept a string, a list of messages, or an object with a `messages` list (the CLI templates' shape)."""
    if isinstance(value, str) and value.strip():
        return value
    messages = value.get("messages") if isinstance(value, dict) else value
    if not isinstance(messages, list) or not messages:
        raise ValueError("input must be a message list or an object with a messages list")
    content = messages[-1].get("content") if isinstance(messages[-1], dict) else None
    if not isinstance(content, str) or not content.strip():
        raise ValueError("the last message needs text content")
    return content


async def demo_crash(value, attempt: int) -> None:
    """Recovery demo: kill the worker in the middle of the first attempt. Off unless RETENCAO_DEMO_HOOKS=1."""
    if attempt == 1 and os.environ.get("RETENCAO_DEMO_HOOKS") == "1" and isinstance(value, dict) and value.get("demo_crash"):
        await asyncio.sleep(float(value.get("demo_crash_after_s", 3)))
        os._exit(1)


class _Stub:
    """Stands in for the agent in offline checks (RETENCAO_STUB=1): no model and no SQL."""

    def run(self, messages: list[dict]):
        turn = sum(1 for m in messages if m["role"] == "user")
        answer = f"[stub] turn {turn}: {messages[-1]['content']}"
        return type("Result", (), {"answer": answer, "messages": messages + [{"role": "assistant", "content": answer}]})()


def _build():
    if os.environ.get("RETENCAO_STUB") == "1":
        return _Stub()
    from agent import config, tools as T
    from agent.agent import RetentionAgent
    from agent.runtime import format_rows, sql

    function = f"{config.TARGET}.perfil_participante"   # created in block 2.2 (03_governed_tool)

    def perfil_participante(id_participante: int) -> str:
        cols, rows = sql(f"SELECT * FROM {function}({int(id_participante)})")
        return format_rows(cols, rows) if rows else "No participant with this id."

    governed = T.Tool(
        "perfil_participante",
        "Profile of one participant: plan, age, tenure, balance range, exit reason, option, deadline, last contact note.",
        {"type": "object", "properties": {"id_participante": {"type": "integer"}}, "required": ["id_participante"]},
        perfil_participante)

    agent = RetentionAgent("v1", pinned_rules=[config.PRIVACY_RULE])   # the rule from block 2.1
    agent.tools = [governed, T.regulation_tool()]                      # the tool from block 2.2
    agent.tool_specs = [t.spec() for t in agent.tools]
    # Not a privacy rule (that one is pinned above): which tools it has now, and the answer language
    # (the tool outputs and the regulation are in Portuguese, and without this it often answers in Portuguese).
    agent.system += ("\n\nIn this deployment your only tools are perfil_participante and ler_regulamento; "
                     "consultar_sql is not available. Always answer in English.")
    return agent


def answer(question: str, session_id: str | None) -> str:
    """One turn. The server runs the invocations of one session one at a time, in order."""
    global _agent
    with _lock:
        if _agent is None:
            _agent = _build()
        history = list(_sessions.get(session_id, [])) if session_id else []
    result = _agent.run(history + [{"role": "user", "content": question}])
    if session_id:
        with _lock:
            _sessions[session_id] = result.messages
    return result.answer
