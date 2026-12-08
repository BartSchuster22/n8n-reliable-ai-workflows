# Isolated-instance reproduction record

Date: 2026-12-08

Tested repository commit: `e63ab3d39cfc09af0a70d9b11204f027a2b2bf9d`

Evidence provenance: sanitized transcription of the operator's terminal output, including the generated rerun summary and subsequent read-only database inspection. No raw execution logs, credentials or private runtime files are included. This is not an independent third-party attestation.

## Environment and result

- Same Linux host as the original proof of concept; original services stopped.
- Fresh demo directory, three separate Linux service identities, distinct loopback ports, separate credentials and state database.
- Existing Node.js 24.23.0 binaries; separate n8n 2.50.8 installation.
- Repository checkout identity, shell syntax and Python syntax verified.
- Generated acceptance summary: [PASS](rerun-summary.json).
- Installed workflow: AI Development Governance - Dynamic Recovery.
- SQLite integrity check: ok. Persisted events: 16.
- Three demo services inactive after the test.

## Persisted card state

| Card | State | Attempt | Revision | Artifact SHA-256 |
| --- | --- | ---: | ---: | --- |
| CARD-01 | DONE | 1 | 4 | `fd4b6c6eae391704d3ec5e44fbd2127a5d0890a9e04559e6c5c24ed82d7cb3ff` |
| CARD-02 | DONE | 2 | 8 | `4ad155682a05e15ee192a492cd226f24b1f36b52874c8657246ed93c06ed2e91` |
| CARD-03 | DONE | 1 | 4 | `21b5ebe418e28b3f9a678f8957628115a7122c29588cb2f692be6b8aa249d4b0` |

The original results are retained separately in [acceptance.json](acceptance.json). The original state-engine escalation and concurrency checks were not repeated by this harness. This run validates the prepared-checkpoint recovery scenario and repeat invocation, not arbitrary crash recovery, concurrent end-to-end execution, live AI integration, dependency locking or production security. Documentation changes after the tested commit do not constitute a new runtime test.
