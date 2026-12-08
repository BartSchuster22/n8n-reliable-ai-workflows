#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]]
systemctl start reliable-demo-dev.service reliable-demo-qa.service reliable-demo-state.service
systemctl is-active reliable-demo-dev.service reliable-demo-qa.service reliable-demo-state.service
