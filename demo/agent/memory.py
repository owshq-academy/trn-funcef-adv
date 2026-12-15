"""Long-term memory for the retention agent (chapter 1.2).

Two backends with the same interface (put, search, list, delete_actor):

- DeltaMemoryStore: a Delta table. Works in any workspace today. Search is a simple keyword ranking.
- ManagedMemoryStore: Databricks agent memory (Beta), REST API /api/2.0/agents/memory-stores.
  Needs the "Agent Memory Sessions" preview turned on by a workspace admin.

Both key entries by (actor_id, session_id, path), like the managed service.
"""
from __future__ import annotations

import re
import unicodedata

from . import config
from .runtime import sql

_STOP = {"a", "o", "e", "de", "do", "da", "dos", "das", "em", "no", "na", "que", "com", "para", "por", "um", "uma",
         "the", "and", "of", "to", "in", "for", "with", "which", "what", "my", "i", "is", "are", "do", "does"}


def _words(text: str) -> set[str]:
    t = unicodedata.normalize("NFKD", (text or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return {w for w in re.findall(r"[a-z0-9_/]+", t) if w not in _STOP and len(w) > 2}


def _write(query: str, params: dict, attempts: int = 4):
    """Writes to the shared memory table can collide (several people running the demo at once). Retry those."""
    import time
    for i in range(attempts):
        try:
            return sql(query, params)
        except Exception as e:
            if "CONCURRENT" not in str(e).upper() or i == attempts - 1:
                raise
            time.sleep(1 + 2 * i)


class DeltaMemoryStore:
    def __init__(self, table: str | None = None):
        self.table = table or f"{config.TARGET}.memoria_agente"
        sql(f"""CREATE TABLE IF NOT EXISTS {self.table} (
                  actor_id STRING NOT NULL, session_id STRING, path STRING NOT NULL,
                  content STRING, description STRING, updated_at TIMESTAMP)
                COMMENT 'Agent long-term memory for the training demo (Delta fallback for managed agent memory).'""")

    def put(self, actor_id: str, path: str, content: str, description: str | None = None, session_id: str | None = None):
        _write(f"""MERGE INTO {self.table} t
                USING (SELECT :actor AS actor_id, :session AS session_id, :path AS path,
                              :content AS content, :descr AS description) s
                ON t.actor_id = s.actor_id AND t.path = s.path AND t.session_id <=> s.session_id
                WHEN MATCHED THEN UPDATE SET content = s.content, description = s.description, updated_at = current_timestamp()
                WHEN NOT MATCHED THEN INSERT (actor_id, session_id, path, content, description, updated_at)
                  VALUES (s.actor_id, s.session_id, s.path, s.content, s.description, current_timestamp())""",
            {"actor": actor_id, "session": session_id, "path": path, "content": content, "descr": description})

    def list(self, actor_id: str) -> list[dict]:
        cols, rows = sql(f"SELECT path, content, description, session_id, CAST(updated_at AS STRING) updated_at "
                         f"FROM {self.table} WHERE actor_id = :actor ORDER BY path", {"actor": actor_id})
        return [dict(zip(cols, r)) for r in rows]

    def search(self, actor_id: str, query: str, limit: int = 5) -> list[dict]:
        entries = self.list(actor_id)
        q = _words(query)
        ranked = sorted(entries, key=lambda e: -len(q & _words(f"{e['path']} {e['content']} {e['description']}")))
        return ranked[:limit]

    def delete_actor(self, actor_id: str):
        _write(f"DELETE FROM {self.table} WHERE actor_id = :actor", {"actor": actor_id})


class ManagedMemoryStore:
    """Databricks managed agent memory (Beta). REST shapes from docs.databricks.com/aws/en/agents/agent-memory/managed-memory."""

    def __init__(self, store_id: str = "retencao-memoria"):
        from databricks.sdk import WorkspaceClient
        self.api = WorkspaceClient().api_client
        self.store_id = store_id
        base = "/api/2.0/agents/memory-stores"
        try:
            self.api.do("GET", f"{base}/{store_id}")
        except Exception:
            self.api.do("POST", base, query={"managed_memory_store_id": store_id},
                        body={"description": "Retention agent memory (Funcef training)"})
        self.base = f"{base}/{store_id}"

    def put(self, actor_id, path, content, description=None, session_id=None):
        existing = [e for e in self._entries(actor_id, path) if e.get("session_id") == session_id]
        if existing:
            eid = existing[0]["name"].split("/")[-1]
            self.api.do("PATCH", f"{self.base}/entries/{eid}", query={"update_mask": "content,description"},
                        body={"content": content, "description": description or ""})
        else:
            body = {"actor_id": actor_id, "path": path, "content": content, "description": description or ""}
            if session_id:
                body["session_id"] = session_id
            self.api.do("POST", f"{self.base}/entries", body=body)

    def _entries(self, actor_id, path=None):
        q = {"actor_id": actor_id}
        if path:
            q["path"] = path
        return self.api.do("GET", f"{self.base}/entries", query=q).get("managed_memory_entries", [])

    def list(self, actor_id):
        return [{"path": e["path"], "content": e.get("content"), "description": e.get("description"),
                 "session_id": e.get("session_id"), "updated_at": e.get("update_time")} for e in self._entries(actor_id)]

    def search(self, actor_id, query, limit=5):
        r = self.api.do("POST", f"{self.base}/entries:search", body={"actor_id": actor_id, "query": query})
        hits = [x["managed_memory_entry"] for x in r.get("results", [])][:limit]
        return [{"path": e["path"], "content": e.get("content"), "description": e.get("description")} for e in hits]

    def delete_actor(self, actor_id):
        for e in self._entries(actor_id):
            self.api.do("DELETE", f"{self.base}/entries/{e['name'].split('/')[-1]}")


def open_store(backend: str = "delta"):
    return ManagedMemoryStore() if backend == "managed" else DeltaMemoryStore()


DISTILL_PROMPT = """You maintain the long-term memory of an analytics assistant. Read the conversation and extract durable facts
about the analyst: preferences they state, corrections they make, the sources they trust, definitions and team conventions.
Skip values from live data that change over time (counts, balances, rates), details the assistant can look up with its tools
(table schemas), one-off tasks, and secrets. Return JSON only: {"keep": [{"path": "/preferencias/<topic>.md",
"content": "...", "description": "..."}], "skip": [{"text": "...", "reason": "..."}]}
Write content, description, text and reason in {language}."""


def distill(transcript: str, model: str | None = None) -> dict:
    """What a memory pipeline does, in one model call: keep durable facts, skip the rest (for the Delta fallback)."""
    import json
    from .runtime import llm
    r = llm().chat.completions.create(model=model or config.HELPER_MODEL, max_tokens=4000,  # room for reasoning
                                      
                                      messages=[{"role": "system", "content": DISTILL_PROMPT.replace("{language}", config.LANGUAGE)},
                                                {"role": "user", "content": transcript}])
    from .agent import text_of
    text = text_of(r.choices[0].message.content).strip()
    text = text[text.find("{"): text.rfind("}") + 1]
    return json.loads(text)
