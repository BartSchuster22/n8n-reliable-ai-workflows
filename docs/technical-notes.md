# Technical notes

## Tested baseline

The original demonstration used n8n 2.50.8, Node.js 24.23.0, Python 3.12.3 and SQLite 3.45.1 on Linux. The workflow and worker files are copied without intentional source changes from the tested baseline. They are not yet a standalone installation.

The workflow uses local HTTP endpoints (DEV 18771, QA 18772, state 18773) with an n8n HTTP Header Auth credential reference. A local token must be configured separately. No token, database, private key or original runtime log is included.

## Execution

The nine nodes read persistent state, select the next permissible action, branch on completion or worker requirement, call a worker, validate the response, commit a state transition and return to the state query.

State changes are guarded by dependencies, revisions, request identity and matching independent artifact evidence. The two-attempt limit means one initial attempt and one correction. The state engine rejects invalid transitions. The result OWNER_REQUIRED is a terminal result, not an external notification.

The recorded recovery run made eight worker requests: seven new executions and one replay of a prepared DEV result. Its fifteen committed transitions plus the prepared checkpoint account for sixteen total transitions. The subsequent invocation did not repeat completed tasks. The state-engine concurrency test used eight parallel identical requests; one transition committed, seven were replayed. That is not a test of concurrent full n8n executions.

## Installation status

The source files require the original directory layout (workers deployed into a bin directory, with sibling artifacts, reports and state directories), separate Linux users n8npoc, n8npoc-dev and n8npoc-qa, the SQLite schema and fixtures, authenticated local service configuration, and n8n credential setup. The setup directory now packages these prerequisites for a fresh Linux VM; the fresh-host run is pending. See [installation](installation.md). Do not execute against an existing production n8n installation or expose these local services publicly.

## Limitations

The workers are deterministic test programs, not AI agents. Shared bearer authentication, writable DEV artifacts and the replay mechanism are adequate only for the limited demonstration. Production access control, immutable artifact publication, full crash recovery, backup restoration, dependency security review and load testing have not been established. No measured business cost reduction is claimed.

The original test artifacts and workflow hashes are preserved in the acceptance summary. Numeric Linux UIDs in source evidence belong to the original isolated test environment; they are not required portable identifiers. The source copy has not yet been rerun from this repository.
