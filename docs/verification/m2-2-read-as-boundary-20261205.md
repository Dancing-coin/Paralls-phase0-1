# M2-2 `read_as` input contract and boundary audit

## Current A-owned implementation

`GameplayReadAs.read_as(principal, scope, as_of_tick, fact_types)` is implemented in `backend/app/gameplay/read_as.py`. Its only supported FactTypes are the two Information report/knowledge types in `_INFORMATION_READS`. It verifies the registry declaration, Information ownership, recipient-private visibility, `recipient_of(subject)` learnability, and the event-to-FactType mapping before calling the recipient-filtered Information readers.

The Information reader test is in `backend/tests/test_siege_information_runtime.py`. The final A input selection contains 19 tests and is registered at `docs/verification/selection/m2-2-read-as-inputs.json`; its result is `selected=19 problems=0 improvements=0`. This verifies A's Information and Organization inputs, not a Morale reader implementation.

## Input-only baseline static call-site findings

These findings describe the input-only baseline before the session adapter unit. The implemented production caller and its current rg/AST evidence are recorded under Information production session adapter below.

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
- At the input-only baseline before the session adapter unit, no production call to `GameplayReadAs` or `.read_as(...)` was found in `backend/app` by the recorded `rg` and AST scan. That baseline had no GameplayReadAs construction wired to the authenticated session or authoritative clock. The session adapter unit below supersedes this baseline finding for Information. The `principal` must come from session binding, never the request payload. The same authoritative driver tick must bound `as_of_tick` and be passed as `authoritative_tick` to `qualification_at`.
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
| Production GameplayReadAs caller and session/clock wiring | Input-only baseline found no caller; superseded by the session adapter unit below |
| Morale target declaration and input mapping | Source declaration checked and executable input probe verified below |
| Morale reader, Morale production dispatch, and combined Morale checkpoint-tail | Not implemented by the input delivery; B owns the domain reader, A owns production assembly |

## Decision and remaining work

Do not route Organization qualification through the current Information-only `GameplayReadAs`, and do not infer a visibility or audience policy from the event's `project` visibility. Morale's owner writer can consume `qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)` as a trusted domain input once the required commits are on the shared baseline.

M2-2 remains **in progress**. The Information reader foundation exists and is focused-tested. Organization qualification supplies the authorization input for the existing Morale FactType. Its own events need no subject-facing FactType declaration for this use. The input-only baseline lacked a session-bound production route and authoritative-clock assembly. The session adapter unit below adds Information assembly. B implements the Morale domain reader against the mapping below. A remains responsible for the shared reader boundary and production session/clock assembly.

The A input contract and its source tests are delivered, while general production `read_as` remains in progress. This does not establish U7 or complete M2-2.

## Concrete Morale mapping delivered to B

The next candidate is `fact:unit:garrison-east:morale`. Use the following exact binding for this versioned content. Query scope is a new reader contract in this delivery, with `{"fact_type_ref": "fact:unit:garrison-east:morale"}` as its complete key set. The caller selects a target fact. Organization and selector come from the trusted content binding. The subject is the authenticated character. The role used to compute the garrison roster does not grant permission to read the faction-visible result.

| Binding | Source and required value |
|---|---|
| FactType / Owner | `fact_types/morale.yaml`, `fact:unit:garrison-east:morale` / `Morale` |
| Organization | `models/morale_resolvers.yaml`, `morale_refold@1.params.organization_ref`, `organization:garrison:east@1` |
| Writer roster role | Same model, `role_ref=role:garrison-defender@1` |
| Reader selector | Fact visibility `learnable_by[0]=faction:zhaoling-garrison`; pass the exact string to `qualification_at` |
| Subject | Session-bound character identity, supplied by A production assembly; request payload cannot override it |
| Event stream | Exact FactType ref `fact:unit:garrison-east:morale`; payload `fact_type` must agree |
| Source revision | Persisted Pool event `stream_revision`, never the Organization qualification revision |
| Qualification revision | Preserve `source_stream_revision` and `validated_stream_revision` separately from the Pool revision |
| EventSchema | `gameplay.pool@1` resolves through `resolve_event_schema_ref` to initialized, adjusted, reserved, released, consumed, bound_changed, threshold_crossed under `gameplay.pool.*`, all `schema_version=1` |
| Writer | `MoraleRefoldAuthority.initialize` / `refold_after_casualty`, principal `actor_gameplay.morale_domain` |

The input probe is [m2-2-morale-input-probe-20261205.py](m2-2-morale-input-probe-20261205.py). It reads the real declaration and resolver, requires all seven schemas from the production factory, initializes through `MoraleRefoldAuthority` with `event_time=10`, and grants the exact faction selector through `OrganizationQualificationAuthority`. After durable reopen it checks seven qualification vectors, the unchanged store snapshot during reads, and the Morale Pool value/revision. It uses a temporary database, removed at exit.

```powershell
$env:PYTHONPATH = 'F:\codex-temp\a-pool-foundation-20261204\backend'
$env:TEMP = 'F:\ptm2map1'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
& F:\codex-temp\paralls-g0-py312\Scripts\python.exe docs/verification/m2-2-morale-input-probe-20261205.py
```

Observed output at parent `900b6b01d6a093fcbf37b8e03891a93f3e2af6b3` with this verification script added, runtime unchanged, Python 3.12.2 / SQLite 3.43.1, import from this A worktree:

```text
schema_keys=7 qualification_vectors=7 durable_reopen=verified read_only=verified
morale_reader=not_run session_clock=not_run combined_checkpoint_tail=not_run
selected=19 problems=0 improvements=0
```

Raw evidence is `F:/paralls-verification/thread-a/m2-2-morale-mapping-20261205-01/{environment.txt,input-probe.txt,selection-console.txt,selection/}`. The selection command is the earlier `compare_selection.py` command with this run's `selection` output directory. The probe verifies writer inputs and source declarations. It does not load the complete inherited rule pack or exercise the subject-facing reader.

### Reader acceptance vectors for B

Use grant `[10,30)` for `character:guard-1` and the exact faction selector above. A query at 9 is unknown, at 10 and 29 allowed, at 30 denied. Another character, another faction, and the roster role without a separate faction grant remain unknown. All seven input vectors are executed by the probe. Existing selection tests cover explicit revocation, unknown state and Organization checkpoint-tail replay.

B's reader must additionally verify the Pool event and committed writer receipt at the requested historical position, replay the complete applicable Pool prefix, and retain its source revision. Missing event time or unavailable source/receipt history yields unknown, with no partial projection. An authorization denial or unknown state uses the wrapper error codes specified above. The generic Pool projector is a trusted reconstruction input and does not authorize a subject. B must test historical Pool changes, mixed-fact rejection without partial output, revoked/expired qualification, durable reopen, and combined qualification + Morale checkpoint-tail. These reader behaviors remain unverified here. A must bind the same authoritative tick and authenticated subject when assembling the production reader call.

### Current and planned boundaries

```mermaid
flowchart LR
  O[Organization authority - implemented] --> Q[Qualification stream - implemented]
  M[Morale authority - implemented] --> P[Pool stream - implemented]
  Q --> R[Morale reader - planned B]
  P --> R
  S[Session and clock - Information implemented A; Morale pending] --> R
  R --> G[GameplayReadAs shared dispatch - extension planned A/B]
```

```mermaid
sequenceDiagram
  participant A as A session assembly - Morale integration planned
  participant B as B Morale reader - planned
  participant Q as qualification_at - implemented
  participant P as Pool reconstruction - implemented
  A->>B: Bound subject, exact scope, as_of_tick, authoritative_tick
  B->>Q: Trusted organization and faction selector
  Q-->>B: allowed / denied / unknown with revisions
  alt allowed
    B->>P: Validated committed historical prefix
    P-->>B: Value and Pool source revision
    B-->>A: Scoped fact
  else denied or unknown
    B-->>A: Explicit error with no partial projection
  end
```

```mermaid
flowchart TD
  C[Versioned content - implemented] --> T[Trusted target to organization / selector binding]
  U[Untrusted request scope] --> V[Exact target validation - reader planned]
  T --> V
  V --> H[Historical qualification gate - reader integration planned]
  E[Committed Organization history - implemented] --> H
  H --> F[Historical Pool prefix - reconstruction implemented]
  W[Committed Morale events - implemented] --> F
  F --> X[Subject-visible scoped result - planned]
```

### Unit DoD status for this input delivery

| Item | Status |
|---|---|
| U1 Owner declaration | Static; existing Morale Native declaration, no classification change |
| U2 FactTypes and visibility | Static declaration checked; exact faction input exercised |
| U3 schema / P-3 | Seven production schema keys required successfully; no new events; graph assertion not rerun by the probe |
| U4 shared mechanisms | Static existing Pool and authority call paths; no runtime change in this delivery |
| U5 R1/R2/R3 | Not evaluated as a domain migration; input durable reopen verified separately |
| U6 reader inventory | Source inventory above and input-specific probe supplied; domain reader and uncovered production caller remain explicit |
| U7 subject reads | Domain reader and production assembly not implemented by this delivery |
| U8 content / Resolver | Declaration and resolver parameters checked; full inherited pack load unverified in this probe |
| U9 probe / baseline | Input probe and 19-node selection verified; full domain probe and full regression not run in this delivery |
| U10 evidence scope | Changed verification source and documents listed in daily; evidence levels and raw paths recorded here |
| U11 selection | Existing 19-node A input selection rerun with zero differences; probe command supplied separately |

## A session and clock adapter implementation plan

Authorized under the continuing A task. Add a strict request model and session service, validating granted actor, current binding and server world clock before invoking the existing reader. Assemble the registered Information pack and production EventStore in main.py and add one request/result envelope route. Test successful recipient reads, cross-actor denial, binding revocation/expiry/epoch changes, unavailable/future clock, untrusted principal fields, private nonrecipient results and zero writes. Register the selection, run focused tests and regression selections, then the shared-runtime full suite. No persisted payload changes. The diagrams above describe the authority boundaries; the session adapter is the A-owned session/clock step in that flow. Morale dispatch awaits B's domain reader.

## Information production session adapter

Implemented against working-tree baseline `40511436ada4fb1cd74b2c3f2095ac0dce1ebbc4`. The unit adds `backend/app/services/gameplay_read_as_session_service.py`, its focused tests and registered selection, and assembles the service in `backend/app/main.py`.

The existing `/ws` envelope dispatcher accepts `gameplay_read_as_request`. Payload fields are `actor_ref`, `scope`, `as_of_tick` and nonempty `fact_types`. The request model forbids extra fields and requires an integer tick greater than or equal to zero. Both the presented binding and current server binding must be active, agree on session/principal/epoch, have unexpired leases at server-observed request time, and grant the requested character. The selected character becomes the reader principal. `_session_world_clock_tick` supplies the authoritative clock. The existing Information reader retains recipient filtering and historical report/delivery checks.

| Condition | Response |
|---|---|
| Missing session binding | Rejected ack, `websocket_session_required` |
| Missing current binding, inactive binding, identity/epoch mismatch or expired lease | Rejected ack, `websocket_session_renewal_required` |
| Character absent from either grant | Rejected ack, `read_as_actor_unauthorized` |
| Authoritative clock unavailable | Rejected ack, `read_as_clock_unavailable` |
| Requested tick exceeds authoritative tick | Rejected ack, `read_as_future_tick` |
| Invalid request or authority fields supplied by client | Rejected ack, existing `invalid_payload:<validation-type>` convention |
| Valid recipient read | Accepted ack followed by `gameplay_read_as_projection` |
| Granted character without recipient entitlement | Existing Information reader returns an empty facts tuple |

All tested accepted and rejected reads preserve the EventStore snapshot. This unit changes no persistent event or schema. Current production dispatch supports `fact:information:siege:report` and `fact:information:siege:report_knowledge`. Morale reader extension and combined qualification replay remain pending B delivery.

### Implemented architecture

```mermaid
flowchart LR
  WS[Existing WebSocket dispatcher - implemented] --> S[GameplayReadAsSessionService - implemented A]
  B[Backend session authority - implemented] --> S
  C[Server world clock - existing provider] --> S
  S --> R[GameplayReadAs Information reader - implemented]
  P[Registered Information pack - implemented] --> R
  E[Production EventStore - existing authority] --> R
  R --> O[Recipient-private projection - implemented]
  M[Morale reader - pending B] -.-> R
```

### Implemented interaction

```mermaid
sequenceDiagram
  participant Client
  participant WS as Existing /ws dispatcher
  participant Service as Session adapter
  participant Authority as Session authority and world clock
  participant Reader as Information reader
  Client->>WS: gameplay_read_as_request
  WS->>Service: Validated request and server-observed context
  Service->>Authority: Resolve current binding and authoritative tick
  Authority-->>Service: Binding and tick or unavailable
  alt Authorized session, granted actor and admitted tick
    Service->>Reader: Granted character, scope, historical tick, FactTypes
    Reader-->>Service: Recipient-filtered scoped projection
    Service-->>WS: Projection
    WS-->>Client: Accepted ack and gameplay_read_as_projection
  else Rejected admission
    Service-->>WS: Explicit error
    WS-->>Client: Rejected ack
  end
```

### Implemented data flow

```mermaid
flowchart TD
  I[Untrusted actor / scope / tick / FactTypes] --> V[Strict request validation]
  V --> G[Both backend grants and current binding checked]
  A[Trusted session identity / epoch / leases] --> G
  G --> T[Historical tick admission]
  C[Trusted server clock] --> T
  T --> R[Recipient and committed-history filtering]
  E[Committed Information / delivery history] --> R
  R --> O[Read-only scoped projection]
  X[Morale qualification + Pool reconstruction - pending B] -.-> R
```

### Focused evidence and coverage

Raw evidence root is `F:/paralls-verification/thread-a/m2-2-session-20261205-01/`. Python is 3.12.2, SQLite is 3.43.1, and `app.__file__` is in this A worktree. TEMP/TMP/TMPDIR use `F:/ptrda1`.

The focused command below returned `60 passed, 6 warnings` in 3.98 seconds, recorded in `focused.txt`. The new session module contains 21 nodes, captured independently in `session-baseline/` and registered in `selection/m2-2-read-as-session.json`.

```powershell
$env:PYTHONPATH = 'F:\codex-temp\a-pool-foundation-20261204\backend'
$env:TEMP = 'F:\ptrda1'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
& F:\codex-temp\paralls-g0-py312\Scripts\python.exe -c "import app; print(app.__file__)"
& F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest backend/tests/test_gameplay_read_as_session_service.py backend/tests/test_siege_information_runtime.py backend/tests/test_websocket_connection_context.py backend/tests/test_gameplay_mirror_session_access_service.py -q
```

The TestClient test exercises the actual ASGI `/ws` route with backend-issued enrollment, private read and rejected cross-character/future requests. It supplies a controlled trusted clock. A running external backend, real live clock progression and visible Unreal/Godot scene were not exercised. Production assembly is source-wired and covered by in-process transport tests.

Static reader inventory is recorded in `read-call-sites.txt`, `reader-boundaries.txt` and `reader-ast.json`. AST finds production construction in main.py and the adapter's `self._reader.read_as` call. A separate read-only review found no actionable issue in the main route, service and tests. That review ran no tests.

### Session adapter unit DoD

| Item | Evidence level and remaining work |
|---|---|
| U1 Owner | Static, existing Information Owner reused; this unit declares no Owner |
| U2 FactTypes | Existing two private FactTypes loaded through the real pack loader; focused integration verified |
| U3 EventSchema / P-3 | No new persistent events; existing registry mappings exercised by report publication and reader tests |
| U4 shared mechanisms | Session binding, existing clock provider and existing reader reused; adapter integration verified |
| U5 R1/R2/R3 | This unit writes no events; domain recovery guarantees remain with existing domain tests, no new adapter checkpoint participant |
| U6 reader inventory | Static rg/AST evidence plus exercised production dispatcher and `/ws` call path |
| U7 subject reads | Information private read and session admission verified with controlled clock; general U7 and Morale reader unfinished |
| U8 content / Resolver | Existing Information pack loaded; no new pack or Resolver |
| U9 probe / regression | Focused 60 tests and eleven selections verified; full result recorded separately below |
| U10 evidence | Working-tree baseline, commands, raw paths, source scope and gaps recorded |
| U11 selection | 21-node session selection registered and independently rerun |

The eleven selections contain 1,290 selection entries with overlap. Every group returned `problems=0 improvements=0`.

| Selection | selected |
|---|---|
| equipment | 87 |
| inventory | 56 |
| modifier | 12 |
| ownership | 24 |
| shared-replay | 990 |
| holdings | 11 |
| life_state | 12 |
| m2-2-organization-qualification | 33 |
| m2-2-read-as-inputs | 19 |
| m2-2-read-as-session | 21 |
| pool | 25 |

Each invocation uses `F:/codex-temp/paralls-g0-py312/Scripts/python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py --repo . --selection <selection.json> --output <evidence-root>/selection-<name>`. Frozen selections come from `absorb-main-3bf3418e/`, all registered unit selections from `selection/`. Raw console output is in `<name>-console.txt` and per-batch runner evidence is in the corresponding selection directory.

Uncovered paths include the real external transport/deployment, live server clock progression, visible scene, Morale dispatch, combined Morale checkpoint-tail, Presence historical reader and full FactType-wide visibility. Harness `--profile all` has not been run for this scoped unit. The backend full result below is separate from harness acceptance.

### Combined working-tree backend full result

The serial full command was `F:/codex-temp/paralls-g0-py312/Scripts/python.exe docs/verification/g0-939c6746/run_baseline.py --repo . --output F:/paralls-verification/thread-a/m2-2-session-20261205-01/full --freeze`, with the same PYTHONPATH/import check and F-drive temporary environment as above. It collected 10,573 nodes and returned `24 failed, 10545 passed, 2 skipped, 2 xfailed, 239 warnings in 1347.45s`, exit 1. Collection errors were zero and `source_unchanged=true`. This is combined working-tree evidence at parent `40511436`; the resulting commit identity is recorded in daily/handoff after commit.

The 24 `(test_name, phase, error_type)` signatures exactly match the earlier Holdings full result at `F:/paralls-verification/thread-a/m1-2-holdings-20261205-04/backend-full/results.json`. Both new and removed signature sets are empty. Raw comparison is `failure-comparison.json`; the complete current result, environment/source hashes and raw output are in `full/` and `full-console.txt`. The full suite remains failed. No failure contract was changed in this unit.

Comparing the two full-run application source-hash maps identifies only main.py and the new session service as different. The scoped eight-file secret scan found zero matches, with the P-1 hash/public-status columns retained in `secret-scan.json`. `git diff --check` and `.harness` status checks were clean apart from Git line-ending notices for Markdown.

### Commit identity and cleanup

Implementation and evidence commit is `6da75d8fdd53b449a15e7bdd482729c0ae7c7e8c`. Its session selection was rerun after commit and returned `selected=21 problems=0 improvements=0`, with the same interpreter/import assertions. Raw evidence is `committed-session-console.txt` and `committed-session/`. The full result above remains the precommit working-tree run.

The current unit's temporary root `F:/ptrda1` was checked before cleanup. Automatic tool policy rejected the PowerShell recursive removal with `blocked by policy`; cleanup was not performed. The directory remains. No alternate deletion mechanism was attempted. Exported evidence remains at the evidence root above.

## 2026-12-05 continuation: trusted session clock and Morale reader boundary

- Current A commits are `7aab1005` (Morale reader integration) and `3b09c019` (session service forwards trusted `authoritative_tick` to the reader). The latter is a focused compatibility fix and does not change persistent event schemas.
- Environment verified with `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`: Python `3.12.2`, SQLite `3.43.1`, and `app.__file__ = F:\codex-temp\a-pool-foundation-20261204\backend\app\__init__.py`.
- Focused session route test: `python -m pytest backend/tests/test_gameplay_read_as_session_service.py -q` returned `21 passed, 6 warnings`.
- Registered frozen selection `docs/verification/selection/m2-2-read-as-session.json` returned `selected=21 problems=0 improvements=0`. Raw output is `F:\paralls-verification\thread-a\m2-2-session-20261205-02\selection-m2-2-read-as-session`.
- Morale reader collection remains blocked by an absent A-branch dependency. `python -m pytest backend/tests/test_morale_read_as.py -q` fails during collection with `ModuleNotFoundError: No module named 'app.gameplay.m6_5_siege_runtime'`. The missing module is part of the M6-5 siege/facility dependency closure. No temporary restoration was committed.
- This evidence therefore distinguishes the session trusted-clock forwarding as **已验证**, Morale reader wiring as **已接入但未验证**, and the Morale executable test as **阻塞**. It does not establish U7 completion, Morale checkpoint + tail replay, Presence, production Gate values, or the full siege flow.
- No full backend run was performed in this continuation. Existing full-suite evidence remains `10545 passed, 24 failed, 2 skipped, 2 xfailed` with unchanged baseline signatures. This is not reported as a pass.

### Current U1-U11 status for this continuation

| Item | Status |
|---|---|
| U1 Owner | Static, existing Morale declaration reused |
| U2 FactType / visibility | Static mapping previously recorded, reader collection blocked |
| U3 EventSchema / P-3 | Static, no new persistent schema in `3b09c019` |
| U4 shared mechanisms | Session binding and trusted clock forwarding verified by 21 focused tests |
| U5 replay | Not verified for Morale |
| U6 reader inventory | Static rg/AST evidence already recorded |
| U7 subject reads | Information path verified, Morale path blocked at collection |
| U8 content / Resolver | Static existing mapping, full M6-5 pack load not verified |
| U9 probe / regression | Session selection verified, Morale selection not executable |
| U10 evidence | This continuation and raw paths recorded |
| U11 selection | `m2-2-read-as-session.json` verified 21/0/0 |
