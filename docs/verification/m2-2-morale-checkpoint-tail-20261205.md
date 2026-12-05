# M2-2 Morale checkpoint + tail replay evidence

## Scope

This unit adds a Morale-domain test that replays the committed Pool event
stream through `GameplayProjectionReplay`. It compares full replay with a
persisted checkpoint plus tail replay. The test does not add a production
GameplayReadAs route or change the shared event store.

## Baseline

| Item | Value |
|---|---|
| Worktree | `F:/codex-temp/a-pool-foundation-20261204` |
| Branch | `thread-a/morale-read-dependencies-20261204` |
| Test commit | `fe58984db31e2d48b1da1d2049ba8c1e34cb01cb` |
| Python | `3.12.2` |
| SQLite | `3.43.1` |
| `app.__file__` | `F:/codex-temp/a-pool-foundation-20261204/backend/app/__init__.py` |
| Import setup | `PYTHONPATH=F:/codex-temp/a-pool-foundation-20261204/backend` |

## Verified

Focused command

```text
F:/codex-temp/paralls-g0-py312/Scripts/python.exe -m pytest backend/tests/test_morale_refold_runtime.py -q
7 passed, 2 warnings
```

The new test asserts equal `state`, `source_revision_vector`,
`last_global_sequence`, `applied_event_ids`, and `projection_hash` between
full replay and checkpoint plus tail replay. Existing tests in the same file
continue to cover the 100 to 75 historical casualty refold, durable reopen,
unknown input zero-write rejection, first-casualty initialization, and receipt
integrity rejection.

Frozen and registered selection commands used

```text
F:/codex-temp/paralls-g0-py312/Scripts/python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py --repo . --selection <selection> --output F:/paralls-verification/thread-a/morale-checkpoint-tail-20261205-01/selection-<name>
```

All runs exited zero. The raw console output and per-batch evidence are under
`F:/paralls-verification/thread-a/morale-checkpoint-tail-20261205-01/`.

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |
| holdings | 11 | 0 | 0 |
| land-right-read-snapshot | 17 | 0 | 0 |
| land-right-replay-integrity | 27 | 0 | 0 |
| life_state | 12 | 0 | 0 |
| m2-2-morale-replay | 7 | 0 | 0 |
| m2-2-organization-qualification | 33 | 0 | 0 |
| m2-2-read-as-inputs | 19 | 0 | 0 |
| m2-2-read-as-session | 21 | 0 | 0 |
| ownership-incremental | 14 | 0 | 0 |
| pool | 25 | 0 | 0 |
| store-read-snapshot | 11 | 0 | 0 |

## Static only

- `GameplayProjectionReplay` is a generic event-stream projector. The test
  proves replay equivalence for Morale Pool events and their revision vector.
- The Morale domain projection still uses `PoolProjector` and is covered by the
  existing durable reopen test without a persisted projection checkpoint.

## Uncovered and blocked

- No production `GameplayReadAs` Morale route or end-to-end selector test was
  added here.
- No production Gateway/L5 dispatcher, Presence writer, or full siege Gate
  execution was added or validated.
- Backend full test suite and Unreal runtime were not run in this unit.
- The first evidence-summary extraction wrapper assumed a `summary.json` file
  that the selection runner does not emit and exited 1 after the selections had
  already completed. The selection commands themselves all exited 0. The
  summary was regenerated from their console files.

## Conclusion level

The Morale event-stream checkpoint plus tail equivalence is **verified**. The
M2-2/U7 domain reader and Architecture v2 migration remain **in progress**.
