# M2-2 Presence historical GameplayReadAs

## Baseline and scope

Base commit `0ec3a85cfa9834d67ace3279273661ef2b4b6997`, A branch `thread-a/ownership-bond-followup-20261121`. The initial results below describe the uncommitted changes atop that commit. Code changes comprise `place_passability_runtime.py`, `read_as.py`, `m6_5_siege_runtime.py` and `test_place_passability_runtime.py` under `backend/`.

Python `D:/python/python.exe` is 3.12.2, SQLite is 3.43.1. `PYTHONPATH` and verified `app.__file__` resolve to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`. TEMP/TMP and pytest temporary files are on F. Unrelated existing worktree files are excluded from this delivery.

## Executable reader contract

| Field | Contract |
|---|---|
| FactType | `fact:place:gate-03:passability` |
| Owner / primitive | Presence / place |
| Declaration | `packs/county_siege_morale_presence_1_0_3/fact_types/gate_passability.yaml` |
| Visibility / selector | faction / `faction:zhaoling-garrison` |
| Scope | Exactly `organization_ref` and `place_ref`, with `place_ref=gate-03` |
| EventSchema | `place@v1`, changed event version 1 |
| Historical source | `place:gate-03:passability`, event envelope `event_time` and `stream_revision` |
| Qualification | Organization `qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)` |
| Allowed | Granted qualification effective at the requested tick and validated Presence history yield one ScopedFact |
| Unavailable | Missing, wrong-subject/faction, expired, revoked or unknown qualification yields empty facts |
| Invalid request | Wrong place, extra/missing scope or future tick raises `read_as_scope_invalid` |
| Historical unknown | Missing/untimed/nonmonotonic/malformed history or incomplete durable receipt yields empty facts |
| Output | `{place_ref, state}`, Presence owner, historical stream revision/time, freshness `as_of_tick-event_time`, full confidence |

Qualification effective intervals retain the existing half-open semantics. A grant ending at tick 21 permits tick 20 and denies tick 21. A revoke effective at tick 35 permits tick 34 and denies tick 35. A read validates the complete persisted Place chain and receipts, then selects the last transition whose event_time is at or before the requested tick. Legacy untimed current-state events remain readable through the existing current-state API, while the historical API reports unavailable history. Same-state assessment confirmations retain the existing separate receipt path.

The M6-5 production builder now assembles the checked siege and Information registries together and injects Presence. A real-builder regression also exposed that its earlier Information-only registry omitted the Morale declaration. Both domain readers now have real-builder coverage. Presence session-envelope routing is a subsequent slice.

## Ownership and interaction diagrams

Implemented boundaries follow the existing source contract in [the Facility/Presence contract](m2-2-facility-presence-source-contract-20261201.md).

```mermaid
flowchart LR
  Organization[Organization qualification authority] --> Store[(Gameplay event store)]
  Presence[Presence assessment authority] --> Store
  Reader[GameplayReadAs] --> Qualification[qualification_at]
  Reader --> History[Presence state_at]
  Qualification --> Store
  History --> Store
  Builder[M6-5 production builder] --> Reader
  Session[Planned Presence session route] -.-> Reader
```

```mermaid
sequenceDiagram
  participant Caller
  participant Reader as GameplayReadAs
  participant Org as qualification_at
  participant Place as Presence state_at
  Caller->>Reader: principal, scope, as_of_tick, authoritative_tick
  Reader->>Reader: validate registered FactType and exact scope
  Reader->>Org: historical subject and faction qualification
  Org-->>Reader: allowed / denied / unknown
  opt qualification allowed
    Reader->>Place: gate-03 and requested tick
    Place-->>Reader: validated historical state or unknown
  end
  Reader-->>Caller: ScopedProjection
```

```mermaid
flowchart LR
  Intent[Principal and requested scope] --> Validation[Registry and tick validation]
  OrgEvents[Authoritative Organization events] --> Qualification[Historical qualification]
  PlaceEvents[Committed Presence events and durable receipts] --> Fold[Historical Place fold]
  Validation --> Qualification
  Qualification --> Fold
  Fold --> Filter[Subject-visible facts]
  Filter --> Projection[ScopedProjection]
```

## Verified RED and GREEN evidence

All pytest commands run from the A root after setting PYTHONPATH and verifying `app.__file__`. `PYTEST_ADDOPTS=-p no:cacheprovider` and `PYTHONDONTWRITEBYTECODE=1` apply.

| Run | Result | Raw output under `F:/paralls-verification/thread-a/` |
|---|---|---|
| Missing historical API RED | 1 passed, 1 failed | `presence-read-as-20261205-red/` |
| Place-scope isolation RED | 1 failed, 9 passed, 11 deselected, 1 warning | `presence-read-as-red-20261205-02/pytest.log` |
| Real builder Presence/Morale registry RED | 2 failed, 1 warning, `read_as_fact_type_unknown` | `presence-read-as-assembly-red-20261205-04/pytest.log` |
| Final focused GREEN | 145 passed, 5 warnings, exit 0 | `presence-read-as-final-20261205-05/pytest.log` and `junit.xml` |

Final focused command follows. `environment.log` beside the output records the verified runtime paths and versions.

```powershell
D:/python/python.exe -m pytest -q backend/tests/test_place_passability_runtime.py backend/tests/test_morale_read_as.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_siege_information_runtime.py backend/tests/test_information_replay_checkpoint.py backend/tests/test_websocket_connection_context.py --basetemp=F:/pv/ta/pra-final05 --junitxml=F:/paralls-verification/thread-a/presence-read-as-final-20261205-05/junit.xml
```

The durable vector commits a grant and blocked state, saves a checkpoint, closes/reopens SQLite, writes a nonempty repair/breach/passable tail and qualification revoke, and compares checkpoint-plus-tail with full replay for state, revisions and event IDs. Reader checks execute against the reopened event store and assert zero writes. This establishes replay equivalence and reopened-store reads. Checkpoint-backed reader acceleration remains unimplemented.

## Static producer and consumer inventory

Obtained with `rg -n 'GameplayReadAs\(|\.read_as\(|place_passability_changed|state_at\(' backend/app scripts packs/county_siege_morale_presence_1_0_3 backend/tests/test_place_passability_runtime.py` and narrower definition searches.

| Role | Location | Classification |
|---|---|---|
| Presence producer | `backend/app/gameplay/place_passability_runtime.py:57`, `commit_assessment` and existing signed assessment path | Existing production writer exercised by focused regressions |
| Historical source reader | `backend/app/gameplay/place_passability_runtime.py:379`, `state_at` | Verified |
| Qualification reader | `backend/app/gameplay/organization_qualification_runtime.py:111`, `qualification_at` | Verified through historical/expiry/revoke vectors |
| Subject-facing reader | `backend/app/gameplay/read_as.py:207` and `:217` | Verified |
| Production assembly | `backend/app/gameplay/m6_5_siege_runtime.py:629` | Verified with real builder for Presence and Morale |
| Event consumer | `backend/app/gameplay/impact_gate_obligation.py:21` | Name-match static inventory, existing behavior unchanged |
| Schema registration | `backend/app/gameplay/place_event_schema.py:14` | Existing factory/graph test exercised |
| Session consumers | `backend/app/main.py:5586`, `:5634`, `:5689` | Existing Information/Morale routes, Presence route pending |
| Replay participant | `GameplayProjectionReplay` in `backend/app/gameplay/replay.py` | Verified generic checkpoint-plus-tail equivalence |

These searches establish current source references. External deployment and dynamic callers remain unverified.

## Unit DoD status

| Item | Status |
|---|---|
| U1 | Static existing Presence Owner declaration reused |
| U2 | Verified existing registered gate-03 FactType |
| U3 | Verified existing factory/graph event-registration test, no event schema changes |
| U4 | Static existing qualification, durable receipt and authority APIs reused |
| U5 | Verified zero-write success/denial/error reads, durable reopen and replay vectors. Broader domain write migration outside this slice |
| U6 | Verified reader tests and static consumer inventory above |
| U7 | Verified direct historical faction reader and real-builder assembly. Presence session route remains to be implemented |
| U8 | Static existing package declaration reused |
| U9 | Focused results above. Selection/full results recorded below when available |
| U10 | Changed code, evidence and uncovered items listed here |
| U11 | Registered `selection/m2-2-presence-read-as.json`, 24 nodes including negative and persistence vectors |

## Uncovered and next work

Presence session-envelope route is unimplemented in this slice. Shared-baseline B acceptance, deployed Gateway, live Unreal inputs, full siege and Harness all remain unverified. No new project-owner decision is required for this bounded reader. M2-2/U7 and Architecture v2 remain open.

The source evidence above is refreshed against the final pre-commit worktree. Commit identity and detached verification will be added after the slice commit is created.

## Selection and gate results

Fresh selection comparison on the worktree used output `F:/paralls-verification/thread-a/presence-read-as-selections-20261205-06/`; the Presence unit selection was rerun separately at `F:/paralls-verification/thread-a/presence-read-as-presence-selection-20261205-08/`.

- Frozen selections: ownership `24/0/0`, modifier `12/0/0`, equipment `87/0/0`, inventory `56/0/0`, shared-replay `990/0/0` for selected/problems/improvements.
- The registered Presence selection contains 24 nodes and returned `24/0/0`.
- All other registered selections were executed serially. One pre-existing Production receipt selection reported `21/1/0` because `tests/test_construction_production_run_receipts.py::test_run_exact_retry_survives_durable_reopen[start]` changed from baseline `passed` to `failed`. A fresh isolated run at this same worktree reproduces the failure without touching Presence files. This is an unrelated gate failure and is not attributed to this slice.
- The remaining registered selections returned zero problems. The exact per-selection output is retained in `summary.log`.

The final source regression was rerun with Python 3.12.2 and SQLite 3.43.1. It returned `145 passed, 5 warnings in 7.27s`, exit 0. The raw output and environment are at `F:/paralls-verification/thread-a/presence-read-as-final-current-20261205-09/`. The selection results above remain worktree evidence and do not establish detached single-commit verification. Full backend, Harness `all`, deployment, live Unreal transport and complete siege were not run.

## Rollback and classification

The code/doc delivery is intended as one independently revertible slice after commit. It changes no persisted event type, schema version or payload field. The production registry assembly fix is behavior-preserving for existing Information readers and enables the already-declared Morale and Presence mappings.

- **已验证:** refreshed focused 145-test regression, frozen five selections, Presence registered selection, all other registered selections except the listed unrelated baseline divergence.
- **仅静态:** consumer inventory, source/event mapping, architecture diagrams and the claim that the slice is independently revertible before the commit exists.
- **已验证:** detached commit `8b2a854339019ac0c0a49a38b2dcc05430b6644f` focused regression returned `145 passed, 5 warnings in 11.33s`, exit 0; Presence selection returned `selected=24 problems=0 improvements=0`, exit 0. Raw output and environment: `F:/paralls-verification/thread-a/presence-read-as-detached-8b2a8543-20261205-10/`.
- **未核实:** full backend, Harness `all`, production Presence session route, deployment, live Unreal transport, complete siege and B shared-baseline acceptance.
