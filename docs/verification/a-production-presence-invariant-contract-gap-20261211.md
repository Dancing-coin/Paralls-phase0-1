# Production and Presence Owner invariant contract gap

Date: 2026-12-11
Scope: Architecture v2 target-two success standard 1 and M5/M8 Owner closure. Static inspection only.

## Formal contract evidence

Read-only formal `docs/architecture-v2/04-Owner/01-Owner定义.md` classifies Production/Facility and Presence/Movement as stewarded Owners. It requires Owner declarations to include cross-FactType invariants and permits a stewarded Owner to host an explicitly registered native Resolver subdomain.

Read-only formal `docs/architecture-v2/04-Owner/02-跨事实不变式.md` states the Production relationship `facility.state == running -> latch.open == false` at line 49, but the checked first-batch catalog does not assign this relationship a stable ID or specify reads, expression fields, check scope, rejection reason, or version. The same inspected catalog has no Presence-owned cross-FactType invariant.

The FactType schema example uses `inv_facility_durability_range` for a Pool FactType invariant. Its current Pack references are on individual integrity/durability Facts. It is not the Owner-level Production state/latch relationship and cannot fill that declaration field by name similarity.

## Current A implementation and verification state

- `fact_type_registry.py` registers Production's native `facility_impact` subdomain with write pattern `fact:facility:gate-03:*` and Resolver `facility_gate_impact@1`.
- H-A-724 activates this subdomain for M6-5 package 1.0.3 and verifies package-version-specific loading. It does not add a top-level Production Owner declaration.
- `presence_assessment@1` is still a model under the formally stewarded Presence Owner. H-A-719 found no Presence top-level declaration or invariant contract.
- Owner declaration compiler currently rejects an empty invariant tuple as `owner_no_invariants`. Existing test `test_owner_declaration_rejects_invalid_classification_or_patterns` protects this behavior.
- H-A-724's package test (`84 passed, 6 warnings`, Production wiring selection `6/0/0`) verifies only the scoped worktree activation. This audit ran no tests and changed no code.

## Decision options

1. **Recommended: formal owner-maintainer publishes stable machine-readable invariant entries.** Assign an ID/version and exact FactType read patterns, expression grammar, check scope, rejection behavior and reason code to the existing Production state/latch clause. Supply at least one Presence-owned cross-FactType invariant with the same fields. A can then register declarations/subdomains and write conformance vectors without inventing semantics.
2. **Treat the prose clauses as sufficient and let A mint IDs/expressions.** This unblocks implementation faster but assigns semantic ownership and failure behavior to A without source authority. Not recommended.
3. **Allow stewarded Owners to omit Owner-level invariants.** This conflicts with the current Owner definition's core-invariant rationale and the current compiler/test contract. Requires a formal spec revision, not a local code exception.

Recommended input fields for each invariant are `id`, `version`, `owner_ref`, participating FactType patterns, formal `expr`, `check_scope`, `on_violation`, `reason_code`, and whether facts can be unavailable/unknown. For Presence, the rule must identify authoritative occupancy/passability inputs and revisions, and whether any failed or unknown input rejects a commit or leaves the derived assessment unknown.

## Status

- **Verified statically:** formal classification; Production prose clause; absence of Presence catalog entry in inspected source; current registry/compiler constraints; current Pack/resolver placement.
- **Worktree-verified separately:** Production subdomain package activation (H-A-724).
- **Not implemented or verified:** Production top-level declaration/invariant execution; Presence invariant/declaration closure; production invariant enforcement for both owners.
- No persisted event, runtime behavior, Pack semantics, or integration ref was changed.
