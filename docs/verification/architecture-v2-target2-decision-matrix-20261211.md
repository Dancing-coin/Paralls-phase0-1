# Architecture v2 Target Two Decision Matrix

Date: 2026-12-11
Status: accepted design directions with partial implementation in the mixed A worktree

| Area | Proposed next action | Required owner input | Shared boundary | Evidence |
|---|---|---|---|---|
| Machine / LifeState | Versioned `machine.transitioned@2` plus dual-read legacy `life_state_changed@2` | Approve event migration and reader/cutover semantics | LifeState runtime, Pack, EventSchema | `a-machine-first-domain-candidate-audit-20261211.md` |
| Information | Implemented native declaration and three Resolver models in A worktree; composed Information v2 Pack includes ReferenceData v1 | Accepted Resolver IDs and invariants; deployment manifest/hash pins; dataset production route and read contract remain open | FactType registry, Pack composition, M6-5 runtime | `a-information-owner-composed-pack-20261211.md` |
| Presence / Production | Register stewarded native subdomains after invariant contract | Stable Presence invariant and Production state/latch invariant fields | FactType registry, Pack admission | `a-production-presence-invariant-contract-gap-20261211.md` |
| Holdings / Inventory | First production slice is atomic reserve/release/settle | Command route, lot/container FactType/scope/unit, legacy bootstrap and receipt migration | `inventory_runtime.py` and callers | `a-holdings-inventory-first-slice-proposal-20261211.md` |
| Process | Implement scheduler and Pool settlement adapters | Tick namespace/cadence/backlog, exit condition revisions, settlement fields/units | Process/Pool owner adapters | `a-process-scheduler-settlement-contract-proposal-20261211.md` |
| Place | Implement semantic occupancy/movement commits | Place FactType/scope, passability source, path revision, tick and visibility | Place/Presence boundary | `a-place-occupancy-movement-contract-proposal-20261211.md` |
| Qualification checkpoint | Add checkpoint-aware reader after state contract approval | Projection identity/version, state shape, legacy retention/fallback | EventStore checkpoint API | `a-organization-qualification-checkpoint-contract-proposal-20261211.md` |

## Decision update — 2026-12-11

The project lead accepted these design directions. This records decisions only and does not claim implementation:

- **Machine / LifeState:** introduce versioned `machine.transitioned@2` and dual-read the existing `gameplay.character.life_state_changed@2`. Preserve the historical event meaning. The existing Facility `gameplay.machine.transitioned@1` remains a separate compatibility contract.
- **Information:** use `information_report_publication@1`, `information_knowledge_update@1`, and `information_dataset_lifecycle@1`; include ReferenceData in the Information Owner closure. Existing payload and permission semantics remain unchanged.
- **Information dataset command names:** declare `information.register_dataset`, `information.correct_dataset`, and `information.revoke_dataset` in the Pack; retain the existing `reference_data.*` runtime input compatibility.
- **Presence / Production:** define and register the formal cross-FactType invariant contract before activating declarations. No invariant ID or expression was supplied by this decision, so activation still needs that authoritative contract.
- **Holdings:** first slice is atomic transfer/reservation without cross-tick in-transit state. Keep `reservation_ref` and `idempotency_key` as distinct compatibility inputs pending formal scope and receipt migration.
- **Bond reads:** private visibility is uniform, readable only by subject or target. The production WebSocket route is authorized, subject to common-boundary review and verification.
- **LifeState classification:** migrate to the formally stewarded Owner classification.
- **Organization qualification stream:** one collection stream per Organization, scoped by domain-separated SHA-256 of the complete Organization reference, with collection revision for CAS and the legacy revision retaining its old meaning. Use a new canonical stream, cutover marker, and dual-read.
- **EventSchema persistence:** additive compatibility is authorized only when all existing event type/version/digest entries remain unchanged. Persist the expanded registry snapshot on first append under it.

## Implementation gate discovered for Information

The approved Information closure spans two currently separate Packs. `county_siege_information` owns report and recipient-knowledge facts, while `reference_data` owns dataset status. The current `load_pack` compiler validates an Owner declaration against each loaded Pack independently. Activating one Information declaration in either Pack requires its entire declared resolver and command set, and each resolver output must be declared in that same loaded registry. A direct declaration therefore cannot cover the approved three-resolver closure without first defining a composed Pack/registry boundary or changing the compiler's cross-Pack aggregation contract.

Evidence is static in `fact_type_registry.py` declaration validation, `rule_pack_validator.py` owner activation, the two Pack manifests, and `test_owner_declaration_registry.py`. No Information declaration or resolver model was added. Implementation can proceed after a narrow composition design is recorded and tests prove the active Pack registry represents all three Information FactTypes without changing existing event semantics.

### Implementation update — 2026-12-11

The composition gate is implemented in the mixed A worktree. `county_siege_information@2.0.0` pins `reference_data@1.0.0` as parent, activates the Information declaration across all three FactTypes, registers the accepted Resolver models and canonical dataset commands, and is loaded by M6-5 into `InformationAuthority`. Existing ReferenceData event types and direct `reference_data.*` runtime inputs remain supported. The focused suite returned `294 passed, 5 warnings`; the new Owner-closure selection returned `4/0/0`. Evidence and raw output are in `a-information-owner-composed-pack-20261211.md` and its linked F-rooted directory.

This update is mixed-worktree evidence. Production deployment manifest selection and trusted hashes are not available for verification. ReferenceData still lacks a production Gateway/L5 route and a dataset `GameplayReadAs` mapping. Full backend, Harness all, commit/clean-checkout, integration, and M8 remain unverified.

### Implementation update — Machine durable writer and Facility migration

The mixed A worktree now contains a caller-input generic `commit_machine_transition()` with authoritative event time, source-revision pinning, zero-write stale rejection, false-condition no-op and exact receipt replay. Facility Gate writes Machine transitioned v2 through the shared evaluator inside its existing atomic Pool/latch batch. The Gate reader keeps historical v1 `{from,to}` replay and validates v2 evidence against the Pool adjustment. Focused Machine/Facility/EventSchema tests returned `71 passed, 6 warnings`; selections returned Machine `36/0/0`, Facility Presence `112/0/0`, and M6-5 `29/0/0`. Evidence: `a-machine-durable-writer-current-a-20261211.md`.

This is mixed A-worktree evidence. Machine-specific checkpoint-tail reconstruction, LifeState event migration, full backend, Harness all, clean checkout, integration, deployment and M8 remain unverified.

## Immediate implementation order after decisions

1. Owner/FactType/Resolver declarations that have complete contracts.
2. Qualification checkpoint projection and reader.
3. One approved Machine migration domain.
4. Holdings first production slice only after common-boundary authorization.
5. Process scheduler/settlement and Place writer after tick/source contracts.
6. M8 and integration verification after clean-checkout evidence.

No item in this matrix is marked complete solely by a proposal or focused selection. 

## 2026-12-11 Information Owner ruling follow-up

The project lead adopted three stable Information invariant IDs and the canonical `information.*` dataset command names while preserving `reference_data.*` runtime inputs. The A mixed worktree contains the declaration, composed Pack, Resolver/runtime connection, and signed authority ingress. Current focused tests returned `299 passed, 5 warnings`; Information, ReferenceData, and siege Information selections returned `6/0/0`, `20/0/0`, and `28/0/0`. Evidence: `docs/verification/a-information-owner-ruling-followup-20261211.md`.

This closes the previously pending command-name and invariant-ID decisions. The behavior checks remain implemented in typed/domain runtime paths rather than a generic invariant-expression registry. Deployment selection and trusted hashes, real signer provisioning, dataset checkpoint projection, full backend, Harness `all`, clean-checkout/integration verification, and M8 remain open.

## 2026-12-11 M1-6 checkpoint/tail current-state update — H-A-782

The generic Machine state projector now consumes the existing `ProjectionCheckpoint` contract and supports checkpoint + tail replay, durable reopen and fail-closed invalid checkpoint/revision-gap handling. Current A mixed-worktree evidence is focused `236 passed, 6 warnings`, M1-6 `43/0/0`, and frozen shared-replay `990/0/0`; details and raw paths are in `docs/verification/a-machine-checkpoint-tail-current-a-20261211.md`. This does not close target-two standard 3: LifeState event migration, authoritative domain initial-state/stream mapping and production consumer closure remain open. Commit, clean checkout, integration, full backend, Harness all, deployment and M8 remain unverified.

## 2026-12-11 Organization qualification checkpoint-aware reader — H-A-784

The A mixed worktree now includes an Organization-qualification checkpoint projector and automatic checkpoint-tail consumption in `qualification_at()`. The projector preserves arbitrary historical queries and legacy cutover fences, validates exact checkpoint events and current source revisions, and returns `unknown` for invalid checkpoint or tail state. A checkpoint is explicitly created through `create_qualification_checkpoint()` and persisted by its caller. Current focused Organization/Morale/Presence/Place evidence is `116 passed, 1 xfailed, 10 warnings`; qualification selection is `41/0/0`. See `docs/verification/a-organization-qualification-checkpoint-reader-20261211.md`. Production checkpoint scheduling, full U7, Owner/Pack closure, full backend, Harness all, commit/clean-checkout, integration, deployment and M8 remain open.

## 2026-12-12 current-state correction — H-A-811 and H-A-812

This dated correction supersedes earlier statements in the decision matrix that ReferenceData has no production ingress. A currently owns `backend/app/main.py`. The A mixed worktree exposes `/api/v2/information/reference-data-command`; the endpoint verifies the configured authority-signed receipt, calls `ReferenceDataAuthority.submit_signed_command()`, and dispatches the committed `world.reference_data.scoped_projection` outbox. Canonical `information.*` Pack commands and legacy `reference_data.*` runtime inputs remain accepted. Current focused verification returned `59 passed, 6 warnings`; current selections returned ReferenceData `20/0/0` and Information Owner closure `6/0/0`. All are mixed A-worktree results. Evidence is `docs/verification/a-reference-data-signed-production-ingress-20261211.md`; current raw results are `F:/paralls-verification/thread-a/reference-data-current-a-recheck-20261212-01/`.

Dataset status is intentionally private to `role:information_authority`. `ReferenceDataAuthority.view_for()` rejects every reader scope other than `authority`; `FrozenReferenceDatasetInput.validate_against()` uses that authority-only API. Current `GameplayReadAs` maps report and recipient knowledge, not dataset status. No actor-facing dataset reader is authorized or evidenced. This is a read-path classification, not proof of a missing public route. Full consumer closure is still incomplete.

The signed ingress directly invokes the Information Owner writer and dispatches its scoped projection. It does not establish a registered L5 reaction for dataset lifecycle commands. Do not count the direct route as proof of L5 reaction coverage. External deployment signer provisioning, deployed v2 Pack/hash selection, clean checkout, integration, full backend, Harness `all`, and M8 remain unverified.

The M5-5 current audit also found that 20 Pack FactType files contain `invariant_refs`, but the model and loader discard the values. Several do not match stable Owner invariant IDs. See `docs/verification/m5-5-current-a-tip-coverage-and-invariant-cutover-20261212.md` and the H-A-812 clarification. This keeps standard 5 incomplete until references are canonicalized and validated under the approved migration boundary.

## 2026-12-12 M5-5 invariant cutover ruling and first implementation slice — H-A-814

The project lead adopted schema-v2 enforcement of complete primitive built-ins and canonical same-Owner references while preserving schema-v1 interpretation and hashes. The A mixed worktree now implements this versioned validation path and retains the reference IDs on compiled schema-v2 FactTypes. Focused tests returned `249 passed, 2 warnings`; seven M5-5 selections returned `71/0/0`. See `docs/verification/m5-5-schema-v2-invariant-reference-support-20261212.md`.

This resolves the schema/cutover direction, not standard 5. Active Pack FactType canonicalization, package/hash migration, and explicit `pack.migrated` cutover remain unverified. Resolver purity, impact-cycle representation, H7, full M5-5, full backend, clean checkout, integration, deployment and M8 remain open.

## Current-state correction after H-A-815 — 2026-12-12

- **Standard 5:** schema-v2 FactType invariant enforcement now has package-level use in M6-5. Versioned Ownership Bond, ReferenceData, and Information package identities load with canonical invariant sets. The old package identities remain available. An in-memory `pack.migrated` test verifies historical package selection before the event and the new set at/after its sequence.
- **Verification scope:** `377 passed, 6 warnings`; M5-5 selections `71/0/0`. Exact hashes and logs are in `docs/verification/m5-5-active-pack-schema-v2-cutover-20261212.md`. These are mixed A-worktree results.
- **Open:** production deployment pins are not configured in the current environment. No durable-store migration-event reopen or live deployment cutover is established. Facility Production invariant registration, Morale/Presence package migration, the broader M5-5 catalogue, full backend, clean checkout, integration, and M8 remain open.


## 2026-12-12 M5-5 Morale/Presence package migration — H-A-818

The local active M6-5 package set now selects schema-v2 `county_siege_morale_presence@1.0.4`; historical 1.0.3 remains available. Morale declares P1–P7 and the registered `MORALE_D8_NARROW@1`, while Presence declares L1–L5. Current mixed-worktree tests returned `70 passed, 6 warnings`; seven existing M5-5 selections returned `71/0/0`, and the new cutover selection returned `2/0/0`. Details and package hashes are in `m5-5-morale-presence-schema-v2-cutover-20261212.md`.

This does not close standard 5. Facility's Production invariant, other active FactTypes, durable migration-event reopen, deployment pins, Resolver purity, impact-cycle representation, H7 and complete M5-5 remain outstanding. Full backend, clean checkout, integration and M8 remain unverified.


## 2026-12-12 M5-5 LifeState schema-v2 archive slice — H-A-820

Added `life_state@2.0.0` with schema-v2 Machine and registered LifeState invariant references while retaining the v1 archive and historical event mapping. The A mixed-worktree LifeState/package suite returned `28 passed, 2 warnings`; the new selection returned `1/0/0`. Evidence: `m5-5-lifestate-schema-v2-cutover-20261212.md`.

This is package/archive verification only. The package is not selected in production, and no durable-store cutover, deployment hash pin, full backend, clean-checkout, integration or M8 acceptance is claimed.


## 2026-12-12 M5-5 combined selection refresh — H-A-822

Following the Morale/Presence and LifeState schema-v2 package slices, all seven existing M5-5 selections plus both new cutover selections returned `74 selected, 0 problems, 0 improvements` across nine successful invocations. Raw outputs: `F:/paralls-verification/thread-a/m55-combined-final-selections-20261212-01/`. These are A mixed-worktree selections only.

## 2026-12-12 final package-cutover selections — H-A-824

After the LifeState cutover test began asserting the legacy Machine v2 event alias, all nine M5-5 registered selections returned `74 selected, 0 problems, 0 improvements` on the mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. Each command exited `0`. Python `3.12.2` and A-worktree import identity were verified. Raw outputs: `F:/paralls-verification/thread-a/m55-combined-final-selections-rerun-20261212-01/`. This does not establish full backend, Harness all, integration or M8 acceptance.

### Final docs gate — H-A-825

After the final selection evidence, target-two matrices, board, handoff and daily entries were updated, the docs Harness passed all six checks with cleanup passing and exit `0` (run `fe8d511bd6bd47828e0cd81c31727895`). Export: `F:/paralls-verification/thread-a/m55-combined-rerun-docs-f-rooted-20261212-03/`; raw CLI log: `F:/paralls-verification/thread-a/m55-combined-rerun-docs-f-rooted-cli-20261212-03.log`. The Harness runtime temp root was explicitly directed to `F:\t`.

## 2026-12-12 M5-5 Facility partial schema-v2 migration — H-A-827

The active M6-5 composition now selects Morale/Presence 1.0.5 over Facility 1.0.2. Three Facility FactTypes with registered built-ins were migrated; the integrity threshold FactType remains schema v1 pending its canonical Production Owner invariant. Focused tests returned `72 passed, 6 warnings`; all ten M5-5 selections returned `75 selected, 0 problems, 0 improvements`. Full evidence and limitations: `m5-5-facility-partial-schema-v2-cutover-20261212.md`.
