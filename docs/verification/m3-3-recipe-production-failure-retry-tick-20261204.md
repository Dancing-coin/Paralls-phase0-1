# Recipe production failure retry tick identity

## Finding and change

At parent `ca5dd82893a21a8dc3e92647b845af977891d8c4`, `ConstructionProductionAuthority.settle_recipe_production_failure` validated the persisted duplicate receipt and compared `failure_reason`, but did not compare the retry request's tick with the persisted `failed_tick`. A request reusing the same run, stream revision and failure policy idempotency key with a different tick therefore returned `duplicate_replayed`.

Commit `661f2bbf` adds the missing `failed_tick` comparison and returns the existing `recipe_production_failure_idempotency_reused` rejection. The regression asserts the rejection writes nothing. The idempotency key, event type and persisted payload remain unchanged.

## Verification

- Environment: Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, and `app.__file__` at `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`. `TEMP`, `TMP` and pytest basetemp were under the individual F: run directory.
- RED: `test_recipe_production_failure_derives_package_mode_and_replays` failed at the new assertion because changed-tick retry returned committed `duplicate_replayed`. Raw output: `F:\paralls-verification\thread-a\m3-3-recipe-failure-tick-red-20261204-01\pytest-red.log`.
- Exact code commit focused run: Pool, Morale, Organization qualification, recipe production and Production Process adapter test files returned `120 passed, 2 warnings`. Raw output: `F:\paralls-verification\thread-a\m3-3-recipe-failure-tick-exact-661f2bbf-20261204-01\pytest-focused.log`.
- Exact code commit registered Production Process adapter selection returned `selected=30 problems=0 improvements=0`. Raw output: `F:\paralls-verification\thread-a\m3-3-recipe-failure-tick-exact-661f2bbf-20261204-01\selection.log`.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `selected=24/12/87/56/990`, each with `problems=0 improvements=0`. Raw output: `F:\paralls-verification\thread-a\m3-3-recipe-failure-tick-selections-20261204-01\`.
- Full backend command `python -m pytest backend/tests -v` returned `5 failed, 11116 passed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, in `1363.65s`. The failures were missing `tokenizers`, Godot task45 parser, Population cold-ready `resource_bounds`, inherited Git config in Population recovery measurement, and Godot task8 parser. The recovery-measurement node was rerun after removing inherited `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_n`/`GIT_CONFIG_VALUE_n` variables and returned `1 passed, 2 warnings`. The full suite was not rerun with that environment correction. Full raw output: `F:\paralls-verification\thread-a\m3-3-recipe-failure-tick-full-20261204-01\pytest-full.log`; corrected single-node output: `F:\paralls-verification\thread-a\m3-3-recipe-failure-tick-env-check-20261204-01\pytest-clean-git-env.log`.
- Staged additions scan across five credential-pattern families returned `credential_pattern_hits=0`.

## Status

This closes one bounded Production failure retry consistency case. M3-3 and M1-5 remain in progress. The full backend is not reported as passed, Harness all was not run, and no production Gate or complete siege claim is made.
