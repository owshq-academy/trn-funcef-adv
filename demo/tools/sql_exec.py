"""Run a .sql file (or one statement) on a SQL warehouse through the Statement Execution API.

Local helper for building and testing the demo from a laptop. In the workspace, the setup
notebook runs the same files with spark.sql instead.

    python sql_exec.py --file ../setup/02_participante.sql --target _lab_treinamento.retencao
    python sql_exec.py --sql "SELECT count(*) FROM _lab_treinamento.retencao.participante"
"""
import argparse, json, os, re, sys, time, urllib.request

HOST = os.environ["DATABRICKS_HOST"].rstrip("/")
TOKEN = os.environ["DATABRICKS_TOKEN"]
WAREHOUSE = os.environ.get("DEMO_WAREHOUSE_ID", "3252644e24cb6dcc")


def _call(method, path, body=None):
    req = urllib.request.Request(HOST + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def run(statement):
    res = _call("POST", "/api/2.0/sql/statements", {"warehouse_id": WAREHOUSE, "statement": statement,
                                                     "wait_timeout": "50s", "on_wait_timeout": "CONTINUE",
                                                     "format": "JSON_ARRAY", "disposition": "INLINE"})
    while res["status"]["state"] in ("PENDING", "RUNNING"):
        time.sleep(3)
        res = _call("GET", f"/api/2.0/sql/statements/{res['statement_id']}")
    if res["status"]["state"] != "SUCCEEDED":
        raise RuntimeError(res["status"].get("error", res["status"]))
    cols = [c["name"] for c in res.get("manifest", {}).get("schema", {}).get("columns", [])]
    return cols, res.get("result", {}).get("data_array", []) or []


def split_statements(text):
    text = "\n".join(l for l in text.splitlines() if not l.strip().startswith("--"))
    return [s.strip() for s in re.split(r";\s*\n", text + "\n") if s.strip()]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--file"); ap.add_argument("--sql")
    ap.add_argument("--target", default="_lab_treinamento.retencao")
    a = ap.parse_args()
    stmts = split_statements(open(a.file).read()) if a.file else [a.sql]
    for s in stmts:
        s = s.replace("{{TARGET}}", a.target)
        t0 = time.time()
        cols, rows = run(s)
        print(f"-- {time.time() - t0:5.1f}s  {s.splitlines()[0][:90]}", file=sys.stderr)
        if rows:
            print("\t".join(cols))
            for r in rows[:50]:
                print("\t".join("" if v is None else str(v) for v in r))
