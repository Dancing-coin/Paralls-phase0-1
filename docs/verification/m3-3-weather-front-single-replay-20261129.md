# M3-3 Organization Weather-Front Single-Response Replay Validation

## Change

`settle_canonical_weather_front_supply` now validates its durable duplicate receipt through `replay_duplicate` before reading the committed event. It checks the transaction, command identity, single-event vector, and event type, then preserves the existing stream and payload checks. A dangling event ID returns the existing `idempotency_key_reused` rejection.

The regression first commits a valid weather-front response, then makes the receipt returned by `get_by_idempotency` contain a missing event ID without changing its cardinality. Retrying now rejects without changing the store snapshot.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Focused edge and fanout tests returned `11 passed, 2 warnings` in `0.45s`. Raw output: `F:\paralls-verification\thread-a\weather-front-single-focused-20261129-01\focused.log`.
- The M3-3 registered selection and 84 prior registered selections plus the five frozen selections completed 90 comparisons with zero problems and improvements. The new test returned `selected=1 problems=0 improvements=0`; frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, all with zero differences. Raw output: `F:\paralls-verification\thread-a\m3-3-weather-front-single-replay-selections-20261129-01\summary.json` and its per-selection logs.
- Full backend suite at parent `a2412742`, before this increment, returned `10,878 passed, 6 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Raw output: `F:\paralls-verification\thread-a\m3-3-weather-front-single-replay-full-20261129-01\full.log`. This is parent evidence, not a full-suite result for the current increment.
- The six full-suite failure node IDs were rerun on clean `a2412742`. The first attempt from `backend/` failed collection because `scripts` was not importable; the corrected root invocation reproduced all six under the inherited environment. Raw output: `F:\paralls-verification\thread-a\weather-front-single-parent-a241-recheck-20261129-02\parent-six.log`. A second run with malformed injected `GIT_CONFIG_*` variables removed returned `5 failed, 1 passed, 2 warnings`; `test_recovery_owner_probe_measures_original_startup_before_full_oracle` passed. The other five failures were the missing `tokenizers` dependency, two Godot type-resolution failures, the Population batch event-read-count assertion, and the `cold_ready` resource-bound assertion. Raw output: `F:\paralls-verification\thread-a\weather-front-single-parent-a241-recheck-20261129-03\parent-six-clean-env.log`.
- P-1 scanned all 99 added lines in the code, test, selection, and initial evidence commit across five credential-pattern families: `patterns-scanned=5 credential-pattern-hits=0`. Raw output: `F:\paralls-verification\thread-a\weather-front-single-replay-p1-20261129-01\p1-scan.log`.
- `git diff --check` passed. Current-increment full backend suite was not run.

## Status

This closes only the corrupted single-response receipt path. The shared fourth-wave runtime change is covered by the project lead's continuing authorization. M3-3 remains in progress; `integration` was not modified. The F-drive Python virtual environment uses its configured base Python runtime at `D:\python`; pytest basetemp, process temp, logs, and comparison output for this increment were placed under F. No D-drive temp output was created by this increment.
