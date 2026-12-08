# M1-1 Ownership Bond Owner declaration — 2026-12-08

## Change

- `REGISTERED_OWNER_DECLARATIONS` now includes Ownership as a `stewarded` Owner for `fact:ownership:*:bonds`.
- Its registered invariant references are `inv_transfer_needs_authority` and `inv_distinct_rights_coexist`, matching the formal Owner and cross-fact invariant documents. It declares no Resolver or commands. The current scope is the Bond FactType only. Credential remains its registered native subdomain.
- `load_pack` activates a stewarded Owner declaration when the loaded package contains an owned Bond FactType. This lets the registry enforce that the package FactType is covered by the declared write set while leaving the Credential package, which declares an Ownership-owned machine FactType but no Bond FactType, under its existing native-subdomain contract.
- A negative test corrupts the Ownership declaration's write pattern and verifies the Bond package is rejected with `owner_fact_write_missing`. The Bond Owner declaration tests are registered in `docs/verification/selection/m1-1-bond-owner-declaration.json`.

## Verification

- Worktree source was based on published A HEAD `7811c49f3790aab2e4a3ff944cac6c5dc043ea71`. Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=<A worktree>/backend`, and `app.__file__` under this A worktree were confirmed. The implementation and evidence are uncommitted at the time of this run.
- Focused Owner declaration, Bond, Credential registry/runtime/reference, checkpoint, rule-pack validator, and M6-5 suite: `367 passed, 5 warnings`, exit `0`. Raw log: `F:/paralls-verification/thread-a/ownership-stewarded-declaration-20261208-03/focused.log`.
- New Bond Owner declaration selection: `selected=2 problems=0 improvements=0`, exit `0`. Raw output: `F:/paralls-verification/thread-a/ownership-stewarded-declaration-selections-20261208-02/bond-owner-declaration.log`.
- Existing Bond expiry selection: `12/0/0`; Owner declaration selection: `2/0/0`; frozen Ownership: `24/0/0`; frozen shared-replay: `990/0/0`. Raw output directories are `F:/paralls-verification/thread-a/ownership-stewarded-declaration-selections-20261208-01/` and `...-02/`.
- G5 worktree coverage ran all `150` registered selection manifests, totaling `1103` selected executions, plus all five frozen selections totaling `1169` executions. Every comparison exited `0` with `problems=0 improvements=0`. The frozen results were Ownership `24/0/0`, Modifier `12/0/0`, Equipment `87/0/0`, Inventory `56/0/0`, and shared-replay `990/0/0`. This is current dirty-worktree evidence, not an exact-commit result. Summary: `F:/paralls-verification/thread-a/ownership-stewarded-declaration-g5-20261208-01/selection-summary.log`.
- The G6 P-1 scan covered `227` added lines and five credential-pattern families with zero hits. Raw output: `F:/paralls-verification/thread-a/ownership-stewarded-declaration-g5-20261208-01/p1-scan.log`.
- A fresh P-1 scan of the currently staged code, test, selection, and evidence files covered `136` added lines across five credential-pattern families and found zero hits. Raw output: `F:/paralls-verification/thread-a/m1-1-bond-ownerdecl-g6-p1-20261209-03/p1-scan.log`.
- The first combined regression run found four rule-pack command-catalog fixtures that became active against an unfinished intermediate version of the Owner declaration. Scoping stewarded activation to a package containing an owned Bond FactType restored those Credential-only fixture paths. The final combined suite above includes the affected rule-pack and Credential tests and passes.
- On 2026-12-09, `D:\python\python.exe -m pytest -q backend/tests` ran on the dirty worktree composition based on A HEAD `7811c49f3790aab2e4a3ff944cac6c5dc043ea71`, with `PYTHONPATH` set to that worktree's `backend`. Result: `5 failed, 11418 passed, 2 skipped, 2 xfailed, 244 warnings in 2106.55s`, exit `1`. This is worktree-composition evidence, not a result for an individual commit. Environment was Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree. Raw log: `F:/paralls-verification/thread-a/ownership-ownerdecl-full-shorttmp-20261209-01/full-backend.log`.
- The same five failing node IDs were rerun at A's direct parent `61f6a3c8c994e8b33dd16ba431317b0ab14bde4a`; all five failed there as well (`5 failed, 1 warning`, exit `1`). The nodes were `test_all_22_repaired_budgets_equal_fixed_official_usage`, `test_task45_headless_probe_observes_shared_path_and_contact_contract`, `test_cold_ready`, `test_recovery_owner_probe_measures_original_startup_before_full_oracle`, and `test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`. This establishes that these failures predate the current Owner declaration worktree changes. The failures cover a missing optional `tokenizers` module, two Godot headless probe parse errors, a cold-ready report missing `resource_bounds`, and a recovery fixture subprocess inheriting an invalid `GIT_CONFIG_VALUE_0`. Raw log: `F:/paralls-verification/thread-a/ownership-ownerdecl-parent-attribution-20261209-01/parent-failing-nodes.log`.

## Status

- Verified: Owner declaration values, Bond package activation, declared write coverage, rejection of an uncovered Bond FactType, and focused/frozen selections.
- Static / bounded: formal invariant IDs were checked against the documentation repository's Owner and cross-fact invariant tables. No formal document changes were made.
- Verified: full backend failure set on the worktree composition and exact reproduction of the five failing nodes at the direct parent. The full backend is not passing.
- Verified on the dirty worktree: all registered selections and all five frozen selections as listed above.
- Not verified: exact-commit selections, Harness all, full M1-1 U1/U2/U7/U8/U9/U10, integration composition, deployment, live Unreal, and complete siege. This slice does not establish M1-1 or Architecture v2 completion.

## M1-1 DoD status for this slice

| DoD | Status | Evidence or reason |
|---|---|---|
| U1 Owner declaration and classification | Verified on the dirty worktree | Registration values and `stewarded` classification are asserted by `test_ownership_bond_has_stewarded_owner_declaration`. |
| U2 Bond FactType declaration and deviation record | Verified on the dirty worktree for this Bond FactType | Package loading resolves `fact:ownership:*:bonds` to Ownership, and an uncovered write pattern is rejected. This does not establish every Bond lifecycle contract. |
| U3 EventSchema graph visibility | Partial, not completed by this slice | EventSchema factory registration has separate evidence in H-A-631. Graph projection delivery is still static-only there. |
| U4 Shared Owner mechanism | Not changed in this slice | Bond lifecycle use of `OwnerCommitBuilder` has separate bounded evidence in H-A-630. |
| U5 R1/R2/R3 | Not changed in this slice | Exercised Bond lifecycle evidence is recorded separately in H-A-630. |
| U6 Reader inventory and persisted-event compatibility | Not applicable to this slice | This slice changes Owner registry/validation and does not change persistent event type, version, or fields. |
| U7 Principal-facing read and visibility | Not done | The package records private party visibility, but a Bond subject-facing `GameplayReadAs` selector remains open. |
| U8 Rule-pack settings and Resolver | Partial | The Ownership Bond FactType and stewarded write-set coverage are verified. Resolver and full package behavior are outside this declaration slice. |
| U9 Probe and baseline comparison | Partial on the dirty worktree | All 150 registered selections and five frozen selections had zero problems. Full backend returned five failures and the same five nodes failed at the direct parent. No exact-commit probe or integration comparison was run. |
| U10 Changed-file evidence | Verified for this slice | Changed implementation files are `backend/app/gameplay/fact_type_registry.py` and `backend/app/gameplay/rule_pack_validator.py`; changed test is `backend/tests/test_ownership_bond_fact_type_stream.py`; selection is `docs/verification/selection/m1-1-bond-owner-declaration.json`. Evidence classifies the bounded results above. |
| U11 Unit selection registration | Verified on the dirty worktree | The two Bond declaration tests are registered in the unit selection and ran with zero problems. Exact-commit selection remains pending. |
