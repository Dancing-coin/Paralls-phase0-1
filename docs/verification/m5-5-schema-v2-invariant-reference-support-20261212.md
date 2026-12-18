# M5-5 schema-v2 invariant reference support

## Decision and scope

The project lead's latest direction to adopt the recommendation is applied as approval of Option A from [the M5-5 cutover audit](m5-5-current-a-tip-coverage-and-invariant-cutover-20261212.md). Pack schema v2 now validates invariant references declared by FactTypes. Pack schema v1 keeps its current interpretation, including treating existing YAML `invariant_refs` as inert package data. This is a first implementation slice in the mixed A worktree, not the active-package migration or M5-5 completion.

Each FactType uses the schema version of the Pack that declared or last overrode it. A schema-v2 overlay therefore preserves a parent's schema-v1 interpretation unless it explicitly overrides that FactType. This source-version rule is the implementation choice for preserving pinned historical packages.

## Implementation

- Pack schema versions 1 and 2 are accepted.
- Schema-v2 FactTypes retain `invariant_refs` in the compiled `FactType` and require all primitive built-ins.
- Built-in IDs follow the formal six-primitive specification: Pool `P1`–`P7`, Machine `M1`–`M5`, Holdings `H1`–`H5`, Bond `B1`–`B7`, Process `R1`–`R6`, and Place `L1`–`L5`.
- Additional references resolve through registered Owner declarations. Unknown references and references owned by a different Owner are rejected.
- Schema-v1 FactTypes compile with an empty invariant-reference tuple. Their YAML values remain in the source content hash and are not interpreted.
- No active Pack was migrated, no `pack.migrated` event was written, and no historical package hash was changed.

## Verification

The mixed A worktree was at branch `thread-a/ownership-bond-followup-20261121`, HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. Python was `3.12.2`, SQLite was `3.43.1`, `PYTHONPATH` pointed to the A worktree's `backend`, and `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.

The focused validator, FactType registry, Owner declaration, and diagnostic suite returned **249 passed, 2 warnings**, exit `0`. Python and SQLite details are in `F:\paralls-verification\thread-a\m5-5-schema-v2-focused-final-02-20261212\environment.log`; the raw pytest log is in the same directory as `pytest.log`.

The seven registered M5-5 selections returned **71 selected, 0 problems, 0 improvements**. The updated FactType/refold selection has 44 nodes. Per-selection logs and outputs are under `F:\paralls-verification\thread-a\m5-5-current-schema-v2-final-02-20261212\`.

## Status and remaining work

- **A mixed-worktree verified:** schema-v2 acceptance and retained references, incomplete built-in rejection, unknown-reference rejection, cross-Owner rejection, schema-v1 inert-reference behavior, and a schema-v2 overlay inheriting a schema-v1 FactType.
- **Static:** the six built-in ID sets were compared with the formal primitive specification; Owner IDs are sourced from the current registered declarations.
- **Not complete:** canonicalize and migrate active Pack FactTypes, verify all active Pack compositions and archive/hash pins, and exercise explicit `pack.migrated` cutover. M5-5 also remains open for Resolver purity attestation, impact-profile cycle representation, H7 append-boundary enforcement, and the complete validator catalogue.
- **Not run for this slice:** full backend, Harness `all`, clean checkout, integration, deployment, and M8.

No commit, push, merge, or ref movement occurred. Results describe the mixed A worktree only.

## 2026-12-12 active-package migration follow-up

H-A-815 adds versioned schema-v2 packages for Ownership Bond and the composed ReferenceData/Information package. The v1 directories remain unchanged. M6-5 default assembly now uses `ownership_bonds@2.0.0`, `reference_data@2.0.0`, and `county_siege_information@2.1.0`. The composed Information package resolves its parent as `reference_data@2.0.0`.

The package-archive and in-memory `pack.migrated` tests verify historical and post-cutover package sets. Current focused tests returned `377 passed, 6 warnings`; the seven registered M5-5 selections returned `71 selected, 0 problems, 0 improvements`. Exact package hashes, raw outputs and limits are in [the active Pack migration evidence](m5-5-active-pack-schema-v2-cutover-20261212.md).

This supersedes the earlier statement that no active Pack had been migrated, for these three M6-5 package identities only. Deployment is still unconfigured locally, so no production-world migration, external hash pin, durable migration-event reopen, or deployment acceptance is claimed. Remaining Pack migrations and the M5-5 Resolver-purity, cycle-representation, H7 and catalogue gaps remain open.
