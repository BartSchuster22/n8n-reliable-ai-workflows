import os
import json
import hmac
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from state import connect, snapshot, transition

BASE = Path(__file__).resolve().parent.parent
DB = BASE / "state/orchestration.sqlite3"

assert os.geteuid() != 0

TOKEN = Path(
    os.environ["CREDENTIALS_DIRECTORY"],
    "worker-token"
).read_text().strip()

class Handler(BaseHTTPRequestHandler):

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def respond(self, status, data):
        raw = json.dumps(data).encode()

        self.send_response(status)
        self.send_header(
            "Content-Type", "application/json"
        )
        self.send_header(
            "Content-Length", str(len(raw))
        )
        self.end_headers()
        self.wfile.write(raw)

    def authorized(self):
        return hmac.compare_digest(
            self.headers.get("Authorization", ""),
            "Bearer " + TOKEN
        )

    def do_GET(self):
        if not self.authorized():
            return self.respond(
                401, {"error": "unauthorized"}
            )

        if self.path == "/health":
            return self.respond(200, {
                "status": "ready",
                "role": "state",
                "uid": os.geteuid()
            })

        if self.path != "/snapshot":
            return self.respond(
                404, {"error": "not_found"}
            )

        db = connect(DB)

        try:
            db.execute("BEGIN")
            result = snapshot(db)
            db.commit()
            self.respond(200, result)
        except Exception:
            self.respond(
                500, {"error": "state_read_failed"}
            )
        finally:
            db.close()

    def do_POST(self):
        if not self.authorized():
            return self.respond(
                401, {"error": "unauthorized"}
            )

        if self.path != "/transition":
            return self.respond(
                404, {"error": "not_found"}
            )

        try:
            length = int(
                self.headers.get("Content-Length", "0")
            )

            if not 0 < length <= 4096:
                raise ValueError("Invalid length")

            request = json.loads(
                self.rfile.read(length)
            )

            if not isinstance(request, dict):
                raise ValueError("Invalid request")

            if set(request) != {
                "request_id", "card",
                "revision", "action"
            }:
                raise ValueError("Invalid fields")

            if request["card"] not in (
                "CARD-01", "CARD-02", "CARD-03"
            ):
                raise ValueError("Invalid card")

            if type(request["revision"]) is not int:
                raise ValueError("Invalid revision")

            if not 0 <= request["revision"] <= 8:
                raise ValueError("Invalid revision")

            if request["action"] not in (
                "START_DEV",
                "DEV_COMPLETE",
                "START_QA",
                "QA_COMPLETE"
            ):
                raise ValueError("Invalid action")

            expected_id = (
                f"{request['card']}-"
                f"{request['revision']}-"
                f"{request['action']}"
            )

            if request["request_id"] != expected_id:
                raise ValueError("Invalid request ID")

        except (ValueError, KeyError, TypeError):
            return self.respond(
                400, {"error": "invalid_request"}
            )

        db = connect(DB)

        try:
            result = transition(db, request)
            self.respond(200, result)

        except ValueError as exc:
            self.respond(409, {
                "error": "transition_rejected",
                "reason": str(exc)
            })

        except Exception:
            self.respond(
                500, {"error": "transition_failed"}
            )

        finally:
            db.close()

server = HTTPServer(
    ("127.0.0.1", 18773),
    Handler
)

server.serve_forever()
