# Cold-ready startup resource-bound investigation

Date: 2026-12-12  
Scope: mixed A worktree at `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`; no commit or ref movement.

## Finding

The cold-ready resource growth came from `M6_5SiegeRuntime.recover_physical_input_obligations()`. It already queried Gate-impact event families with an `event_type` filter, but its Presence-assessment recovery loop called unfiltered `GameplayEventStore.read_events()` and discarded unrelated events after decoding them. A temporary verifier copy under `F:/paralls-verification/thread-a/cold-ready-callstack-diagnostic-20261212-01/` captured decode call stacks without changing A source. For histories 24 and 40, the unfiltered call decoded 144 and 208 events respectively, a 64-event increase matching the added SQL rows and payload.

The A source now queries the two registered Presence-assessment input event types separately and orders their combined results by `global_sequence` before recovery. This keeps cross-version order and avoids changing the EventStore API or persisted event contracts. Existing Gate-impact recovery paths are unchanged.

## TDD and focused verification

- Regression test: `test_physical_input_recovery_reads_only_presence_assessment_event_types` in `backend/tests/test_m6_5_siege_runtime.py`.
- RED: before the implementation change, the test observed one `read_events()` call with `{}` and failed against the two expected `event_type`-filtered calls. The test output was observed during this run; no separate RED log was exported.
- GREEN command: `F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q -p no:cacheprovider backend/tests/test_m6_5_siege_runtime.py backend/tests/test_facility_gate_layered_runtime.py` from the A `backend/` directory, with `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend` and F-rooted temporary paths. Result: `74 passed, 6 warnings in 4.33s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under A were confirmed. Raw log: `F:/paralls-verification/thread-a/m65-presence-recovery-bounded-reads-20261212-01/pytest.log`.
- Cold-ready pytest: `test_population_cold_ready_gate.py::test_cold_ready` returned `1 passed, 2 warnings in 31.24s`, exit `0`, using the same Python and A-worktree import. Raw log: `F:/paralls-verification/thread-a/cold-ready-gate-fixed-recovery-read-20261212-01/pytest.log`.
- Direct verifier command: `python scripts/verification/verify_population_long_session_recovery.py --population 2 --histories 24 40 --repeats 1 --output F:/paralls-verification/thread-a/cold-ready-fixed-report-20261212-01/gate`. The runner returned exit `1` because this two-actor diagnostic is not the formal acceptance configuration (`formal_acceptance_configuration=false`). Its resource diagnostic itself passed. Raw output: `F:/paralls-verification/thread-a/cold-ready-fixed-report-20261212-01/stdout.log`; report and manifest are under `.../gate/`.

| Metric | Before, history 24 / 40 | After, history 24 / 40 |
|---|---:|---:|
| SQL rows | 397 / 461 | 253 / 253 |
| SQL payload bytes | 278684 / 342047 | 145266 / 145242 |
| Total model decode calls | 363 / 427 | 219 / 219 |
| Sampled SQLite VM steps | 5900 / 6200 | 5500 / 5500 |
| Payload ratio | 1.227365 | 0.999835 |
| Resource bound | failed | passed |

The original threshold remains `1.1`; no threshold was changed. Both histories retained eight replay windows and matched their full-history oracles.

## Scope and remaining verification

Evidence applies to the mixed A worktree and the cold-ready diagnostic configuration. It does not establish isolated-commit, clean-checkout, integration, formal 1,000/10,000-window resource acceptance, Harness `all`, or M8. The post-fix full backend run is recorded separately when it completes. No `main.py`, EventStore core, persisted schema, or event payload was changed. No commit, push, merge, or ref movement occurred.

The first post-fix full-backend invocation was launched from the `backend/` subdirectory with only the required backend `PYTHONPATH`. It stopped during collection with 54 import errors (`scripts` and `backend` were unavailable from that cwd), exit `2`, before running tests. Its log is preserved at `F:/paralls-verification/thread-a/goal2-backend-post-cold-ready-fix-20261212-01/pytest.log`. A corrected full run was started from the repository root with the same A-backend `PYTHONPATH`; its outcome is pending at `F:/paralls-verification/thread-a/goal2-backend-post-cold-ready-fix-20261212-02/pytest.log`.

That root-launched full run completed with `11,504 passed, 16 failed, 2 skipped, 2 xfailed, 245 warnings` in `1617.64s`, exit `1`. `test_cold_ready` passed. The 16 remaining failures were one calibration test blocked by missing optional `tokenizers`, one Combat target-visibility assertion, and 14 nested Harness evidence cases whose deep temp paths raised `FileNotFoundError`. Running the complete affected nested-evidence module with short `TEMP/TMP/TMPDIR=F:\t803` returned `40 passed, 2 warnings`, exit `0`; its raw log is `F:/paralls-verification/thread-a/nested-harness-evidence-short-temp-20261212-01/pytest.log`. A second full backend run with short `F:\t804` temp paths is underway at `F:/paralls-verification/thread-a/goal2-backend-post-cold-ready-short-temp-20261212-01/pytest.log`.
## Post-fix full backend completion

The corrected full backend run used the A repository root, Python 3.12.2, SQLite 3.43.1, PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend, and TEMP=TMP=TMPDIR=F:\t804. Inherited GIT_CONFIG_* variables were removed from the test process only. The recorded command was python -m pytest -v -p no:cacheprovider backend/tests.

The run collected 11,523 backend tests and returned 11,518 passed, 2 failed, 2 skipped, 2 xfailed, 245 warnings in 1612.87s, exit 1. The cold-ready test and nested temp-report failures no longer appear. The complete nested-evidence module separately returned 40 passed, 2 warnings in 10.72s, exit 0, using the short F-rooted temp path.

The two remaining full-suite failures are test_all_22_repaired_budgets_equal_fixed_official_usage, blocked by the environment's missing optional tokenizers module, and test_private_combat_sources_are_current_visible_and_read_only, whose current-faction observation has an empty target_catalog. The latter remains under the Combat classification and visibility gap recorded in H-A-798. Neither failure is attributed to the cold-ready bounded-read change. Raw full-suite output and environment are in F:/paralls-verification/thread-a/goal2-backend-post-cold-ready-short-temp-20261212-01/; nested module output is in F:/paralls-verification/thread-a/nested-harness-evidence-short-temp-20261212-01/.

This remains a failed full-backend result on the mixed A worktree. It is not isolated-commit, clean-checkout, integration, Harness all, deployment, or M8 evidence.
