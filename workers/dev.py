import json
import sys
import os
from pathlib import Path

assert os.geteuid() != 0

card = sys.argv[1]
attempt = int(sys.argv[2])

assert card in ("CARD-01", "CARD-02", "CARD-03")
assert attempt in (1, 2)

base = Path(__file__).resolve().parent.parent

value = {
    "CARD-01": 10,
    "CARD-02": 20,
    "CARD-03": 30
}[card]

# Deliberate defect for the first CARD-02 attempt.
if card == "CARD-02" and attempt == 1:
    value = 999

artifact = {
    "card": card,
    "attempt": attempt,
    "value": value,
    "dev_uid": os.geteuid()
}

path = base / "artifacts" / f"{card}-{attempt}.json"

with path.open("x") as f:
    json.dump(artifact, f, sort_keys=True)

print(json.dumps(artifact))
