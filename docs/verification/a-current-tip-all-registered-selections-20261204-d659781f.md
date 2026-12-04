# A current-tip registered-selection sweep 2026-12-04

## Scope and environment

- Tested documentation HEAD: `d659781fb15e3c006abb9b15e9b0ee13ec6faaf3` on `thread-a/ownership-bond-followup-20261121`.
- The latest code commit remains `df69251738f516d199f2ce9c3ee1977daa22fbb6`; the tested HEAD contains no later changes under `backend/app`, `backend/tests`, or `packs`.
- Python `3.12.2`; SQLite `3.43.1`; `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`; `app.__file__` resolved to the A worktree.
- Pytest TEMP/TMP/TMPDIR and all comparer outputs were placed under `F:\pv\ta\sel-20261204-01\`.
- The sweep enumerated all 129 `docs/verification/selection/*.json` manifests and retained every raw comparer output and `results.json` under the run directory.

## Results

- All `129` registered selections completed with exit code `0`.
- They contained `805` selected-node occurrences in total. Every manifest reported `problems=0 improvements=0`.
- The 132 `results.json` files include per-selection batches for manifests with more than 40 nodes. Each environment record reports unchanged application source hashes and the expected HEAD before and after its run.
- Summary: `completed=129 failed=0`.
- Raw output: `F:\pv\ta\sel-20261204-01\summary.log` and `environment.log`; individual logs and result manifests are in the same directory.

## Interpretation and remaining gates

- This is the registered unit-selection comparison gate at the recorded A code tip. It is not a full backend run, Harness `all`, production Gate verification, deployment, live transport, or complete siege evidence.
- The latest recorded full backend run at equivalent code tip `df692517` returned `4 failed, 11117 passed, 2 skipped, 2 xfailed, 227 warnings`, exit code `1`; see `docs/verification/m1-5-projector-receipt-validation-20261204.md`.
- M1-5, M2-2/U7 and Architecture v2 remain incomplete. `integration` and `main` were not changed.
