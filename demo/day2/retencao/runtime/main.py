"""Serve the retention agent with Agent Bricks. The agent code in agent/ does not change.

This file is the only new code a deployed agent needs: it registers RetentionAgent as the
invoke and recovery handlers of a DurableAgentServer.
"""
import asyncio
import os

import mlflow
import uvicorn
from databricks_agentkit import DurableAgentServer, InvocationContext, configure_tracing

from runtime import service

configure_tracing(autolog=mlflow.openai.autolog)   # on only when the deploy sets an experiment
app = DurableAgentServer()


@app.invoke
async def invoke(input, context: InvocationContext) -> dict:
    question = service.question_of(input)
    await context.emit({"type": "status", "message": f"attempt {context.attempt}"})
    await service.demo_crash(input, context.attempt)
    answer = await asyncio.to_thread(service.answer, question, context.session_id)
    return {"answer": answer, "attempt": context.attempt}


@app.recover
async def recover(input, context: InvocationContext) -> dict:
    # A worker died in the middle of a run. The tools only read, so asking again is safe.
    if context.attempt > service.MAX_ATTEMPTS:
        raise RuntimeError(f"gave up after {service.MAX_ATTEMPTS} attempts")
    return await invoke(input, context)


def main() -> None:
    uvicorn.run("runtime.main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
