# Reproducing the demonstration

**Status:** isolated-instance recovery acceptance passed on 8 December 2026 from commit `e63ab3d39cfc09af0a70d9b11204f027a2b2bf9d`. The test used a new installation on the same Linux host, with existing Node.js binaries and a separate n8n package installation. See [reproduction evidence](../evidence/reproduction.md). The original test results remain in evidence/acceptance.json. Independent-host reproduction and the optional shared n8n runtime path have not been tested.

Use an authorized Linux test machine with systemd, Python 3, Git, and Node.js **24.23.0** with npm installed through your trusted runtime distribution. The original host used Python 3.12.3 and SQLite 3.45.1. Allow sufficient free disk space and RAM (the original installation occupied about 4.3 GB). The installer pins n8n 2.50.8; transitive npm dependencies are not locked. This is not a production or security-reviewed installation.

## Isolation

The fixed demo namespace is /opt/n8n-reliable-demo with dedicated identities n8ndemo, n8ndemo-dev, n8ndemo-qa; n8n editor/task broker ports 5688/5689 and worker/state ports 18871–18873, bound to localhost. Existing demo directories, identities, units or occupied ports cause refusal. The original source workflow is retained byte-for-byte; the installer renders a runtime copy changing only port numbers and worker account names where required. No services are enabled at boot and no public firewall rules are added.

Run on a fresh authorized test VM or on an authorized test host with these resources free. Avoid shared production hosts. Do not change permission settings of an existing n8n package tree.

## Installation

After cloning the repository, run:

```bash
sudo bash setup/install.sh --isolated-demo
sudo bash setup/start.sh
sudo python3 tests/acceptance.py
sudo bash setup/stop.sh
```

Alternatively reuse an existing **trusted, readable** n8n 2.50.8 installation to avoid installing npm dependencies twice:

```bash
sudo bash setup/install.sh --isolated-demo --reuse-n8n /absolute/path/to/node_modules/.bin/n8n
```

The existing Node.js 24.23.0 and npm must be on PATH. The installer does not install Node.js itself. The reused runtime is not modified; the new instance gets its own HOME, credential, database, workspaces and services. A permission failure when accessing an existing runtime must not be solved by broadening permissions on unrelated services.

The recovery harness prepares a DEV checkpoint, restarts only the three demo services, runs the configured workflow, repeats it and verifies actual persisted results. Expected: 3 completed cards, 16 transitions, 8 post-restart worker requests (7 new, 1 replay), 0 repeat worker requests, 4 matching artifact hashes and no AI calls. It does not rerun the separate original state-engine concurrency and terminal escalation tests. It is intentionally one-shot. Preserve any failed instance and evidence; do not reset or delete state to obtain a passing result.

## Optional visual inspection

After acceptance:

```bash
sudo bash setup/start.sh
sudo bash setup/n8n.sh start
```

Use a local browser or SSH tunnel to port 5688. Create the local owner account if prompted. Open the Dynamic Recovery workflow and execution history. Do not publish the workflow or expose the editor publicly. Stop the foreground process with Ctrl+C and run setup/stop.sh.

Raw logs remain in the private evidence directory under the demo installation. Share only the sanitized summary or reviewed screenshots; do not publish raw execution logs, the local n8n database or credentials.
