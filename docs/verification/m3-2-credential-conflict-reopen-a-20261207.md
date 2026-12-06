# Credential conflict rejection and durable retry recovery

## Bounded execution plan

Source `d37b06a1568800e0021bf690dda2c1869aaf28db`, runtime acceptance `73a27cee9a1299faa25d25919fa619d347c40805`. This test-only unit extends the approved M3-2 captured-read and durable idempotent-retry contract. Architecture, sequence and data-flow diagrams remain in [the captured revision evidence](m3-2-credential-issue-snapshot-a-20261207.md).

1. Preserve the existing six memory/SQLite schema v1/v2/v3 cases and their assertions. Add three SQLite cases that close immediately after the real inventory race rejects issuance.
2. Reopen the same database and construct a fresh Credential authority with the existing definition registry. Restore the existing explicit v2 authority activation for schema v2/v3. Verify the complete rejected state survived reopen unchanged before retrying with the original command arguments and idempotency key.
3. Reuse the successful retry, issued revision, duplicate receipt, projection and final reopen assertions. Persisted event contracts, runtime code and baseline assertions remain as currently implemented.
4. Run focused tests, register the three added nodes, commit the acceptance source, then run all registered and frozen selections at that exact commit. Record current broad gates separately from earlier full/Harness results. Push only A's branch.

## Acceptance limits

The conflict is induced through a real Inventory authority append after captured reading. The schema v2/v3 fixture pre-provisions authority fences. First-use lazy fence provisioning and API-specific checkpoint-tail remain outside this matrix. This unit introduces no new writer, schema, Owner or event field. U1/U3 are static, U2/U4/U5/U6 require the stated focused run, U7 remains partial, U8 is not performed, U9 requires exact-commit selection evidence, U10 records scope and rollback, U11 requires registered nodes. Complete Architecture v2 and full U7/U9 remain open.

## Execution record

The fixture now covers three additional SQLite reopen-before-retry cases while preserving the six original node IDs and assertions. A fresh Credential authority is constructed after reopen. Complete snapshot equality is checked before and after v2 reactivation. No runtime code changed.

Precommit focused command is `python -m pytest <Credential/adventure/Ownership/owner-base files> -q --tb=short`, exact arguments retained in `focused-command.json`. Result `207 passed, 6 warnings in 11.97s`, exit 0. Python 3.12.2, SQLite 3.43.1, A-worktree `app.__file__`, F PYTHONPATH and existing short F temporary root verified. Pytest cache and bytecode are disabled. Raw runner/environment/stdout `F:/paralls-verification/thread-a/m32-credential-conflict-reopen-20261207-01/`. This test-only coverage unit required no runtime fix. Prior full backend and Harness failures remain attributed to runtime acceptance `73a27cee`, H-A-552 and H-A-558. This unit requires no new factual input from B.

## Exact-commit acceptance

Acceptance source is `30e386104c75ce15d502f93431d821440f9c971c`. The runner, exact commands, per-stage import probes, stdout and exit codes are retained under `F:/paralls-verification/thread-a/m32-credential-conflict-reopen-committed-30e38610-20261207-01/`. The runner completed with exit 0. `aggregate-summary.json` records each comparison and `final-summary.json` records source and protected-ref invariance.

| Verification | Actual result | Grade |
|---|---|---|
| Credential/adventure/Ownership/owner-base focused files | `207 passed, 6 warnings in 11.79s`, exit 0 | Verified within this matrix |
| All registered manifests | 137 manifests, 928 selected-node executions, problems 0, improvements 0 | Verified |
| Frozen ownership/modifier/equipment/inventory/shared-replay | Selected `24/12/87/56/990`, each problems 0, improvements 0 | Verified |
| All selection comparisons | 142 comparisons, all exit 0 | Verified |
| Tracked backend/tests/packs/selection identity | `a3c754e144b7925d9044ca6fc99f93722c6f1f37f4a47b75b210aabfd65837ad`, fixed throughout | Verified |
| HEAD and local/remote-tracking integration/main refs | Fixed throughout, exact values in `protected-refs-before.json` and `final-summary.json` | Verified |
| Full backend and Harness all at this test-only commit | Not rerun | Not performed |

Each pytest stage first verified Python 3.12.2, A's `backend/app/__init__.py` and F temporary allocation. SQLite is 3.43.1. TEMP/TMP/TMPDIR point to the pre-existing `F:/t/a-cr1207`. Short per-stage basetemp, disabled bytecode and disabled pytest cache were used.

The earlier full backend result belongs to `73a27cee` and remains `5 failed, 11221 passed, 2 skipped, 2 xfailed`, exit 1. Those five node/signature failures reproduced in its direct parent. Harness all at that source failed in docs under H-A-552, leaving later profiles unexecuted. H-A-558 remains open. This coverage extension does not close U9.

## Unit DoD and remaining coverage

| Item | Status and limit |
|---|---|
| U1 | Static applicability, existing Credential/Ownership authority boundaries |
| U2 | Verified conflict/retry/replay behavior for the nine registered cases |
| U3 | Static, existing schemas and runtime contracts retained |
| U4 | Verified state/projector assertions within the matrix |
| U5 | Verified rejected-command complete snapshot equality after the competing Inventory commit, with v2 fences pre-provisioned |
| U6 | Verified SQLite immediate rejection/reopen/retry and final-state reopen, API-specific checkpoint-tail remains unverified |
| U7 | Partial, dependent focused/registered/frozen consumers exercised, complete caller coverage remains unverified |
| U8 | Migration not performed by this test-only unit |
| U9 | Focused and selection checks verified, broad gates remain blocked as recorded above |
| U10 | Evidence and rollback recorded, actual revert/transplant not executed |
| U11 | Three added SQLite reopen nodes registered and executed alongside the preserved six nodes |

First-use lazy authority-fence provisioning, API-specific checkpoint-tail recovery, production session budgets, full U7/U9, deployment, live Unreal and full siege remain unverified. Production publication configuration and Presence direct observation authority retain their separately recorded open inputs. B supplies no additional factual input for this unit.

## Rollback and retention

Scoped rollback is `git revert 30e386104c75ce15d502f93431d821440f9c971c`. Its independence is a static judgment based on the test/selection/evidence-only diff. Actual revert and independent transplantation were not executed.

P-1 scans cover the five existing patterns and the unit's changed lines. Raw scan records retain the already-public column and sanitized hits. Diff whitespace and explicit staged paths are checked before the evidence commit. Tracked `.harness` status is clean and its static top-level contents were inspected.

Prior automatic approval review rejected owned-temp cleanup under `F:/t/a-ci1207` before execution. That cleanup remains unexecuted. This unit's temporary root `F:/t/a-cr1207` and exported raw evidence are retained on F. Cleanup was not retried through another shell or language. Existing unrelated untracked paths remain present.
