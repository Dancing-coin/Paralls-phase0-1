# M2-2 `read_as` input contract and boundary audit

## Current A-owned implementation

`GameplayReadAs.read_as(principal, scope, as_of_tick, fact_types)` is implemented in `backend/app/gameplay/read_as.py`. Its only supported FactTypes are the two Information report/knowledge types in `_INFORMATION_READS`. It verifies the registry declaration, Information ownership, recipient-private visibility, `recipient_of(subject)` learnability, and the event-to-FactType mapping before calling the recipient-filtered Information readers.

The Information reader test is in `backend/tests/test_siege_information_runtime.py`. The final A input selection contains 19 tests and is registered at `docs/verification/selection/m2-2-read-as-inputs.json`; its result is `selected=19 problems=0 improvements=0`. This verifies A's Information and Organization inputs, not a Morale reader implementation.

## Static call-site findings

Commands and exact source locations:

```text
rg -n "class GameplayReadAs|def read_as|_INFORMATION_READS|declaration.owner_ref|learnable_by" backend/app/gameplay/read_as.py
rg -n "GameplayReadAs\(|read_as\(" backend/app backend/tests/test_siege_information_runtime.py
rg -n "def qualification_at|QUALIFICATION_EVENT" backend/app/gameplay/organization_qualification_runtime.py backend/app/gameplay/organization_qualification_event_schema.py
rg -n "fact:.*qualification|membership_qualification" packs backend/app/gameplay/fact_type_registry.py backend/app/models/fact_type.py
```

Observed results:

- `GameplayReadAs` production definition and its two direct calls to `InformationAuthority` are at `read_as.py:46-104`.
- All direct construction/calls of `GameplayReadAs` found by the second command are in `backend/tests/test_siege_information_runtime.py:674-804`. No production caller was found under `backend/app`.
- Organization's `qualification_at` exists at `organization_qualification_runtime.py:111`; its persisted event is `gameplay.organization.membership_qualification_recorded@1`, declared at `organization_qualification_event_schema.py:6-9` and registered through the event schema factory.
- No Organization qualification FactType or pack declaration matched the final search. The qualification API is an authoritative historical input contract for domain writers, not currently a player-facing `GameplayReadAs` FactType.

## B-facing contract

### Currently supported recipient-visible FactTypes

| FactType | Owner / primitive | scope key | visibility and selector | source event schema | authoritative producer and reader |
|---|---|---|---|---|---|
| `fact:information:siege:report` | Information / Machine | `report_ref` | `class=private`, `learnable_by=[recipient_of(subject)]`, report channel; event policy is `actor:<recipient>` | `gameplay.information.siege_report_published@1` | `InformationAuthority.publish_siege_report`; `read_report_for_recipient`; mapped in `_INFORMATION_READS` |
| `fact:information:siege:report_knowledge` | Information / Machine | `report_event_id` | `class=private`, `learnable_by=[recipient_of(subject)]`, report channel; event policy is `actor:<recipient>` | `gameplay.information.knowledge_updated@1` | `InformationAuthority.update_from_delivery` / `update_knowledge`; `read_knowledge_for_recipient`; mapped in `_INFORMATION_READS` |

Both FactTypes are declared by `packs/county_siege_information/fact_types/{report,report_knowledge}.yaml`. The report read requires the report event and a matching committed delivery with the same source stream/revision, recipient, effective window, and `known_at_world_tick <= as_of_tick`. Knowledge additionally requires its committed private chain to the report and delivery. A recipient mismatch, revoked report, expired window, unknown source revision, or not-yet-known fact yields no visible fact. `GameplayReadAs` rejects an invalid scope instead of ignoring extra or missing keys. Requesting both FactTypes requires both `report_ref` and `report_event_id`.

The existing test vector publishes the report at tick 15 and makes the recipient aware at tick 16. At `as_of_tick=16`, the report has `event_time=15`, `known_time=15`, `freshness=1`; knowledge has `event_time=16`, `known_time=15`. A different recipient receives neither FactType. These Information Facts do not use role/faction qualification. Recipient binding comes from the committed delivery chain.

### Organization qualification as a trusted selector input

Organization qualification is not a third visible FactType. It is an Organization-owned access input for a domain reader such as Morale. Do not publish or return its `project` events as subject-visible facts, and do not infer permission from Organization membership-delegation or population-roster data.

| Item | Contract |
|---|---|
| Owner | Organization, as named by `OrganizationQualificationAuthority` and its event schema |
| Owner classification | Not asserted here. The existing registry declares Morale as Native, but has no Organization declaration; no Organization classification decision is recorded in the cited handoff |
| Event schema | `gameplay.organization.membership_qualification_recorded@1`, registered by `create_stormnight_event_schema_registry()` |
| Visibility | Persisted event uses `project`; this is replay visibility, not a subject audience policy |
| Stream key | `gameplay:organization:{organization_ref}:qualification:{len(subject_ref)}:{subject_ref}:{len(selector)}:{selector}` |
| Selectors | `role:<registered-role-ref>` or `faction:<registered-faction-ref>`; role grants do not imply faction grants and vice versa |
| Payload | `organization_ref`, `subject_ref`, `selector`, `qualification_state` (`granted`, `revoked`, `unknown`), `effective_from_tick`, optional half-open `effective_to_tick`, `supersedes_event_id`, `recorded_at_tick`, `source_stream_id`, `source_revision` |
| Authority | `OrganizationQualificationAuthority.record` is the only writer; this matches the project-owner decision that Organization authority explicitly issues qualification |
| History query | `qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)` validates the full stream, receipts, event time, contiguous revision, and predecessor chain |

The result carries `status` (`allowed`, `denied`, `unknown`), the matched event's source stream/revision/event id, and `validated_stream_revision` for the current full stream. `effective_from_tick` is inclusive and `effective_to_tick` is exclusive. A grant recorded before its effective tick remains unknown before that tick. A revoke recorded ahead of its effective tick preserves the prior grant until the revoke's effective tick. At or after expiration, a known grant is denied. An explicit `unknown` state remains unknown. Missing, malformed, gap/corrupt, or unreceipted history and `as_of_tick > authoritative_tick` return `unknown`.

For B's Morale reader, apply this mapping before reading the Morale target FactType:

| Qualification result | Morale read result | Required error code |
|---|---|---|
| `allowed` | Continue to the target FactType's own registered reader and selector contract | none |
| `denied` | Reject the read without returning a partial projection | `read_as_qualification_denied` |
| `unknown` | Fail closed without returning a partial projection | `read_as_qualification_unknown` |

Those two `read_as_qualification_*` codes are the B-facing wrapper contract. They are not currently emitted by `GameplayReadAs` or `qualification_at`. `qualification_at` returns an `unknown` view without an error code, including for malformed query IDs. Its read path does not append events. The current `GameplayReadAs` codes remain `read_as_input_invalid`, `read_as_fact_type_unknown`, `read_as_visibility_model_unavailable`, `read_as_visibility_forbidden`, `read_as_fact_type_reader_unavailable`, `read_as_qualification_unavailable`, `read_as_fact_type_mapping_invalid`, and `read_as_scope_invalid`.

### Historical selector test vectors

Use the exact current fixture refs `organization:county@1`, `character:guard-1`, and `role:garrison@1` unless the Morale pack provides a different registered selector. Required vectors are:

| Vector | Expected result |
|---|---|
| Grant `[10,30)`, query at 10 / 29 / 30 | allowed / allowed / denied |
| Grant effective at 10, authoritative tick 9; then authoritative tick 10 | unknown / allowed |
| Role grant exists, query same subject and organization for another role | unknown; no inherited role |
| Role grant exists, query faction selector with no faction grant | unknown; no inherited faction |
| Explicit faction grant is recorded in its own stream | faction selector allowed; role stream unchanged |
| Revoke effective at 20 and recorded at 15, query at 19 / 20 | allowed / denied |
| Missing grant, explicit unknown, malformed org ref, corrupt receipt/revision/predecessor | unknown; no partial read and no store mutation |
| Durable close/reopen after grant then revoke | historical result remains allowed before 20 and denied at/after 20 |
| Checkpoint plus tail containing revoke, then reopen | full replay and checkpoint-tail projection state/revision vector agree; `qualification_at` still returns the historical values |

The last vector proves the Organization event stream can be rebuilt and queried after generic checkpoint-plus-tail replay. It does not prove a Morale checkpoint participant exists or that Morale output is included in that checkpoint. B must combine the qualification query with its own target FactType writer and checkpoint/replay participant tests.

### Registry, session, and clock wiring

- `GameplayReadAs` accepts `principal`, `scope`, `as_of_tick`, `fact_types`, an `InformationAuthority`, and a loaded `FactTypeRegistry`. It validates each requested declaration against the registry and `fact_types_for_event(event_type, 1)` before invoking a reader.
- Load the Information pack through `load_pack` with `owner_domains={"Information": "information"}`. Organization qualification's event schema is registered in `event_schema_registry.py` by `create_stormnight_event_schema_registry()`; that registration does not create an Organization qualification FactType.
- No production call to `GameplayReadAs` or `.read_as(...)` was found in `backend/app` by the recorded `rg` and AST scan. No GameplayReadAs construction is wired to the authenticated session principal or authoritative clock. The `principal` must come from session binding, never the request payload. The same authoritative driver tick must bound `as_of_tick` and be passed as `authoritative_tick` to `qualification_at`.
- A's versioned pack declares `fact:unit:garrison-east:morale` in `packs/county_siege_morale_presence_1_0_2/fact_types/morale.yaml`. It identifies Morale as Owner, uses a distribution Pool and `entity_ref` identity, declares faction visibility with `faction:zhaoling-garrison`, and names `gameplay.pool@1` as the EventSchema reference. This is static declaration evidence. The B reader still needs an explicit query scope, a trusted mapping from the target to the Organization reference and faction selector, and a verified mapping to the concrete persisted Pool event types and revisions. `GameplayReadAs` currently dispatches only the two Information FactTypes.

## Verification and evidence levels

The A input selection command is:

```powershell
& F:\codex-temp\paralls-g0-py312\Scripts\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo F:\codex-temp\a-pool-foundation-20261204 `
  --selection docs/verification/selection/m2-2-read-as-inputs.json `
  --output F:\paralls-verification\thread-a\m2-2-read-as-20261205-01\selection-compare
```

Result: `selected=19 problems=0 improvements=0`. Direct focused run: `19 passed, 2 warnings`. Raw output and collect listing are under `F:\paralls-verification\thread-a\m2-2-read-as-20261205-01\`. `app.__file__` was `F:\codex-temp\a-pool-foundation-20261204\backend\app\__init__.py`, Python was `3.12.2`, and SQLite was `3.43.1` from the environment recorded with M1-2.

| Claim | Evidence level |
|---|---|
| Information FactType and recipient-private behavior | Verified by the 5 Information nodes in the input selection |
| Organization qualification grant/revoke/expiry, selector isolation, durable reopen, checkpoint-tail, and revision behavior | Verified by the 13 Organization nodes in the input selection |
| Pool initialization event time and idempotency input | Verified by the selected Pool node |
| Production GameplayReadAs caller and session/clock wiring | Static-only; AST/rg found no production caller |
| Morale target FactType, reader, production session route, and combined Morale checkpoint-tail | Not verified; requires B's target FactType/reader and production integration |

## Decision and remaining work

Do not route Organization qualification through the current Information-only `GameplayReadAs`, and do not infer a visibility or audience policy from the event's `project` visibility. Morale's owner writer can consume `qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)` as a trusted domain input once the required commits are on the shared baseline.

M2-2 remains **in progress**. The Information reader foundation exists and is focused-tested. General production `read_as` remains unverified because there is no migrated domain consumer wired to it, and the Organization qualification input has no corresponding FactType declaration. Adding a reader contract requires that domain's authoritative FactType and audience policy from its owner. No session-bound production route or authoritative-clock assembly for `GameplayReadAs` was found.

The A input contract and its source tests are delivered, while general production `read_as` remains in progress. This does not establish U7 or complete M2-2.
