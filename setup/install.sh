#!/usr/bin/env bash
# Dedicated demo installation on Linux/systemd; refuses existing demo resources.
set -euo pipefail
umask 022
[[ $EUID -eq 0 ]] || { echo "Run as root on an authorized Linux test host"; exit 1; }
[[ "${1:-}" == "--isolated-demo" ]] || { echo "Required: --isolated-demo"; exit 1; }
shift
RUNTIME=""
if [[ "${1:-}" == "--reuse-n8n" ]]; then
  [[ $# -eq 2 ]] || exit 1
  RUNTIME="$(realpath -e "$2")"
  [[ -f "$RUNTIME" && -x "$RUNTIME" ]] || exit 1
  [[ "$RUNTIME" == /* && "$RUNTIME" != *" "* ]] || exit 1
elif [[ $# -ne 0 ]]; then
  echo "Unexpected arguments"; exit 1
fi
SRC="$(cd "$(dirname "$0")/.." && pwd)"
BASE=/opt/n8n-reliable-demo
[[ ! -e "$BASE" ]] || { echo "Existing demo directory; refusing overwrite"; exit 1; }
for cmd in node npm python3 systemctl runuser useradd; do command -v "$cmd" >/dev/null; done
[[ "$(node --version)" == v24.23.0 ]] || { echo "Install Node.js 24.23.0 first"; exit 1; }
NODEBIN="$(dirname "$(command -v node)")"
[[ "$NODEBIN" != *" "* ]] || exit 1
for user in n8ndemo n8ndemo-dev n8ndemo-qa; do
  if getent passwd "$user" >/dev/null || getent group "$user" >/dev/null; then
    echo "Existing demo identity: $user. Choose a host without these demo identities."; exit 1
  fi
done
for role in dev qa state; do
  [[ ! -e "/etc/systemd/system/reliable-demo-$role.service" ]]
done
python3 - <<'PY'
import socket
for port in (5688,5689,18871,18872,18873):
    with socket.socket() as s:
        s.bind(("127.0.0.1",port))
PY
install -d -m 755 "$BASE" "$BASE/bin" "$BASE/workflows"
for user in n8ndemo n8ndemo-dev n8ndemo-qa; do
  useradd --system --user-group --no-create-home --shell /usr/sbin/nologin "$user"
done
install -d -m 750 -o n8ndemo -g n8ndemo "$BASE/home" "$BASE/app" "$BASE/state" "$BASE/evidence"
install -d -m 755 -o n8ndemo-dev -g n8ndemo-dev "$BASE/artifacts"
install -d -m 755 -o n8ndemo-qa -g n8ndemo-qa "$BASE/reports"
install -d -m 700 "$BASE/secrets"
# Preserve the versioned baseline; render only environment-specific identities and ports.
python3 "$SRC/setup/render_instance.py" "$SRC" "$BASE"
install -m 644 "$SRC/setup/init_state.py" "$BASE/bin/"
printf '%s\n' "$NODEBIN" > "$BASE/node-bin"
runuser -u n8ndemo -- python3 "$BASE/bin/init_state.py" "$BASE/state/orchestration.sqlite3"
python3 - "$BASE/secrets/worker-token" <<'PY'
import os,secrets,sys
fd=os.open(sys.argv[1],os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,"w") as f: f.write(secrets.token_hex(32))
PY
if [[ -z "$RUNTIME" ]]; then
  runuser -u n8ndemo -- env HOME="$BASE/home" PATH="$NODEBIN:/usr/bin:/bin" npm install --prefix "$BASE/app" --save-exact --no-audit --no-fund n8n@2.50.8
  RUNTIME="$BASE/app/node_modules/.bin/n8n"
fi
runuser -u n8ndemo -- test -x "$RUNTIME"
# The existing package tree must be readable by the new account. Do not chmod it.
printf '%s\n' "$RUNTIME" > "$BASE/n8n-bin"
[[ "$(bash "$SRC/setup/n8n.sh" --version | tail -n 1)" == "2.50.8" ]] || { echo "Unexpected n8n runtime version"; exit 1; }
for role in dev qa state; do
  case "$role" in
    dev) user=n8ndemo-dev; writable=artifacts; args="worker_http.py dev 18871";;
    qa) user=n8ndemo-qa; writable=reports; args="worker_http.py qa 18872";;
    state) user=n8ndemo; writable=state; args="state_http.py";;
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
chown n8ndemo:n8ndemo "$CRED"
chmod 600 "$CRED"
bash "$SRC/setup/n8n.sh" import:credentials --input="$CRED"
rm -f -- "$CRED"
bash "$SRC/setup/n8n.sh" import:workflow --input="$BASE/workflows/poc-03.json"
bash "$SRC/setup/n8n.sh" --version
echo "Installation complete. Run setup/start.sh then tests/acceptance.py."
