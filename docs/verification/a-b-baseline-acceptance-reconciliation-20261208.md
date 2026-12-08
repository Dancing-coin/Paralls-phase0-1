# A/B baseline and acceptance reconciliation — 2026-12-08

This record reconciles A and B branch refs, parent chains, boards, handoffs, daily notes, committed evidence, and available raw logs. Chat reports were used only to locate records. Acceptance status below is based on reachable commits and evidence tied to a stated tested SHA.

## Ref and workspace snapshot

The remote refs were refreshed and independently checked with `git ls-remote` on 2026-12-08.

| Ref or checkout | Exact state | Workspace state |
|---|---|---|
| `origin/integration` | `cd79102589670d64ac8d8b342dd91673c4d710e3`, parent `95b649f7dde982b19d386670f46384e7ce378c78`, tag `integration-2026-12-03` | Remote ref unchanged by this reconciliation |
| `origin/thread-a/ownership-bond-followup-20261121` | `7a9ebd229e079e76550a3ed7dc2158696c7d2362`, parent `0882c8205a062218abb8d9247e5a373f7675eaf3` | Reachable and current remote A tip |
| A code checkout at `F:/codex-temp/paralls-v2-thread-a-bond-20261121-independent` | Branch `thread-a/ownership-bond-followup-20261121`, local HEAD `465306c72c8094dbb7f3d780d3a0239b6473e9ef`, upstream `origin/thread-a/ownership-bond-followup-20261121` at `7a9ebd229e079e76550a3ed7dc2158696c7d2362`, ahead 1 and behind 0 | The local Bond code commit is unpushed. The checkout remains dirty with the two coordination documents modified, the two verification documents untracked before this reconciliation, and three pytest temporary directories. These are disclosed and were not folded into the code commit. No B, integration, main, or runtime ref was changed by this reconciliation. |
| A coordination checkout at `F:/codex-temp/paralls-v2-thread-a-bond-20261121` | Same local branch name, HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, upstream `origin/thread-a/ownership-bond-followup-20261121`, zero ahead and four behind | Three tracked coordination documents are modified and several unrelated files/directories are untracked. They were left untouched. This checkout is stale relative to the remote A tip. |
| `origin/thread-b/morale-read-as-20261203` | Current tip `2c28721d49a09c2406cfb86e74a988d1d2bd19d8`, parent `15ff464bc2b44b15129d8b75d65f1d398347d7f3`, tested source ancestor `8600f7f30b5cdaed94707ca2a6362a489633b5f0` | Reachable from the remote B ref |
| `origin/thread-b/information-replay-20261127` | `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9` | Reachable from the remote B ref and A remote history, not from current integration |

Raw ref and checkout status output is under `F:/paralls-verification/thread-a/baseline-reconciliation-20261208-01/`.

The independent code checkout has no local `origin/integration` tracking ref. The integration and remote-ref queries were therefore run from the A coordination checkout after `git fetch origin`; the exact commands and outputs are retained in the raw directory above.

## Organization qualification dependency

The original A delivery branch is `origin/thread-a/organization-qualification-delivery-20261203`. Its four-commit chain is:

| Commit | Parent | Purpose |
|---|---|---|
| `5dedfaf88347d7c00eb40cf823f7aeb98f7c70ee` | `810a46c1249918c09b42fa1fe0c12d7d784579d2` | Optional persisted `GameplayEvent.event_time` |
| `86255953277080142e7404a10d1548db1f305987` | `5dedfaf88347d7c00eb40cf823f7aeb98f7c70ee` | Shared duplicate-receipt validation |
| `239d3a96e80201eee0796ec0a5bd39a394601dfb` | `86255953277080142e7404a10d1548db1f305987` | Organization historical qualification authority, schema, registry, tests, and selection |
| `b6c3e4f768efea021dd1dc64ffa6ea71874f16a6` | `239d3a96e80201eee0796ec0a5bd39a394601dfb` | Preserve existing domain replay errors |

Those original SHA values are not ancestors of current integration. Integration contains the corresponding tested code candidate under different commit SHAs:

| Commit | Parent | Integration path |
|---|---|---|
| `f3c59c8ab52f7a7be534a97088a06bb210a87d2c` | `810a46c1249918c09b42fa1fe0c12d7d784579d2` | Optional persisted `GameplayEvent.event_time` |
| `a1e835d9db546ff8f7834bd6237556ba4fa6109a` | `f3c59c8ab52f7a7be534a97088a06bb210a87d2c` | Shared duplicate-receipt validation |
| `ee5eef2bd51088c0f08c5b66d0e0394d5c9f1d50` | `a1e835d9db546ff8f7834bd6237556ba4fa6109a` | Organization qualification authority and tests |
| `95b649f7dde982b19d386670f46384e7ce378c78` | `ee5eef2bd51088c0f08c5b66d0e0394d5c9f1d50` | Preserve existing domain replay errors |

The integration and A delivery trees have no differences across the eight declared paths. The current integration tip `cd791025` has `95b649f7` as its direct parent and adds documentation and selection metadata. The integration candidate returned `94 passed, 2 warnings`, Organization selection `33/0/0`, and frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay `24/12/87/56/990`, all with zero problems and improvements. Full backend and Harness all were not run.

Evidence is `origin/integration:docs/verification/organization-qualification-integration-20261203.md`. Raw output is `F:/paralls-verification/merge/organization-qualification-20261203/`. The older H-A-375 note that integration remained at `810a46c1` is historical and superseded by the reachable `95b649f7` → `cd791025` chain. The independent A source branch still has its own qualification implementation history, including `8512c572`, `2d38f923`, `bd63a73e`, and `7fa0ea22`.

## Morale reader delivery

The currently published B ref is `origin/thread-b/morale-read-as-20261203` at `2c28721d49a09c2406cfb86e74a988d1d2bd19d8`. Its documentation-only parent is `15ff464bc2b44b15129d8b75d65f1d398347d7f3`. The parent and implementation chain is:

| Commit | Parent | Role |
|---|---|---|
| `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f` | `5252b2cf9f7ad17dc299fa82dc55d485fc07fab4` | B compatibility/dependency change for Pool initialization time and hierarchical Organization IDs |
| `5d5f25660303ea785dae9bed4e3d20786180b07e` | `89e9e5f7185fffddfd08c61f1d33acd3b502cb6f` | Morale reader wiring |
| `8600f7f30b5cdaed94707ca2a6362a489633b5f0` | `5d5f25660303ea785dae9bed4e3d20786180b07e` | B acceptance/evidence commit and exact source SHA tested by A's clean-checkout recheck |
| `15ff464bc2b44b15129d8b75d65f1d398347d7f3` | `8600f7f30b5cdaed94707ca2a6362a489633b5f0` | Later B evidence and coordination update |

A's compatibility commit `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e` is the direct child of B base `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. It remains reachable from `origin/thread-a/morale-b-direct-child-20261206`, but is not an ancestor of current A, B Morale, or integration. B's `89e9e5f7` is a separate patch commit with parent `5252b2cf`, not a literal cherry-pick in the original ancestry. B's committed `compatibility-diff.log` shows no changes in Pool runtime/tests or Organization qualification runtime/schema, one blank-line difference in the Organization tests, and B-specific EventSchema registry content retained during conflict resolution. This verifies the compatibility behavior B used, not an identical commit tree.

The current B ref points to `2c28721d49a09c2406cfb86e74a988d1d2bd19d8`, with documentation-only parent `15ff464bc2b44b15129d8b75d65f1d398347d7f3`; the tests in both B's latest report and A's clean-checkout report are tied to source SHA `8600f7f3`. `2c28721d` is not an ancestor of A local `465306c7` or A remote `7a9ebd22`. A verified that the `backend/` and `packs/` trees are identical between `8600f7f3` and `2c28721d`.

### Verification tied to the exact B source SHA

| Evidence owner and tested SHA | Focused tests | Reader and frozen selections | Full backend and Harness |
|---|---|---|---|
| B report at tested SHA `8600f7f30b5cdaed94707ca2a6362a489633b5f0` | `176 passed, 6 warnings`, exit 0 | Morale `9/0/0`; frozen `24/12/87/56/990`, all zero problems and improvements | Not run for this slice |
| A detached clean-checkout recheck of B SHA `8600f7f30b5cdaed94707ca2a6362a489633b5f0` | `176 passed, 5 warnings`, exit 0 | Frozen `24/12/87/56/990`, all zero problems and improvements | Not run |

B's exact evidence is `origin/thread-b/morale-read-as-20261203:docs/verification/m2-2-b-morale-read-as-20261206.md` and the current-tip update `origin/thread-b/morale-read-as-20261203:docs/verification/m2-2-b-morale-current-tip-20261208.md`. B raw logs are under `F:/paralls-verification/thread-b/m2-2-morale-read-as-acceptance-20261206-01/` and `F:/paralls-verification/thread-b/morale-current-tip-revalidation-20261208-01/`. A's clean-checkout evidence is [here](m2-2-b-morale-clean-checkout-20261208.md), with raw output `F:/paralls-verification/thread-a/b-morale-clean-recheck-8600f7f3-20261208-01/`.

The evidence covers positive values `100` and `75`, role/faction isolation, historical qualification, expiry/revocation, SQLite reopen, and generic checkpoint plus tail equality with full replay. It explicitly does not verify session/actor binding for a Morale transport, delivery-aware principal propagation, checkpoint-backed Pool projection, U9, full M2-2/U7, deployment, live Unreal, or a complete siege. Full backend and Harness all are not claimed for this reader. The separate Information full-backend result below must not be attached to this Morale SHA.

### A-side Morale result kept separate from B's source

A's own composition report tested SHA `482969adb1dbd97e5ba209b49f0edbd5f1194201`, parent `e2c0c878ffc6cf1946dc7e70bd7c219c9f28b6d6`. It is an ancestor of A remote tip `7a9ebd22`, not the current tip. It reports `75 passed, 10 warnings`, A read-as selection `34/0/0`, B node IDs replayed against A's definitions `9/0/0`, and frozen selections `24/12/87/56/990` with zero differences. Full backend and Harness all were not run. Its evidence is [A's current composition record](m2-2-morale-current-a-tip-482969ad-20261208.md), raw output `F:/paralls-verification/thread-a/m22-morale-current-a-tip-c67f24f23acc4d0b81053820b1d6ef02/`.

The A remote tip is four commits beyond the stale coordination checkout and has source changes after `482969ad`. Therefore the `75 passed` result is valid for `482969ad`, not a fresh test result for `7a9ebd22` or the dirty Bond worktree. Replaying B's nine node IDs using A's definitions also does not validate B's exact code tree.

## Information replay delivery

B's Information delivery chain is:

| Commit | Parent | Role |
|---|---|---|
| `a61c93ad650c45de49c472461e28904e50181159` | `99c7be5f5b290e82f4f2f4d70ea0ac40d7499851` | Persist Information knowledge event time |
| `a1719826dab56621de89174c5ee981166e2f07db` | `a61c93ad650c45de49c472461e28904e50181159` | Durable checkpoint and tail replay tests |
| `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9` | `a1719826dab56621de89174c5ee981166e2f07db` | Register the checkpoint-tail selection |

The exact chain is an ancestor of current A tip `7a9ebd22` and is not in current integration `cd791025`.

The committed evidence reports `24 passed, 6 warnings` for the focused durability suite and `selected=26 problems=0 improvements=0`. The report does not pin those runs to a separate source SHA beyond its B delivery worktree, so these are recorded at delivery-worktree scope. Its full backend run was not green, with `10,769 passed, 22 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. No full five-group selection run is reported for that unit. Evidence is `origin/thread-b/information-replay-20261127:docs/verification/information-replay-20261127/evidence.md`; raw output is `F:/paralls-verification/thread-b/information-replay-20261127-a99c7b/`.

These results belong to the Information replay delivery and must not be reported as Morale reader or current integration results.

## Reconciled status and next baseline

| Delivery | Branch status | Integration status | Other-thread status |
|---|---|---|---|
| Organization qualification input | **分支已验证**. A isolated source delivery and the integration code candidate have linked focused evidence. | **已进入 integration 并复验**. The tested `95b649f7` candidate is an ancestor of current `cd791025`. | **对方已基于该基线验收**. B's later reader tests exercised qualification history on B's own source SHA `8600f7f3`. |
| B Morale reader | **分支已验证** at exact source SHA `8600f7f3`. B ref `2c28721d` publishes that tested source unchanged through its documentation-only parents. | **未进入 integration**. `89e9e5f7`, `5d5f2566`, `8600f7f3`, `15ff464b`, and `2c28721d` are not ancestors of integration. | **对方已基于该基线验收** for the bounded Morale reader slice. B explicitly leaves U7 and transport/replay integration gaps open. |
| A Morale composition | **分支已验证** at A ancestor `482969ad`, with the exact results above. | **未复验** on integration for this exact A composition. | **对方已基于其他分支基线验收**. B's reader result is on B's own source branch, not on A `482969ad` or integration. |
| B Information replay | **分支已验证** at B delivery SHA `e185cfa8`, and the exact commits are also ancestors of A `7a9ebd22`. | **未进入 integration**. `e185cfa8` is not an integration ancestor. | **对方已基于该基线验收** for the bounded unit evidence, with a non-green full-backend result. |

For B's next reader work, use the published B code baseline `2c28721d49a09c2406cfb86e74a988d1d2bd19d8` (tested source `8600f7f3`). For any claim about shared integration behavior, use `cd79102589670d64ac8d8b342dd91673c4d710e3` as the starting integration SHA and first establish the intended merge composition. The current B reader source is not in integration.

Older records saying the B `8600f7f3` result was unpublished or unreachable are superseded as ref-status statements by the current `2c28721d` remote ref. `15ff464b` remains its documentation-only parent. The tested-source SHA remains `8600f7f3`. Older notes saying A's Morale composition was at the current tip are historical because A has advanced to `7a9ebd22`. The prior note that production Gate values were unconfigured is also superseded. H-A-623 verifies the approved versioned values in package content with `71 passed, 6 warnings`; deployment and full siege activation remain unverified.

The commands, ref ancestry, source-tree comparison, and evidence-path checks from this reconciliation are recorded in `F:/paralls-verification/thread-a/baseline-reconciliation-20261208-01/`. This documentation update does not change branch refs, integrate code, or claim Architecture v2 completion.


## Current A checkout snapshot after reconciliation

The final read-only snapshot in this checkout reports `HEAD=465306c72c8094dbb7f3d780d3a0239b6473e9ef`, upstream `origin/thread-a/ownership-bond-followup-20261121=7a9ebd229e079e76550a3ed7dc2158696c7d2362`, and branch state `ahead 1, behind 0`. `git status --short` reports modified `docs/v2-coordination/board.md` and `docs/v2-coordination/handoff.md`, untracked `docs/verification/a-b-baseline-acceptance-reconciliation-20261208.md`, untracked `docs/verification/m1-1-bond-scoped-facttype-read-as-20261208.md`, and three pre-existing pytest temporary directories. No code or B-owned path was changed by this reconciliation. The current remote integration ref is `cd79102589670d64ac8d8b342dd91673c4d710e3`.

This record remains uncommitted and unpushed. The local Bond commit `465306c7` is therefore a branch-local candidate, not a published A delivery.
