"""The retention agent: a plain tool-calling loop on a Databricks-hosted model, traced with MLflow.

    agent = RetentionAgent("v1")
    result = agent.ask("Why is participant 104233 likely to withdraw?")
    result.answer, result.input_tokens, result.latency_s

Session keeps the conversation across turns and can compact it (chapter 1.3).
"""
from __future__ import annotations

import json
import time
import warnings
from dataclasses import dataclass, field

import mlflow
from mlflow.entities import SpanType

from . import config, context, tools as T
from .runtime import llm, use_target_schema

warnings.filterwarnings("ignore", message=".*PydanticSerializationUnexpectedValue.*")
warnings.filterwarnings("ignore", category=UserWarning, module="pydantic")


@dataclass
class Result:
    answer: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    llm_calls: int = 0
    tool_calls: list = field(default_factory=list)
    latency_s: float = 0.0
    trace_id: str | None = None
    calls: list = field(default_factory=list)      # prompt tokens of each model call
    messages: list = field(default_factory=list)   # conversation after this turn (no system message)

    def summary(self) -> dict:
        return {"input_tokens": self.input_tokens, "output_tokens": self.output_tokens, "llm_calls": self.llm_calls,
                "tool_calls": len(self.tool_calls), "latency_s": round(self.latency_s, 1),
                "cache_read_tokens": self.cache_read_tokens}


class RetentionAgent:
    def __init__(self, version: str = "v1", *, memory=None, actor_id: str | None = None, session_id: str | None = None,
                 pinned_rules: list[str] | None = None, capped: bool = True, model: str | None = None,
                 max_steps: int = 10, max_tokens: int = 4000):
        self.version = version
        self.model = model or config.MODEL
        self.max_steps, self.max_tokens = max_steps, max_tokens
        self.pinned_rules = pinned_rules
        use_target_schema()
        self.parts = context.system_parts(version, memory is not None, pinned_rules)
        self.system = "\n\n".join(t for _, t in self.parts)
        self.tools = T.toolset(version, capped=capped, memory=memory, actor_id=actor_id, session_id=session_id)
        self.tool_specs = [t.spec() for t in self.tools]
        self.name = f"retention_agent_{version}"

    # ------------------------------------------------------------ one turn

    def run(self, messages: list[dict]) -> Result:
        """Continue a conversation whose last message is the user's. Returns the answer and the new messages."""
        msgs = [dict(m) for m in messages]
        res = Result(answer="")
        t0 = time.time()
        with mlflow.start_span(name=self.name, span_type=SpanType.AGENT) as span:
            span.set_inputs({"question": msgs[-1]["content"], "history_messages": len(msgs) - 1})
            span.set_attributes({"agent_version": self.version, "model": self.model,
                                 "pinned_rules": bool(self.pinned_rules), "tools": len(self.tools)})
            for _ in range(self.max_steps):
                r = llm().chat.completions.create(model=self.model, max_tokens=self.max_tokens, tools=self.tool_specs,
                                                  messages=[{"role": "system", "content": self.system}] + msgs)
                u = r.usage
                res.llm_calls += 1
                res.input_tokens += u.prompt_tokens
                res.output_tokens += u.completion_tokens
                res.cache_read_tokens += getattr(u, "cache_read_input_tokens", 0) or 0
                res.calls.append(u.prompt_tokens)
                m = r.choices[0].message
                if not m.tool_calls:
                    res.answer = text_of(m.content)
                    if r.choices[0].finish_reason == "length":
                        res.answer = (res.answer + "\n\n[stopped: the answer hit the output token limit]").strip()
                    msgs.append({"role": "assistant", "content": res.answer})
                    break
                msgs.append({"role": "assistant", "content": m.content or "",
                             "tool_calls": [{"id": c.id, "type": "function",
                                             "function": {"name": c.function.name, "arguments": c.function.arguments}}
                                            for c in m.tool_calls]})
                for c in m.tool_calls:
                    with mlflow.start_span(name=c.function.name, span_type=SpanType.TOOL) as ts:
                        ts.set_inputs(_safe_json(c.function.arguments))
                        out = T.call(self.tools, c.function.name, c.function.arguments)
                        ts.set_outputs(out)
                    res.tool_calls.append({"name": c.function.name, "arguments": c.function.arguments, "chars": len(out)})
                    msgs.append({"role": "tool", "tool_call_id": c.id, "content": out})
            else:
                res.answer = "(stopped: too many steps)"
                msgs.append({"role": "assistant", "content": res.answer})
            res.latency_s = time.time() - t0
            span.set_outputs(res.answer)
            span.set_attributes({"input_tokens": res.input_tokens, "output_tokens": res.output_tokens,
                                 "llm_calls": res.llm_calls})
            res.trace_id = span.trace_id
        res.messages = msgs
        return res

    def ask(self, question: str) -> Result:
        return self.run([{"role": "user", "content": question}])


def text_of(content) -> str:
    """Claude on Databricks can return a list of blocks (reasoning + text). Keep only the text."""
    if isinstance(content, list):
        return "".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return content or ""


def _safe_json(s):
    try:
        return json.loads(s or "{}")
    except Exception:
        return {"raw": s}


# ---------------------------------------------------------------- sessions and compaction (chapter 1.3)

SUMMARY_PROMPT = """You compress an analyst's conversation with a data assistant so the analysis can continue in a smaller
context. Summarize the findings so far: which participants were analysed and the key numbers found. At most 120 words.
Write it in {language}. Output only the summary."""


class Session:
    def __init__(self, agent: RetentionAgent, messages: list[dict] | None = None):
        self.agent = agent
        self.messages = messages or []
        self.turns: list[dict] = []

    def ask(self, question: str) -> Result:
        res = self.agent.run(self.messages + [{"role": "user", "content": question}])
        self.messages = res.messages
        self.turns.append({"question": question, **res.summary(),
                           "context_tokens": res.calls[-1] if res.calls else 0,  # window size at the answer
                           "tool_chars": sum(t["chars"] for t in res.tool_calls)})
        return res

    def user_turns(self) -> list[int]:
        return [i for i, m in enumerate(self.messages) if m["role"] == "user"]

    def compact(self, keep_last_turns: int = 2, model: str | None = None) -> str:
        """Replace everything but the last turns with a model-written summary. Returns the summary."""
        starts = self.user_turns()
        cut = starts[-keep_last_turns] if len(starts) > keep_last_turns else 0
        old, recent = self.messages[:cut], self.messages[cut:]
        transcript = "\n".join(f"{m['role'].upper()}: {text_of(m.get('content'))[:600]}" for m in old
                               if m["role"] in ("user", "assistant") and text_of(m.get("content")))
        r = llm().chat.completions.create(model=model or config.HELPER_MODEL, max_tokens=3000,  # room for reasoning
                                          messages=[{"role": "system", "content": SUMMARY_PROMPT.replace("{language}", config.LANGUAGE)},
                                                    {"role": "user", "content": transcript}])
        summary = text_of(r.choices[0].message.content).strip()
        self.messages = [{"role": "user", "content": f"Summary of our conversation so far:\n{summary}"},
                         {"role": "assistant", "content": "Understood. I will continue from this summary."}] + recent
        return summary

    def to_json(self) -> str:
        return json.dumps({"messages": self.messages, "turns": self.turns}, ensure_ascii=False)

    @classmethod
    def from_json(cls, agent: RetentionAgent, text: str) -> "Session":
        d = json.loads(text)
        s = cls(agent, d["messages"])
        s.turns = d.get("turns", [])
        return s


# ---------------------------------------------------------------- context budget (chapter 1.1)

def _prompt_tokens(system: str, tool_specs=None) -> int:
    kw = {"tools": tool_specs} if tool_specs else {}
    r = llm().chat.completions.create(model=config.MODEL, max_tokens=1,
                                      messages=[{"role": "system", "content": system}, {"role": "user", "content": "ok"}], **kw)
    return r.usage.prompt_tokens


def measure_budget(agent: RetentionAgent, result: Result | None = None) -> list[dict]:
    """Tokens of each part of the fixed context, measured with the model's own tokenizer.

    If a Result is given, also splits what the run sent: the fixed context repeated on every call,
    and everything that piled up during the run (tool outputs, the model's own messages)."""
    mlflow.tracing.disable()  # the 1-token measuring calls are not part of the story; keep them out of the traces
    try:
        base = _prompt_tokens(".")
        rows = [{"component": name, "tokens": _prompt_tokens(text) - base} for name, text in agent.parts]
        rows.append({"component": f"tool definitions ({len(agent.tool_specs)} tools)",
                     "tokens": _prompt_tokens(".", agent.tool_specs) - base})
    finally:
        mlflow.tracing.enable()
    fixed = sum(r["tokens"] for r in rows)
    if result is not None:
        rows.append({"component": f"fixed context x {result.llm_calls} calls", "tokens": fixed * result.llm_calls})
        rows.append({"component": "tool outputs and history piled up during the run",
                     "tokens": max(result.input_tokens - fixed * result.llm_calls, 0)})
        rows.append({"component": "TOTAL input tokens of the run", "tokens": result.input_tokens})
    return rows
