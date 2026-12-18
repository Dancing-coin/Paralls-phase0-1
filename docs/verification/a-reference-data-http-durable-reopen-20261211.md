# ReferenceData signed HTTP route durable-reopen probe — 2026-12-11

## Scope

This probe exercised the existing signed ReferenceData API route through FastAPI `TestClient`, then closed and reopened the SQLite `DurableGameplayEventStore`, rebuilt the runtime against the reopened store, and submitted the exact same signed receipt. It used the current mixed A worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` on `thread-a/ownership-bond-followup-20261121`.

The probe did not start the production ASGI server or its full lifespan, spawn a separate server process, or inspect deployed signer configuration. It does not establish process restart or deployment verification.

## Result

| Step | Result |
|---|---|
| First `POST /api/v2/information/reference-data-command` | HTTP `200`, `new_commit` |
| SQLite store close and reopen with the same EventSchema registry | Completed |
| Runtime rebuilt with the same configured test signer | Completed |
| Exact same signed receipt submitted through the route | HTTP `200`, `duplicate_replayed` |
| Persisted ReferenceData event count after retry | `1` |
| Event identity after retry | Same event ID as first response |
| Outbox dispatch calls | `2`, both for `world.reference_data.scoped_projection` |

This verifies route-to-writer behavior across a durable-store reopen within one Python process and one `TestClient`. It confirms receipt replay and no duplicate append. A real process restart and production HTTP deployment remain unverified.

## Environment and raw evidence

- Python `3.12.2`, executable `D:\python\python.exe`.
- SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Temporary database, probe script, environment record, runtime import check and raw output are under `F:\paralls-verification\thread-a\a-reference-data-http-durable-reopen-20261211-01\`.

Raw output is `probe.log`; the executed probe is `http-durable-reopen-probe.py`. It contains assertions for both HTTP responses, the idempotency statuses, event count, event ID equality, and outbox topic.

No repository code, test, Pack, ref, commit, push, merge, integration, or main ref was changed for this probe. Its result is mixed-worktree evidence only.

## Documentation Harness follow-up — 2026-12-12

After recording H-A-792 in the board, handoff, and daily log, a fresh `scripts/verification/harness.py --profile docs --export-evidence F:\paralls-verification\thread-a\a-main-exclusive-docs-20261212-01` run returned `overall_docs_passed=True`; all six checks were `proved`, `overall_harness_passed=True`, cleanup passed, and the process exited `0`. Python was `3.12.2`, SQLite was `3.43.1`, and `app.__file__` resolved inside the A worktree. The internal run scope and `TEMP`/`TMP`/`TMPDIR` were under F. Exported evidence is `F:\paralls-verification\thread-a\a-main-exclusive-docs-20261212-01\`; raw CLI output is `F:\paralls-verification\thread-a\tmp-a-main-exclusive-docs-20261212-01\harness.log`. This is documentation consistency evidence only.
