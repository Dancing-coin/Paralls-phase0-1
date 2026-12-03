# M3-3 identity upgrade replay after unrelated package activation

Date: 2026-12-04
Code/test commit: `e6f414d4eeaf23c7b73bc574aef8075bcfd822c9`

## Defect and correction

An identical `facility_identity_upgrade@1` retry was rejected after the package registry activated an unrelated package. The retry rebuilt its command digest using the current active patch-set revision, which differed from the revision persisted by the original command. The retry now reconstructs the digest with the original revision stored on the committed event, then requires the complete persisted payload and event metadata to match the admitted transformation. Corrupt payloads still return `idempotency_key_reused` without writes.

The regression failed on parent `1786e7b90bf96b61732b2e95d37eb71b4a0aaa71` with `idempotency_key_reused` after unrelated package activation. Raw RED output: `F:/paralls-verification/thread-a/m3-3-identity-upgrade-replay-compat-20261204-01/red/red.log`. After the correction, both the ordinary duplicate and the unrelated-package activation replay pass. The corrupt-payload regression remains in the focused suite.

## Exact-commit verification

Verification worktree: `F:/codex-temp/a-identity-upgrade-replay-verify-e6f414d4`. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under that detached A worktree were verified. `PYTHONPATH` was set to its `backend` directory.

The identity-upgrade, Pool and Organization qualification test files returned `73 passed, 2 warnings`. This includes Pool initialization `event_time` persistence/idempotency and invalid-time rejection, plus versioned Organization reference durable reopen and malformed-reference rejection.

The registered identity-upgrade selection returned `selected=5 problems=0 improvements=0`. Frozen selections returned:

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| Ownership | 24 | 0 | 0 |
| Modifier | 12 | 0 | 0 |
| Equipment | 87 | 0 | 0 |
| Inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

Raw output: `F:/paralls-verification/thread-a/m3-3-identity-upgrade-replay-compat-20261204-01/`. The final P-1 five-family scan of the code, test and documentation additions returned zero hits; its output is `p1-scan.log` in that directory.

## Scope

This closes the unrelated-package activation replay compatibility case for the facility identity upgrade path. Pool/Organization input fixes remain separate A-branch commits and remain subject to integration's normal merge process. Full backend, all registered selections, Harness all, durable reopen for this replay case, and Architecture v2 acceptance were not run or established. M3-3 and Architecture v2 remain incomplete. `integration` and `main` were not modified.
