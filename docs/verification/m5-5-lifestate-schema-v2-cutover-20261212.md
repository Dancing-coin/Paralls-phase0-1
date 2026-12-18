# M5-5 LifeState schema-v2 Pack migration slice

Date: 2026-12-12  
A branch: `thread-a/ownership-bond-followup-20261121`  
A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Scope: mixed A worktree. No commit, push, merge or ref movement.

## Package

Added `packs/life_state_2_0_0` as a schema-v2 archive while preserving `life_state@1.0.0`. Its existing private Machine FactType retains the current `life_state@v2` EventSchema and historical LifeState aliases. It declares M1–M5 plus registered LifeState Owner invariants `inv_death_requires_basis` and `inv_health_zero_not_dead`.

Computed package hashes using A's Machine/EventSchema handlers and LifeState Owner domain:

| Package | Content hash | Compiled invariant refs |
|---|---|---|
| `life_state@1.0.0` | `a273ccf839bcd16b0f83d2058f9757c54ca359b32b18c460f9a410f9be25000e` | schema-v1 references compile inert |
| `life_state@2.0.0` | `1a50220079ccc2d179354d4497a38af9fb57455012bfbd029c2e6c87cccc1596` | M1–M5, `inv_death_requires_basis`, `inv_health_zero_not_dead` |

The package is not wired to a production package selector. No production LifeState package cutover or external trusted hash pin is claimed.

## Verification

Environment: Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`, `app.__file__=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`, temp root `F:\\t`.

- Test-first run failed because the v2 package directory did not exist. After creating the versioned package, the test passed.
- `test_life_state_rule_pack.py` plus `test_package_migration_runtime.py`: `28 passed, 2 warnings`, exit `0`. Raw log: `F:/paralls-verification/thread-a/m55-lifestate-pack-focused-20261212-01/pytest.log`.
- New selection `docs/verification/selection/m5-5-lifestate-schema-v2-cutover.json`: `selected=1 problems=0 improvements=0`, exit `0`. Output: `F:/paralls-verification/thread-a/m55-lifestate-pack-selection-20261212-01/`.
- The migration test loads both package identities, confirms v1 refs stay inert and v2 canonical references validate, retains historical LifeState and Machine v2 event mapping, records `pack.migrated`, and resolves old/new package identity on opposite sides of the event sequence. It uses the in-memory GameplayEventStore.

## Status

**A mixed-worktree verified:** schema-v2 package load, registered invariants, historical event mapping and in-memory cutover resolution.

**Static:** package source and content hashes were checked. The registered selection runs one test and is not isolated-commit evidence.

**Not verified:** production selector/activation, durable migration-event reopen, external deployment hash pins, full backend after this change, Harness `all`, clean checkout, integration and M8. This does not complete M1-6 or M4-1. No runtime writer or reader changed.


## Combined M5-5 selection refresh

After this package was added, all seven existing M5-5 selections plus the Morale/Presence and LifeState package-cutover selections were rerun on the same mixed A worktree. Total: `74 selected, 0 problems, 0 improvements`, all nine invocations exit `0`. Raw outputs: `F:/paralls-verification/thread-a/m55-combined-final-selections-20261212-01/`.

## Final selection refresh after legacy-alias assertion update

The LifeState package-cutover test was tightened to assert retention of the legacy Machine v2 event alias. All nine M5-5 selections were rerun against the same mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`: `74 selected, 0 problems, 0 improvements`; each command exited `0`. Python `3.12.2` and `app.__file__=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py` were verified. Raw outputs: `F:/paralls-verification/thread-a/m55-combined-final-selections-rerun-20261212-01/`.

## Final M5-5 selection refresh — H-A-827

All ten M5-5 selections, including the new Facility partial-cutover vector, returned `75 selected, 0 problems, 0 improvements` on the same mixed A worktree. Raw outputs: `F:/paralls-verification/thread-a/m55-facility-combined-selections-20261212-01/`. Facility scope and unresolved threshold invariant are detailed in `m5-5-facility-partial-schema-v2-cutover-20261212.md`.
