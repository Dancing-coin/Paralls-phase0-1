# M5-5 Facility partial schema-v2 package cutover

Date: 2026-12-12  
A branch: `thread-a/ownership-bond-followup-20261121`  
Source HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Scope: mixed A worktree. No commit, push, merge, fetch or ref movement.

## Package change

Added `county_siege_facility@1.0.2` as a schema-v2 child of the preserved `county_siege_facility@1.0.1` archive. It overrides three FactTypes whose complete invariant sets are already registered: `gate_leaf_durability` and `gate_latch_durability` use Pool `P1`–`P7`, while `gate_latch` uses Machine `M1`–`M5`.

The integrity FactType remains inherited from schema v1. Its current reference `facility_integrity_breach_threshold@1` has no canonical Production Owner invariant registration, so this migration leaves it inert under the existing v1 interpretation. The Gate threshold rule and all persisted event meanings remain unchanged.

Added `county_siege_morale_presence@1.0.5`, based on the existing 1.0.4 archive and pinning Facility 1.0.2 as its parent. The M6-5 default now loads 1.0.5. Version 1.0.4 and its Facility 1.0.1 parent chain remain available for historical resolution.

Computed local package hashes:

| Identity and loader context | Content hash |
|---|---|
| Facility 1.0.1, standalone loader | `9fa0f03d5f50c1055a1e4f1611494297493557f89ae566004512e25c69074af9` |
| Facility 1.0.2, standalone loader with 1.0.1 parent | `cfe27a8c2f9c943d0b374351db292e3929c17b37f18082fbdf80a4440fc220af` |
| M6-5 Morale/Presence 1.0.5, production Owner domains and command outputs | `a213ab03f45cbcab4d6b5611cffcd11639908378dcfc98a82a52f0c7a9f42ef6` |

The resolved source lineage is Facility 1.0.1 → Facility 1.0.2 → Morale/Presence 1.0.5. These are local hashes, not deployment trust pins.

## Verification

Environment: Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`, and `app.__file__` under that A worktree. Temporary paths were directed to F drive.

- Test-first check failed on missing `county_siege_morale_presence_1_0_5`, as expected before adding the package.
- Focused package migration and M6-5 suites returned `72 passed, 6 warnings`, exit `0`. Raw log: `F:/paralls-verification/thread-a/m55-facility-current-contract-20261212-04.log`.
- The focused migration test confirms v1 threshold compatibility, canonical built-ins for the three migrated Facility FactTypes, active M6-5 selection of 1.0.5, and historical package resolution before and after the in-memory `pack.migrated` event.
- All ten M5-5 registered selections returned `75 selected, 0 problems, 0 improvements`; each command exited `0`. Raw outputs: `F:/paralls-verification/thread-a/m55-facility-combined-selections-20261212-01/`. The new one-node manifest is `selection/m5-5-facility-partial-schema-v2-cutover.json`.
- Package hashes and resolved lineage probe: `F:/paralls-verification/thread-a/m55-facility-package-audit-20261212-01/package-audit.log`.

## Status and limits

**A mixed-worktree verified:** partial schema-v2 migration, registered Pool/Machine built-ins, preserved v1 threshold FactType, default local M6-5 selection, and in-memory cutover replay.

**Static:** archive directories retain the historical package content. External deployment archive and trusted hash pins are not configured here.

**Not verified:** durable-store reopen of this package migration, deployment cutover, clean checkout, integration, full backend, Harness `all`, and M8. Production's canonical threshold invariant remains missing and must be supplied by its Owner maintainer. No threshold semantics were inferred for this migration.

## Durable cutover replay follow-up — 2026-12-12

The registered Facility partial-cutover test now uses `DurableGameplayEventStore`. It closes and reopens the SQLite store after writing `pack.migrated`, resolves the legacy package and schema-v1 interpretation at the historical position, resolves the migrated package with its pinned content hash at the cutover sequence, then retries the same migration and confirms no second event is written. The test retains the existing boundary that `facility_integrity_breach_threshold@1` is not migrated without a registered Production invariant.

Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the A worktree were verified. The full package migration test file returned `27 passed, 2 warnings`, exit `0`; the M5-5 Facility cutover selection returned `selected=1 problems=0 improvements=0`, exit `0`. Raw focused output is `F:/paralls-verification/thread-a/m55-facility-durable-cutover-focused-20261212-01/pytest.log`; raw selection output is `F:/paralls-verification/thread-a/m55-facility-durable-cutover-selection-20261212-01.log`.

This verifies durable replay for the Facility partial schema-v2 package migration in the mixed A worktree. The full M6-5 package composition, deployment trust pins, clean checkout, integration, full backend, Harness `all`, and M8 remain unverified. No commit, push, merge, or ref movement occurred.

After the follow-up evidence and A board entry were recorded, the Harness `docs` profile passed all six checks with `overall_docs_passed=True`, cleanup passed, and exit `0`. Run ID `7f09c4bbdc3a471e93e0807b17cbac2d`; exported evidence is `F:/paralls-verification/thread-a/m55-facility-durable-cutover-docs-20261212-01/`; raw CLI log is `F:/paralls-verification/thread-a/m55-facility-durable-cutover-docs-20261212-01.log`. Temporary paths used `F:\t`.

After H-A-830 was added, the final docs-profile refresh again passed all six checks, with `overall_docs_passed=True`, cleanup passed, and exit `0`. Run ID `2ff185ecbe8e4832babe291268e484e7`; exported evidence is `F:/paralls-verification/thread-a/m55-facility-durable-cutover-docs-final-20261212-01/`; raw CLI log is `F:/paralls-verification/thread-a/m55-facility-durable-cutover-docs-final-20261212-01.log`. Temporary paths used `F:\t`.
