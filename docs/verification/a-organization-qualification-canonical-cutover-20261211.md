# Organization qualification canonical collection cutover

Date: 2026-12-11

## Scope and approved semantics

This is a mixed A-worktree implementation and verification record. It implements the confirmed one-collection-stream-per-Organization contract using a domain-separated SHA-256 scope ID derived from the complete `organization_ref`. Canonical command `expected_revision`, event `stream_revision`, and payload `source_revision` use the collection stream revision. Existing v1 per-key streams, event meanings, revisions, and receipts remain unchanged and readable.

The first write to each `(subject_ref, selector)` commits a cutover marker and canonical v2 qualification event atomically. The marker pins the legacy stream head, last event ID, and cutover tick. It also includes a read-revision fence for the legacy stream so a concurrent legacy append causes the batch to reject. Reads fold the frozen legacy prefix followed by canonical events. They return `unknown` if the collection history, receipt, marker, frozen head, revision chain, or event payload is invalid.

## Changed paths

- `backend/app/gameplay/event_store.py` permits a supplied EventSchema registry only when it is a strict-or-equal superset of the persisted registry and all old `(event_type, schema_version, schema_digest)` entries are unchanged. The active registry is the supplied superset. Existing write metadata refresh persists it in the same transaction as the first append. Snapshot restore applies the same rule.
- `backend/app/gameplay/organization_qualification_event_schema.py` retains qualification v1 and registers canonical qualification v2 plus the cutover marker schema.
- `backend/app/gameplay/organization_qualification_runtime.py` adds the canonical stream identity, atomic cutover, collection CAS, legacy/canonical dual-read, receipt validation, and fail-closed history checks.
- `backend/tests/test_gameplay_event_schema_registry.py` covers durable and in-memory snapshot reopening with additive schemas, new-version append, subsequent reopen, and rejection of a changed saved digest.
- `backend/tests/test_organization_qualification_runtime.py` covers collection stream and revision behavior, multi-key append order, legacy cutover, old-schema database reopen, durable reopen, receipt/history validation, graph projection, and checkpoint plus tail replay.
- `backend/tests/test_morale_read_as.py`, `backend/tests/test_morale_websocket_read.py`, `backend/tests/test_morale_production_websocket.py`, `backend/tests/test_place_passability_runtime.py`, and `backend/tests/test_presence_production_websocket.py` use canonical collection revisions and validate existing read consumers against the new writer.

## Verification

Python is `3.12.2`, executable `D:\python\python.exe`. `PYTHONPATH` points to this A worktree's `backend`, and `app.__file__` resolves to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`. Pytest `TEMP`, `TMP`, `TMPDIR`, and output directories are under `F:\paralls-verification\thread-a\`.

| Scope | Command | Result | Raw output |
|---|---|---|---|
| Organization, schema registry, store contract, storage persistence/lazy restore, Morale and Presence readers/producers/WebSocket | `D:\python\python.exe -m pytest backend/tests/test_organization_qualification_runtime.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_gameplay_event_store_contract.py backend/tests/test_gameplay_event_store_persistence.py backend/tests/test_gameplay_event_store_lazy_restore.py backend/tests/test_morale_read_as.py backend/tests/test_morale_production_websocket.py backend/tests/test_morale_websocket_read.py backend/tests/test_place_passability_runtime.py backend/tests/test_presence_production_websocket.py -q` | `183 passed, 25 warnings`, exit 0 | `F:\paralls-verification\thread-a\a-organization-qualification-canonical-cutover-20261211-18\pytest-qualification-consumers-storage.log` |
| Whole repository pytest collection | `D:\python\python.exe -m pytest -v` | Collection stopped: `ModuleNotFoundError: No module named 'jsonschema'` in `scripts/verification/tests/test_motion_profile_contract.py`; exit 2. No backend tests were reported as failed in this attempt. | `F:\paralls-verification\thread-a\a-organization-qualification-canonical-cutover-20261211-15\pytest-full.log` |
| Backend full suite, initial run before adapting the remaining Morale call-site tests to collection revisions | `D:\python\python.exe -m pytest -v backend/tests` | `11,459 passed, 22 failed, 2 skipped, 2 xfailed, 244 warnings`, exit 1. Six failures were Morale tests still using legacy per-key revisions/event IDs. The other 16 are listed in the raw log and include calibration, Population cold-ready/Harness evidence, and recovery child Git config failures. This run is superseded for current results by the final run below. | `F:\paralls-verification\thread-a\a-organization-qualification-canonical-cutover-20261211-16\pytest-backend-full.log` |
| Backend full suite, after adapting Morale qualification tests to canonical collection revision/event semantics | `D:\python\python.exe -m pytest -v backend/tests` | `11,464 passed, 17 failed, 2 skipped, 2 xfailed, 244 warnings`, exit 1, in `1652.21s`. The six qualification/Morale failures from the preceding run are absent. | `F:\paralls-verification\thread-a\a-organization-qualification-canonical-cutover-20261211-19\pytest-backend-full.log` |

## Status and remaining gaps

Verified at mixed-worktree scope: the bounded tests above. The tests include old-schema database reopen followed by canonical cutover, but no clean-checkout or committed-code verification was run. No selection suite, Harness all, integration verification, or M8 acceptance was run.

Still open for target two: Organization top-level Owner declaration, qualification FactType Pack/Resolver model contract, production command route, and a qualification reader that consumes checkpoint state rather than reconstructing full history. The current checkpoint-plus-tail test proves replay equivalence for the persisted stream, not that `qualification_at` reads from the checkpoint.

The 17 remaining backend failures are `test_all_22_repaired_budgets_equal_fixed_official_usage`, `test_cold_ready`, fourteen `test_nested_gameplay_evidence` parameter cases, and `test_recovery_owner_probe_measures_original_startup_before_full_oracle`. Captured diagnostics include `KeyError: 'resource_bounds'` for cold-ready and child Git's `missing config value GIT_CONFIG_VALUE_0` for recovery. These failures remain unclassified against an unmodified baseline in this run and are not represented as passing. No attempt was made to edit the unrelated calibration or Population/Harness paths.

No commit, push, merge, integration/main update, or user-data cleanup was performed.
