# Credential issuance captured Ownership revision

## Bounded execution plan

Source `0baca959a4d85efe592e6dc2b17b2f4427380a91`. This unit investigates the approved captured-read/revision conflict contract within A-owned Credential code. Existing architecture, sequence and data-flow diagrams are linked from [the captured inventory evidence](m3-2-credential-issue-snapshot-a-20261207.md).

1. Preserve existing tests. Add schema v1/v2/v3 and memory/SQLite/immediate-reopen cases using a real Ownership title transfer after the issuance event snapshot is captured. Pre-provision v2 authority fences.
2. Require revision_conflict and complete snapshot equality after the competing transfer. Retry the same key using fresh events, verify duplicate receipt and persistent reopen. Credential remains evidence-only under the existing title-transfer contract.
3. Run RED before runtime edits. If reproduced, replace fresh Ownership heads in issuance with the already captured Ownership projector revision. No persisted schema or authority contract change is planned.
4. Run focused tests, register new nodes, commit scoped source, then verify that exact source using registered/frozen selections, full backend and Harness all. Attribute failures without changing unrelated files. Record evidence, DoD, daily and handoff, then push A only.

## Initial status

The v1/v2 fresh-head behavior is statically observed. Its race has not yet been dynamically verified. v3 is the captured-revision control. Full U7/U9, first-use fence provisioning and checkpoint-tail remain outside this focused matrix. No additional factual input from B is required.

## Reproduction and focused verification

RED returned `6 failed, 3 passed, 2 warnings in 0.69s`, exit 1. All six v1/v2 cases failed at the expected rejection assertion because issuance committed after a real Ownership title transfer. All three v3 control cases passed. Runtime now pins Ownership revision from the same captured projector in v1/v2 as in v3. Persisted event types, versions and payloads retain their existing contracts. Existing duplicate results are checked before snapshot/revision capture. An unrecorded conflict can retry with the original key against fresh facts.

GREEN focused Credential/adventure/Ownership/owner-base coverage returned `216 passed, 6 warnings in 13.15s`, exit 0. Exact arguments and stdout are retained in `F:/paralls-verification/thread-a/m32-credential-ownership-snapshot-20261207-01/`. The fixture pre-provisions v2 stream fences. SQLite variants include closing immediately after rejection, snapshot equality after reopen, same-key retry, duplicate zero-write and final reopen. Existing nine inventory-race nodes remain intact.

Python is 3.12.2, SQLite 3.43.1, app resolves to this A worktree, and TEMP/TMP/TMPDIR point to `F:/t/a-co1207`. Both pytest stages used a fresh existing F root, disabled bytecode and disabled pytest cache. The trailing evidence-inspection command referenced a nonexistent `runner.py` after GREEN had finished. The actual archived runner is `run.py`, identified before reuse. GREEN itself exited 0.

Static consumer evidence is retained as `reader-rg.txt`. Credential projector, reference chain, presentation and land-right continue reading the same event contracts. This correction adds no event/schema/Owner and touches no storage-core or other-owner runtime. Full/backend Harness and exact-commit selections are pending. U1/U3 are static, U2/U4/U5/U6 have focused bounded verification, U7 partial, U8 not performed, U9 pending, U10 scoped rollback is unexecuted and U11 registers nine new nodes. No new B input is required.
