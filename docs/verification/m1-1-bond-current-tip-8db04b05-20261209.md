# M1-1 Bond latest A-tip verification

Date: 2026-12-09

## Source and scope

- Exact source: A remote tip `8db04b050e647b19bd8dba01fd75ff3398ec6a21`, parent `7811c49f3790aab2e4a3ff944cac6c5dc043ea71`.
- Verification ran in detached clean worktree `F:/codex-temp/a-bond-reverify-8db04b05`. Python was `3.12.2`, SQLite was `3.43.1`, and `app.__file__` resolved to `F:/codex-temp/a-bond-reverify-8db04b05/backend/app/__init__.py`. `PYTHONPATH` pointed to that worktree's `backend`; TEMP/TMP and pytest basetemp were under `F:/paralls-verification/thread-a/bond-current-tip-8db04b05-20261209-01/`.
- This rerun covers the Bond changes at the current A tip, including the stewarded Ownership declaration added after the prior exact tested tip `61f6a3c8`. It does not test B's Morale reader or an integration composition.

## Results

| Check | Command / scope | Result | Raw evidence |
|---|---|---|---|
| Focused suite | `pytest -q -p no:cacheprovider` over Bond FactType/read/lifecycle/temporal consumer, Ownership runtime/checkpoint, EventSchema registry, Credential readers/writers/replay, LandRight/adventure references, and M6-5 siege tests (16 files) | `372 passed, 6 warnings`, exit 0 | `F:/paralls-verification/thread-a/bond-current-tip-8db04b05-20261209-01/focused.log` |
| Bond expiry U11 | `docs/verification/selection/m1-1-bond-expiry.json`, expanded from 12 to 22 collected nodes and pinned to source tip `8db04b05` | `selected=22 problems=0 improvements=0`, exit 0 | `bond-u11-selection.log` and `selection-bond-unit/` under the raw directory |
| Frozen Ownership | `docs/verification/absorb-main-3bf3418e/ownership.json` | `selected=24 problems=0 improvements=0`, exit 0 | `ownership.log` and `selection-ownership/` under the raw directory |
| Frozen shared-replay | `docs/verification/absorb-main-3bf3418e/shared-replay.json` | `selected=990 problems=0 improvements=0`, exit 0 | `shared-replay.log` and `selection-shared-replay/` under the raw directory |

The 10 added U11 nodes were collection-verified and cover the Ownership stewarded declaration and Bond FactType coverage, scoped stream identity/revisions, Bond package and EventSchema mapping, legacy stream replay, subject/target private reads, historical revoke/expiry, and durable reopen. Exact node names and outcomes are in the selection JSON.

## Status and limits

- **Branch verified:** yes, limited to exact A source `8db04b05` and the focused/selection scope above.
- **Entered integration and reverified:** no. Current integration was `cd79102589670d64ac8d8b342dd91673c4d710e3`, which does not contain this A source tip.
- **Other thread accepted on this baseline:** not established. The B Morale reader is not in this source tree.
- P-1 scanned 122 staged added lines across five credential-pattern families and found `credential_pattern_hits=0`; raw output is `F:/paralls-verification/thread-a/bond-current-tip-8db04b05-20261209-01/p1-scan-final.log`.
- Full backend, all registered selections, Harness all, U9, deployment, live Unreal, complete siege, and integration composition were not run.
- M1-1 remains incomplete. This evidence does not resolve the high-level Bond transfer-direction discrepancy (`previous_target/new_target`) versus the detailed EventSchema (`previous_subject/new_subject`), nor prove the complete migration U1-U11 gates.

Original command/environment/selection outputs are in `F:/paralls-verification/thread-a/bond-current-tip-8db04b05-20261209-01/`.