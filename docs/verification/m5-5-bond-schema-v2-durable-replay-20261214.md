# M5-5 Ownership Bond schema-v2 durable package migration replay

Date: 2026-12-14
Worktree: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
Branch: `thread-a/ownership-bond-followup-20261121`
HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`

## Scope

This bounded acceptance closes the durable-store reopen gap for the existing `ownership_bonds@1.0.0 -> ownership_bonds@2.0.0` package migration test. It exercises the existing `PackageMigrationAuthority`, `DurableGameplayEventStore`, archive loader and historical package resolver. No runtime or test source was changed.

## Independent result

The lead reran a copied external probe with `D:\\python\\python.exe` 3.12.2, SQLite 3.43.1, and the A worktree's `backend/app` import. Exit code was `0`. The probe first ran the existing in-memory Bond migration test, then persisted one `pack.migrated` event in SQLite.

- Before and after the cutover, package identity and pinned content hashes matched `ownership_bonds@1.0.0` and `ownership_bonds@2.0.0`.
- The historical v1 Bond FactType retained empty `invariant_refs`.
- The v2 Bond FactType retained `B1` through `B7`, `inv_transfer_needs_authority`, and `inv_distinct_rights_coexist`.
- The persisted event had `authority_only` visibility and the expected migration payload.
- The database was closed and reopened twice. Historical sequence resolution returned the v1 package before sequence 1 and v2 after sequence 1.
- An exact retry after reopen returned `duplicate_replayed` with the same event IDs and global sequence range. Every SQLite table row matched the pre-retry snapshot.
- The final database contained one event, one transaction, one stream head, three metadata rows, and no checkpoints or outbox rows. The temporary database was removed.
- Eleven source and package files had identical SHA-256 values before and after the probe.

Raw evidence is in `F:/paralls-verification/thread-a/bond-durable-replay-lead-20261214-01/`, including `probe.py`, `probe.log`, `result.json`, and `exit-code.txt`. The worker's first probe had a Windows cleanup failure from an unclosed inspection connection. That script was corrected and its later pass is retained separately under `F:/paralls-verification/thread-a/bond-durable-replay-20261214-01/`.

## Boundary

This closes only the Bond durable package replay and exact-retry gap. It does not verify Bond writer execution, production deployment archive/hash configuration, a clean checkout, integration, or complete U8.
