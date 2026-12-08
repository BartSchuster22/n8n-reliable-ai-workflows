import os
import sys
import json
import hmac
import subprocess
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

ROLE = sys.argv[1]
PORT = int(sys.argv[2])
BASE = Path(__file__).resolve().parent.parent

assert ROLE in ("dev", "qa")
assert os.geteuid() != 0

TOKEN = Path(
    os.environ["CREDENTIALS_DIRECTORY"],
    "worker-token"
).read_text().strip()

class Handler(BaseHTTPRequestHandler):

    def respond(self, status, data):
        raw = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def authorized(self):
        return hmac.compare_digest(
            self.headers.get("Authorization", ""),
            "Bearer " + TOKEN
        )

    def do_GET(self):
        if self.path != "/health":
            return self.respond(404, {"error": "not_found"})
        if not self.authorized():
            return self.respond(401, {"error": "unauthorized"})

        self.respond(200, {
            "status": "ready",
            "role": ROLE,
            "uid": os.geteuid()
        })

    def do_POST(self):
        if self.path != "/execute":
            return self.respond(404, {"error": "not_found"})

        if not self.authorized():
            return self.respond(401, {"error": "unauthorized"})

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 2048:
                raise ValueError("invalid_length")

            data = json.loads(self.rfile.read(length))
            card = data["card"]
            attempt = data["attempt"]

            if card not in ("CARD-01", "CARD-02", "CARD-03"):
                raise ValueError("invalid_card")

            if type(attempt) is not int or attempt not in (1, 2):
                raise ValueError("invalid_attempt")

        except (ValueError, KeyError, TypeError):
            return self.respond(400, {"error": "invalid_request"})

        folder = "artifacts" if ROLE == "dev" else "reports"
        output = BASE / folder / f"{card}-{attempt}.json"

        if output.exists():
            try:
                result = json.loads(output.read_text())
                return self.respond(200, {
                    "role": ROLE,
                    "replayed": True,
                    "result": result
                })
            except Exception:
                return self.respond(409, {
                    "error": "invalid_existing_result"
                })

        try:
            proc = subprocess.run(
                [
                    "/usr/bin/python3",
                    str(BASE / "bin" / f"{ROLE}.py"),
                    card,
                    str(attempt)
                ],
                capture_output=True,
                text=True,
                timeout=15
            )

            result = json.loads(proc.stdout)

            valid = proc.returncode == 0
            if ROLE == "qa":
                valid = valid or (
                    proc.returncode == 1
                    and result.get("passed") is False
                )

            if not valid:
                raise RuntimeError("worker_failure")

            self.respond(200, {
                "role": ROLE,
                "replayed": False,
                "result": result
            })

        except Exception:
            self.respond(500, {"error": "worker_failure"})

server = HTTPServer(("127.0.0.1", PORT), Handler)
server.serve_forever()
