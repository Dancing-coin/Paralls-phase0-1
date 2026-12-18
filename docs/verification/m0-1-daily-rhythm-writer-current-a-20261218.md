# M0-1 Daily Rhythm current-A writer trace

- Date: 2026-12-18. A worktree `G:/codex-temp/paralls-v2-thread-a-bond-20261121`, branch `thread-a/ownership-bond-followup-20261121`, HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.
- Scope: resolve `daily_rhythm_runtime.py`'s direct `append_batch` site from its fixed producer callers through storage and current registry boundaries. Static writer attribution plus a fresh focused test run. No runtime, test, schema, Pack, or Owner declaration changed.

## Writer path

`WorldContinuityRuntime.__init__` initializes each roster actor when its `daily-rhythm:{actor_id}` stream is empty. `WorldContinuityRuntime.confirm_population_cadence` calls `DailyRhythmRuntime.publish_state` for each confirmed actor update. The two fixed callers select `daily_rhythm.initialized` and `daily_rhythm.state_updated`, respectively.

The production main assembly passes `gameplay_event_store` as `owner_store`. With that store configured, `DailyRhythmRuntime._publish` builds a single-event batch for `daily-rhythm:{actor_id}` under principal `daily_rhythm_runtime`, using an event-derived idempotency key. It appends the batch before publishing the corresponding `AuthorityEvent` to the bus. Without an injected store, the same methods publish to the bus without a durable append, so construction context determines whether the call is a writer.

The payload `fact_types` list contains state-field labels. Current `FactType` metadata maps the four Daily Rhythm state FactTypes to the `daily_rhythm` graph domain. Those labels are not additional event candidates and do not establish a Pack mapping for either persisted event.

## Owner and read/replay boundary

`create_daily_rhythm_event_schema_registry` declares local v1 schemas for both events. Neither event has an exact declaration in the Stormnight EventSchema factory, a governed contract, a Pack FactType mapping, or a built-in `OwnerDeclaration`. The four `daily_rhythm` FactType-to-domain entries do not fill those gaps.

The bus receives each event after append. The current H7 trace found no event-store reader or checkpoint/replay participant for either event, and the authority graph regression asserts that these events are not projected as authority-graph facts. The Population hot-state representation and Daily Rhythm event stream therefore remain separate current state representations. H-A-1656 records the failure window where a hot-state commit succeeds before `publish_state` append fails. S-2's durable Owner treatment remains with the responsible owner.

The read-path search found three adjacent consumers that must remain distinct from event-stream projection:

- `WorldContinuityRuntime.__init__` reads `daily-rhythm:{actor_id}` stream heads to decide whether to emit an initialization event. It does not read event payloads or restore Population hot-state rows from the stream.
- `advance_b0_row` calculates `activity_phase` from the requested tick through the pure `DailyRhythmRuntime.phase_at` function. The resulting Population hot-state value is used by Character Core candidate construction and presentation animation selection. These consumers read the Population projection, not the Authority Event stream.
- Population recovery serializes and restores the hot-state fields, including `activity_phase`. The recovery checkpoint is anchored in Population cadence/recovery state and does not fold the Daily Rhythm event stream.

Accordingly, the event stream currently has an initialization head check and live bus publication, while durable state reads for Character Core, presentation and recovery use the separate Population hot-state projection. No event-stream-based read-as route or replay participant was found for the two Daily Rhythm event types.

## Verification

- Python `3.13.5`, SQLite `3.45.3`; `app.__file__` resolves to this worktree's `backend/app/__init__.py`.
- `test_daily_rhythm_runtime.py`, `test_world_runtime_population_cadence.py`, `test_population_continuous_runtime.py`, and `test_authority_graph_projection.py`: `54 passed, 7 warnings`, exit `0`.
- Raw log: `G:/paralls-verification/thread-a/m0-1-daily-rhythm-current-a-20261218-01/pytest.log`, SHA-256 `F6DCF7D7E5EE8F417720A24589AE1D30BDECF3E03D0AA0816B969897A9F0704B`.
- JUnit: `G:/paralls-verification/thread-a/m0-1-daily-rhythm-current-a-20261218-01/junit.xml`, SHA-256 `739819AB68A68A9B83B7ED122F04A2CC8B2BCD5ED5C226B2F755E999F3C17E254`.
- Current source fingerprints: `daily_rhythm_runtime.py` `B93BC4F929CA6D5439B9220ED0A732294E96695AA9BD40C16199CB0D30C9C3CD`; `population_continuity/world.py` `EAB0559E859A68C2FCDF3D68FBC0012C81AE0234745BC3C1356237C0E2ACC567`; `fact_type.py` `12A6E04B12B3C9B74F08533531BD67258E9D44156750732E015CA632E340CB32`; `fact_type_registry.py` `FBCFC329A93FC2E1F089AE5753780F8A02AF7DAA3582F4CDC4C5682B5A549A0A1`; `event_schema_registry.py` `447F566AC45441E745D5851A2052F9D31DBAE6E5F9584E5E1A6F1049B22D50B7`.
- Existing H-A-1053 records the prior caller mapping and 54-test run. H-A-1656 records the current A recovery failure-window probe. This report reconciles that evidence with the current source hashes and rerun.

## Classification

The two event names are current persisted writer candidates under the production store assembly. Their canonical Owner, exact Pack/contract mapping, append capability, replay reader, and Population/Daily Rhythm transaction boundary remain unresolved. This trace does not infer a semantic Owner or close H7, S-2, or M0-1.
