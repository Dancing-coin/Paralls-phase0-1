# Information Owner ruling follow-up — 2026-12-11

## Scope and current decision

The project lead adopted two recommendations for the Information Owner:

- Register three stable, versioned Owner invariants covering signed report source/revision and recipient window, knowledge updates tied to a committed delivery for the same recipient, and stable dataset identity with terminal revocation.
- Use `information.register_dataset`, `information.correct_dataset`, and `information.revoke_dataset` as canonical Pack commands while preserving existing `reference_data.*` runtime inputs.

This record verifies their current A-worktree implementation. It does not claim a commit-level, clean-checkout, remote-branch, integration, full-backend, Harness-all, deployment, or M8 result.

## Implementation checked

- `backend/app/gameplay/fact_type_registry.py` registers the Information declaration with `information.report_source_pinned@1`, `information.knowledge_after_delivery@1`, and `information.dataset_lifecycle@1`, and declares the three canonical dataset commands.
- `packs/county_siege_information_2_0_0/` declares those commands and composes the existing `reference_data@1.0.0` Pack. Existing `reference_data.*` envelopes and persisted event contracts remain supported.
- `backend/app/gameplay/information_resolver_runtime.py`, `information_runtime.py`, and `reference_data_runtime.py` connect the registered models to the current domain validation and writer paths.
- The report and knowledge runtime checks bind signed source evidence, recipient, delivery, revisions, and effective windows. ReferenceData validation keeps dataset identity stable through correction and rejects correction after terminal revocation. The declaration records stable invariant IDs, while the concrete checks remain in their existing typed model and runtime paths. No generic invariant-expression registry was added.
- `backend/app/main.py` exposes the signed ReferenceData authority ingress. The current coordination boundary assigns `main.py` to A.

## Verification

All results below are from the mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` on branch `thread-a/ownership-bond-followup-20261121`. The local cached upstream ref was `origin/thread-a/ownership-bond-followup-20261121` and A was 8 commits behind it. The local cached `origin/integration` was `cd79102589670d64ac8d8b342dd91673c4d710e3`. No fetch or ref update was performed. The working tree had unstaged modifications and untracked files from other A units, with zero staged paths.

Environment: Python `3.12.2` (`D:\python\python.exe`), SQLite `3.43.1`, `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, and `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`. `TEMP`, `TMP`, and `TMPDIR` were `F:\paralls-verification\thread-a\a-information-ruling-current-20261211-01\tmp`.

| Check | Result | Scope |
|---|---|---|
| Information / ReferenceData / M6-5 focused pytest, 9 modules | `299 passed, 5 warnings`, exit `0` | Current mixed A worktree |
| `information-owner-closure` frozen selection | `selected=6 problems=0 improvements=0`, exit `0` | Current mixed A worktree |
| `reference_data` frozen selection | `selected=20 problems=0 improvements=0`, exit `0` | Current mixed A worktree |
| `siege_information` frozen selection | `selected=28 problems=0 improvements=0`, exit `0` | Current mixed A worktree |
| LifeState selection | `selected=20 problems=0 improvements=0`, exit `0` | Current mixed A worktree, existing raw evidence |
| M1-6 Machine selection | `selected=43 problems=0 improvements=0`, exit `0` | Current mixed A worktree, existing raw evidence |
| Frozen shared-replay selection | `selected=990 problems=0 improvements=0`, exit `0` | Current mixed A worktree, existing raw evidence |

Focused command:

```powershell
D:\python\python.exe -m pytest -p no:cacheprovider -q backend/tests/test_owner_declaration_registry.py backend/tests/test_reference_data_pack.py backend/tests/test_infra_reference_data_license_admission.py backend/tests/test_information_production_wiring.py backend/tests/test_information_source_report_read.py backend/tests/test_information_replay_checkpoint.py backend/tests/test_siege_information_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_rule_pack_validator.py
```

Fresh focused logs and the three Information selections are under `F:\paralls-verification\thread-a\a-information-ruling-current-20261211-01\`. The LifeState/M1-6/frozen shared-replay outputs are under `F:\paralls-verification\thread-a\lifestate-machine-final-selections-20261211-01\`.

Runtime behavior is exercised by tests for invalid or stale report sources, recipient-private publication and effective windows, knowledge updates requiring a committed same-recipient delivery, dataset correction/revocation lifecycle, invalid signature and stale revision zero-write rejection, and durable idempotent re-open. The association from each stable invariant identifier to its runtime checks was statically reviewed. The tests do not execute a separate invariant-expression engine.

## Remaining gaps

- The implementation is uncommitted and only mixed-worktree verified. No independent commit or clean-checkout test was run.
- Production deployment selection of the composed Information Pack and its trusted hashes, real signer provisioning, and HTTP-process restart/reopen remain unverified.
- ReferenceData stays authority-only. This unit does not add an actor-facing dataset `GameplayReadAs` mapping or Information dataset checkpoint reader.
- Full backend, Harness `all`, integration and M8 remain unverified. The latest full-backend evidence is H-A-775 and is a failure, not a pass.
- The three stable IDs are registered, but there is no generalized machine-readable invariant-expression registry. Existing concrete runtime and typed validation remain the enforcement points.

No code, branch ref, commit, push, merge, integration or main ref was changed for this follow-up.

## Documentation verification

Final docs Harness after the evidence, proposal, target-two decision matrix, board, handoff, and daily entry were updated: all six checks passed, `overall_docs_passed=True`, cleanup passed, exit `0`. Python was `3.12.2`. Export: `F:\paralls-verification\thread-a\a-information-ruling-docs-final-20261211-03\`; raw CLI log and temporary metadata: `F:\paralls-verification\thread-a\tmp-information-ruling-docs-final-20261211-03\`. This validates documentation consistency only.
