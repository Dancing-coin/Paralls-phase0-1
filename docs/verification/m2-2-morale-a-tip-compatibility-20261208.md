# M2-2 Morale A-tip compatibility recheck — 2026-12-08

- Source: A tip `570cf04b0c2fcfeb1fbd6bfe9e3d114dbfca2331`.
- Environment: Python `3.12.2` from `D:/python/python.exe`, SQLite `3.43.1`, `app.__file__` resolved to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- Command: `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend D:/python/python.exe -m pytest backend/tests/test_morale_read_as.py backend/tests/test_morale_production_websocket.py backend/tests/test_pool_checkpoint.py backend/tests/test_organization_qualification_runtime.py -q`
- Result: `71 passed, 9 warnings`, exit `0`. Raw output: `F:/paralls-verification/thread-a/morale-a-tip-combined-20261208-01/pytest.log`.

## Dependency conclusion

B commit `89e9e5f7` cannot be cherry-picked onto this A tip as-is. Its Pool hunk is based on the pre-checkpoint implementation and conflicts with A's checkpoint-consuming Pool projector. Applying it wholesale would remove A's checkpoint APIs. A already contains equivalent `PoolAuthorityService.initialize(event_time=...)`, idempotency binding, hierarchical Organization references, and checkpoint-backed Pool/Morale reads.

B's reader commit remains a functional reference, but the A-tip compatibility run verifies the corresponding paths already present in A. This evidence does not establish B branch publication or close M2-2/U7.

## B action required

B should provide a reachable combined delivery SHA based on a shared baseline with the full parent chain and correct upstream. The delivery must independently verify WebSocket session/actor binding, delivery-aware principal propagation, full Pool event-stream consumption with checkpoint + tail equivalence, historical granted/revoked/expired/unknown qualification, cross-role/faction isolation, durable reopen, duplicate reads, and zero writes on denied or unknown reads. B should include focused raw output and the frozen `24/12/87/56/990` selection results. No additional Organization qualification input is required from A.

Presence remains separately dependent on Facility/Production authority, event time, source revision, and production Gateway/L5 evidence.

`gate-03` content is versioned in A commit `9a97a7282d80e94099009fafa14315900f92d444`; deployment loading and production execution remain unverified.
