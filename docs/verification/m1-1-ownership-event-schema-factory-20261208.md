# M1-1 Ownership EventSchema factory slice

## Scope

Commit `794a83a0f91ca07a224e5ade53cdecdcc241360c` registers the existing Ownership v1 event types in the production EventSchema factory. It preserves event names, payloads, and schema version 1. The regression test also verifies that the event types resolve to the `ownership` graph domain.

This is bounded U3 evidence for EventSchema factory registration and FactType-domain mapping. It does not establish runtime delivery into the graph projection, the complete Owner declaration, a Bond FactType package, read visibility, or M1-1 completion.

## Environment

- Python `3.12.2` from `D:\python\python.exe`.
- SQLite `3.43.1`.
- Exact-commit `app.__file__`: `F:\codex-temp\a-ownership-schema-u3-verify-20261208-01\backend\app\__init__.py`.
- Exact-commit `PYTHONPATH`: `F:\codex-temp\a-ownership-schema-u3-verify-20261208-01\backend`.
- Exact-commit `TEMP`, `TMP`, `TMPDIR`, pytest basetemp, logs, and selection outputs were under `F:\paralls-verification\thread-a\`.

## Verification

| Check | Command or selection | Result |
|---|---|---|
| Regression red | `python -m pytest backend/tests/test_gameplay_event_schema_registry.py::test_ownership_event_schemas_are_registered_in_production_factory -q` before implementation | `1 failed, 1 warning`; `event_schema_unregistered` for `gameplay.ownership.right_granted` |
| Focused exact-commit test | `python -m pytest backend/tests/test_gameplay_event_schema_registry.py -q` at `794a83a0` | `17 passed, 1 warning`, exit 0 |
| Frozen Ownership selection | `compare_selection.py` with `ownership.json` at `794a83a0` | `selected=24 problems=0 improvements=0` |
| Frozen shared-replay selection | `compare_selection.py` with `shared-replay.json` at `794a83a0` | `selected=990 problems=0 improvements=0` |
| Full backend / Harness all | Not run for this narrow slice | Unverified |

P-1 scanned the code commit and staged documentation additions across assignment-shaped secrets, AWS access keys, GitHub tokens, JWTs, and private-key headers. Each family had zero hits.

Raw outputs are in:

- `F:/paralls-verification/thread-a/ownership-event-schema-u3-red-20261208-01/`
- `F:/paralls-verification/thread-a/ownership-event-schema-u3-exact-commit-794a83a0-20261208-01/`
- `F:/paralls-verification/thread-a/ownership-event-schema-u3-exact-ownership-794a83a0-20261208-01/`
- `F:/paralls-verification/thread-a/ownership-event-schema-u3-exact-shared-replay-794a83a0-20261208-01/`

The first red-test preflight left `TMPDIR` pointing at `D:\codex-temp\user-temp`. Python's `tempfile.gettempdir()` created and immediately removed its standard temporary probe there. The pytest basetemp and captured log were on F. All later preflights explicitly set `TEMP`, `TMP`, and `TMPDIR` to F.

## Remaining M1-1 gaps

- U1/U2/U7/U8 remain open for the Ownership declaration, Bond FactType identity/scope, rule-pack settings, and consumer visibility contract.
- Actual graph projection delivery was not exercised. The registry mapping is verified, while projection subscription and runtime delivery remain static-only for this slice.
- U4/U5 evidence remains bounded to the earlier Bond implementation paths. U9, U10 for this commit, U11 registration, full backend, and Harness all were not assessed here.
