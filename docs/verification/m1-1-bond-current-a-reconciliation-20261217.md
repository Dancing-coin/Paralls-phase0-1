# M1-1 Bond current A-worktree reconciliation

Date: 2026-12-17  
Worktree: `G:\codex-temp\paralls-v2-thread-a-bond-20261121`  
Branch: `thread-a/ownership-bond-followup-20261121`  
HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`

## Reconciled status

This entry reconciles the M1-1 board summary against H-A-815, H-A-1265, H-A-1266, H-A-1555, H-A-1597, and the current source/test paths. It is a static evidence reconciliation. No runtime, package, or persisted event semantics were changed.

| Area | Current evidence | Status |
|---|---|---|
| Event schema, FactType, and projection registration | `ownership_event_schema.py`, the schema-v2 Bond package, and focused registry/validator tests establish registration and invariant-reference resolution. | Bounded registration/validation evidence. This does not prove production lifecycle graph delivery. |
| Production P-3 delivery | H-A-1265 exercised all five lifecycle event types through the application store, outbox dispatcher, authority bus, and isolated graph. Events marked `authority_only` produced no Bond outbox rows, bus events, or graph hits. A positive-control event reached the graph. | Formal policy decision remains open. Direct projector tests and registration do not close the application delivery requirement. |
| Private historical reads | H-A-1265 verified subject/target access over grant, expiry, transfer, supersede, and revoke, with outsider denial at sampled ticks. H-A-1597 separately passed six route and schema-v2 validator tests. | Bounded application/read-route evidence. Application grant ingress and the separate LandRight fragment were outside H-A-1265. |
| U8 durable rights coexistence and retry | H-A-1266 verified typed/scope-separated rights, conflict rejection without writes, SQLite reopen, and exact retries. | Bounded durable-state evidence. |
| U8 invariant execution and transfer admission | H-A-1266 found that the package declares B1–B7 and `inv_transfer_needs_authority` / `inv_distinct_rights_coexist`, while the writer has no execution path for declared invariant references. H-A-1597 covers schema-v2 reference validation, which is a package-validation result. | Runtime enforcement remains unverified. The Owner must identify authoritative transfer evidence, consideration or requisition reason, revision pins, and required Resolver registration before a transfer implementation can be selected. |
| Historical archive/checkpoint compatibility | H-A-1555 migrated the available fixtures and passed its focused tests, but the external historical archive corpus was absent. | Fixture evidence only. Corpus completeness remains unverified. |
| Remaining unit acceptance | Prior U1/U2, U9/U10, full backend, Harness `all`, clean-checkout and integration gates remain as recorded in the detailed M1-1 evidence. | M1-1 remains in progress. |

## Decisions needed from the responsible owner

1. For P-3, either formally record an exception for raw private Bond lifecycle events, or specify a recipient-scoped graph projection with its permitted fields and query/replay privacy contract. The existing production behavior is private delivery with no Bond graph projection.
2. For U8 transfer admission, name the authoritative source for transfer authorization and consideration/requisition evidence, define the revision pins, and confirm the Resolver registration. Until then, the runtime writer must not infer or invent these inputs.
3. Identify or provide the authoritative external Bond archive/checkpoint corpus if corpus-wide migration compatibility is required.

## Verification boundary

This reconciliation uses the retained H-A-815, H-A-1265, H-A-1266, H-A-1555, and H-A-1597 records and current A source paths. It does not claim a new test run, source implementation, formal policy acceptance, complete M1-1, or integration. The most recent six-test run remains H-A-1597 (`6 passed, 4 warnings`, exit 0). Its exact pytest temporary directory was later removed after the user authorized cleanup; H-A-1670 records the resolved path and post-removal check. The previous cleanup-failure description remains in the historical H-A-1597 record.
