# Information Owner composed Pack — 2026-12-11

## Scope and evidence class

This is evidence from the mixed, uncommitted A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. The A branch, upstream, and integration refs were not changed. This does not establish a commit, clean-checkout, integration, full-backend, Harness-all, deployed-environment, or M8 result.

The implementation follows the accepted Information Owner direction: one native Information declaration covers report publication, recipient knowledge, and ReferenceData lifecycle. The v2 `county_siege_information@2.0.0` Pack composes the unchanged `reference_data@1.0.0` parent. Pack commands for dataset operations are `information.register_dataset`, `information.correct_dataset`, and `information.revoke_dataset`. Existing `ReferenceDataAuthority.register/correct/revoke` runtime entry points and their `reference_data.*` envelopes remain accepted.

## Implemented in the current worktree

- `fact_type_registry.py` registers Information as native with the three Resolver identities, stable Owner invariant IDs, declared reads, commands, and writes.
- `information_resolver_runtime.py` provides the Pack handlers. `information_runtime.py` evaluates the report and knowledge Resolver models when a composed registry is supplied. `reference_data_runtime.py` uses the shared dataset lifecycle evaluator while retaining existing event types and direct runtime inputs.
- `packs/county_siege_information_2_0_0/` declares the canonical Information dataset commands and the report/knowledge models, and pins `reference_data@1.0.0` as its parent. The ReferenceData FactType, EventSchema, event payloads, and historical Pack remain unchanged.
- M6-5 loads the composed v2 Pack and supplies its registry to `InformationAuthority`. Deployment must select `county_siege_information@2.0.0` and include the pinned ReferenceData parent in its archive and trusted-hash manifest.
- The deployment test keeps the v1 and v2 Information hashes separate. The first RED run failed with `package_archive_content_hash_mismatch` because it assigned the v2 composed hash to v1. Correcting the fixture made the v1/v2 archive bootstrap and composed owner checks pass.

## Verification

Environment: Python `3.12.2`, SQLite `3.43.1`, `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`. `PYTHONPATH`, `TEMP`, and `TMP` were set to the A worktree backend and the new F-rooted run directory.

| Verification | Result | Scope |
|---|---|---|
| Deployment bootstrap RED | `1 failed`; expected `package_archive_content_hash_mismatch` from the v1/v2 hash collision | Mixed A worktree, before fixture correction |
| Corrected bootstrap + composed Pack | `2 passed, 5 warnings` | Mixed A worktree |
| Information/ReferenceData/M6-5 focused suite | `294 passed, 5 warnings`, exit `0` | Mixed A worktree, 9 test files; final rerun |
| Frozen `siege_information` selection | `selected=28 problems=0 improvements=0`, exit `0` | Current A tests and runtime |
| Frozen `reference_data` selection | `selected=16 problems=0 improvements=0`, exit `0` | Current A tests and runtime |
| New `information_owner_closure` selection | `selected=4 problems=0 improvements=0`, exit `0` | Four registered nodes covering declaration, composed Pack, deployment selection, and legacy input |
| Harness docs profile | `overall_docs_passed=True`, six checks proved, cleanup passed, exit `0` | Mixed A worktree documentation consistency only; final rerun after evidence edits |

Exact verification commands, run from `F:\codex-temp\paralls-v2-thread-a-bond-20261121` with `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend` and `TEMP`/`TMP` rooted under each new F run directory:

```powershell
D:\python\python.exe -m pytest -p no:cacheprovider -q backend/tests/test_owner_declaration_registry.py backend/tests/test_reference_data_pack.py backend/tests/test_infra_reference_data_license_admission.py backend/tests/test_information_production_wiring.py backend/tests/test_information_source_report_read.py backend/tests/test_information_replay_checkpoint.py backend/tests/test_siege_information_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_rule_pack_validator.py
D:\python\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\selection\siege_information.json --output F:\paralls-verification\thread-a\a-information-owner-focused-20261211-02\selection-siege_information
D:\python\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\selection\reference_data.json --output F:\paralls-verification\thread-a\a-information-owner-focused-20261211-02\selection-reference_data
D:\python\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\selection\information-owner-closure.json --output F:\paralls-verification\thread-a\a-information-owner-focused-20261211-02\selection-information-owner-closure
D:\python\python.exe scripts/verification/harness.py --profile docs --export-evidence F:\paralls-verification\thread-a\a-goal2-docs-after-information-owner-20261211-03
```

Raw outputs for the final focused rerun and all three selections are under `F:\paralls-verification\thread-a\a-information-owner-focused-20261211-02\`. The initial bootstrap RED output is under `F:\paralls-verification\thread-a\a-information-owner-bootstrap-red-20261211-01\`. The new selection manifest is `docs/verification/selection/information-owner-closure.json`; its comparison output is `F:\paralls-verification\thread-a\a-information-owner-focused-20261211-02\selection-information-owner-closure\`. The final docs profile export is `F:\paralls-verification\thread-a\a-goal2-docs-after-information-owner-20261211-03\`.

## Remaining gaps

- No deployment configuration or trusted content-hash source was present in the worktree. Whether the running deployment selects Information v2 and includes ReferenceData v1 is unverified. No environment or secret configuration was changed.
- ReferenceData remains authority-only through its existing API and `FrozenReferenceDatasetInput` consumer. No new production Gateway/L5 route or `GameplayReadAs` dataset-status mapping was added.
- Checkpoint-consuming Information dataset projection and Generic Machine v2 migration are not established by this unit.
- Full backend, Harness all, clean checkout, isolated commit verification, integration, and M8 were not run.

## Current A-side classification

- **Verified in mixed A worktree:** Information declaration and model-backed composed Pack admission; separate v1/v2 archive hashes; selected Information and ReferenceData runtime paths; legacy `reference_data.*` entry-point tests.
- **Static:** the configured production loader accepts package-specific domain mappings and uses the selected Information package registry; the external deployment manifest must provide the new pack identities and hashes.
- **Unverified:** deployed pack selection, dataset production route, dataset `GameplayReadAs`, commit/branch/integration validation, full backend, Harness all, and M8.

## Current mixed A-worktree refresh — H-A-780

On 2026-12-11, the same nine-file focused suite was rerun at current A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. Result: `294 passed, 6 warnings`, exit `0`. The selections returned `siege_information 28/0/0`, `reference_data 16/0/0`, and `information_owner_closure 4/0/0`, all exit `0`. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under A were confirmed. Raw logs are in `F:/paralls-verification/thread-a/a-information-owner-current-20261211-04/`.

This refresh confirms current mixed-worktree Pack/Resolver and selected runtime behavior only. Deployment manifest selection and trusted hashes, the ReferenceData production Gateway/L5 writer, dataset `GameplayReadAs`, clean checkout, integration, full backend, Harness `all`, and M8 remain unverified. No code or refs changed during this refresh.

## 2026-12-11 approved Information contract recheck

- Rechecked the currently implemented ruling in the mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. The focused Information/ReferenceData/M6-5 suite returned `294 passed, 5 warnings`, exit `0`. The three frozen/current selections returned `siege_information 28/0/0`, `reference_data 16/0/0`, and `information_owner_closure 4/0/0`, each exit `0`.
- Environment: Python `3.12.2`, SQLite `3.43.1`, `app.__file__` resolved to the A worktree. `TMPDIR`, `TEMP`, and `TMP` resolved to `F:\paralls-verification\thread-a\tmp-information-owner-recheck-20261211-01`. Exact logs and per-selection outputs are under `F:\paralls-verification\thread-a\a-information-owner-recheck-20261211-01\`.
- A preliminary docs-profile attempt set only `TEMP`/`TMP`; Python still chose `D:\codex-temp\user-temp`. That run reported cleanup passed and a read-only existence check confirmed its owned run directory was removed. It is excluded as F-rooted evidence. The corrected docs-profile run set `TMPDIR` as well and used `F:\paralls-verification\thread-a\tmp-information-final-ruling-docs-20261211-02` for run-scope; export `F:\paralls-verification\thread-a\a-information-final-ruling-docs-20261211-02\` records `overall_harness_passed=true`, six docs checks, cleanup passed, exit `0`.
- This is mixed-worktree verification only. It does not establish a committed or clean-checkout result, deployment selection, Information dataset Gateway/L5 route, dataset `GameplayReadAs`, full backend, Harness all, integration, or M8.

- Post-ledger verification after recording H-A-772: `scripts/verification/harness.py --profile docs --export-evidence F:\paralls-verification\thread-a\a-information-final-ruling-docs-20261211-03` returned `overall_docs_passed=True`, all six checks proved, `overall_harness_passed=True`, cleanup passed, exit `0`. Python `3.12.2`; both Harness run-scope and `TMPDIR/TEMP/TMP` were under `F:\paralls-verification\thread-a\tmp-information-final-ruling-docs-20261211-03`. The exact exported report and command log are in the linked directory.
