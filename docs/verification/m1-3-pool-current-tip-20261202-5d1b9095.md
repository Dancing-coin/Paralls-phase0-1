# M1-3 Pool current A-tip selection verification

## Baseline and environment

- A worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`.
- Branch: `thread-a/ownership-bond-followup-20261121`.
- Verified code HEAD: `5d1b90954036591d738ecc6e21e53dd09217ef59`.
- Python: `3.12.2 (tags/v3.12.2:6abddd9, Feb  6 2024, 21:26:36) [MSC v.1937 64 bit (AMD64)]`.
- SQLite: `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Python environment: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`.
- Successful raw output: `F:\paralls-verification\thread-a\m1-3-pool-current-tip-20261202-5d1b9095-rerun\`.

## Verified

- The registered current Pool selection `docs/verification/selection/m1-3-pool.json` was executed directly from the `backend` directory by passing each registered `tests[].test_name` to pytest.
- Result: `50 passed, 6 warnings in 2.50s`, exit code 0. Raw output: `pytest.log`.
- This run verifies those 50 registered test nodes against the current A code tip. It is a direct test run, not a frozen-baseline comparator result.

## Execution note

- The first invocation used the repository root as pytest's working directory. Pytest could not resolve node IDs prefixed with `tests/` and returned exit code 4 with `no tests ran`. No test executed or failed. The corrected run used the `backend` directory and completed successfully. The initial output is retained at `F:\paralls-verification\thread-a\m1-3-pool-current-tip-20261202-5d1b9095\`.

## Remaining M1-3 work

- This selection does not close M1-3. The formal migration plan and current A handoff leave Pool's production temporal integration dependent on M1-5 Process tick policy, scheduler ownership/dispatch, durable process-instance, package migration, and Pool settlement contracts.
- M1-3/U7 subject-facing `read_as`, remaining external reader completeness, and the post-freeze migration probe are also outstanding. The current verification did not run the frozen baseline selections, full backend, or Harness all.
- The formal `03-承接映射.md` Pool gap list is the older scope inventory. The current code has bounded values, reservation, window integration, threshold hysteresis, and aggregation tests. This current-tip run alone does not establish the full Pool DoD or v2 completion.
