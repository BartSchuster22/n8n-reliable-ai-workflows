"""Initialize a new demo database; never reset an existing database."""
import sqlite3
import sys
import os
from pathlib import Path

path = Path(sys.argv[1])
os.umask(0o077)
fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
os.close(fd)
with sqlite3.connect(path) as db:
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE cards (
        id TEXT PRIMARY KEY, priority INTEGER NOT NULL UNIQUE,
        state TEXT NOT NULL DEFAULT 'READY' CHECK (state IN
          ('READY','DEV_RUNNING','READY_FOR_QA','QA_RUNNING','DONE','OWNER_REQUIRED')),
        attempt INTEGER NOT NULL DEFAULT 1 CHECK (attempt BETWEEN 1 AND 2),
        revision INTEGER NOT NULL DEFAULT 0, artifact_sha256 TEXT
    );
    CREATE TABLE dependencies (
        card_id TEXT NOT NULL REFERENCES cards(id),
        dependency_id TEXT NOT NULL REFERENCES cards(id),
        PRIMARY KEY(card_id, dependency_id), CHECK(card_id != dependency_id)
    );
    CREATE TABLE events (
        sequence INTEGER PRIMARY KEY AUTOINCREMENT,
        request_id TEXT NOT NULL UNIQUE,
        card_id TEXT NOT NULL REFERENCES cards(id),
        previous_state TEXT NOT NULL, next_state TEXT NOT NULL,
        attempt INTEGER NOT NULL, evidence_json TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)
    db.executemany("INSERT INTO cards(id,priority) VALUES (?,?)",
                   [("CARD-01",1),("CARD-02",2),("CARD-03",3)])
    db.executemany("INSERT INTO dependencies VALUES (?,?)",
                   [("CARD-02","CARD-01"),("CARD-03","CARD-02")])
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
print("Fresh database initialized")
