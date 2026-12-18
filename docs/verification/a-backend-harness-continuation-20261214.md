# A backend and Harness continuation — 2026-12-14

## Scope

Continued verification on A worktree `F:/codex-temp/paralls-v2-thread-a-bond-20261121`, branch `thread-a/ownership-bond-followup-20261121`, HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. Existing worktree changes were preserved. No commit, push, merge, repository dependency-file change, or runtime-policy change was made. The optional tokenizer package was installed only under an external verification directory for one calibration test.

## Backend tests

`python -m pytest -v backend/tests` exited `1` after 1457.91 seconds with `11,534 passed, 1 failed, 2 skipped, 2 xfailed, 244 warnings`. The single failure was `test_all_22_repaired_budgets_equal_fixed_official_usage`. Its optional external tokenizer and sealed calibration evidence were present, so the test imported `tokenizers` and failed with `ModuleNotFoundError`. `tokenizers` is not declared in `backend/pyproject.toml` or `backend/ci-constraints.txt`. No package was installed.

Raw log: `F:/paralls-verification/thread-a/full-backend-current-a-20261214-05.log`.

## Harness

Harness `docs` passed all six checks and cleanup, exit `0`, run ID `95f84b112dce4c858a988a1691029c3d`. Exported evidence: `F:/paralls-verification/thread-a/architecture-v2-continue-docs-20261214-01/`.

Harness `all` used Godot 4.6.3 and exited `1` at `harness-embodied-task`, after thirteen preceding profiles passed. Cleanup passed, run ID `76b1cec985af4a13a7f1daed7f9d9a0e`. The focused backend selection passed `79` tests. Its Godot probe still uses client-originated `embodied_interaction_session_probe`; the current WebSocket handler deliberately rejects that untrusted client-created consent path with `session_access_unavailable`, so no session projection was produced. Running the same profile directly with `D:\python\python.exe` reproduced the failure. This continuation did not weaken or change the authorization gate.

Harness `all` export: `F:/paralls-verification/thread-a/architecture-v2-all-current-a-20261214-01/`.

The release-gate companion profile `mainline-unified-runtime` was run independently with `D:\python\python.exe` and Godot 4.6.3. All eight checks passed, cleanup passed, exit `0`, run ID `77450e6c7bc3411d81556a81cce9007d`. Exported evidence: `F:/paralls-verification/thread-a/architecture-v2-mainline-current-a-20261214-01/`.

## Follow-up verification after correcting the embodied-session probe

The embodied-session verifier was aligned with the documented authorization contract. Focused affected tests returned `53 passed`. Harness `harness-embodied-task` passed its 79 backend tests and live Godot probe with Godot 4.6.3 and Python 3.12.2. The probe verifies rejection of untrusted session proposals, uniform denial for known and unknown session projection pulls, and that no denied session events reach the consumer. Production authorization behavior did not change.

The backend suite was rerun with only the optional-tokenizer calibration test deselected and returned `11,534 passed, 2 skipped, 1 deselected, 2 xfailed`. The tokenizer package was placed at `F:/paralls-verification/thread-a/tokenizers-0.20.3-python312-verify`; with that external path, the calibration test passed. No project dependency declaration changed.

Harness `all` used Godot 4.6.3 and Python 3.12.2. Every profile passed except `siming-heavenly-runtime`, whose preflight requires active heavenly Siming mode, an online Siming LLM, endpoint, model, API key, and a live runtime attempt. Those inputs were unavailable, so the profile and aggregate run exited `1`. Harness cleanup passed. `mainline-unified-runtime`, `harness-embodied-task`, `docs`, and the other aggregate profiles passed. Run ID `42ca84670e33488d86a548a2329c5c71`. Exported evidence: `F:/paralls-verification/thread-a/architecture-v2-all-after-auth-probe-and-env-fix-20261214-01/`.

The temporary run scope was cleaned. `git diff --check` and final `.harness` residue checks are recorded with H-A-1201 in the A board after this ledger update.

## Remaining work

The complete backend suite has not been rerun with the optional tokenizer package available to the project test environment. The broad Harness aggregate remains red because the online heavenly-Siming runtime prerequisites were unavailable. H7 still has five authority inputs and two semantic rulings open, and C-A-003's shared append-boundary decision is awaiting its designated owner. Architecture v2 acceptance remains open. The A board remains the sole active ledger.
