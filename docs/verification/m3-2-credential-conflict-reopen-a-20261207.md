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

Precommit focused command is `python -m pytest <Credential/adventure/Ownership/owner-base files> -q --tb=short`, exact arguments retained in `focused-command.json`. Result `207 passed, 6 warnings in 11.97s`, exit 0. Python 3.12.2, SQLite 3.43.1, A-worktree `app.__file__`, F PYTHONPATH and existing short F temporary root verified. Pytest cache and bytecode are disabled. Raw runner/environment/stdout `F:/paralls-verification/thread-a/m32-credential-conflict-reopen-20261207-01/`. No runtime fix or new RED claim is made by this test-only coverage unit. Exact-commit selections are pending. Prior full backend and Harness failures remain attributed to runtime acceptance `73a27cee`, H-A-552 and H-A-558. This unit requires no new factual input from B.
