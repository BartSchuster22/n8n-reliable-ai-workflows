#!/usr/bin/env bash
set -euo pipefail
BASE=/opt/n8n-reliable-demo
[[ $EUID -eq 0 ]]
NODEBIN="$(cat "$BASE/node-bin")"
exec runuser -u n8npoc -- env HOME="$BASE/home" PATH="$NODEBIN:/usr/bin:/bin" N8N_LISTEN_ADDRESS=127.0.0.1 N8N_HOST=localhost N8N_PORT=5678 N8N_DIAGNOSTICS_ENABLED=false N8N_VERSION_NOTIFICATIONS_ENABLED=false N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=true "$BASE/app/node_modules/.bin/n8n" "$@"
