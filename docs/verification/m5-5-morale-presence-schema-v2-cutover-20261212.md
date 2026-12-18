# M5-5 Morale and Presence schema-v2 Pack migration

Date: 2026-12-12  
A branch: `thread-a/ownership-bond-followup-20261121`  
A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Scope: mixed A worktree. No commit, push, merge or ref movement.

## Migration

Added `packs/county_siege_morale_presence_1_0_4` as a schema-v2 identity. Existing `county_siege_morale_presence@1.0.3` and its directory remain intact for historical package resolution. The active M6-5 source default now selects 1.0.4. `main.py` registers the new package identity in the package-specific Owner-domain map while retaining the 1.0.3 entry.

The v2 Morale FactType declares `P1` through `P7` and the same-Owner invariant `MORALE_D8_NARROW@1`. Presence declares `L1` through `L5`. The inherited Facility 1.0.1 FactTypes retain their schema-v1 interpretation through the source-version rule. Their historical content and the separate Facility Production-threshold gap are unchanged.

Computed package identities under the A runtime handlers and M6-5 Owner domains:

| Package | Content hash | Invariant interpretation |
|---|---|---|
| `county_siege_morale_presence@1.0.3` | `b1680b7cd0923ef0d04f6216c2b350bbf146d981185b5bbea9c7fc1e655021c2` | Historical Morale references compile inert under schema v1 |
| `county_siege_morale_presence@1.0.4` | `06505b719e7e6cc580c9ec4990e55b3e0b926ded6878aa9ea83fcbdd6d386f60` | Morale P1–P7 + `MORALE_D8_NARROW@1`; Presence L1–L5 |

These are local content hashes, not deployment trust pins. No deployment manifest is configured in this environment.

## Verification

Environment: Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`, temporary root `F:\t`.

- The test-first check failed while the default still resolved 1.0.3 and the 1.0.4 package did not exist. The observed assertions identified the two missing migration steps. The initial console output was not separately exported.
- Corrected focused package/migration/runtime suite: `70 passed, 6 warnings`, exit `0`. Raw log: `F:/paralls-verification/thread-a/m55-morale-presence-focused-20261212-02/pytest.log`.
- The seven existing M5-5 selections returned 71 selected occurrences, zero problems, zero improvements. Individual outputs are under `F:/paralls-verification/thread-a/m55-morale-presence-final-selections-20261212-01/`.
- New cutover selection `docs/verification/selection/m5-5-morale-presence-schema-v2-cutover.json`: `selected=2 problems=0 improvements=0`, exit `0`. Output: `F:/paralls-verification/thread-a/m55-morale-presence-new-selection-20261212-01/`.
- The cutover test loads v1 and v2 package identities, validates inert legacy references and canonical v2 references, records `pack.migrated`, and confirms historical package resolution on either side of the cutover sequence. This test uses the in-memory GameplayEventStore.
- `git diff --check` reports an unrelated pre-existing extra blank line at EOF in `backend/tests/test_life_state_case_death_caller.py`. The A worktree has many pre-existing uncommitted changes, which were retained.

## Status

**A mixed-worktree verified:** active local M6-5 default package selection, canonical Morale/Presence FactType invariant references, v1 archive preservation and in-memory `pack.migrated` historical resolution.

**Static:** package hash computation and the inheritance/source-schema mapping were inspected. The registered selection executes test nodes but is not commit or clean-checkout evidence.

**Not verified:** durable-store reopen of `pack.migrated`, external deployment archive/trust pins, production-world cutover, full backend after this change, Harness `all`, clean checkout, integration and M8. Facility's missing canonical Production invariant remains a separate blocked FactType and was not migrated. M5-5 also remains open for Resolver purity, impact-cycle representation, H7 append-boundary enforcement and the rest of the validator catalogue.


## Combined M5-5 selection refresh after the LifeState archive slice

After both the Morale/Presence and LifeState package changes, all seven existing M5-5 selections and both new package-cutover selections were rerun on the same mixed A worktree. Total: `74 selected, 0 problems, 0 improvements`, all nine invocations exit `0`. Raw outputs: `F:/paralls-verification/thread-a/m55-combined-final-selections-20261212-01/`. This combined refresh supersedes the earlier seven-plus-two split in this report.

## Final selection refresh after LifeState alias assertion update

After the LifeState migration test was tightened to assert the legacy Machine v2 event alias, all nine M5-5 selections were rerun against the same mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`: `74 selected, 0 problems, 0 improvements`; each command exited `0`. Python `3.12.2` and the A-worktree `app.__file__` were verified. Raw outputs: `F:/paralls-verification/thread-a/m55-combined-final-selections-rerun-20261212-01/`.

## Final package lineage refresh — H-A-827

The active local M6-5 composition now resolves Facility 1.0.1 → Facility 1.0.2 → Morale/Presence 1.0.5. The separate Facility partial migration evidence covers this addition. All ten M5-5 selections now return `75 selected, 0 problems, 0 improvements` in `F:/paralls-verification/thread-a/m55-facility-combined-selections-20261212-01/`.
