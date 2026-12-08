import sqlite3
import json
import sys
import hashlib
import pwd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA synchronous=FULL")
    return db

def snapshot(db):
    return {
        "cards": [
            dict(r) for r in db.execute(
                "SELECT * FROM cards ORDER BY priority"
            )
        ],
        "dependencies": [
            dict(r) for r in db.execute(
                "SELECT * FROM dependencies"
            )
        ]
    }

def verify_artifact(card, attempt):
    path = BASE / "artifacts" / f"{card}-{attempt}.json"
    raw = path.read_bytes()
    data = json.loads(raw)

    uid = pwd.getpwnam("n8npoc-dev").pw_uid

    if (
        path.stat().st_uid != uid
        or data["dev_uid"] != uid
        or data["card"] != card
        or data["attempt"] != attempt
    ):
        raise ValueError("Invalid DEV artifact")

    return hashlib.sha256(raw).hexdigest()

def verify_qa(card, attempt, expected_hash):
    path = BASE / "reports" / f"{card}-{attempt}.json"
    report = json.loads(path.read_text())
    uid = pwd.getpwnam("n8npoc-qa").pw_uid

    required = {
        "identity",
        "attempt",
        "expected_value",
        "separate_identity",
        "artifact_owner",
        "artifact_read_only"
    }

    if (
        path.stat().st_uid != uid
        or report["qa_uid"] != uid
        or report["card"] != card
        or report["attempt"] != attempt
        or report["artifact_sha256"] != expected_hash
        or verify_artifact(card, attempt) != expected_hash
        or set(report["checks"]) != required
        or any(type(v) is not bool
               for v in report["checks"].values())
        or type(report["passed"]) is not bool
        or report["passed"] != all(
            report["checks"].values()
        )
    ):
        raise ValueError("Invalid QA evidence")

    return report

def transition(db, request):
    required = {
        "request_id", "card", "revision", "action"
    }

    if set(request) != required:
        raise ValueError("Invalid request fields")

    card = request["card"]
    action = request["action"]

    canonical = json.dumps(
        request, sort_keys=True, separators=(",", ":")
    )

    db.execute("BEGIN IMMEDIATE")

    try:
        existing = db.execute(
            "SELECT * FROM events WHERE request_id=?",
            (request["request_id"],)
        ).fetchone()

        if existing:
            saved = json.loads(existing["evidence_json"])

            if saved["request"] != canonical:
                raise ValueError("Request ID conflict")

            db.commit()
            return {
                "replayed": True,
                "result": saved["result"]
            }

        row = db.execute(
            "SELECT * FROM cards WHERE id=?", (card,)
        ).fetchone()

        if not row:
            raise ValueError("Unknown card")

        if row["revision"] != request["revision"]:
            raise ValueError("Stale revision")

        old = row["state"]
        attempt = row["attempt"]
        previous_attempt = attempt
        digest = row["artifact_sha256"]
        evidence = None

        if old == "READY" and action == "START_DEV":
            blocked = db.execute("""
                SELECT COUNT(*)
                FROM dependencies d
                JOIN cards c ON c.id=d.dependency_id
                WHERE d.card_id=?
                AND c.state!='DONE'
            """, (card,)).fetchone()[0]

            if blocked:
                raise ValueError("Dependency not completed")

            new = "DEV_RUNNING"

        elif old == "DEV_RUNNING" and action == "DEV_COMPLETE":
            digest = verify_artifact(card, attempt)
            new = "READY_FOR_QA"

        elif old == "READY_FOR_QA" and action == "START_QA":
            new = "QA_RUNNING"

        elif old == "QA_RUNNING" and action == "QA_COMPLETE":
            evidence = verify_qa(card, attempt, digest)

            if evidence["passed"]:
                new = "DONE"

            elif attempt < 2:
                new = "READY"
                attempt += 1
                digest = None

            else:
                new = "OWNER_REQUIRED"

        else:
            raise ValueError("Forbidden state transition")

        revision = row["revision"] + 1

        db.execute("""
            UPDATE cards
            SET state=?, attempt=?, revision=?,
                artifact_sha256=?
            WHERE id=?
        """, (new, attempt, revision, digest, card))

        result = {
            "card": card,
            "state": new,
            "attempt": attempt,
            "revision": revision,
            "artifact_sha256": digest
        }

        payload = json.dumps({
            "request": canonical,
            "result": result,
            "qa_evidence": evidence
        })

        db.execute("""
            INSERT INTO events (
                request_id, card_id, previous_state,
                next_state, attempt, evidence_json
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            request["request_id"],
            card,
            old,
            new,
            previous_attempt,
            payload
        ))

        db.commit()

        return {
            "replayed": False,
            "result": result
        }

    except Exception:
        db.rollback()
        raise

if __name__ == "__main__":
    db = connect(sys.argv[1])

    if sys.argv[2] == "snapshot":
        result = snapshot(db)

    elif sys.argv[2] == "transition":
        result = transition(db, json.loads(sys.argv[3]))

    else:
        raise ValueError("Unknown operation")

    print(json.dumps(result))
    db.close()
