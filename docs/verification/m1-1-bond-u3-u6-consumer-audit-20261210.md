# M1-1 Bond U3–U6 registry, shared mechanism, behavior, and consumer audit

## Scope and verification target

- A branch worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`, branch `thread-a/ownership-bond-followup-20261121`, HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` with existing uncommitted changes.
- Runtime verification ran with Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, and `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- This audit addresses the M1-1 migration spec's U3–U6 requirements. It does not claim M1-1 completion, integration acceptance, complete historical archive compatibility, or U9–U11 completion.

## U3 — EventSchema registration and graph discovery

**Verified at registry/discovery level.** `ownership_event_schema.py` declares all five Bond lifecycle event names in the graph-discovery tuple and registers version 1 in the production EventSchema factory. `ownership_bonds` FactType references `ownership.bonds@1` and binds the grant/supersede event types. `test_ownership_bond_pack_registers_private_scope_fact_type_and_event_schema` checks those mappings. `test_machine_event_schemas_are_registered_and_visible_to_fact_type_registry` and the production-registry factory verify lifecycle event names are registered and included by `gameplay_schema_event_types()`.

**P-3 graph dispatch verified for the five Bond lifecycle events.** `FACT_TYPE_REGISTRY.event_types()` exposes registered schema events, and `HeavenlyAuthorityEventProjector.project()` maps each Bond event to the `ownership` domain. `test_domain_schema_events_are_discovered_and_projected` now exercises grant, revoke, transfer, expiry, and supersede through the projector and asserts one `causal_event` node with the Ownership domain for each event. This verifies the graph dispatch path and domain projection for those five event types. It does not establish graph query visibility policy, delivery to every downstream graph consumer, or complete Bond acceptance.

## U4 — Shared commit mechanism

**Verified at the Bond writer path.** `OwnershipAuthorityService` routes Bond writes through `OwnerCommitBuilder.build` at `ownership_runtime.py:1238` and `:1472`. The tested grant, revoke, transfer, expiry, and supersede cases exercise those helpers, expected Ownership revisions, duplicate handling, and atomic transactions. `OwnerCommitBuilder` use is evidenced for this unit. No requirement was inferred to rewrite existing domain-specific digest, result-digest, pin, idempotency prefix, or append semantics into one shape.

## U5 — R1/R2/R3 behavior vectors

**Bounded tests passed.** The 17-file run covers Bond FactType/Owner declaration, schema registry, lifecycle, checkpoint, rule-pack validation, Credential, reference chain/rebuild/checkpoint, LandRight revision vectors, Adventure references/closure, Gift, fixed-offer purchase, governed-contract catalog lookup, and the legacy title debt sample. The Bond runtime tests include exact retry, changed retry rejection, no-write rejection, scope/revision isolation, transfer/supersede, immutable closed attribute keys, Decimal normalization, expiry, revoke, and checkpoint/tail reconstruction.

R2 attribute/Decimal behavior is present in this mixed worktree and was covered by the current focused run. It remains uncommitted, so this record does not establish the separately reviewable commit boundary required for R2.

## U6 — Current readers and migration compatibility

| Current caller | Use observed in A source | Related test coverage in the focused run |
|---|---|---|
| `credential_runtime.py` | Validates Bond references and reads projected Bond state for credential operations | `test_credential_runtime.py`, `test_credential_checkpoint.py`, `test_credential_reference_v2_land_right_revision_vector.py` |
| `credential_reference_chain.py` | Resolves `ownership.bonds@1` by Bond reference and builds the input from Ownership events | `test_credential_reference_chain.py`, `test_credential_reference_rebuild.py` |
| `land_right_runtime.py` | Reads Ownership/Bond projection during land-right revision checks | `test_credential_v2_land_right_revision_vector.py` |
| `adventure_basic_reference.py` | Rebuilds Ownership projection at reference and presentation boundaries | `test_adventure_basic_reference.py` |
| `adventure_basic_closure.py` | Includes Ownership projection in closure evidence and snapshot reconstruction | `test_adventure_basic_closure_evidence.py` |
| `gift_runtime.py` | Reads legacy active Ownership rights for gift transfer | `test_gift_runtime.py` |
| `fixed_offer_purchase.py` | Reads legacy active Ownership rights for fixed-offer purchase | `test_fixed_offer_purchase.py` |
| `ownership_bond_temporal_consumer.py` | Scans and expires time-bounded Bond facts | `test_ownership_bond_lifecycle.py`, `test_ownership_checkpoint.py` |
| `read_as.py` and the `/ws` handler in `main.py` | Projects scoped private Bond facts for the bound subject or target | `test_ownership_bond_read_as.py`, `test_websocket_connection_context.py`, `test_morale_production_websocket.py` |
| `governed_contract_catalog.py` | Declares `OwnershipProjector` as replay-reader metadata; no direct payload access found in the scanned path | `test_governed_contract_catalog_lookup.py` |
| `ownership_contract_debt_sample.py` | Reads only the legacy `OwnershipProjection.rights` title-right mapping for collateral. It does not read `active_bonds` or the scoped Bond FactType. | `test_ownership_contract_debt_sample.py` passed in the combined run |

The static search also found the central `OwnershipProjector`, compatibility `active_right_by_asset` view, and legacy `gameplay:ownership` stream. Existing Bond FactType tests cover reading a legacy grant event through the Ownership projector. The sample debt consumer is an adjacent legacy-title consumer, not a Bond collection reader. The current focused run does not inventory every persisted archive/checkpoint file or prove compatibility for archives outside the exercised fixtures.

## Current focused verification

- Command: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\a-bond-u3-u6-reader-audit-20261210-01\combined-17-files\pytest-temp backend/tests/test_ownership_bond_fact_type_stream.py backend/tests/test_ownership_bond_lifecycle.py backend/tests/test_ownership_checkpoint.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_owner_declaration_registry.py backend/tests/test_rule_pack_validator.py backend/tests/test_credential_runtime.py backend/tests/test_credential_reference_chain.py backend/tests/test_credential_reference_rebuild.py backend/tests/test_credential_checkpoint.py backend/tests/test_credential_v2_land_right_revision_vector.py backend/tests/test_adventure_basic_reference.py backend/tests/test_adventure_basic_closure_evidence.py backend/tests/test_gift_runtime.py backend/tests/test_fixed_offer_purchase.py backend/tests/test_governed_contract_catalog_lookup.py backend/tests/test_ownership_contract_debt_sample.py`.
- Result: `408 passed, 2 warnings in 12.33s`, exit code `0`. Raw log `F:/paralls-verification/thread-a/a-bond-u3-u6-reader-audit-20261210-01/combined-17-files/pytest.log`.
- Frozen selections: Bond Owner declaration `2/0/0`, Bond private read route `5/0/0`, Ownership `24/0/0`, and shared-replay `990/0/0`, each exit code `0`.
- Raw pytest, environment, selection logs and batch output are under `F:/paralls-verification/thread-a/a-bond-u3-u6-reader-audit-20261210-01/`.
- All results are from the mixed uncommitted A worktree. No commit, push, merge, or integration/main change was made.

## Remaining evidence needed

- Inventory persisted Bond archives and checkpoint snapshots beyond the current test fixtures.
- Cover or explicitly exclude the `ownership_contract_debt_sample.py` caller from the production migration scope.
- Create the separately reviewable R2 commit boundary, then verify that commit in a clean detached worktree.
- Complete remaining U8 package invariants, U9–U11 gates, full-backend/Harness checks, and integration review under their own acceptance scope.

## P-3 graph-dispatch follow-up

- The five-event parameterized graph projection test passed in the mixed, uncommitted A worktree: `22 passed, 6 warnings in 1.21s`; the five Bond cases are included in this file-level run. The registered frozen selection returned `selected=5 problems=0 improvements=0`, exit code `0`.
- The production path is statically traceable from `gameplay_schema_event_types()` in `backend/app/gameplay/event_schema_registry.py:501`, through `FACT_TYPE_REGISTRY.event_types()` in `backend/app/models/fact_type.py:94` and the application subscription in `backend/app/main.py:2384`, to event-to-domain dispatch in `backend/app/services/authority_graph_projector.py:103`. The runtime projection is covered by `backend/tests/test_authority_graph_projection.py::test_domain_schema_events_are_discovered_and_projected` for each of the five event types.
- Environment: Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, and `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Raw pytest log: `F:/paralls-verification/thread-a/a-bond-u3-u6-reader-audit-20261210-01/bond-p3-graph/pytest.log`. Raw comparison summary: `F:/paralls-verification/thread-a/a-bond-u3-u6-reader-audit-20261210-01/bond-p3-graph-comparison-run-2.log`; batch artifacts: `F:/paralls-verification/thread-a/a-bond-u3-u6-reader-audit-20261210-01/bond-p3-graph/selection-comparison-run-2/`.
- This is a working-tree result only. It does not validate a standalone commit, a clean checkout, or integration. The detailed Bond audit remains bounded to U3–U6 and does not claim M1-1 completion.
