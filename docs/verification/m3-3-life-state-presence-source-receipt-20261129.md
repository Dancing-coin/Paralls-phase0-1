# M3-3 LifeState Population source receipt validation

Date: 2026-11-29

## Defect and change

`CanonicalLifeStateAuthority.initialize_alive_from_presence` accepted activation and Presence events by checking their transaction principal and event membership. It did not validate the durable idempotency result. A damaged `resulting_stream_revisions` vector on either source could therefore still produce an `alive` LifeState event.

The source ownership readers now share complete receipt validation through `replay_duplicate`. Existing principal rules remain in force: Presence requires its exact principal, while activation accepts the existing `population:` and `world_runtime.` namespaces. The regression covers each source receipt and confirms rejection leaves the exported store snapshot unchanged.

Code/test commit: `9d48ab688aad04e076a2fc690d554599f285d5d1`.

## Environment

- Python `3.12.2`: `D:\Temp\paralls-g0-py312\Scripts\python.exe`.
- SQLite `3.43.1`.
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`.
- `app.__file__` resolved to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- Pytest temporary files and raw verification output were on F:.

## Verification

- P-1 scan of documentation additions and the complete staged/committed branch delta returned `patterns-scanned=5 credential-pattern-hits=0`. Raw output: `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-p1-docs-branch-20261129-01/p1-docs-branch-scan.log`.
- After adding the full-suite evidence, the staged documentation and combined branch delta were scanned again. Result: `patterns-scanned=5 credential-pattern-hits=0`. Raw output: `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-p1-final-docs-branch-20261129-01/p1-docs-branch-scan.log`.

- TDD RED: `python -m pytest backend/tests/test_population_activation_presence_service.py::test_initial_alive_rejects_incomplete_source_receipt_without_writing -q` returned `2 failed, 2 warnings` before the fix. Both damaged source receipts still committed an `alive` LifeState event. Raw output: `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-red-20261129-01/pytest-red.log`.
- Focused: `python -m pytest backend/tests/test_population_activation_presence_service.py backend/tests/test_life_state_case_death_caller.py backend/tests/test_action_consequence_boundaries.py -q` returned `46 passed, 1 xfailed, 2 warnings`, exit `0`. Raw output: `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-focused-20261129-01/pytest-focused.log`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/12/87/56/990` selected nodes, all with zero problems and improvements. Raw outputs are under `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-{ownership,modifier,equipment,inventory,shared-replay}-20261129-01/`.
- All 87 registered unit selections ran at documentation tip `25d3f1b4` and code/test tip `9d48ab68`, totaling 475 selected nodes; every selection returned zero problems and improvements. Raw outputs are under `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-registered-*-20261129-01/`.
- Full backend command: `python -m pytest backend/tests -q --basetemp F:/paralls-verification/thread-a/m3-3-life-state-presence-source-full-20261129-01/pytest-tmp`. Result: `10,897 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, in `1407.27s`, at code/test tip `9d48ab68`. The five failures exactly match the prior full run at `677a30ac`: `test_all_22_repaired_budgets_equal_fixed_official_usage`, `test_task45_headless_probe_observes_shared_path_and_contact_contract`, `test_cold_ready`, `test_recovery_owner_probe_measures_original_startup_before_full_oracle`, and `test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`. No new failure appeared. Raw output: `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-full-20261129-01/pytest-full.log`.
- P-1 scan of staged code/test additions returned `patterns-scanned=5 credential-pattern-hits=0`. Raw output: `F:/paralls-verification/thread-a/m3-3-life-state-presence-source-p1-code-20261129-01/p1-code-scan.log`.
- `git diff --cached --check` passed before the code/test commit.

## Status

This increment validates Population activation and Presence receipts before initial-alive admission. Repository-wide M3-3 and M6-5 remain in progress. Production Gate values remain unconfigured because no authoritative deployment profile was supplied; `.env.example` remains demo-only. Deployment, live Unreal transport, and complete siege execution remain unverified. `integration` was not modified.
