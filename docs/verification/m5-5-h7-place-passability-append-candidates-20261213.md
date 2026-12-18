# M5-5 H7 PlacePassabilityAuthority append candidates

Date: 2026-12-13  
Scope: resolve three dynamic `event_specs` append records in `PlacePassabilityAuthority`, identify their distinct persisted events and reconcile the H7 owner-input template.  
Classification: static source, caller, EventSchema factory, governed-contract, Pack mapping, reader and replay audit with focused tests. No runtime implementation changed.

## Append-site classification

| Writer path | Event | Persisted role |
| --- | --- | --- |
| `commit_assessment` | `gameplay.presence.place_passability_changed` | Writes a passability state transition from a validated breach assessment. |
| `_commit_impact_assessment`, changed-state branch | `gameplay.presence.place_passability_changed` | Writes the same state-transition event after validating a signed Presence assessment and resolver output. |
| `_commit_impact_assessment`, unchanged-state branch | `gameplay.presence.place_passability_confirmed` | Writes an authority-only completion receipt to the `:assessments` stream when the trusted assessment confirms the current state. It does not change the passability projection. |

The production M6-5 composition exposes the direct `presence.reevaluate` command and calls `commit_signed_assessment` after receiving the signed Presence assessment. Both methods use the same `population.presence_authority` principal. The three append records therefore yield two distinct event candidates.

## Registry and mapping evidence

- Both events have explicit v1 declarations in `PLACE_EVENT_SCHEMAS`, with digests `sha256:architecture-v2:place:passability-changed:v1` and `sha256:architecture-v2:place:passability-confirmed:v1`. `create_stormnight_event_schema_registry` calls `register_place_event_schemas`, so both have exact factory registrations. Each candidate is `canonical-evidence` on this registration evidence.
- The current governed-contract catalog has no exact entry for either event.
- The Place FactType uses the schema-family alias `place@v1`. Per the H7 candidate-join rule, aliases are not exact event-level Pack FactType mappings. Both `pack_facttype_exact_mapping` values remain `no`, with no canonical Owner, FactType, primitive, stream, scope, visibility or producer capability inferred.

## Readers and replay

`PlacePassabilityAuthority.state` and `state_at` rebuild the state from `place_passability_changed`. `GameplayReadAs` reads the same state-transition event through the Presence Place FactType schema. `rebuild_impact_gate_obligations` consumes both event types as passability step receipts. The confirmation event participates in idempotency validation and obligation completion only. It is not treated as a passability transition or a separate Place fact by the reader.

## H7 owner-input reconciliation

Added the two candidates to the external H7 owner-input CSV. It now contains 197 unique event rows across 26 columns, with 8 `canonical-evidence`, 113 `contract-only` and 76 `unmapped`. The three matching `PlacePassabilityAuthority` rows in the external append-payload classification resolve to the two event names. The 267-site direct-syntax inventory remains 267 rows.

## Verification

- `test_place_passability_runtime.py`, `test_m6_5_siege_runtime.py` and `test_gameplay_event_schema_registry.py` returned `92 passed, 5 warnings`.
- CSV validation confirmed 197 unique names, 26 columns, status counts `8/113/76`, both new candidates and all three dynamic append classifications.
- Focused test output: `F:/paralls-verification/thread-a/h7-place-passability-tests-20261213-01/pytest.log`; exit code `0`.
- Full 267-call writer-family closure, canonical Owner/FactType mappings, and the common append-boundary capability ruling remain open.
