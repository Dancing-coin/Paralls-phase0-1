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
| Morale target declaration and input mapping | Source declaration checked and executable input probe verified below |
| Morale reader, production session route, and combined Morale checkpoint-tail | Not implemented or verified by this delivery; B owns the domain reader, A owns production assembly |

## Decision and remaining work

Do not route Organization qualification through the current Information-only `GameplayReadAs`, and do not infer a visibility or audience policy from the event's `project` visibility. Morale's owner writer can consume `qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)` as a trusted domain input once the required commits are on the shared baseline.

M2-2 remains **in progress**. The Information reader foundation exists and is focused-tested. Organization qualification supplies the authorization input for the existing Morale FactType. Its own events need no subject-facing FactType declaration for this use. No session-bound production route or authoritative-clock assembly for `GameplayReadAs` was found. B implements the Morale domain reader against the mapping below. A remains responsible for the shared reader boundary and production session/clock assembly.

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
  S[Session and clock assembly - planned A] --> R
  R --> G[GameplayReadAs shared dispatch - extension planned A/B]
```

```mermaid
sequenceDiagram
  participant A as A session assembly - planned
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
