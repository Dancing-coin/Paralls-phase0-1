# M2-2 R-B-002/R-B-003 and M3-1 current A-tip verification

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- Tested HEAD: `ae1218a3b62657f92eadd5d1730ca39e36b2846a`
- Python: `3.12.2` at `F:\codex-temp\thread-a-python312\Scripts\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output root: `F:\paralls-verification\thread-a\rb002-rb003-current-ae1218a-20261206-2bfef92008cd4f98bb4d66b655cba2a4` and `F:\paralls-verification\thread-a\m31-frozen-current-ae1218a-20261206-fe452844ac184fa7a48eb51021ed3c62`.

## R-B-002 and R-B-003 interface checks

Command:

```powershell
& 'F:\codex-temp\thread-a-python312\Scripts\python.exe' -m pytest -p no:cacheprovider --basetemp '<new F: run directory>\pytest-temp' -q backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_morale_read_as.py
```

Raw output is in the first directory above (`env.log`, `focused.log`). Result: `74 passed, 2 warnings in 1.32s`, exit `0`.

- R-B-002: optional Pool initialization `event_time` is accepted, persisted and included in idempotency behavior. Existing callers remain compatible.
- R-B-003: `organization:garrison:east@1` is accepted, malformed references remain rejected, and qualification history remains readable after durable reopen.
- These checks establish the A-side interfaces. They do not establish that the candidates have been applied to `integration` or consumed and accepted by B.

## M3-1 frozen selection revalidation

Using `docs/verification/absorb-main-3bf3418e/compare_selection.py` against this A checkout, the five frozen selections returned:

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

Raw outputs are under the second directory above. The first interrupted shared-replay invocation produced no summary and is not counted. A fresh invocation completed with `selected=990 problems=0 improvements=0`.

This is frozen-selection evidence only. The 132 registered manifests / 852 node occurrences and full backend results referenced by older M3-1 evidence were not rerun at this HEAD. M3-1 remains open for its other gates and Architecture v2 acceptance.

## Not verified

- Integration transfer/application and B's Morale positive-read acceptance.
- Full backend, Harness `all`, deployment, live Unreal transport and complete siege.
- Full M3-1 acceptance, all registered selection manifests and U1–U10 reassessment.
- This evidence does not mark M2-2/U7, M3-1 or Architecture v2 complete.
