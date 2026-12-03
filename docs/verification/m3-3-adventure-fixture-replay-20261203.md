# M3-3 Adventure Basic fixture receipt validation

## Finding

`AdventureBasicScenario2._append_fixture_event` appended fixture events directly and accepted the generic store's duplicate result without validating the transaction, event vector, or resulting stream revisions. A corrupted `resulting_stream_revisions` receipt was returned as a committed exact retry.

The helper now calls shared `replay_duplicate` before append. It checks the fixture principal, payload digest, command and transaction IDs, and expected event type. An exact retry still returns the original receipt. The fix is limited to the fixed Adventure Basic scenario fixture writer. It does not change a production Owner writer or persisted event schema.

## Verification

Code commit: `7e114728d06ba575a26f5593970ae96e1d6460c7`.

| Check | Result |
|---|---|
| RED reproduction | `test_fixture_retry_replays_exact_result_and_rejects_corrupted_receipt` failed because corrupted result revisions were accepted |
| Exact-commit worktree focused tests | 9 Adventure Basic test files, `37 passed, 6 warnings` |
| Exact-commit registered test | `m3-3-adventure-fixture-replay.json`, `selected=1 problems=0 improvements=0` |
| Frozen Ownership / Modifier / Equipment / Inventory / shared-replay | `24 / 12 / 87 / 56 / 990`, each `problems=0 improvements=0` |
| Full backend at exact commit | `5 failed, 11069 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. Raw output: `F:/paralls-verification/thread-a/m3-3-adventure-fixture-full-7e114728-01/full-backend.log` |
| `git diff --check` | Passed before code commit |

Python `3.12.2` and `app.__file__` under the detached F-drive verification worktree are recorded in `F:/paralls-verification/thread-a/m3-3-adventure-fixture-commit-7e114728-01/environment.log`. The RED run is `F:/paralls-verification/thread-a/m3-3-adventure-fixture-receipt-20261203-01/red-run-03.log`; the exact-commit focused run is `F:/paralls-verification/thread-a/m3-3-adventure-fixture-commit-7e114728-01/focused.log`. Frozen-selection output is under `F:/paralls-verification/thread-a/m3-3-adventure-fixture-frozen-7e114728-01/`.

P-1 scanned five credential-pattern families across 38 added code/test lines and found zero hits. Raw output: `F:/paralls-verification/thread-a/m3-3-adventure-fixture-receipt-p1-20261203-01/p1-code-test.log`.

The full run's `test_recovery_owner_probe_measures_original_startup_before_full_oracle` failure was caused by the inherited empty `GIT_CONFIG_VALUE_0`. Re-running that exact node in the same detached commit after removing inherited `GIT_CONFIG_*` returned `1 passed, 2 warnings`. Python was `3.12.2`, SQLite `3.43.1`, and `app.__file__` resolved under the detached F-drive worktree. Raw run, environment, and exit evidence are `F:/paralls-verification/thread-a/m3-3-adventure-fixture-git-env-20261203-02/focused.log`, `environment.log`, and `exit.txt`. The final staged-additions P-1 scan covered 56 lines across five credential-pattern families and found zero hits; output is `p1-staged-final.log` in the same directory. The full backend was not rerun, so its recorded five-failure result remains the full-suite result. The other four failures were missing `tokenizers`, two Godot type-resolution probes, and Population cold-ready's missing `resource_bounds`.

## Scope limits

This closes one fixture retry path only. M3-3 remains in progress. Production Gate values remain unconfigured by the existing owner decision. The exact-commit full backend run failed as recorded above. Harness all was not run.
