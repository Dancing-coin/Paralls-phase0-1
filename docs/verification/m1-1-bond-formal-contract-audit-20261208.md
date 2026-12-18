# M1-1 Bond formal-contract audit

## Scope and source

- A branch source: `b4b7b6f15c6590e192ba76281a22e8ae198cc6d3`.
- Formal references were read from the read-only Paralls-docs repository: Bond primitive and EventSchema specifications, FactType definition and full schema, Owner definition and cross-fact invariants, and the 2026-11-22 migration plan.
- Current A checkout: `F:/codex-temp/paralls-v2-thread-a-bond-20261121-independent`, branch `thread-a/ownership-bond-followup-20261121`.
- Environment preflight reported Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` at `F:/codex-temp/paralls-v2-thread-a-bond-20261121-independent/backend/app/__init__.py`.
- This is a static contract audit. No pytest, selection, full-backend, or Harness run was performed for this documentation-only audit.
- Raw `rg` and formal-source output is at `F:/paralls-verification/thread-a/m11-bond-contract-audit-b4b7-20261208-01/static-audit.log`.
- P-1 scanned the four staged documentation files across five credential-pattern families: `patterns_scanned=5 credential_pattern_hits=0`. Raw output is at `F:/paralls-verification/thread-a/m11-bond-contract-audit-b4b7-20261208-01/p1-scan.log`.

## Current implementation evidence

`backend/app/gameplay/ownership_runtime.py` declares all five Bond event types and replays grant, revoke, transfer, expiry, and supersede events in `OwnershipProjector`. The authority service checks source-event existence, term bounds, competing active keys, and expected Ownership revision before appending. Bond event writes use the `OwnerCommitBuilder` path. They remain in the shared `gameplay:ownership` event stream.

The immutable attribute allowlist is enforced by grant and supersede writers through `_bond_attributes(..., enforce_schema_keys=True)`. Replay calls `_bond_attributes` without that flag. This preserves readability of already-persisted payloads while new writes follow the formal closed key sets. The formal rule-pack requirement to reject unknown attributes at registration is not a reason to relax the writer allowlist.

`backend/app/gameplay/ownership_event_schema.py` registers the existing event names and version 1 in the production EventSchema factory. It does not describe or validate payload fields. The current schema registration therefore does not establish the formal field-level Bond EventSchema contract.

Direct Bond projection consumers include `credential_runtime.py`, `credential_reference_chain.py`, `land_right_runtime.py`, `adventure_basic_reference.py`, `adventure_basic_closure.py`, `gift_runtime.py`, `fixed_offer_purchase.py`, and the temporal expiry consumer. The credential Resolver declares `ownership.bonds@1` as an input and constructs it from `OwnershipProjector`. No current Ownership Bond FactType or Bond production rule package is present under `packs/`.

## Formal-to-code alignment

| Contract | Current evidence | Status |
|---|---|---|
| Five Bond kinds and directional subject/target | `ownership_runtime.py` validates five types and projects subject and target separately | Bounded runtime coverage exists in prior M1-1 evidence |
| Scope and term | Grant persists `scope` and nullable `term_expires_at`; expiry appends an event at a confirmed world tick | Bounded runtime coverage exists; no Bond FactType scope identity/revision mapping is declared |
| Source event traceability | Grant, transfer, and supersede paths require a stored `source_event_ref` | Bounded runtime coverage exists |
| No conflicting active `(type, subject, target, scope)` | Grant, transfer, and supersede check the projected active key before append | Bounded runtime coverage exists |
| Immutable, closed attributes | New grant and supersede writes enforce the per-type allowlist; replay remains permissive for historical payload readability | Write path aligns; historical payloads have not been inventoried here |
| Revoke/expire/supersede preserve history | Lifecycle events are appended and projected from event history | Bounded replay coverage exists |
| Event payload schema | Grant, revoke, expiry, and supersede payloads broadly match the formal field set. Transfer currently writes fields `{bond_ref, previous_subject, new_subject}` and a separate new `bond.granted` event in the same transaction. Formal EventSchema lists `new_bond_ref` on the transfer event itself. | Transaction-level effect is represented, but the persisted transfer event payload differs from the formal field contract |
| Bond FactType and visibility | No Ownership Bond FactType package or read-as declaration exists. Current Bond events are marked `authority_only`, while generic event reads are not filtered by that field. | Missing; a subject-facing selector cannot be inferred from current event metadata |
| FactType scope and revision stream | Bond writes use shared stream `gameplay:ownership`; existing readers expose `ownership.bonds@1` as a projection alias | Missing mapping between persisted shared-stream revisions and the formal FactType identity/revision contract |

Formal Ownership is `stewarded` and lists `bond` as its primitive. Its cross-fact invariants are `inv_transfer_needs_authority` and `inv_distinct_rights_coexist`. The latter is partially reflected in the multi-type projection and legacy `active_right_by_asset` compatibility view. This audit did not establish a production package that declares the Owner invariants and the Bond FactType together.

## Migration boundary

The existing v1 event names and stored transfer shape have readers in the Ownership projector and downstream consumers. Changing those event names, fields, or semantics would require enumerating and migrating persisted readers. The migration plan says persistent event type, version, or payload changes require separate handling. This audit makes no such change.

A package-only declaration would be incomplete until it identifies how the shared `gameplay:ownership` stream maps to the formal Bond FactType revision model, and supplies a justified `visibility.learnable_by` selector backed by an actual principal-bearing reader. Choosing a global scope or public selector without that evidence would create an unverified contract.

## Conclusion and next action

- Verified in this audit: current source locations, existing writer/projector event usage, downstream reader call sites, the closed write-time attribute check, and the absence of an Ownership Bond package.
- Static-only: interpretation of formal spec alignment and the current shared-stream/projection mapping. No runtime behavior was tested in this audit.
- Still open: a formally valid Bond FactType identity/scope and revision mapping, a subject-facing visibility selector and production `GameplayReadAs` contract, and the transfer event field alignment decision. M1-1 U1/U2/U7/U8 and unit-wide acceptance remain open.
- No additional Organization input is needed from B for Morale. The reported B Morale results remain B-reported evidence and were not rerun from B's source tree in this audit.
- No integration, main, or B ref was modified.

## Correction — transfer payload and specification mismatch

A follow-up source check at A HEAD `0882c8205a062218abb8d9247e5a373f7675eaf3` supersedes the transfer-payload row above. Both production Bond transfer write paths include `new_bond_ref` in the persisted `gameplay.ownership.bond_transferred` payload (`ownership_runtime.py:838-842` and `:909-913`), and the projector requires and consumes that field (`:315-327`). The detailed EventSchema specification also lists `previous_subject`, `new_subject`, and `new_bond_ref` (`02-原语/04-事件schema规格.md:258-262`).

A separate formal inconsistency remains. The high-level primitive summary lists `previous_target` and `new_target` (`02-原语/02-六原语规格.md:227`), while the detailed EventSchema uses subject replacement. The current implementation follows the detailed EventSchema and creates a replacement Bond in the same transaction. Treat the semantic direction as unresolved at the specification level before changing it.

The earlier statement that the current persisted payload omits `new_bond_ref` was incorrect. The remaining implementation gap is the Bond FactType and its independent scope/revision mapping. This correction is static source/spec evidence only. No pytest or selection was run. Raw grep output: `F:/paralls-verification/thread-a/m11-bond-audit-correction-20261208-01/`.

## 2026-12-11 Bond U8 invariant-reference closure probe

Static comparison found a concrete unresolved U8 contract gap. The Bond FactType declares invariant_refs = [ownership_bond_lifecycle@1]. No rule-pack invariant or registry entry with that ID was found. The formal Bond primitive lists built-in invariants B1 through B7, and the formal Ownership cross-fact invariant catalog lists inv_transfer_needs_authority and inv_distinct_rights_coexist. The Owner declaration registers the latter two names, but no executable invariant compiler/registry entry for the Bond lifecycle ref was found in the current code. Current load_pack does not validate invariant_refs, so successful package loading alone does not establish that this rule setting resolves.

The registry source shows Ownership as stewarded with empty resolvers, while the current runtime implements Bond lifecycle writes. The existing Ownership package and writer therefore do not yet show how the formal invariant expressions are compiled and enforced by a generic primitive writer. This is a standard-5 / M5-5 mechanism dependency as well as M1-1 U8 evidence.

Recommendation: leave the current persisted events and package references unchanged until the generic M5-5 invariant resolution contract is implemented. Then bind the Bond FactType to all required B1-B7 primitive invariants and the applicable Ownership invariants, add registration-time rejection for unresolved or incomplete references, and prove writer enforcement against the existing event/replay behavior. Do not treat adding names to YAML as closure while the runtime has no resolving/enforcing path.

Formal sources: six primitive Bond rules in 02-原语/02-六原语规格.md §4; FactType invariant resolution and completeness in 03-事实类型/04-FactType完整schema.md §6; Ownership invariants inv_transfer_needs_authority and inv_distinct_rights_coexist in 04-Owner/02-跨事实不变式.md. Current A code paths statically checked: packs/ownership_bonds/fact_types/bonds.yaml:12; backend/app/gameplay/fact_type_registry.py:74-97; backend/app/gameplay/rule_pack_validator.py:790-856. No code or tests changed in this audit.

## 2026-12-11 M5-5 invariant reference inventory

A read-only YAML inventory of all current Pack files found 11 Pack versions with 19 FactType declarations. The formal primitive invariant completeness requirement is not met by any of the 19 declarations: Bond 1/1, Machine 4/7, Place 3/3, Pool 8/8. There are no Holdings or Process FactType instances in this inventory. Pool Gate declarations omit P2-P5; Morale omits P1-P7; Machine report/LifeState/reference-data declarations omit M1-M5; Place passability declarations omit L1-L5; Bond omits B1-B7.

This means enabling strict completeness validation against every Pack immediately would reject current and historical package versions. The migration must preserve old pack interpretation for replay while new package versions carry complete references and satisfy strict validation. Before implementing a loader mode/version split, inspect the formal pack migration and archive contracts. This is not a reason to weaken the formal requirement or backfill historical YAML in place.

Pack inventory at this checkout: county_siege_facility 1.0.0 and 1.0.1; county_siege_information 1.0.0; county_siege_morale_presence 1.0.0, 1.0.1, 1.0.2 and 1.0.3; credential_reference 1.0.0; life_state 1.0.0; ownership_bonds 1.0.0; reference_data 1.0.0. The YAML inventory was run with D:\\python\\python.exe and PyYAML; no runtime tests were run. Raw inventory was terminal-only and was not saved as a separate artifact.
