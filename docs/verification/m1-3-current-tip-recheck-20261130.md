# M1-3 Pool/Morale current A-tip recheck

Date: 2026-11-30

## Scope

This is a documentation-only recheck of retained M1-3 verification outputs produced at A HEAD `9467ff80145b2387f066cca09adb195acea6a2c0`. It records the present Pool/Morale selection and frozen-selection results. It does not complete M1-3 or U1-U11.

## Baseline and environment

- Branch: `thread-a/ownership-bond-followup-20261121`.
- A HEAD in the retained test metadata: `9467ff80145b2387f066cca09adb195acea6a2c0`.
- Retained run directory: `F:\paralls-verification\thread-a\m1-3-current-tip-20261130-01\`.
- Retained metadata records Python `3.12.2`, executable `F:\codex-temp\thread-a-python312\Scripts\python.exe`, and repository root `F:\codex-temp\paralls-v2-thread-a-bond-20261121`.
- A separate live environment check for this documentation update returned SQLite `3.43.1` and `app.__file__ = F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- The retained run metadata records the pre-run worktree status as `?? Godot/`. This user-owned untracked path was not changed or included.
- Backend and test files have no diff from the preceding A commit `b8081e24` to `9467ff80`.

## Verification results

The retained focused log reports `253 passed, 6 warnings` in `10.50s`; its exit marker is `pytest_exit=0`. The log is `focused.log` in the retained run directory.

| Selection | Selected | Problems | Improvements | Exit |
|---|---:|---:|---:|---:|
| M1-3 Pool | 49 | 0 | 0 | 0 |
| Domain Owner | 1 | 0 | 0 | 0 |
| Frozen Ownership | 24 | 0 | 0 | 0 |
| Frozen Modifier | 12 | 0 | 0 | 0 |
| Frozen Equipment | 87 | 0 | 0 | 0 |
| Frozen Inventory | 56 | 0 | 0 | 0 |
| Frozen Shared Replay | 990 | 0 | 0 | 0 |

Each selection's `results.json`, invocation metadata, collected node IDs, environment metadata, and per-batch logs are retained under the corresponding subdirectory of `F:\paralls-verification\thread-a\m1-3-current-tip-20261130-01\`. The M1-3 Pool selection definition is `docs/verification/selection/m1-3-pool.json`.

## M1-3 status by unit requirement

This recheck confirms the Pool/Morale code and registered selection at the stated A tip. The Owner declaration increment has its separate evidence in `m1-3-morale-owner-declaration-20261129.md`. This record does not broaden that increment's claim: the approved Morale D8 native subdomain declaration is evidenced there, while the full M1-3 Owner classification/declaration requirement remains open for any declarations required by the formal unit contract.

M1-3 remains in progress. The existing board records the remaining gaps, including subject-facing Pool/Morale `read_as`, external reader completeness, the frozen migration probe, and production scheduling/content dependent on M1-5 `temporal_process`. Pool has no checkpoint writer, reader, or cache. Its applicable checkpoint-free durable full replay has prior evidence, and no physical checkpoint deletion is claimed.

## Verification limits

- This document records retained test and selection results, not a newly executed test run in this documentation-only update.
- Full backend was not run for this recheck. The prior full-suite results and known failures remain those recorded in the Morale Owner declaration evidence.
- Production scheduling and non-zero production content, subject-facing Morale reads, external Godot/Unreal/deployment consumers, full migration probe, production Gate values, live Unreal transport, and complete siege execution remain unverified.
- No runtime, schema, storage-core, shared-boundary, `integration`, `main`, external documentation repository, or `Godot/` content was changed.

## Conclusion level

- **Verified from retained run output:** focused Pool/Morale tests and the seven listed selections at A HEAD `9467ff80`, Python `3.12.2`; live import path and SQLite version check for this documentation update.
- **Static or previously evidenced:** unit requirement mapping and remaining integration gaps, cross-referenced to existing M1-3 evidence and the task board.
- **Not verified:** full backend at this A tip and the production/runtime items listed above.
