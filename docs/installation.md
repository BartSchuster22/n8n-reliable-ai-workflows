# Reproducing the demonstration

**Status:** installation and acceptance harness supplied for review; a fresh-host execution has not yet been verified. The recorded results in evidence/acceptance.json refer to the original tested deployment.

Use a disposable Ubuntu/Debian Linux VM with systemd, Python 3, Git, and Node.js **24.23.0** with npm installed through your trusted package/runtime distribution. The original host used Python 3.12.3 and SQLite 3.45.1. Allow at least 5 GB of free disk space for dependencies, preferably more, and approximately 2 GB of available RAM. Internet access to npm is required. The installer pins n8n 2.50.8; transitive npm dependencies are not locked in this repository. This is a demonstration, not a production or security-reviewed installation.

Do not run on the original development host, a shared production host, or a host with existing n8npoc identities. Ports 5678, 5679, 18771, 18772 and 18773 must be free. The installer intentionally refuses an existing demo directory or identities. It creates local users and systemd services; no services are enabled at boot and no public firewall rules are added.

After cloning this repository onto the disposable VM:

```bash
sudo bash setup/install.sh --fresh-host
sudo bash setup/start.sh
sudo python3 tests/acceptance.py
sudo bash setup/stop.sh
```

The acceptance harness prepares a DEV checkpoint, restarts the services, runs the unchanged workflow, repeats it and checks the actual persisted results. Expected: 3 completed cards, 16 transitions, 8 post-restart worker requests (7 new, 1 replay), 0 repeat worker requests, 4 matching artifact hashes and no AI calls. It does not rerun the separate original state-engine concurrency and terminal escalation tests. It is intentionally one-shot; use a fresh VM for another installation instead of deleting evidence or resetting the existing state.

A failed install may leave a partially created directory/users; inspect the error and use a clean VM, rather than rerunning destructively. The script does not install Node.js itself. The original test encountered npm dependency warnings; investigate any dependency or runtime errors, and do not weaken package security controls blindly.

## Optional visual inspection

After acceptance, start the services again and run:

```bash
sudo bash setup/start.sh
sudo bash setup/n8n.sh start
```

Use a local browser or an SSH local tunnel to port 5678. Create the local owner account if prompted. Open the Dynamic Recovery workflow and its execution history. Do not publish the workflow or expose the editor publicly. Stop the foreground process with Ctrl+C, then run setup/stop.sh.

Raw logs remain in the private evidence directory under the demo installation. Share only the sanitized summary or reviewed screenshots; do not publish raw execution logs, the local n8n database or credentials. The credential is generated on each fresh installation and imported separately.
