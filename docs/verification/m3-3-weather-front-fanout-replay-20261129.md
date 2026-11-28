# M3-3 Weather-Front Organization Fanout Replay Validation

## Change

`settle_canonical_weather_front_supply_fanout` now validates duplicate receipts with shared `replay_duplicate` before dereferencing committed events. It checks the durable transaction, two committed event IDs, event identity and type, command ID, and transaction ID, then retains the existing Organization, commitment, weather event, and source revision checks. Corrupt receipts use the existing `idempotency_key_reused` rejection.

The RED regression replaces one of the two committed event IDs with a missing ID while preserving receipt cardinality. Before the fix the retry raised `KeyError('evt:missing')`; it now rejects without writes. An initial append-an-extra-ID test passed because the path already rejected the wrong event count, so the regression was narrowed to the uncovered same-cardinality corruption.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Related fanout and Ecology consumer adapter tests returned `11 passed, 2 warnings`.
- New registered M3-3 selection returned `selected=1 problems=0 improvements=0`. All 84 registered selections and the five frozen selections were rerun serially, 89 comparison runs total, with zero problems or improvements. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay counts were `24/12/87/56/990`, each `problems=0 improvements=0`.
- Full backend suite returned `10,877 passed, 6 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The six failures were `test_all_22_repaired_budgets_equal_fixed_official_usage`, `test_task45_headless_probe_observes_shared_path_and_contact_contract`, `test_batch_result_reads_each_committed_event_once_on_commit_and_replay`, `test_cold_ready`, `test_recovery_owner_probe_measures_original_startup_before_full_oracle`, and `test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`.
- Those same six nodes failed on parent `d441548d43560ae4b59b9c1cdb044816e3207cba` in a detached worktree, `6 failed, 2 warnings`. This attributes the observed full-suite failures to the existing parent baseline, not this increment.
- An initial full selection attempt used Python's cached D-drive temp path despite `TEMP/TMP` overrides. Its generated pytest data was moved to the F-drive verification directory. A second attempt repeated that behavior; its generated test data was also moved to F. Subsequent focused and full-suite runs used explicit F-drive `--basetemp`. D-drive source directories for those two attempts are empty except for pytest-created symbolic links, which were left in place because this environment cannot recreate those links on F.
- `git diff --check` passed. P-1 scanned added code/test lines across five credential-pattern families and returned `patterns-scanned=5 credential-pattern-hits=0`; raw output is `F:\paralls-verification\thread-a\m3-3-weather-front-fanout-replay-20261129-03\p1-scan.log`.
- Full-suite output: `F:\paralls-verification\thread-a\m3-3-weather-front-fanout-replay-full-20261129-01\full.log`. Parent comparison: `F:\paralls-verification\thread-a\m3-3-weather-front-fanout-replay-parent-20261129-02\parent.log`. Selection summaries: `F:\paralls-verification\thread-a\m3-3-weather-front-fanout-replay-selections-20261129-02\summary.json`; all raw comparisons are in the same directory. Focused output: `F:\paralls-verification\thread-a\m3-3-weather-front-fanout-replay-20261129-03\focused.log`.

## Status

This closes the corrupt-receipt replay path in Organization weather-front fanout only. The shared fourth-wave runtime was disclosed to B in `docs/v2-coordination/comms/2026-11-28-thread-a.md`. M3-3 remains in progress. The backend full-suite gate is not green. `integration` was not modified.
