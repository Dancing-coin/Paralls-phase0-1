# M1-5 durable temporal next-tick projection

## Scope

Code commit `8a3c958f8e64772684591d30cb20fa3a3a069981` extends the shared Process lifecycle projection with an optional `next_tick` on start and step events, plus each committed step's `scheduled_world_tick`. A temporal step must match the projected scheduled tick and provide a strictly later successor tick or `null`. Non-temporal historical events remain readable. Checkpoints created before these optional fields existed remain readable and recover the new fields as `None`.

This change adds no EventSchema, FactType, Owner, writer, scheduler, Pool caller, or domain adapter. A domain must still derive and persist its authoritative tick values. `next_tick` projection does not complete temporal scheduling or M1-5.

Base before code: `9560a100a06800e54b20acaae7990ec061c58a81`. The focused RED run failed the three new tests for the expected missing projection, legacy checkpoint normalization, and tick mismatch rejection. Its raw output is `F:/paralls-verification/thread-a/m1-5-next-tick-projection-20261203-01/red.log`. The first green run returned `46 passed, 2 warnings` in the Process test file. The complete Process/Pool/Status/Ecology focused run returned `100 passed, 2 warnings`.

## Verification

Environment: Python `3.12.2`, SQLite `3.43.1`; `PYTHONPATH` pointed to the A worktree `backend`; `app.__file__` resolved to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`. Raw focused and selection outputs are under `F:/paralls-verification/thread-a/m1-5-next-tick-projection-20261203-02/`.

| Check | Result |
|---|---|
| `pytest -q backend/tests/test_process_runtime.py backend/tests/test_pool_runtime.py backend/tests/test_status_temporal_consumer.py backend/tests/test_ecology_temporal_consumer.py backend/tests/test_ecology_temporal_replay_participant.py backend/tests/test_infra_ecology_process_lifecycle.py backend/tests/test_infra_ecology_drought_process.py` | `100 passed, 2 warnings` |
| M1-5 temporal selection at code commit | `selected=9 problems=0 improvements=0` |
| Frozen Ownership / Modifier / Equipment / Inventory / shared-replay | `24 / 12 / 87 / 56 / 990`, each zero problems and improvements, 1,169 occurrences total |
| All registered selections | 99 selection files, 751 selected-node occurrences, all zero problems and improvements |
| `git diff --check` | Passed |

The committed-code M1-5 selection manifest is `docs/verification/selection/m1-5-temporal-process.json`, pinned to code commit `8a3c958f8e64772684591d30cb20fa3a3a069981`.

## Full backend

The full backend command was run on the pre-commit working tree containing the exact code and tests now in `8a3c958f8e64772684591d30cb20fa3a3a069981`. Source fingerprints remained unchanged throughout the run. Command:

```powershell
D:/Temp/paralls-g0-py312/Scripts/python.exe -m pytest -q backend/tests -o cache_dir=F:/paralls-verification/thread-a/m1-5-next-tick-projection-full-20261203-01/cache --basetemp=F:/paralls-verification/thread-a/m1-5-next-tick-projection-full-20261203-01/temp
```

Result: exit `1`, `4 failed, 11069 passed, 2 skipped, 2 xfailed, 227 warnings` in `1408.84s`. All four failing node IDs match the immediately preceding full backend run at `8658c0aca0c22f71da7c9feee6043a40188890ef`, which returned `4 failed, 11065 passed, 2 skipped, 2 xfailed, 227 warnings`; the four added passes account for the increased pass count. The same failures are recorded in the prior raw output `F:/paralls-verification/thread-a/m1-5-temporal-process-full-20261203-01/full-backend.log`.

| Failing node | Observed cause, unchanged from prior run |
|---|---|
| `tests/test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | Missing optional `tokenizers` package |
| `tests/test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot cannot resolve `CharacterMotor` in the headless probe |
| `tests/test_population_cold_ready_gate.py::test_cold_ready` | Existing `resource_bounds.passed` assertion remains false, with 394/458 SQL rows and 277822/341185 payload bytes for history sizes 24/40 |
| `tests/test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Godot cannot resolve `CharacterEmbodimentAssetRegistry` in the headless probe |

Full backend acceptance is not met. No change was made to those unrelated dependencies, Godot probes, or Population resource bounds.

## Status

| Area | Status |
|---|---|
| Additive temporal fields in shared Process projection | Verified |
| Checkpoint plus tail equivalence for temporal progress | Verified |
| Legacy checkpoint compatibility without temporal fields | Verified |
| Wrong scheduled tick rejection | Verified |
| Existing non-temporal lifecycle and temporal consumer regressions | Verified by focused tests and registered selections |
| Production tick source, Owner writer, EventSchema, clock authorization, tick/exit policy resolver, scheduler dispatch, and Status adapter | Not implemented |
| Full backend | Not passed, due to the four previously reproduced failures above |
| Harness all, live Unreal transport, production Gate values, complete siege, and replay scaling | Not run or not verified |

The code slice is independently reversible with `git revert 8a3c958f8e64772684591d30cb20fa3a3a069981` while later code does not depend on temporal projection fields. It is on the A branch and was not pushed to `integration` or `main`.
