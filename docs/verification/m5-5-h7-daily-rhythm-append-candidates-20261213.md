# M5-5 H7 DailyRhythm append candidates

Date: 2026-12-13  
Scope: resolve the dynamic `DailyRhythmRuntime._publish` append record, trace its fixed callers and separate persisted events from payload FactType labels.  
Classification: static source, production composition, registry, contract-catalog, Pack, reader/replay audit with focused tests. No runtime implementation changed.

## Append-site classification

`DailyRhythmRuntime._publish` receives its event type from two fixed methods:

| Caller | Persisted event | Evidence |
| --- | --- | --- |
| `initialize` | `daily_rhythm.initialized` | `WorldContinuityRuntime.__init__` calls it for each roster actor when the actor stream is empty. |
| `publish_state` | `daily_rhythm.state_updated` | `WorldContinuityRuntime.confirm_population_cadence` calls it for each confirmed actor update. |

The production main composition constructs `WorldContinuityRuntime` with the shared GameplayEventStore as `owner_store` and the production AuthorityEventBus. When the store is supplied, `_publish` commits one event to `daily-rhythm:{actor_id}` before publishing its AuthorityEvent. Both event types are persisted writer candidates from one append site.

The `fact_types` payload member carries labels such as `daily_rhythm.fatigue_state` and `daily_rhythm.activity_phase_state`. These labels describe state fields. They are not additional persisted event types.

## Registry and mapping evidence

- `create_daily_rhythm_event_schema_registry` declares local v1 schemas for both names. It is an isolated registry and neither event has an exact registration in `create_stormnight_event_schema_registry`.
- Exact event-name searches found no governed contract or Pack FactType mapping for either name. Both rows remain `unmapped`; canonical Owner, FactType, primitive, stream, scope, visibility and producer-capability fields remain unset.
- `FactType` enum labels and event-bus event type strings do not establish an exact Pack mapping or an Architecture v2 Owner declaration.

## Readers and replay

The producer broadcasts both committed events through `AuthorityEventBus`. `PopulationHotState` remains a compatibility projection and is not reconstructed from these event-store records. No event-store reader or checkpoint/replay participant consuming either event type was found in the searched runtime. The authority-graph regression explicitly verifies that daily-rhythm authority events do not project as authority-graph facts.

## H7 owner-input reconciliation

Added the two event candidates to the external H7 owner-input CSV. It now contains 199 unique rows across 26 columns, with 8 `canonical-evidence`, 113 `contract-only` and 78 `unmapped`. The matching row in the external append-payload classification resolves `_publish` to its two fixed caller event types. The direct-syntax inventory remains at 267 rows.

## Verification

- `test_daily_rhythm_runtime.py`, `test_world_runtime_population_cadence.py`, `test_population_continuous_runtime.py` and `test_authority_graph_projection.py` returned `54 passed, 5 warnings`.
- CSV validation confirmed 199 unique names, 26 columns, status counts `8/113/78`, both event candidates and the single resolved append classification.
- Focused test output: `F:/paralls-verification/thread-a/h7-daily-rhythm-tests-20261213-01/pytest.log`; exit code `0`.
- Full 267-call writer-family closure, canonical mappings, event-store replay coverage and the shared append-boundary capability ruling remain open.
