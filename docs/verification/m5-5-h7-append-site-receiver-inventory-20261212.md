# M5-5 H7 append-site receiver inventory

Date: 2026-12-12
Scope: static AST scan of the current A worktree `backend/app`

## Results

The fresh AST scan found 267 direct `.append_batch(...)` call expressions in 92 Python files, with zero parse errors. This matches the earlier candidate count recorded under H-A-837. The scan classified syntax locations and receiver expressions only. It did not infer that every receiver is a `GameplayEventStore`, map aliases to concrete store types, or classify events by FactType versus platform, migration, legacy, or non-v2 purpose.

| Source subtree | Calls |
|---|---:|
| `gameplay/` | 231 |
| `population_continuity/` | 17 |
| `services/` | 14 |
| `main.py` | 2 |
| `world_runtime/` | 2 |
| `character_agent/` | 1 |
| Total | 267 |

| Receiver expression | Calls |
|---|---:|
| `self._store` | 178 |
| `self.store` | 72 |
| `store` | 5 |
| `self._source` | 3 |
| `gameplay_event_store` | 2 |
| `self._object_store` | 2 |
| `super()` | 1 |
| `prefix_store` | 1 |
| `past` | 1 |
| `self._street_store` | 1 |
| `guarded_store` | 1 |

The complete syntax inventory records source path, line, enclosing class/function, receiver expression and call arguments in the external CSV. Raw results and the scanner are under `F:/paralls-verification/thread-a/m55-h7-callsite-classification-20261212-01/`. The scan uses the A worktree at `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` and a Python 3.12.2 interpreter.

## Boundary conclusion

This is a stronger location/receiver inventory, not the producer-family classification required before enabling mandatory L3 authorization. The next inventory pass must resolve store types and each persisted event family, including helper-built batch values. A count by path or receiver cannot establish a complete FactType writer set. No code or tests changed, and `event_store.py` was not modified.

H7 still requires a project-lead ruling on a staged producer migration and authorization enforcement at the common append boundary. The existing options and recommendation remain in `m5-5-h7-principal-boundary-decision-20261212.md`. This scan does not validate authenticated principal capabilities, H7 runtime behavior, full M5-5, integration or M8.

## H-A-842 documentation gate

After recording the receiver inventory, the fresh Harness `docs` profile passed all six checks, `overall_docs_passed=True`, cleanup passed, exit `0`; run ID `d638b26bec754824a2ffb332228aee5f`. Export: `F:\paralls-verification\thread-a\h7-inventory-docs-20261212-01\`; raw CLI log: `F:\paralls-verification\thread-a\h7-inventory-docs-20261212-01-cli.log`. Documentation consistency only.
