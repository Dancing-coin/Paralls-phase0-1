# M1-5 Process tick identity consistency

## Change

`temporal_process_work` parses the scheduled world tick from `work_ref` (`process-tick:<process_id>:<tick>`). It now rejects a candidate when that identity differs from `ScheduledWork.due_time.step_index`, so selection order and due-time evaluation cannot refer to different ticks. The regression test used tick identity 4 with due time step 3. Before the code change it failed because no `ValueError` was raised. After the change it rejects with `process_temporal_work_invalid`.

This is a shared selector invariant. It adds no clock authority, event, schema, Owner, scheduler, or domain writer.

## Verification

- Commit: `d81a339c980337e360b4d7cc804177dfdd9a5604`.
- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` was verified in the A worktree and again in the detached verification worktree.
- Focused Process/Status/Ecology tests: `82 passed, 2 warnings`, exit 0. Source hashes before and after the run match in `F:/paralls-verification/thread-a/m1-5-process-tick-identity-green-20261204-01/`.
- Registered temporal Process selection: `selected=10 problems=0 improvements=0`.
- Frozen ownership/modifier/equipment/inventory/shared-replay selections: `24/12/87/56/990`, all `problems=0 improvements=0`.
- Exact-commit full backend run: `4 failed, 11,114 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1 in `1546.94s`. The four failures were the missing local `tokenizers` dependency, two Godot headless parser probes (`CharacterMotor` and `CharacterEmbodimentAssetRegistry`), and Population `test_cold_ready` resource bounds. The cold-ready assertion reported rows `385→449`, payload bytes `275353→338729`, and decode calls `353→417`. These are the same failure classes recorded at the prior A full backend tip. No new failure was observed in the Process-focused or frozen selections.
- Full-backend raw log, environment, tested SHA, exit code, and before/after source hashes are under `F:/paralls-verification/thread-a/m1-5-process-tick-identity-full-d81a339c-20261204-01/`. The pytest basetemp was `F:/m5d81-01/pytest`. Its cleanup was attempted after verification but rejected by the execution environment, so that temporary directory remains on F:.

## Status

- **Verified**: identity-to-step consistency regression, focused compatibility suite, temporal Process registered selection, and the five frozen comparisons.
- **Full backend**: failed with the four listed failures. It is not reported as passing.
- **Still incomplete**: authoritative scheduler/clock binding, production temporal Owner adapters and dispatch, Pool receipt-driven Process advancement in production, three-family migration, Harness all, production Gate values, deployment, complete siege, and M1-5 U1–U11 as a whole.

M1-5 and Architecture v2 remain incomplete.
P-1 scanned the staged evidence and coordination additions across five credential-pattern families and found zero hits. Raw output: `F:/paralls-verification/thread-a/m1-5-process-tick-identity-full-d81a339c-20261204-01/p1-doc-scan.log`.
