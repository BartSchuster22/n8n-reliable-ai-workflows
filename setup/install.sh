#!/usr/bin/env bash
# Run only on a fresh, disposable Ubuntu/Debian system with systemd.
set -euo pipefail
umask 022
[[ $EUID -eq 0 ]] || { echo "Run as root on a disposable Linux host"; exit 1; }
[[ "${1:-}" == "--fresh-host" ]] || { echo "Required: --fresh-host"; exit 1; }
SRC="$(cd "$(dirname "$0")/.." && pwd)"
BASE=/opt/n8n-reliable-demo
[[ ! -e "$BASE" ]] || { echo "Existing demo directory; refusing overwrite"; exit 1; }
for cmd in node npm python3 systemctl runuser useradd; do command -v "$cmd" >/dev/null; done
[[ "$(node --version)" == v24.23.0 ]] || { echo "Install Node.js 24.23.0 first"; exit 1; }
NODEBIN="$(dirname "$(command -v node)")"
[[ "$NODEBIN" != *" "* ]] || exit 1
for user in n8npoc n8npoc-dev n8npoc-qa; do
  if getent passwd "$user" >/dev/null || getent group "$user" >/dev/null; then
    echo "Existing demo identity: $user. Use a fresh host."; exit 1
  fi
done
for role in dev qa state; do
  [[ ! -e "/etc/systemd/system/reliable-demo-$role.service" ]]
done
python3 - <<'PY'
import socket
for port in (5678,5679,18771,18772,18773):
    with socket.socket() as s:
        s.bind(("127.0.0.1",port))
PY
install -d -m 755 "$BASE" "$BASE/bin" "$BASE/workflows"
for user in n8npoc n8npoc-dev n8npoc-qa; do
  useradd --system --user-group --no-create-home --shell /usr/sbin/nologin "$user"
done
install -d -m 750 -o n8npoc -g n8npoc "$BASE/home" "$BASE/app" "$BASE/state" "$BASE/evidence"
install -d -m 755 -o n8npoc-dev -g n8npoc-dev "$BASE/artifacts"
install -d -m 755 -o n8npoc-qa -g n8npoc-qa "$BASE/reports"
install -d -m 700 "$BASE/secrets"
install -m 644 "$SRC"/workers/*.py "$SRC/setup/init_state.py" "$BASE/bin/"
install -m 644 "$SRC/workflows/poc-03.json" "$BASE/workflows/"
printf '%s\n' "$NODEBIN" > "$BASE/node-bin"
runuser -u n8npoc -- python3 "$BASE/bin/init_state.py" "$BASE/state/orchestration.sqlite3"
python3 - "$BASE/secrets/worker-token" <<'PY'
import os,secrets,sys
fd=os.open(sys.argv[1],os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,"w") as f: f.write(secrets.token_hex(32))
PY
runuser -u n8npoc -- env HOME="$BASE/home" PATH="$NODEBIN:/usr/bin:/bin" npm install --prefix "$BASE/app" --save-exact --no-audit --no-fund n8n@2.50.8
for role in dev qa state; do
  case "$role" in
    dev) user=n8npoc-dev; writable=artifacts; args="worker_http.py dev 18771";;
    qa) user=n8npoc-qa; writable=reports; args="worker_http.py qa 18772";;
    state) user=n8npoc; writable=state; args="state_http.py";;
  esac
  cat > "/etc/systemd/system/reliable-demo-$role.service" <<EOF
[Unit]
Description=Reliable n8n demo $role
[Service]
Type=simple
User=$user
Group=$user
UMask=0022
ExecStart=/usr/bin/python3 $BASE/bin/$args
LoadCredential=worker-token:$BASE/secrets/worker-token
Restart=on-failure
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$BASE/$writable
MemoryMax=128M
TasksMax=16
EOF
done
systemctl daemon-reload
CRED="$(mktemp "$BASE/home/credential-XXXXXX.json")"
trap 'rm -f -- "$CRED"' EXIT
python3 - "$BASE/secrets/worker-token" "$CRED" <<'PY'
import json,sys
from pathlib import Path
token=Path(sys.argv[1]).read_text().strip()
Path(sys.argv[2]).write_text(json.dumps([{"id":"pocWorkerAuth001","name":"PoC Worker Authentication","type":"httpHeaderAuth","data":{"name":"Authorization","value":"Bearer "+token}}]))
PY
chown n8npoc:n8npoc "$CRED"
chmod 600 "$CRED"
bash "$SRC/setup/n8n.sh" import:credentials --input="$CRED"
rm -f -- "$CRED"
bash "$SRC/setup/n8n.sh" import:workflow --input="$BASE/workflows/poc-03.json"
bash "$SRC/setup/n8n.sh" --version
echo "Installation complete. Run setup/start.sh then tests/acceptance.py."
