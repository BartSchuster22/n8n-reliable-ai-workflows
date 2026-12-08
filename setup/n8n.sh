#!/usr/bin/env bash
set -euo pipefail
BASE=/opt/n8n-reliable-demo
[[ $EUID -eq 0 ]]
NODEBIN="$(cat "$BASE/node-bin")"
N8NBIN="$(cat "$BASE/n8n-bin")"
exec runuser -u n8ndemo -- env HOME="$BASE/home" PATH="$NODEBIN:/usr/bin:/bin" N8N_LISTEN_ADDRESS=127.0.0.1 N8N_HOST=localhost N8N_PORT=5688 N8N_RUNNERS_BROKER_PORT=5689 N8N_RUNNERS_BROKER_LISTEN_ADDRESS=127.0.0.1 N8N_USER_FOLDER="$BASE/home" N8N_DIAGNOSTICS_ENABLED=false N8N_VERSION_NOTIFICATIONS_ENABLED=false N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=true "$N8NBIN" "$@"
