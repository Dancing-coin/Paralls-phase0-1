# M1-5 Process EventSchema factory closure — 2026-12-12

## Scope and provenance

This records the current A-worktree fix for the Production Process event schema factory. Source HEAD is `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` on `thread-a/ownership-bond-followup-20261121`; the branch remains eight commits behind `origin/thread-a/ownership-bond-followup-20261121`. The implementation and test are uncommitted additions to the retained mixed worktree. No other existing changes were reverted or replaced, and no commit, push, merge, or integration/main ref changed.

## Finding and change

`production_process_event_schema.py` already declared seven Production Owner event registrations for `started`, `step_done`, `interrupted`, `resumed`, `completed`, `failed`, and `cancelled`. `create_stormnight_event_schema_registry()` did not call that module's registration function. A runtime lookup therefore raised `EventSchemaRegistryError(event_schema_unregistered)` for `gameplay.construction_production.process_started@1`.

The A-owned factory now imports and calls `register_production_process_event_schemas`. It adds only those existing v1 declarations. Event names, versions, payload definitions, Owner stream, recipe descriptor contracts, and event meanings were not changed. `recipe_production@2` remains the distinct content/family contract; this registration does not introduce generic `gameplay.process.*` Owner events.

The regression test `backend/tests/test_production_process_event_schema_factory.py` checks all seven exact registrations, schema declaration discovery, and the existing `construction_production` FactType domain mapping.

## Test-first evidence

Before the factory change, the new test failed as expected with `event_schema_unregistered` for `gameplay.construction_production.process_started@1`. Raw RED output: `F:\paralls-verification\thread-a\process-event-schema-red-20261212-01\pytest.log`.

After the additive registration, the Process runtime/adapter, construction production start/finish/receipts, recipe content/descriptor, terminal Owner receipts, EventSchema registry, additive durable registry reopen tests, and new factory regression test returned `178 passed, 2 warnings in 4.24s`, exit `0`. Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH` and `app.__file__` were verified against A. Raw output and environment are under `F:\paralls-verification\thread-a\process-schema-wiring-green-20261212-01\`.

The passing test confirms schema registration and FactType domain discovery. It does not run the graph projection with a committed Process event, so P-3 runtime delivery is still unverified. This focused run also does not close scheduler cadence/catch-up ownership, authoritative tick namespace, pause/handoff lifecycle, versioned exit-condition inputs, Pool settlement, full backend, Harness `all`, integration, deployment, or M8.

## Full backend run on the mixed A worktree

After the focused run, the full backend suite was run from `backend/` with `PYTHONPATH` set to this worktree's `backend`:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -v
```

The output reported `collected 11522 items` and finished with `11495 passed, 23 failed, 2 skipped, 2 xfailed, 245 warnings in 1614.42s (0:26:54)`, pytest exit `1`. The launching wrapper printed `FULL_BACKEND_EXIT=1`; its own shell exit was `0`, so the pytest result is failure. Raw stdout/stderr is retained at `F:\paralls-verification\thread-a\process-schema-full-backend-20261212-01\pytest.log`; environment details are in `environment.log`. Python was `3.12.2`, SQLite `3.43.1`, and `app.__file__` resolved to this A worktree.

The 23 failures group as follows: one missing `tokenizers` module in a calibration contract test; one Combat visibility unpacking error; one cold-ready `resource_bounds` key error; fourteen nested gameplay-evidence cases failing while writing child report temp files; three Population mixed-verification cases raising `population_recovery_checkpoint_context`; two Presence production cases failing to find/retain `source_presence_event_id`; and one recovery-measurement subprocess failing because Git reported missing `GIT_CONFIG_VALUE_0`. The complete test names and tracebacks are in the raw log. These are observed failure modes only. Their relation to pre-existing baseline behavior or individual dirty changes has not been isolated.

The full run included and passed `test_ownership_bond_production_websocket_read_is_private_and_historical`. It therefore adds mixed-worktree evidence for the A-owned `main.py` route, but it does not establish a clean-checkout or integration result. The full run does not pass, and none of the 23 failures is attributed to the Process EventSchema factory without further isolation.

After writing the full-run result to the A board, handoff, daily and target-two matrix, the `docs` Harness profile was rerun. All six checks passed, `overall_docs_passed=True`, `overall_harness_passed=True`, cleanup passed, exit `0`. Export: `F:\paralls-verification\thread-a\process-schema-docs-20261212-03\`; raw command log: `profiles/docs/1/command.log`; run id `5605855e9260414bb571dcad6b071430`.

Cleanup of the pytest run's `pytest-temp/` directory was attempted only after resolving and checking that the target was beneath the unique run root. The command executor rejected recursive removal, so the 8,781 files (about 0.97 GB at inspection) remain. The raw log and environment were preserved. Cleanup is not completed.
