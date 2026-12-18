# Presence production read-as current A-worktree verification

Date: 2026-12-12  
A branch: `thread-a/ownership-bond-followup-20261121`  
A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Scope: mixed A worktree, not an isolated commit or integration checkout

## Environment

- Python `3.12.2`, SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- `TEMP`, `TMP` and `TMPDIR` used `F:\t`. Pytest output remained on F.

## Focused verification

From the A repository root:

```powershell
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest -q -p no:cacheprovider backend/tests/test_presence_production_websocket.py backend/tests/test_population_presence_production.py backend/tests/test_place_passability_runtime.py --basetemp F:\paralls-verification\thread-a\presence-read-as-current-a-20261212-01\pytest-temp
```

Result: `35 passed, 24 warnings in 48.49s`, exit `0`.

Coverage includes a signed physical breach input, committed Facility/Presence source events, authenticated WebSocket session binding, actor/faction/organization/place isolation, missing qualification rejection, historical qualification timing, source event time and revision, current/future tick rejection, durable reopen, and zero-write read behavior. This documents only the cases exercised by the named tests. It does not establish full M2-2/U7 or the complete siege.

Raw output: `F:/paralls-verification/thread-a/presence-read-as-current-a-20261212-01/pytest.log`. The same directory contains the verified interpreter/import environment and pytest exit code.

## Registered selections

The frozen comparison script replayed four registered A selections serially on the same mixed worktree:

| Selection | Result |
|---|---:|
| `m2-2-presence-websocket-route.json` | `selected=1 problems=0 improvements=0` |
| `m2-2-presence-read-as.json` | `selected=29 problems=0 improvements=0` |
| `m2-2-facility-presence-source-contract.json` | `selected=112 problems=0 improvements=0` |
| `m6-5-presence-passability.json` | `selected=8 problems=0 improvements=0` |

All comparison commands exited `0`. Raw outputs are under `F:/paralls-verification/thread-a/presence-read-as-current-a-selections-20261212-01/`.

## Status and limits

This is current mixed A-worktree evidence for the Presence production input/read route and the four listed selections. It strengthens target-two standards 2, 4 and 10 without closing any standard. Presence Owner declaration and canonical invariant closure, complete M2-2/U7 caller audit, all-domain read classification, full backend, Harness `all`, clean checkout, integration, deployment, live Unreal and M8 remain incomplete or unverified. The current full-backend result remains the separately recorded failed run. No source code, event contract, refs, commit, push or merge changed in this verification.

## Documentation gate

After H-A-844 and the target-two matrix update, the Harness `docs` profile passed all six checks, `overall_docs_passed=True`, cleanup passed, exit `0`; run ID `592400584fa54b86a9541d4f140f924d`. Export: `F:\paralls-verification\thread-a\presence-read-as-docs-20261212-01\`; raw CLI log: `F:\paralls-verification\thread-a\presence-read-as-docs-20261212-01-cli.log`. Documentation consistency only.
