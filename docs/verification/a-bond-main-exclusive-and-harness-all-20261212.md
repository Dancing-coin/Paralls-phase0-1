# Bond `main.py` ownership and Harness `all` follow-up

Date: 2026-12-12  
A worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`  
Branch: `thread-a/ownership-bond-followup-20261121`  
HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Upstream: `origin/thread-a/ownership-bond-followup-20261121`; the A branch is 8 commits behind its locally cached upstream.  
Scope: current mixed A worktree. No source or refs changed in this follow-up.

## `main.py` ownership and Bond route

The current unified-thread rules in `docs/v2-coordination/PROTOCOL.md` and `BOUNDARIES.md` assign `backend/app/main.py` to A. The earlier shared-file label is historical. The Bond private WebSocket read route is already present in the A worktree, with session binding, actor allowance, authoritative tick, and `GameplayReadAs` checks. This follow-up made no `main.py` edit.

Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, and `app.__file__` under that worktree were verified. The corrected command was:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q -p no:cacheprovider backend/tests/test_ownership_bond_read_as.py backend/tests/test_websocket_connection_context.py::test_ownership_bond_read_requires_bound_actor_and_preserves_private_historical_scope backend/tests/test_morale_production_websocket.py::test_ownership_bond_production_websocket_read_is_private_and_historical
```

Result: `5 passed, 6 warnings in 5.16s`, exit `0`. The coverage includes historical reads, private access for the subject and target, outsider denial, active WebSocket session/actor binding, and the production WebSocket route. The first invocation named a nonexistent pytest node and exited `4` before the corrected run. Both outputs are retained in `F:/paralls-verification/thread-a/bond-main-route-a-exclusive-20261212-01/`.

## Harness startup diagnosis

The original Harness `all` startup failure was reproduced with a long F-rooted temp path. A temporary child-startup probe captured `FileNotFoundError` while `CharacterAgentSessionStore` wrote its migration marker from `backend/app/character_agent/storage/session_store.py:111`. The attempted path was 277 characters beneath `F:\paralls-verification\thread-a\harness-tmp\paralls-harness-...\profiles\character-agent-execution\1\...`. No application source was changed for diagnosis.

The same `character-agent-execution` profile passed without instrumentation when Python used the short, existing temp root `F:\t`: `overall_character_agent_execution_passed=True`, profile passed, cleanup passed, exit `0`. The F-rooted exported evidence is `F:/paralls-verification/thread-a/goal2-character-agent-execution-short-temp-20261212-01/`. The path-length correlation is strong; the exact Windows filesystem failure mechanism is not independently instrumented.

Harness `all` was then run with Python `3.12.2`, A-worktree `app.__file__`, and `TEMP=TMP=TMPDIR=F:\t`. It returned `13` profiles passed, `harness-embodied-task` failed, `66` profiles not executed, cleanup passed, exit `1`. Raw output is `F:/paralls-verification/thread-a/goal2-harness-all-short-f-temp-20261212-01/`, run id `9a4c4f5879b2483bbaee0d15123d6a3d`.

The failing profile's seven focused checks passed (`79 passed, 6 warnings`). Its Godot probe reported `live_backend.accepted=false` and received zero session events. The production handler for `embodied_interaction_session_probe` intentionally returns `session_access_unavailable` because the client chooses participant identities and cannot establish participant disclosure or consent authority. The verifier currently requires `accepted=true`. This is a verification-contract mismatch, not evidence to weaken the production authorization gate.

## Harness profile disposition

Keep the production denial for client-selected participants. If this repository-wide Harness profile is separately required to pass, align its probe with the existing uniform-denial/no-write contract, or provide a trusted server-side session fixture and real session binding before asserting a successful live projection. The formal M8 section does not list Harness `all` as an independent gate. It requires A1–A7 and B1–B3 evidence, measured B1–B4 performance, a full run with baseline refresh, and evidence for standards 1–11. Therefore this profile failure is recorded as a broader Harness result and does not create an M8 semantic ruling.

This evidence applies to the mixed A worktree. It is not isolated-commit, clean-checkout, integration, or M8 evidence. No commit, push, merge, or ref movement occurred.

## Fresh documentation gate after H-A-806 ledger correction

After recording the final H-A-806 disposition, the current A worktree passed `scripts/verification/harness.py --profile docs --python-exe D:\python\python.exe --export-evidence F:\paralls-verification\thread-a\h807-docs-final-20261212-01` with Python `3.12.2`. All six documentation checks were proved, `overall_docs_passed=True`, `overall_harness_passed=True`, and cleanup passed. Run ID: `89152d7bb1d3451995433bbd1f8fb861`. The run manifest binds this result to A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` plus dirty digest `75d6d005f15f1684969c9bc2c9d42daac902a55d96ef6885d90622a16a1ffa67`.

Raw report and runner manifest: `F:/paralls-verification/thread-a/h807-docs-final-20261212-01/`. The temporary run scope used existing short F-rooted path `F:\t` and Harness cleanup passed. This is documentation consistency evidence only; it does not change the failed `Harness all` or backend full-suite results.
