# M0-1 Current A registered Owner write traces

- Date: 2026-12-18 (Asia/Shanghai). A branch `thread-a/ownership-bond-followup-20261121`, HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. The inspected source is the current dirty worktree.
- Scope: trace the four built-in `REGISTERED_OWNER_DECLARATIONS` in `fact_type_registry.py` to selected event batches and stream identities where current source makes them explicit. This is a bounded static source trace. It does not establish production reachability, complete event-store coverage, or semantic acceptance of the Owner contracts.
- `REGISTERED_OWNER_IDS` also admits `Presence` and `Production`, but neither has a built-in `REGISTERED_OWNER_DECLARATIONS` entry. Production has a separate `REGISTERED_OWNER_NATIVE_SUBDOMAINS` entry for `facility_impact`, which is not a substitute for a canonical Owner declaration. Presence has no corresponding built-in native-subdomain entry in this registry. The M6-5 Pack-specific Presence and Production joins below remain Pack/runtime-scoped evidence.

| Registered Owner | Declared write surface | Current selected append evidence | Mapping status |
|---|---|---|---|
| Ownership | `fact:ownership:*:bonds` | `OwnershipAuthorityService` in `ownership_runtime.py` builds Bond events such as `gameplay.ownership.bond_granted` and `gameplay.ownership.bond_expired` against `bond_fact_type_id(scope)`, which returns `fact:ownership:s-<scope>:bonds`. The same service also writes title-right events `gameplay.ownership.right_granted` and `gameplay.ownership.right_transferred` to `gameplay:ownership`, with `actor_gameplay.ownership_domain` as principal. | Bond events have a direct stream-pattern match to the declaration. Title-right stream writes are a separate observed legacy surface and need a formal Owner/FactType disposition. The event names in `ownership_event_schema.py` include both Bond and title-right families, so schema registration alone does not resolve that disposition. |
| Morale | `fact:unit:*:morale` | `MoraleRefoldAuthority` delegates initialization and adjustment to `PoolAuthorityService` using `_MORALE_PRINCIPAL = actor_gameplay.morale_domain`. Its projection reads the selected `PoolDefinition.fact_type`, and refold receipts expect `gameplay.pool.adjusted` events. | Current source links the declared fact pattern to Pool-backed streams and Pool event types. The Morale module is an adapter over the shared Pool writer, so a direct-append-only scan of `morale_refold_runtime.py` misses its persisted writer. |
| LifeState | `fact:character:*:lifestate` | `life_state_runtime.py` uses `gameplay:character:life:<actor>` streams and appends schema-v2 `gameplay.machine.transitioned` events for presence admission and confirmed case death. The Machine payload uses `fact:character:*:lifestate`. Legacy `gameplay.character.life_state_changed` events remain accepted before the Machine cutover. | Current Machine writes match the declared fact pattern in payload while using per-actor event streams. Principal identity differs between presence-admission and case-death operations. |
| Information | Report, report-knowledge, and dataset-status facts | `information_runtime.py` appends siege-report publication events to `gameplay:information:report:<recipient>:<report>` and knowledge updates to `gameplay:information:knowledge:<recipient>:<report>`. Their payloads name `fact:information:siege:report` and `fact:information:siege:report_knowledge`. `reference_data_runtime.py` separately writes `gameplay.reference_data.dataset_registered`, `.dataset_corrected`, and `.dataset_revoked` to `gameplay:reference_data:<dataset_ref>` with principal `authority:reference_data`. The Information dataset-status FactType declares schema alias `reference_data_dataset_status_v1`, which the registry resolves to those three v1 event types; the emitted runtime payload does not carry that alias. | All three declaration entries now have a current source writer path. The dataset event-to-FactType relationship is an alias-based schema join validated during Pack loading. The alias resolves all three event types, while the Pack itself does not list each event name inline. The authority-only read/replay route and absence of a `GameplayReadAs` mapping are already recorded in the current board's historical evidence. |

## Consequences for the M0-1 map

- `_PRINCIPAL` strings and registered declarations are insufficient by themselves. Ownership's declaration matches scoped Bond streams, while title rights share an authority service, principal and schema module but persist to a separate stream.
- The direct `append_batch` inventory undercounts writers delegated through helper services. Morale's selected Pool writes are reached through `PoolAuthorityService`.
- FactType payloads, event streams, event types, principals and Owner declaration patterns are separate fields. They should be joined at the selected batch construction, not inferred from same-domain names.
- The dataset writer path is located, but its alias-based Pack join and formal Owner contract closure remain separate questions. The title-right legacy stream remains an explicit M0-1 disposition question. No canonical migration decision is implied by this report.

## Source pointers

- `backend/app/gameplay/fact_type_registry.py:111-184` — built-in Owner declaration values.
- `backend/app/gameplay/ownership_runtime.py:37-42`, `652-750`, `1137-1195`, `1510-1540` — scoped Bond FactType construction, selected Bond events, temporal expiry, and generic title-right append.
- `backend/app/gameplay/ownership_event_schema.py:9-30` — registered title-right and Bond event families.
- `backend/app/gameplay/morale_refold_runtime.py:47-99`, `101-223`, `227-235` — Pool adapter, refold selection and projection.
- `backend/app/gameplay/life_state_runtime.py:18-30`, `43-90`, `358-369`, `485-498` — principal aliases, stream shape, payload FactType, and append batches.
- `backend/app/gameplay/information_runtime.py:23-30`, `154-156`, `255-288`, `568-580`, `707-740` — Information FactTypes, stream constructors and selected append batches.
- `backend/app/gameplay/reference_data_runtime.py:108-170`, `233-270`, `300-322` — signed command entry, dataset stream constructor, selected lifecycle writer and projection/replay event use.
- `backend/app/gameplay/event_schema_registry.py:309-317` and `backend/app/gameplay/reference_data_event_schema.py:1-14` — registered alias FactType binding and explicit ReferenceData event schemas.

Static-only current-source review. No runtime or test source changed, and no tests ran during source inspection.

## Current title-right producer boundary

The current full `backend/app` search distinguishes these writers of the registered `gameplay.ownership.right_granted` or `gameplay.ownership.right_transferred` events on `gameplay:ownership`:

| Writer path | Event construction and commit path | Current source evidence |
|---|---|---|
| `OwnershipAuthorityService` | `grant_initial_title`, `transfer_title`, `grant_right`, `transfer_right`, and the municipal certificate operation construct Owner events. The generic helper uses `OwnerCommitBuilder`; the certificate path uses an `EventStoreSettlementPlan`. | `ownership_runtime.py:469-651`, `1330-1420`, `1500-1530` |
| `GiftAuthorityService.gift_asset` | Includes `right_transferred` directly in a four-event inventory/commerce batch under the Gift principal. It does not obtain an Ownership fragment at this append site. | `gift_runtime.py:75-80`, `135-165` |
| `FixedOfferAuthorityService.purchase` | Includes `right_transferred` directly in a multi-event economy/inventory/commerce batch under the fixed-purchase principal. It does not obtain an Ownership fragment at this append site. | `fixed_offer_purchase.py:119-126`, `280-300` |
| `LandRightTransferAuthority.transfer` | When the request includes an Ownership bond, it obtains a typed Bond transfer fragment. The no-bond branch emits a title-right transfer event directly under the LandRight principal. | `land_right_runtime.py:41-46`, `123-159`, `207-265` |
| Economy package-declared exchange | `EconomyAuthorityService._settle_family_exchange` obtains an `OwnershipAuthorityService` owner-authorized fragment and combines it into a multi-owner atomic batch. | `economy_runtime.py:1130-1195`; fragment builder `ownership_runtime.py:1424-1484` |

`credential_runtime.py` and `organization_government_runtime.py` contain current title-right stream reads and validation, not additional selected title-right append sites in the search. The separate unprefixed `ownership.right_transferred` in `embodied_handoff_authority_service.py` uses other streams and is not this registered Gameplay event.

The current active `ownership_bonds_2_0_0` Pack declares only `fact:ownership:*:bonds`. The built-in Ownership OwnerDeclaration has the same writes pattern. There is no title-right FactType in either active Bond Pack or built-in Ownership declaration. The H7 candidate reconciliation independently records exact Pack FactType lookups as absent for the two title-right event types.

## Owner decision input

Two bounded treatments remain for the responsible architecture owner to select:

1. Extend Ownership's canonical write contract with a title-right FactType, its identity/schema/invariants, and a caller admission contract. Then route composite title-right mutations through Ownership-authorized fragments or an explicitly accepted equivalent.
2. Retain `gameplay:ownership` title-right writes as a named legacy compatibility surface, define its allowed producers and read/replay boundary, and record the versioned cutover condition before the surface is expanded.

Current source and H7 evidence establish the surfaces and the missing Pack join. They do not authorize either semantic treatment. This decision is separate from the scoped Bond FactType lifecycle already present in the active Pack.

## Explicit Pack activation paths observed

The current code has no single global Pack manifest. These source paths explicitly load or resolve Pack content:

| Loader path | Explicit package identity and Owner domain binding | Activation limit |
|---|---|---|
| `load_m6_5_package()` | The default path loads `county_siege_morale_presence@1.0.5`, with facility parents `1.0.1` and `1.0.2`; Owner domains map Morale, Presence, and Production. | Used only when no `PackageArchive` is supplied. With an archive, the function resolves the caller-supplied `morale_presence` PackageRef. |
| `load_information_owner_pack()` | Loads `county_siege_information@2.1.0`, with `reference_data@2.0.0` as parent; maps Information to the `information` domain. | Called by the default M6-5 assembly. Archive mode resolves the supplied Information PackageRef instead. |
| M6-5 Ownership Bond loader | Loads `ownership_bonds@2.0.0` and maps Ownership to the `ownership` domain. | Used by the default M6-5 assembly. Archive mode resolves the supplied `ownership_bonds` PackageRef. |
| `load_credential_pack(directory)` | Loads the supplied directory and maps Ownership to `credential_reference`. | Package identity is caller-supplied and validated from the loaded content. The helper does not choose a deployment version. |
| `PackageArchive` construction | Iterates caller-supplied `PackageRef` to directory mappings, checks exact identities, and resolves them against content hashes. | This validates a configured archive but does not identify which deployment configuration is active. |

These are explicit activation paths, not a complete inventory of deployed Pack sets. Pack directories in the repository and Pack defaults in a scenario must not be treated as globally active configuration. M0-1 still needs deployment-level PackageRefs and content hashes to prove the active Pack set for any specific environment.

- `backend/app/gameplay/m6_5_siege_runtime.py:62-70`, `128-138`, `270-291`, `648-662` — hard-coded default pack paths and archive-mode selection.
- `backend/app/gameplay/credential_reference_chain.py:74-82` — caller-supplied credential Pack directory.
- `backend/app/gameplay/package_migration_runtime.py:75-130` — caller-supplied archive directories and exact PackageRef identity validation.

## Default M6-5 Presence Pack write join

The default M6-5 Pack composition declares `fact:place:gate-03:passability` to Owner `Presence`, with `host: ue`. `M6_5_OWNER_DOMAINS` maps Presence to domain `presence`. The current `PlacePassabilityAuthority` sets the stream to `place:<gate_ref>:passability`, uses principal `population.presence_authority`, selects `gameplay.presence.place_passability_changed`, and appends the atomic batch. For the configured `gate-03`, the Pack FactType value equals the runtime stream ID.

This is a direct Pack FactType-to-stream and runtime event trace for the default M6-5 configuration. It does not establish an active deployed PackageArchive or current production caller reachability. The observed `host: ue` is Pack metadata; the append code runs through the backend `GameplayEventStore`. This report does not infer the intended host semantics from those two facts. The existing board item H-A-681 records the unresolved formal example conflict between this Place/faction Pack contract and the external machine/public example.

- `packs/county_siege_morale_presence_1_0_5/fact_types/gate_passability.yaml:1-16` — Presence FactType and host metadata.
- `backend/app/gameplay/m6_5_siege_runtime.py:72-80`, `275-290` — Owner domain binding and default Pack load path.
- `backend/app/gameplay/place_passability_runtime.py:20-25`, `53-57`, `165-194` — selected event, stream, principal, and append batch.

The same M6-5 assembly injects `PlacePassabilityAuthority` into `GameplayReadAs` and merges the loaded Pack FactTypes into its read registry. `presence_read` is handled by the application's `/ws` message path in `main.py`; it requires a bound active session, restricts `actor_ref` to the session's allowed actors, and rejects an `as_of_tick` later than the authoritative world tick. The reader requests `fact:place:gate-03:passability`, and `GameplayReadAs` checks Owner `Presence`, primitive `place`, schema `place@v1`, faction visibility and the same registered event mapping. It then obtains `organization_ref` qualification at the requested historical tick using selector `faction:zhaoling-garrison`, reads `PlacePassabilityAuthority.state_at(place_ref, as_of_tick)`, and returns the projected state with source revision/time metadata.

This closes the current source path from the default M6-5 Presence FactType and writer to the registered `/ws` reader. A focused current-A loopback run below verifies the authenticated WebSocket route and durable reopen under its fixture package configuration. Neither the source trace nor fixture-backed run identifies the PackageRefs and content hashes active in an external deployment.

- `backend/app/gameplay/m6_5_siege_runtime.py:695-730` — `GameplayReadAs` assembly with Presence authority and loaded Pack FactTypes.
- `backend/app/gameplay/read_as.py:104-130`, `169-185`, `293-350` — Presence contract checks, organization qualification and historical state projection.
- `backend/app/main.py:3786-3810`, `4772-4800`, `5786-5838` — `/ws` entry, envelope dispatch and authenticated `presence_read` branch.

## Presence writer/reader focused runtime verification

Python `3.12.2` resolved `app` to the current A worktree's `backend/app/`. From `backend/`, the focused command ran `test_place_passability_runtime.py`, `test_presence_production_websocket.py`, and `test_websocket_connection_context.py::test_presence_read_uses_bound_actor_scope_and_authoritative_world_clock` with `-B -p no:cacheprovider`. Result: `31 passed, 23 warnings` in `49.46s`, exit `0`. The loopback TCP cases exercise signed-source admission, the actual `/ws presence_read` path, historical qualification, unauthorized actor/place/tick rejection, and durable reopen under test fixture configuration.

- JUnit: `G:/paralls-verification/thread-a/m0-1-presence-reader-runtime-20261218-01/junit.xml`, SHA-256 `31ED65E439F4734A64E47B27AC5E03F09F0475C19F693144CD7EF675FD8FA190`.
- This is focused current-A runtime evidence. It does not establish the external deployment's active PackageRefs/content hashes or a live Unreal/Godot consumer result.

## Default M6-5 Facility Pack write join

The default M6-5 Package composition inherits the Production-owned Facility facts from `county_siege_facility@1.0.2` and its `1.0.1` parent. The facts include Pool streams `fact:facility:gate-03:durability` and `fact:facility:gate-03:latch-durability`, plus Machine stream `fact:facility:gate-03:latch`. M6-5 maps Pack Owner `Production` to domain `facility_impact`.

`FacilityGateLayeredAuthority` derives each stream from the same `fact:facility:<gate>:<layer>` identity. It builds a `FACILITY_PRINCIPAL`-authorized fragment, selects `gameplay.pool.adjusted` for the Pool streams and `gameplay.machine.transitioned` for the latch stream, then appends the single multi-stream batch. The selected facility principal is `actor_gameplay.construction_production_domain`.

This closes the default M6-5 Pack-to-writer source join for these four facts. `Production` remains absent from the four built-in `REGISTERED_OWNER_DECLARATIONS`; this Pack-specific mapping does not establish a general Production Owner declaration or deployed PackageArchive selection.

- `packs/county_siege_facility_1_0_2/pack.yaml:1-12` and `fact_types/*.yaml` — Production Owner facts and versioned composition.
- `packs/county_siege_facility_1_0_1/pack.yaml` and `fact_types/*.yaml` — inherited integrity and gate facts.
- `backend/app/gameplay/m6_5_siege_runtime.py:64-66`, `73-80`, `270-292`, `300-330` — facility parent Pack paths, Owner domain mapping, and runtime definition construction.
- `backend/app/gameplay/facility_gate_layered_runtime.py:18-24`, `33-120`, `187-347` — principal, FactType identity, delegated Pool initialization, selected Pool/Machine batch and append.

## Ownership credential-reference native-subdomain write trace

`REGISTERED_OWNER_NATIVE_SUBDOMAINS` assigns `Ownership/credential_reference` the write pattern `fact:credential:*:link`; the caller-supplied `credential_reference` Pack maps Owner `Ownership` to that domain and declares the same FactType with `owner_ref: Ownership`. The Pack model also declares that link FactType as its write target. This is distinct from a `Credential` Owner declaration.

The runtime has two materially different writer paths. Its default v1 issue/revoke/supersede events append to the shared `gameplay:credentials` stream under `actor_gameplay.credential_domain`; this does not use the declared FactType as the event stream. The opt-in v2 path, entered only after `activate_v2_authority()`, places link events on `fact:credential:c-<encoded-id>:link`, which matches the declared pattern, and appends with `actor_gameplay.credential_domain_v2`. Issue, revoke, and supersede also append `item_claimed` or `item_released` events to `fact:credential:c-<encoded-item-ref>:holder` in the same batch. The current Pack and native-subdomain write declarations contain no `holder` FactType. The Pack's `credential_link_legacy_v1` event-schema resolution names only the three v1 event types; v2 link/holder validators and schema identities are local to `credential_v2_event_schema.py`.

The companion G3 design document proposes both the link and holder Machine templates under a new `Credential` Owner, and labels phase B as pending its stage-4 gate. The current Goal 2 gap matrix classifies `Credential` as a legacy compatibility ID and maps `fact:credential:*:link` to `Ownership/credential_reference`. These are different Owner contracts. One option is to retain the current formal Owner classification and extend the `Ownership/credential_reference` contract with the holder FactType, then reconcile the G3 proposal. The other is to adopt the G3 independent Credential Owner design and migrate the existing link subdomain, Pack Owner, resolver binding, and both FactTypes to it under an explicit stage-4 ruling. Current board evidence supports retaining the existing Owner classification as the working baseline; this report does not enact or finalize that semantic choice.

This is a static writer and contract-shape join. `rg` found no production call to `activate_v2_authority()` in `backend/app`; tests activate it directly. The report therefore does not establish a production v2 cutover. Current Pack/registry holder declarations, the v1 shared stream, v2 schema-registration boundary, G3 Owner classification, and deployment Pack activation remain distinct unresolved M0-1 contract/activation questions. No canonical migration or Owner semantics are inferred.

- `backend/app/gameplay/fact_type_registry.py:198-209` — Ownership credential-reference native-subdomain write declaration.
- `packs/credential_reference/pack.yaml:1-18`, `fact_types/credential_link.yaml:1-16`, `models/credential_command.yaml:1-18` — caller-supplied Pack Owner, FactType, and model write declaration.
- `backend/app/gameplay/credential_reference_chain.py:73-80`, `88-103`, `150-170` — Pack domain binding, Owner construction, and evaluate-then-Owner call path.
- `backend/app/gameplay/credential_runtime.py:334-383`, `424-494`, `499-615`, `619-690` — v1/v2 principals, activation, selected events/streams, batch construction and append.
- `backend/app/gameplay/credential_v2_event_schema.py:38-103`, `109-154` and `backend/app/gameplay/event_schema_registry.py:341-350` — local v2 schemas/stream constructors and Pack legacy schema resolution.

### Credential reader and graph-domain boundary

Current `gameplay_schema_event_types()` discovers all eight Credential v1/v2/holder event names from domain schema modules, and `FACT_TYPE_REGISTRY.from_event_type()` maps each to schema-name domain `credential`. This global event-domain registration does not supply a principal-facing FactType reader. `GameplayReadAs` has branches for Information, Morale, Presence, and Ownership Bond reads, with no Credential mapping; its direct request for an undeclared Credential FactType is rejected by the existing registry lookup.

The current source consumers are `CredentialProjector` for v1/v2 link and holder state, `CredentialPresentationValidator` for link/right and inventory checks, `CredentialReferenceChain.freeze_inputs` for the declared credential resolver input, `LandRightTransferAuthority.transfer` for credential presentation and revision pins, and Adventure Basic closure for projected credential state. LandRight includes `item_claimed`/`item_released` stream heads in its revision vector but constructs only title-right transfer events on its no-Bond path; the event-name match there is read/pin evidence, not another holder writer. These are current source consumers, not a complete external/deployment reader inventory.

- `backend/app/gameplay/event_schema_registry.py:510-530`, `backend/app/models/fact_type.py:64-104` — domain-schema discovery and schema-name event-domain mapping.
- `backend/app/gameplay/read_as.py:59-180` — supported principal-facing read families and absence of a Credential path.
- `backend/app/gameplay/credential_runtime.py:74-257`, `261-324` — projection and presentation consumers.
- `backend/app/gameplay/credential_reference_chain.py:101-147` — frozen resolver input construction.
- `backend/app/gameplay/land_right_runtime.py:130-205` — credential validation and revision pin reads.
- `backend/app/gameplay/adventure_basic_closure.py:241-260` — closure projection consumer.


## ReferenceData FactType alias-to-event join

The inherited `reference_data@2.0.0` Pack declares `fact:information:*:dataset_status` with `event_schema_ref: reference_data_dataset_status_v1`. `load_information_owner_pack()` loads that Pack as the parent of `county_siege_information@2.1.0` and binds Owner `Information` to domain `information`. During Pack validation, `require_event_schema_ref()` resolves the alias through `resolve_event_schema_ref()` and requires the three registered v1 `gameplay.reference_data.dataset_*` schemas. `ReferenceDataAuthority._append()` selects one of those event types from the operation and appends it to `gameplay:reference_data:<dataset_ref>`. The event payload has dataset record fields, not the schema alias.

A direct current-A probe of `load_information_owner_pack()` returned the inherited Information FactType with the alias and the three event/schema-version pairs. Focused `test_reference_data_pack.py` and `test_infra_reference_data_license_admission.py` passed with 31 tests. JUnit: `G:/paralls-verification/thread-a/m0-1-reference-data-alias-runtime-20261218-01/junit.xml`. This confirms the source-level alias join and selected lifecycle behavior; it does not close the ReferenceData Owner contract, deployment Pack selection, or principal-facing `GameplayReadAs` coverage.

- `packs/reference_data_2_0_0/fact_types/dataset_status.yaml:1-16` and `pack.yaml:1-12` — Information FactType and inherited Pack declaration.
- `packs/county_siege_information_2_1_0/pack.yaml:1-15` and `backend/app/gameplay/m6_5_siege_runtime.py:128-135` — parent Pack composition and Owner domain binding.
- `backend/app/gameplay/rule_pack_validator.py:1010`, `backend/app/gameplay/event_schema_registry.py:291-360`, `backend/app/gameplay/reference_data_event_schema.py:5-15` — alias resolution and registered event versions.
- `backend/app/gameplay/reference_data_runtime.py:280-305` — selected operation event type, stream, and append path.
