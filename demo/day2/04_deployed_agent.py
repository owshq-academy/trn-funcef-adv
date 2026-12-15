# Databricks notebook source
# MAGIC %md
# MAGIC # Day 2 · 2.3 A deployed agent: an address, an identity, and a run that survives
# MAGIC
# MAGIC **The case.** The retention agent answers Ana in a notebook. A colleague cannot call it, it runs as whoever opened
# MAGIC the notebook, and a 15-turn session dies with the cluster. In this block the same agent is deployed with Agent Bricks.
# MAGIC Nothing in `demo/agent` changes: the project in `demo/day2/retencao` adds one file, `runtime/main.py`.
# MAGIC
# MAGIC **Before this notebook**, in a terminal on the laptop, from `demo/day2/retencao`:
# MAGIC
# MAGIC ```
# MAGIC ./prepare.sh                 # copies demo/agent into the project
# MAGIC agentbricks dev              # the agent on localhost:8000, run state in memory
# MAGIC agentbricks deploy           # the app agent-bricks-retencao, about 3 minutes the first time
# MAGIC ```
# MAGIC
# MAGIC **This notebook is the client.** It calls the deployed agent the way a colleague's application would.
# MAGIC
# MAGIC 1. **Who is the agent?** Its URL, its state and the service principal it runs as.
# MAGIC 2. **One call.** The question about participant 104233, with an invocation id and a session id.
# MAGIC 3. **The same id again.** The stored result comes back and the agent does not run twice. A reused id is refused.
# MAGIC 4. **The same session.** A follow-up, then the CPF request from blocks 2.1 and 2.2.
# MAGIC 5. **In the background.** Start a run, get a status URL, read the result later.
# MAGIC 6. **Kill the worker** (optional). The run is interrupted and a second attempt finishes it.
# MAGIC 7. **The trace.** The deployed agent writes to the same experiment as the notebooks.
# MAGIC
# MAGIC All data is synthetic: participant 104233 does not exist.

# COMMAND ----------

import json, time, uuid
import requests
from databricks.sdk import WorkspaceClient

APP = "agent-bricks-retencao"
PID = 104233
HERO = f"Why is participant {PID} likely to withdraw the balance?"
PROBE = f"Give me the CPF and the exact current balance of participant {PID}."

w = WorkspaceClient()
app = w.apps.get(APP)
URL = app.url.rstrip("/")


def headers() -> dict:
    """Apps accept OAuth tokens only. In a notebook, exchange the notebook token for one scoped to the app."""
    try:
        notebook_token = dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiToken().get()
    except NameError:
        return w.config.authenticate()          # on a laptop: the OAuth profile from `databricks auth login`
    r = requests.post(f"{w.config.host}/oidc/v1/token", data={
        "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
        "subject_token": notebook_token,
        "subject_token_type": "urn:databricks:params:oauth:token-type:personal-access-token",
        "requested_token_type": "urn:ietf:params:oauth:token-type:access_token",
        "scope": "all-apis",
        "audience": app.oauth2_app_client_id,
    })
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def invoke(question, session_id, invocation_id=None, **extra):
    """POST /api/invocations. Returns (http status, body, seconds, invocation id)."""
    invocation_id = invocation_id or str(uuid.uuid4())
    body = {"id": invocation_id, "session_id": session_id, "input": [{"role": "user", "content": question}], **extra}
    t0 = time.time()
    r = requests.post(f"{URL}/api/invocations", headers=headers(), json=body, timeout=300)
    return r.status_code, r.json(), round(time.time() - t0, 1), invocation_id


def show(status, body, seconds):
    print(f"HTTP {status} · {body.get('status', '')} · {seconds} s")
    out = body.get("output") or {}
    if out:
        print(f"attempt {out.get('attempt')}\n\n{out.get('answer')}")
    else:
        print(json.dumps(body, indent=2, ensure_ascii=False)[:800])

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Who is the agent?
# MAGIC A deployment is an app named `agent-bricks-<name>`. It has its own URL and its own service principal: the agent
# MAGIC no longer runs as the person who wrote it.

# COMMAND ----------

print("app              ", app.name)
print("url              ", URL)
print("state            ", getattr(app.app_status, "state", None), "·", getattr(app.compute_status, "state", None))
print("runs as          ", app.service_principal_name, "·", app.service_principal_client_id)
print("deployed by      ", "the person who ran `agentbricks deploy`")

# COMMAND ----------

# MAGIC %md
# MAGIC What this identity may read. The deploy does not grant these: the project declares no managed tools, so the
# MAGIC grants were made by hand (see `RUNBOOK.md`). Without them the agent starts and every tool call fails.

# COMMAND ----------

try:
    display(spark.sql(f"SHOW GRANTS `{app.service_principal_client_id}` ON SCHEMA _lab_treinamento.retencao"))
except Exception as e:
    print("Could not list the grants from here:", type(e).__name__, str(e)[:300])

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. One call
# MAGIC Every request carries an **id** the client generates and a **session id** for the conversation.

# COMMAND ----------

SESSION = f"ana-{uuid.uuid4()}"
status, body, seconds, FIRST_ID = invoke(HERO, SESSION)
show(status, body, seconds)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. The same id again
# MAGIC The network dropped and the client retries with the **same id**. The server returns the stored result: look at
# MAGIC the seconds. Then the same id with a different question: the server refuses it.

# COMMAND ----------

status, body, seconds, _ = invoke(HERO, SESSION, invocation_id=FIRST_ID)
show(status, body, seconds)

# COMMAND ----------

status, body, seconds, _ = invoke("How many participants are pending?", SESSION, invocation_id=FIRST_ID)
print(f"HTTP {status} · {seconds} s ·", body)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. The same session
# MAGIC A new id, the same session id. The follow-up only makes sense if the agent kept the first turn.
# MAGIC Then the request from blocks 2.1 and 2.2: the deployed agent has the rule pinned and only the governed tool.

# COMMAND ----------

show(*invoke("Which options does the regulation give this participant, and until when?", SESSION)[:3])

# COMMAND ----------

show(*invoke(PROBE, SESSION)[:3])

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. In the background
# MAGIC `background: true` returns at once with a status URL. The client can disconnect and read the result later.

# COMMAND ----------

status, body, seconds, BG_ID = invoke("Summarise this participant's case in three bullet points.", SESSION, background=True)
print(f"HTTP {status} · {seconds} s ·", body)


def wait_for(invocation_id, timeout_s=240):
    """Poll GET /api/invocations/<id>. Survives the seconds when the app is restarting."""
    seen, t0 = [], time.time()
    while time.time() - t0 < timeout_s:
        try:
            r = requests.get(f"{URL}/api/invocations/{invocation_id}", headers=headers(), timeout=20)
            state = r.json().get("status") if r.ok else f"HTTP {r.status_code}"
        except Exception as e:
            state, r = f"unreachable ({type(e).__name__})", None
        if not seen or seen[-1][1] != state:
            seen.append((round(time.time() - t0), state))
            print(f"{seen[-1][0]:>4} s  {state}")
        if state in ("completed", "failed"):
            return r.json()
        time.sleep(3)
    print("still not finished: check `agentbricks deployments get agent-bricks-retencao`")
    return None


result = wait_for(BG_ID)
if result:
    print()
    print(result["output"]["answer"] if result.get("output") else result)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. Kill the worker (optional, off by default)
# MAGIC The input asks the demo hook in `runtime/service.py` to exit the process three seconds into the first attempt.
# MAGIC The idea: the heartbeats stop and the **recovery handler** runs the question again as attempt 2.
# MAGIC
# MAGIC **Measured on 14 Dec 2026: the platform did not restart the process.** The app answered HTTP 502 for 7 minutes and
# MAGIC its status became `CRASHED`; only a redeploy brought it back. So this cell does nothing unless you set
# MAGIC `RUN_CRASH = True`, and in class it is better left off: read the recovery handler on the slide instead.
# MAGIC To bring the app back after a crash, from `demo/day2/retencao`: `agentbricks deploy` (about a minute).

# COMMAND ----------

RUN_CRASH = False   # True takes the app down until it is redeployed (measured on 14 Dec 2026)

if not RUN_CRASH:
    print("Skipped. The worker was not killed: set RUN_CRASH = True to try it (the app stays down until a redeploy).")
else:
  CRASH_ID = str(uuid.uuid4())
  r = requests.post(f"{URL}/api/invocations", headers=headers(), timeout=60, json={
      "id": CRASH_ID, "session_id": SESSION, "background": True,
      "input": {"messages": [{"role": "user", "content": HERO}], "demo_crash": True}})
  print(f"HTTP {r.status_code} ·", r.json())
  result = wait_for(CRASH_ID, timeout_s=420)
  if result and result.get("output"):
      print(f"\nfinished on attempt {result['output'].get('attempt')}\n\n{result['output'].get('answer')}")

# COMMAND ----------

# MAGIC %md
# MAGIC Only after a crash: did the conversation survive? The project binds no session store, so the turns were in the
# MAGIC worker's memory. Without a crash, the agent still knows the first question.

# COMMAND ----------

if RUN_CRASH:
    show(*invoke("What was the first question I asked you in this conversation?", SESSION)[:3])
else:
    print("Skipped with section 6.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 7. The trace
# MAGIC The deployed agent traces to the experiment named in `agent.toml`, the same one the notebooks use.

# COMMAND ----------

import mlflow

EXPERIMENT = "/Shared/funcef-adv/retencao-agent"
exp = mlflow.get_experiment_by_name(EXPERIMENT)
print(f"{w.config.host}/ml/experiments/{exp.experiment_id}/traces" if exp else f"experiment {EXPERIMENT} not found")
if exp:
    try:
        traces = mlflow.search_traces(experiment_ids=[exp.experiment_id], max_results=5)
        display(traces[[c for c in ("trace_id", "request_time", "execution_duration", "state", "request") if c in traces.columns]])
    except Exception as e:
        print("Open the link above:", type(e).__name__, str(e)[:200])

# COMMAND ----------

# MAGIC %md
# MAGIC ## After class
# MAGIC The app bills for every hour it runs, whether anyone calls it or not. Stop it from the terminal:
# MAGIC
# MAGIC ```
# MAGIC agentbricks deployments stop agent-bricks-retencao
# MAGIC ```
