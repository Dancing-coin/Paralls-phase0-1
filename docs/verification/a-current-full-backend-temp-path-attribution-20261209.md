# A-side full backend failure and temporary-path attribution

- Date: 2026-12-09
- Scope: diagnostic for A local branch `thread-a/ownership-bond-projection-20261209`; it is not the primary A follow-up remote branch and no matching remote ref was found.
- Full-suite source: `38dd50f7d5cd73a689de4c186462cfd5217c1f30`, parent `2c72425408f01003a581007e0d3c4b90323b1766`.
- Immediate parent source: `2c72425408f01003a581007e0d3c4b90323b1766`, parent `69dc7ac00f961915717fc3542ee5b5e43da4fd9b`.
- Environment: Python `3.12.2`, SQLite `3.43.1`; each clean checkout asserted `app.__file__` inside its own `backend`.

## Full backend and parent differential

The full backend run on the exact `38dd50f7` checkout returned `19 failed, 11,408 passed, 2 skipped, 2 xfailed, 251 warnings in 1564.88s`, exit 1. This is a failed full run and does not establish M3-1 or Architecture v2 completion. Raw output: `F:/paralls-verification/thread-a/a-current-full-38dd50f7-20261209-01/pytest.log`; environment: the same directory's `environment.log`.

The 19 failed node IDs were rerun at direct parent `2c724254`. All 19 failed there as well, exit 1. This establishes that the failure set was present on the parent, not that the full suite passed. Raw output: `F:/paralls-verification/thread-a/a-current-full-parent-diff-38dd50f7-2c724254-20261209-01/pytest.log`.

## Nested evidence path diagnosis

The full run's 14 `test_nested_gameplay_evidence` parameter cases failed while writing nested report paths. An intermediate shorter root still returned `7 failed, 7 passed`; its raw output is `F:/paralls-verification/thread-a/a-current-full-short-temp-38dd50f7-20261209-01/pytest.log`.

A clean detached checkout of the same `38dd50f7` source was then tested with the same 14 cases and an explicitly short F-drive temporary root. Command:

```powershell
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest backend/tests/test_population_harness_evidence.py::test_nested_gameplay_evidence -v --tb=short --basetemp=F:\pt\m\p
```

`PYTHONPATH=F:\w\c38\backend`; `TEMP`, `TMP`, and `TMPDIR` were `F:\pt\m`. Python was `3.12.2`, SQLite `3.43.1`, and `app.__file__` was `F:\w\c38\backend\app\__init__.py`. Result: `14 passed, 2 warnings in 12.85s`, exit 0. Exact command and raw output are under `F:/paralls-verification/thread-a/m31-temp-path-exact-38dd50f7-20261209-01/`.

The same source passes all 14 cases with the short root, while the full run's long root failed them. This attributes those 14 failures to temporary-path length/depth in this test environment. The exact Windows path limit was not measured. The remaining five full-suite failures still make the full run non-green and were reproduced in the direct-parent failed-node run. Harness `all`, the current primary A remote tip, integration and main were not tested by this diagnostic.

## Status

- Branch-combination evidence: verified for exact source `38dd50f7` only, with full backend failing and 14 nested tests passing under the short root.
- Entered integration and revalidated: no.
- Accepted by the other thread on this baseline: not verified.
- The local detached verification worktree and its owned short temporary directory were removed after the run. Raw logs remain under the F-drive evidence directory.
