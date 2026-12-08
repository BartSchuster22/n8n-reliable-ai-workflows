# Technical notes

## Tested baseline

The original demonstration used n8n 2.50.8, Node.js 24.23.0, Python 3.12.3 and SQLite 3.45.1 on Linux. The workflow and worker files are copied without intentional source changes from the tested baseline. They are accompanied by an isolated-instance installer whose recovery acceptance passed on 8 December 2026.

The workflow uses local HTTP endpoints (DEV 18771, QA 18772, state 18773) with an n8n HTTP Header Auth credential reference. A local token must be configured separately. No token, database, private key or original runtime log is included.

## Execution

The nine nodes read persistent state, select the next permissible action, branch on completion or worker requirement, call a worker, validate the response, commit a state transition and return to the state query.

State changes are guarded by dependencies, revisions, request identity and matching independent artifact evidence. The two-attempt limit means one initial attempt and one correction. The state engine rejects invalid transitions. The result OWNER_REQUIRED is a terminal result, not an external notification.

The recorded recovery run made eight worker requests: seven new executions and one replay of a prepared DEV result. Its fifteen committed transitions plus the prepared checkpoint account for sixteen total transitions. The subsequent invocation did not repeat completed tasks. The state-engine concurrency test used eight parallel identical requests; one transition committed, seven were replayed. That is not a test of concurrent full n8n executions.

## Installation status

The setup directory packages these prerequisites in an isolated runtime directory. The renderer changes the worker identities to n8ndemo-dev and n8ndemo-qa, the worker and state ports to 18871–18873, and retains the original versioned sources. The demo n8n instance uses ports 5688/5689 and a separate home and state database. The configuration was installed and the recovery acceptance passed from commit `e63ab3d39cfc09af0a70d9b11204f027a2b2bf9d` on the same Linux host in a separate instance. See [installation](installation.md). Do not execute against an existing production n8n installation or expose these local services publicly.

## Limitations

The workers are deterministic test programs, not AI agents. Shared bearer authentication, writable DEV artifacts and the replay mechanism are adequate only for the limited demonstration. Production access control, immutable artifact publication, full crash recovery, backup restoration, dependency security review and load testing have not been established. No measured business cost reduction is claimed.

The original test artifacts and workflow hashes are preserved in the acceptance summary. Numeric Linux UIDs in source evidence belong to the original isolated test environment; they are not required portable identifiers. The versioned workflow source remains unchanged; the renderer adapts only the environment-specific settings. The recovery harness was rerun from the presentation repository. See [reproduction evidence](../evidence/reproduction.md). The optional shared n8n runtime path and independent-host reproduction remain untested.
