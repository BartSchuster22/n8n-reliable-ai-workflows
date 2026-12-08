"""One-shot recovery acceptance on the freshly installed demo; root required.
Does not reset state. Run in the dedicated demo instance, with no demo editor or other
demo orchestrator running. Writes private raw logs and a separate summary.
"""
import hashlib
import json
import os
import sqlite3
import subprocess
import time
import urllib.request
import urllib.error
from pathlib import Path

BASE = Path("/opt/n8n-reliable-demo")
SRC = Path(__file__).resolve().parents[1]
DB = BASE / "state/orchestration.sqlite3"
SERVICES = ["reliable-demo-" + r + ".service" for r in ("dev","qa","state")]
assert os.geteuid() == 0
os.umask(0o077)
token = (BASE / "secrets/worker-token").read_text().strip()

def call(port, path, body=None, auth=True):
    headers = {"Content-Type":"application/json"}
    if auth:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}",
        headers=headers, data=None if body is None else json.dumps(body).encode())
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def health():
    for _ in range(20):
        try:
            for role,port in (("dev",18871),("qa",18872),("state",18873)):
                r=call(port,"/health")
                assert r["role"] == role and r["uid"] != 0
            return
        except OSError:
            time.sleep(.5)
    raise RuntimeError("Services unavailable")

def execute(name):
    path = BASE / "evidence" / (name+".log")
    with path.open("x") as f:
        p = subprocess.run(["bash",str(SRC/"setup/n8n.sh"),"execute",
              "--id=pocWorkflow00003","--rawOutput"],
              stdout=f,stderr=subprocess.STDOUT,timeout=180)
    assert p.returncode == 0, f"n8n failed; inspect {path} locally"
    raw=path.read_text()
    result=json.JSONDecoder().raw_decode(raw[raw.index("{\n"):])[0]
    assert result["status"]=="success" and result["finished"] is True
    return result["data"]["resultData"]["runData"]

def output(run):
    return run["data"]["main"][0][0]["json"]

def count(db, sql):
    return db.execute(sql).fetchone()[0]

for name in ("recovery.log","repeat.log","rerun-summary.json"):
    assert not (BASE/"evidence"/name).exists(), "Existing evidence; do not overwrite"
with sqlite3.connect(DB) as db:
    assert count(db,"SELECT COUNT(*) FROM cards WHERE state='READY' AND revision=0")==3
    assert count(db,"SELECT COUNT(*) FROM events")==0
assert not list((BASE/"artifacts").iterdir())
assert not list((BASE/"reports").iterdir())
health()
for port in (18871,18872,18873):
    try:
        call(port,"/health",auth=False)
    except urllib.error.HTTPError as e:
        assert e.code==401
    else:
        raise AssertionError("Missing authentication")
r=call(18873,"/transition",{"request_id":"CARD-01-0-START_DEV",
    "card":"CARD-01","revision":0,"action":"START_DEV"})
assert r["result"]["state"]=="DEV_RUNNING"
r=call(18871,"/execute",{"card":"CARD-01","attempt":1})
assert r["replayed"] is False
subprocess.run(["systemctl","restart",*SERVICES],check=True)
health()
first=execute("recovery")
repeat=execute("repeat")
report=output(first["Final Report"][-1])
assert report["outcome"]=="ALL_DONE"
assert report["completed"]==["CARD-01","CARD-02","CARD-03"]
calls=[output(r) for r in first["Execute DEV or QA"]]
assert len(calls)==8
assert calls[0]["role"]=="dev" and calls[0]["result"]["card"]=="CARD-01"
assert calls[0]["replayed"] is True
assert sum(c["replayed"] is True for c in calls)==1
assert "Execute DEV or QA" not in repeat and "Commit State Transition" not in repeat
assert output(repeat["Final Report"][-1])["outcome"]=="ALL_DONE"
with sqlite3.connect(DB) as db:
    assert count(db,"SELECT COUNT(*) FROM events")==16
    assert count(db,"SELECT COUNT(*) FROM cards WHERE state='DONE'")==3
    assert count(db,"SELECT attempt FROM cards WHERE id='CARD-02'")==2
    assert count(db,"SELECT COUNT(*) FROM events WHERE previous_state='QA_RUNNING' AND next_state='READY'")==1
    assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
artifacts=list((BASE/"artifacts").glob("*.json"))
reports=list((BASE/"reports").glob("*.json"))
assert len(artifacts)==len(reports)==4
for p in reports:
    r=json.loads(p.read_text())
    assert r["artifact_sha256"]==hashlib.sha256((BASE/"artifacts"/p.name).read_bytes()).hexdigest()
    assert r["passed"] is (p.name!="CARD-02-1.json")
summary={"outcome":"PASS","cards_completed":3,"transitions":16,
         "worker_requests_after_restart":8,"replayed_worker_requests":1,
         "new_worker_requests":7,"repeat_worker_requests":0,
         "conditional_qa_retry":True,"hash_checks":4,"real_ai_executions":0,
         "scope":"isolated-instance recovery acceptance; not concurrent full workflows or crash recovery"}
with (BASE/"evidence/rerun-summary.json").open("x") as f:
    json.dump(summary,f,indent=2)
print(json.dumps(summary,indent=2))
