# M3-1 OwnerCommitBuilder current A-tip verification

## Scope and baseline

- A branch `thread-a/ownership-bond-followup-20261121`.
- A tip `33b2c423a68670963dc1bab09c72f0cd451a99ff`.
- Backend and packs are unchanged from the tested M3-1 code tree `04ad9e7235992e2283ed292b4f83e42d8984a65e`.
- Python `3.12.2` from `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`.
- SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Raw output root `F:\paralls-verification\thread-a\m31-a-head-33b2c423-20261206-01\`.

## Focused M3-1 verification

The focused OwnerCommitBuilder and migrated-consumer command covered the builder, Ownership, Credential, Holdings, Pool, Morale, Process and durable receipt paths.

- Result `202 passed, 2 warnings in 4.92s`, exit `0`.
- Raw output `focused.log` and environment identity `environment.log` are in the raw output root above.

## Registered selection verification

The frozen comparer was run serially once for every manifest in `docs/verification/selection/`.

- Manifest count `133`.
- Selected-node occurrences `859`.
- Every comparer exited `0` with `problems=0 improvements=0`.
- Raw logs and comparer output `selection-summary.txt` and the per-manifest `*-selection.log` files are in `F:\paralls-verification\thread-a\m31-a-head-33b2c423-20261206-01\`.

The required five frozen absorb-main selections were also run in the same verification session.

- ownership `selected=24 problems=0 improvements=0`.
- modifier `selected=12 problems=0 improvements=0`.
- equipment `selected=87 problems=0 improvements=0`.
- inventory `selected=56 problems=0 improvements=0`.
- shared-replay `selected=990 problems=0 improvements=0`.
- Total frozen depth `1,169` nodes, all comparer runs exit `0`.

## Full-backend status and limits

- The latest full backend run at ancestor `04e2b574e07005c8d10fe58d955e19268a8e04aa` returned `11157 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`.
- That result is combined-worktree evidence and is not per-slice evidence. The current A tip is a descendant with no backend or packs diff from that tested code tree.
- Harness `all`, integration application, deployment, live Unreal transport, complete siege, and B's positive M2-2/U7 reader acceptance were not run here.

## Conclusion level

- **已验证**: focused M3-1 suite, 133 registered selection manifests, five frozen selections, Python/SQLite/import identity.
- **仅静态**: source equivalence from the current tip to the previously full-tested code ancestor.
- **未核实**: full backend at this exact documentation tip, Harness `all`, integration application, deployment, live Unreal transport, complete siege, and full Architecture v2 acceptance.
- M3-1 remains `待门禁`. This evidence does not claim M3-1, M2-2/U7, or Architecture v2 complete.
- P-1 staged-addition scan checked five credential-pattern families and returned `patterns-scanned=5 credential-pattern-hits=0`. Raw output `F:/paralls-verification/thread-a/m31-a-head-33b2c423-20261206-01/p1-scan.log`.
