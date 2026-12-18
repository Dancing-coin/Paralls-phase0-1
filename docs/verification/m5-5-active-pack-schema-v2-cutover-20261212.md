# M5-5 active Pack schema-v2 migration slice

## Scope

This mixed-worktree slice migrates the A-local M6-5 Ownership Bond and Information package defaults to schema-v2 packages. Schema-v1 directories remain in place with their original content. Information moves as a parent/child package set because `county_siege_information@2.0.0` pins `reference_data@1.0.0`.

The default M6-5 package loader now uses `ownership_bonds@2.0.0`, `reference_data@2.0.0`, and `county_siege_information@2.1.0`. The composed Information package resolves its parent as `reference_data@2.0.0`. Existing package-archive loading still accepts the old versions for historical replay.

## Package identities and canonical hashes

Hashes below are the content hashes produced by `load_pack()` with the listed Owner domains and Resolver handlers. They are not commits or production deployment pins.

| Package | Schema | Content hash | Status |
|---|---:|---|---|
| `ownership_bonds@1.0.0` | 1 | `992c773606e376491cc95926238856c9c0a71866de31561b541c4d645133ca8b` | Historical directory retained; v1 refs remain inert |
| `ownership_bonds@2.0.0` | 2 | `08df22dcfc1c3c6ce05b17970923e44753f91497538c059d614d1c1b15bbf399` | M6-5 default package |
| `reference_data@1.0.0` | 1 | `80aa5cc6d21951a09528f97506d9e345129be434e161b7f99ba88b7f5226d04d` | Historical parent retained |
| `reference_data@2.0.0` | 2 | `5f28b2ea254918fcf2faaed77a8a227aa3d6b9b3c095c2bf61abe20fbf19e653` | M6-5 Information parent |
| `county_siege_information@2.0.0` | 1 | `9d05637de3832b96418a0fbc19ef07561e7019a3d9d46625a922c5c0c609eb78` | Historical child retained with its v1 parent pin |
| `county_siege_information@2.1.0` | 2 | `4c7cce65216fa81002bffbc9a2fda80acc3e3e54b40a9008c982a9513b74ad34` | M6-5 default child, parent `reference_data@2.0.0` |

The v2 Bond FactType references `B1`–`B7`, `inv_transfer_needs_authority`, and `inv_distinct_rights_coexist`. ReferenceData uses `M1`–`M5` and `information.dataset_lifecycle@1`. The report and recipient-knowledge FactTypes use `M1`–`M5` plus their registered Information invariants `information.report_source_pinned@1` and `information.knowledge_after_delivery@1`.

## Migration and replay checks

Two package migration tests load both old and new archives, pin their computed content hashes, append `pack.migrated`, and resolve package sets on either side of the event's global sequence. The Information test migrates the paired ReferenceData/Information set and verifies all three canonical FactType invariant lists. The Bond test verifies that the v1 package compiles with inert refs and the v2 package compiles with the complete Bond set.

These tests use an in-memory `GameplayEventStore`. They exercise the existing platform control-plane event and replay resolver, not durable-store reopen, an external deployment, or a production-world cutover. The current process has no configured `SIEGE_RULE_PACK_*` deployment manifest (`deployment_configured=False`). Actual deployment must separately provide its trusted package archive and hash pins.

## Verification

Source identity was A branch `thread-a/ownership-bond-followup-20261121`, HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, upstream `origin/thread-a/ownership-bond-followup-20261121` (locally reported eight commits behind). The A worktree remains mixed and dirty. Python was `3.12.2`, SQLite `3.43.1`, `PYTHONPATH` pointed to this worktree's `backend`, and `app.__file__` resolved under this A worktree.

| Check | Result | Raw evidence |
|---|---|---|
| Package migration, M6-5 runtime, ReferenceData Pack, RulePack/FactType registry, Ownership reader and checkpoint, Information production wiring | `377 passed, 6 warnings`, exit `0` | `F:/paralls-verification/thread-a/m5-5-schema-v2-final-focused-20261212-01/pytest.log` |
| Schema-v2 RulePack/FactType/Owner/diagnostic suite | `237 passed, 2 warnings`, exit `0` | `F:/paralls-verification/thread-a/m5-5-active-pack-validator-focused-20261212-01/pytest.log` |
| Seven M5-5 registered selections | `71 selected, 0 problems, 0 improvements`; each exit `0` | `F:/paralls-verification/thread-a/m5-5-schema-v2-final-selections-20261212-01/summary.log` |
| Package identity, resolved-parent, invariant-list and deployment-config probe | exit `0`; `deployment_configured=False` | `F:/paralls-verification/thread-a/m5-5-schema-v2-final-selections-20261212-01/pack-audit-final.log` and `historical-information-hash.log` |

The pytest environment log records Python, SQLite and `app.__file__` in each corresponding run directory. All test runs set `PYTHONPATH` to this A worktree and used the short F-rooted temp path `F:\t`.

## Status and remaining work

- **A mixed-worktree verified:** both schema-v2 package families load with canonical invariant references; M6-5 default assembly selects the v2 Bond package; the Information parent/child identities and archive hashes load; in-memory `pack.migrated` replay selects the old or new package set at the correct history position.
- **Static / environment:** current local settings do not configure the deployment archive. No remote or production trusted hashes were available to verify.
- **Still open:** migrate other active FactTypes, including Morale/Presence and Facility; resolve the missing registered Production invariant for `facility_integrity_breach_threshold@1`; verify durable `pack.migrated` replay, package-pin deployment, Resolver purity, impact-cycle representation, H7 append-boundary enforcement, and the complete M5-5 catalogue.
- **Not run:** full backend, Harness `all`, clean checkout, integration, deployment, live Unreal, or M8. The latest repository-wide backend remains the separate failed result recorded in H-A-805/H-A-806.

No `main.py` edit was needed. Its existing Bond private-read route remains A-owned and is covered by H-A-796. No commit, push, merge, or ref movement occurred.

## Documentation gate

After adding H-A-815 and the target-two matrix updates, the fresh Harness `docs` profile passed all six checks, `overall_docs_passed=True`, cleanup passed, exit `0`. Export: `F:/paralls-verification/thread-a/m5-5-active-pack-docs-harness-20261212-01/`; raw CLI log: `F:/paralls-verification/thread-a/m5-5-active-pack-docs-harness-cli-20261212-01.log`; run ID `5716ad6ee93d472796143cdd33d4d915`. This is documentation consistency evidence only.
