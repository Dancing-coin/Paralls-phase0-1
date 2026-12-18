# Production and Presence Owner closure audit

Date: 2026-12-11
Scope: Architecture v2 target-two success criteria 1 and 2. Static review only.

## Evidence inspected

- Formal Owner definition, read-only: `Paralls-docs/docs/architecture-v2/04-Owner/01-Owner定义.md` lines 39–56 classifies Production/Facility and Presence/Movement as stewarded. Line 56 allows a stewarded Owner to grow a native Resolver subdomain while retaining its Owner identity.
- Formal cross-fact invariants, read-only: `Paralls-docs/docs/architecture-v2/04-Owner/02-跨事实不变式.md` line 49 lists `facility.state == running -> latch.open == false` for Production. The current listed catalog has no Presence-owned cross-fact invariant.
- A registry: `backend/app/gameplay/fact_type_registry.py` lines 74–115 declares only Ownership and Morale. Lines 379–392 reject top-level resolvers on stewarded declarations and require at least one invariant. Lines 432–455 require every active Owner model to appear in that top-level declaration's resolver list. Lines 617–673 validate separately registered native subdomains.
- Current Pack facts: `packs/county_siege_facility/fact_types/` and `packs/county_siege_facility_1_0_1/fact_types/` assign four facility FactTypes to Production. `packs/county_siege_morale_presence_1_0_3/fact_types/gate_passability.yaml` assigns passability to Presence.
- Current models: `packs/county_siege_morale_presence_1_0_3/models/gate_resolvers.yaml` declares `facility_gate_impact@1` under Production (lines 1–20) and `presence_assessment@1` under Presence (lines 22 onward). Both models are loaded in `backend/app/gameplay/m6_5_siege_runtime.py` through `M6_5_RESOLVER_HANDLERS` at lines 112–113. `MORALE_OWNER_DOMAINS` currently activates Morale and Presence, but not Production, at lines 66–69.
- Existing native-subdomain example: `REGISTERED_OWNER_NATIVE_SUBDOMAINS` has only Ownership / credential_reference. Its behavior is covered by `backend/tests/test_owner_declaration_registry.py` lines 19–70. The same test file explicitly expects an Owner with empty `invariants` to fail as `owner_no_invariants` at lines 128–136.

## Finding

The Pack contains Production and Presence-owned model Resolver implementations, while the formal top-level classification is stewarded. This can be consistent only if these implementations are admitted as explicitly registered native subdomains of the same Owners, as the formal definition allows. They are currently written as ordinary top-level Owner models. The registry has no Production or Presence declaration or native-subdomain registration, so standard-one closure is absent.

Presence adds a second contract gap. The formal Owner and cross-fact-invariant documents inspected here do not name a Presence-owned cross-fact invariant, while the code registry rejects declarations with an empty invariant list. No invariant was invented in this audit.

The Production package also contains a Machine FactType whose state-set schema is not a Resolver model. It must remain separately classified from `facility_gate_impact@1` when closing the Owner model list.

## Options and recommendation

1. Keep both formal Owners stewarded and register `facility_gate_impact@1` and `presence_assessment@1` as native subdomains under Production and Presence. This follows the formal Owner exception and preserves the parent Owner IDs. Production's existing invariant can be attached to its declaration. Before activating Presence, identify the cross-fact invariant required by the formal Owner contract but absent from the inspected invariant catalog.
2. Promote either whole Owner to native. This conflicts with the current formal classification and is not recommended without a formal-spec change.
3. Amend the formal Owner and invariant contracts to allow a stewarded Owner with no Owner-level cross-fact invariant. This conflicts with the formal definition that cross-fact invariants are a core part of an Owner, so it is not recommended without a spec revision.
4. Leave the current models inactive until each Owner's invariant and native-subdomain contracts are resolved. This preserves classification but leaves current Pack closure incomplete.

Recommended direction: option 1. Keep the registry's nonempty invariant rule and ask the formal Owner maintainer to supply the Presence invariant missing from the current catalog. Keep the `presence_assessment@1` identity, inputs, output, and event meanings unchanged while registering its ownership. Do not rename persisted events or introduce a new Owner.

## Verification and limits

- Verified statically by direct reads and `rg` on the A mixed worktree and read-only formal documents. No code, Pack, tests, or external document changed in this audit.
- No pytest, clean checkout, commit, branch-combination, integration, or M8 verification was run.
- This audit does not enumerate every historical Production writer or every event schema. The broader Owner-to-FactType/write closure remains open.
