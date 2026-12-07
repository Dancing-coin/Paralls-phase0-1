# M3-1 OwnerCommitBuilder current A-tip verification

Date: 2026-12-08

This is bounded current-tree evidence for the A worktree. It does not claim
M3-1, U7, U9, or Architecture v2 completion.

## Baseline and environment

- Worktree: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- A tip: `27e3b3887fb93897303a3d66fa0c18072390b3b3`
- Python: `3.12.2`, `F:\\codex-temp\\paralls-g0-py312\\Scripts\\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`
- `app.__file__`: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`

## Verification

The focused OwnerCommitBuilder and migrated-owner retry command was rerun in
a detached temporary worktree at the exact A tip above. It returned
`7 passed, 2 warnings in 0.44s`, exit code `0`. It covered event-batch and
revision preservation, optional fields, caller receipts, duplicate and
wrong-holder zero-write behavior, Credential and Holdings retries, Pool retry,
and Process runtime paths.

The earlier `59 passed` value in the previous version of this document has no
matching raw log in the named evidence directory and is not used as evidence
for this A tip. Logs from other runs are not substituted.

The registered manifest is
`docs/verification/selection/m3-1-owner-commit-builder.json`. Its `head` is
`working-tree`, so this remains current-tree selection evidence. The comparison
returned `selected=7 problems=0 improvements=0`, exit code `0`.

Focused raw output is retained at
`F:\\paralls-verification\\thread-a\\m3-1-current-a-tip-27e3b388-20261208-01`.
Selection raw output is retained at
`F:\\paralls-verification\\thread-a\\m3-1-current-a-tip-27e3b388-20261208-02`.

## U1-U10 and uncovered scope

U1/U2 are static for this unit. U3 selected compatibility, U4 mechanism use,
and U5 bounded retry and zero-write behavior are verified. U6 has bounded
caller coverage. U7 is partial. U8 was not run. U9 was not run in full. U10
independent transplant or revert was not run.

Authoritative production scheduling namespaces, scheduler ownership,
catch-up/pause/handoff policy, durable temporal scheduling, Pool settlement,
remaining lifecycle adoption, full backend, Harness all, deployment, live
Unreal, complete siege, Presence authority, and the B shared-baseline Morale
reader acceptance remain open.

Conclusion: bounded evidence verified, M3-1 remains subject to gate review.
