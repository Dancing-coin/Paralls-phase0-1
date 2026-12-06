# M3-3 A-owned replay path audit

## Scope

- Snapshot: `33b2c423a68670963dc1bab09c72f0cd451a99ff` on `thread-a/ownership-bond-followup-20261121`.
- This audit covers A-owned migrated paths only. It does not classify shared-boundary, B-owned, or unassigned runtimes.
- No runtime code changed in this audit.

## Static evidence

The A-owned paths were inspected with `rg` for `get_by_idempotency`, `get_idempotency_record`, and `replay_duplicate`.

| Path | Replay handling observed | Result |
|---|---|---|
| `credential_runtime.py` | `_duplicate` delegates to `replay_duplicate` with legacy event-type compatibility | Verified statically |
| `ownership_runtime.py` | command paths validate existing receipts with `replay_duplicate`, including expected event vectors | Verified statically |
| `land_right_runtime.py` | `_duplicate` delegates to `replay_duplicate` | Verified statically |
| `pool_runtime.py` | `_duplicate` delegates to `replay_duplicate` | Verified statically |
| `organization_qualification_runtime.py` | history validation and command retry both use `replay_duplicate` | Verified statically |
| `package_migration_runtime.py` | migration retry uses `replay_duplicate` before append | Verified statically |
| `production_process_runtime.py` | lifecycle and legacy reconciliation paths use `replay_duplicate` plus source-transaction checks | Verified statically |

The shared helper validates the idempotency digest, committed transaction identity, event count, event IDs, event ordering, event types when supplied, global sequence range, and resulting stream revisions. This audit found no additional A-owned custom replay path that can be fixed without changing another owner or a shared boundary.

## Fresh focused verification

- Python `3.12.2` from `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`.
- SQLite `3.43.1`.
- `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Command: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py --basetemp F:\paralls-verification\thread-a\rb002-rb003-a-head-33b2c423-20261206-02\pytest-temp`.
- Result: `63 passed, 2 warnings`, exit `0`.
- Raw output: `F:\paralls-verification\thread-a\rb002-rb003-a-head-33b2c423-20261206-02\pytest.log`.

## Boundaries and remaining work

- M1-2 production Holdings integration remains blocked by the shared `inventory_runtime.py` boundary.
- M1-5 remains incomplete because authoritative tick and exit namespaces, scheduler ownership, temporal instance persistence, package migration, Pool settlement, and domain adoption contracts are still open.
- M3-3 repository-wide replay coverage remains incomplete for shared, B-owned, and unassigned paths.
- No full backend, Harness `all`, integration application, deployment, live Unreal transport, or complete siege was run in this audit.

## Conclusion levels

- A-owned replay routing: **仅静态**.
- Pool and Organization qualification compatibility inputs: **已验证** by the focused run above.
- Repository-wide R2 completion and Architecture v2 completion: **未核实**.
