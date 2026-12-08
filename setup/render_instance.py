"""Render isolated demo configuration without modifying the tested baseline."""
import json
import sys
from pathlib import Path

src, base = map(Path, sys.argv[1:])
ports = {"18771":"18871", "18772":"18872", "18773":"18873"}
for name in ("dev.py","qa.py","state.py","state_http.py","worker_http.py"):
    text = (src / "workers" / name).read_text()
    text = text.replace("n8npoc-dev","n8ndemo-dev").replace("n8npoc-qa","n8ndemo-qa")
    if name == "state_http.py":
        assert text.count("18773") == 1
        text = text.replace("18773","18873")
    target = base / "bin" / name
    with target.open("x") as f:
        f.write(text)
    target.chmod(0o644)
workflow = (src / "workflows/poc-03.json").read_text()
baseline = json.loads(workflow)
for old,new in ports.items():
    assert old in workflow
    workflow = workflow.replace(old,new)
rendered = json.loads(workflow)
assert len(baseline["nodes"]) == len(rendered["nodes"]) == 9
assert baseline["connections"] == rendered["connections"]
assert baseline["settings"] == rendered["settings"]
target = base / "workflows/poc-03.json"
with target.open("x") as f:
    f.write(workflow)
target.chmod(0o644)
print("Isolated configuration rendered; baseline unchanged")
