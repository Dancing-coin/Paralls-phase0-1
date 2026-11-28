# M3-3 Organization marker and batch replay validation

## Change

Code/test commit `25e78206` closes two replay-path defects in `organization_government_runtime.py`.

- Generic Domain Acceptance Marker recovery now validates the stored transaction and complete committed-event receipt through `replay_duplicate`. A dangling marker event previously returned `committed=True, duplicate_replayed`; it now rejects with `domain_acceptance_marker_idempotency_key_reused` and performs no writes.
- Operating-window due batch replay uses the transaction's persisted events after `replay_duplicate` validates the receipt. This preserves one event-index read per committed event instead of reading each event a second time while grouping results.

No event name, schema, payload, or storage-core behavior changed. The file is a shared fourth-wave boundary; this is a narrow replay-integrity change under the existing project-lead authorization. M3-3 remains in progress.

## Environment

- Python `3.12.2`: `D:\Temp\paralls-g0-py312\Scripts\python.exe`.
- SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Pytest temporary files and raw verification output were on F:.

## Verification

- Parent RED at `ddb919a6`: marker regression returned `committed=True, duplicate_replayed`; batch event-read regression observed two reads per committed event. Raw logs: `F:\paralls-verification\thread-a\organization-m3-3-red-parent-20261129-01\marker-red.log` and `batch-red.log`.
- Focused marker, grain-custody, grain-intake, and batch-equivalence tests: `50 passed, 2 warnings`. Raw output: `F:\paralls-verification\thread-a\organization-m3-3-combined-focused-20261129-01\focused.log`.
- Registered marker selection: `selected=2 problems=0 improvements=0`.
- Registered operating-window batch selection: `selected=2 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections: `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, `990/0/0`. Current final-selection run directories are under `F:\paralls-verification\thread-a\organization-marker-receipt-final-selection-20261129-01\`, `organization-window-batch-final-selection-20261129-01\`, and `organization-m3-3-final-{ownership,modifier,equipment,inventory,shared-replay}-20261129-01\`.
- Current-code backend full suite: `10,881 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, in `1417.92s`. Failed nodes were `test_all_22_repaired_budgets_equal_fixed_official_usage`, `test_task45_headless_probe_observes_shared_path_and_contact_contract`, `test_cold_ready`, `test_recovery_owner_probe_measures_original_startup_before_full_oracle`, and `test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`. Existing records classify these failure families as missing optional `tokenizers`, Godot parser/type resolution, out-of-scope `cold_ready` resource bounds, and recovery measurement environment state. No parent full suite was run in this turn. Raw output: `F:\paralls-verification\thread-a\organization-m3-3-final-full-20261129-01\full.log`.
- P-1 scan across code, tests, selections, and final documentation additions: `added_lines=96 patterns_scanned=5 credential_pattern_hits=0`. Raw output: `F:\paralls-verification\thread-a\organization-m3-3-p1-final-20261129-01\p1-final.log`. `git diff --check` passed.

U1-U10 do not apply to this replay-integrity increment. U11 is represented by the two registered selections. The full backend suite is not a pass. `integration` was not modified.
