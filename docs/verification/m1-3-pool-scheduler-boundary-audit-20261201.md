# M1-3 Pool production scheduler boundary audit

Date: 2026-12-01

## Baseline and scope

- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `900945b08d057367966749d93b4679cc64492008`
- Python: `3.12.2`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Scope: static audit of the M1-3 production integration boundary. No runtime or persisted event contract was changed.

## Evidence

The Pool primitive exposes `PoolAuthorityService.integrate`, accepts an explicit tick delta and `window_ref`, and persists the resulting adjustment. `PoolDefinition.rate_per_tick` is validated and consumed by the primitive. The formal Pool specification requires tick settlement through the Pool Owner and an idempotent world-window reference.

An AST scan over every Python file under `backend/` found no production call to `.integrate`. The only calls were:

| File | Lines | Classification |
|---|---:|---|
| `backend/tests/test_pool_runtime.py` | 391, 393, 395 | test-only primitive coverage |

The repository has world-tick providers and temporal consumers, but none currently dispatches Pool integration. Existing Pool tests therefore prove explicit primitive behavior and replay, not production scheduling from the authoritative clock.

## Decision

No scheduler was added in this audit. A scheduler would need an assigned Owner/dispatcher contract, a stable world-window identity, boundary rules for revision, threshold, pause, handoff and version changes, and the M1-5 temporal process contract. Adding one without those inputs would invent production event semantics and could not be independently verified within A's current file boundary.

## Status

- **Verified:** current-tip static AST inventory and the existing Pool focused/selection evidence recorded in `m1-3-current-tip-recheck-20261201-554fae85.md`.
- **Static only:** absence of a production integration caller and the dependency on the M1-5 temporal process contract.
- **Needs owner input:** scheduler ownership, world-window cadence, boundary settlement semantics, non-zero rate-bearing production Pool declarations, and whether within-window zero trajectories require persisted intermediate samples.
- **Not run here:** full backend, Harness all, production Gate, deployment, live Unreal transport, and complete siege.

This audit does not claim M1-3, M2-2, U7, or Architecture v2 completion.
