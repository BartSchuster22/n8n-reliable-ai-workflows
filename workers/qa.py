import json
import sys
import os
import hashlib
import pwd
from pathlib import Path

assert os.geteuid() != 0

card = sys.argv[1]
attempt = int(sys.argv[2])

assert card in ("CARD-01", "CARD-02", "CARD-03")
assert attempt in (1, 2)

base = Path(__file__).resolve().parent.parent

path = base / "artifacts" / f"{card}-{attempt}.json"
raw = path.read_bytes()
artifact = json.loads(raw)

expected = {
    "CARD-01": 10,
    "CARD-02": 20,
    "CARD-03": 30
}[card]

dev_uid = pwd.getpwnam("n8npoc-dev").pw_uid

checks = {
    "identity": artifact["card"] == card,
    "attempt": artifact["attempt"] == attempt,
    "expected_value": artifact["value"] == expected,
    "separate_identity": os.geteuid() != dev_uid,
    "artifact_owner": path.stat().st_uid == dev_uid,
    "artifact_read_only": not os.access(path, os.W_OK)
}

report = {
    "card": card,
    "attempt": attempt,
    "qa_uid": os.geteuid(),
    "artifact_sha256": hashlib.sha256(raw).hexdigest(),
    "checks": checks,
    "passed": all(checks.values())
}

target = base / "reports" / f"{card}-{attempt}.json"

with target.open("x") as f:
    json.dump(report, f, sort_keys=True)

print(json.dumps(report))
sys.exit(0 if report["passed"] else 1)
