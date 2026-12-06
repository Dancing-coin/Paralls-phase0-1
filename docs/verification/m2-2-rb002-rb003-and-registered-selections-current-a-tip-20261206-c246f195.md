# M2-2 R-B-002/R-B-003 and registered selections at current A tip

## Baseline and environment

- Tested commit: `c246f195057f789ba6438eeeeed5af180203a25b` on `thread-a/ownership-bond-followup-20261121`.
- Python: `3.12.2`, launched from `F:\codex-temp\thread-a-python312\Scripts\python.exe`.
- SQLite: `3.43.1`.
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- New focused-run output: `F:\paralls-verification\thread-a\rb002-rb003-current-c246f195-20261206-01\`.
- Registered-selection output: `F:\paralls-verification\thread-a\m31-all-registered-current-c246f195-20261206-01\`.

## Focused verification

Command:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\rb002-rb003-current-c246f195-20261206-01\pytest-tmp -q backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_morale_read_as.py
```

Result: `74 passed, 2 warnings in 1.31s`, exit code `0`. Raw environment and pytest output are `environment.log` and `focused.log` in the focused-run directory.

The Pool tests cover backward-compatible optional initialization `event_time`, persisted timestamp and idempotency binding. The Organization qualification tests cover `organization:garrison:east@1`, malformed-reference rejection, and durable qualification history. Morale refold/read tests were included as consumers of these inputs.

## Registered selections

All `133` manifests under `docs/verification/selection/*.json` were compared serially against this A code tip. The raw directory has `133` comparer logs plus environment and summary files. Summing the comparer `selected=` values gives `859` node occurrences. All 133 logs report `problems=0 improvements=0`; the summary records exit code `0` for every manifest.

Raw per-selection output and the manifest/exit summary are under `F:\paralls-verification\thread-a\m31-all-registered-current-c246f195-20261206-01\`.

## Status and limits

- **Verified on A:** R-B-002 Pool initialization time support and R-B-003 hierarchical Organization reference support pass the focused current-tip tests. The 133 registered selection comparisons also pass on A's current code tree.
- **Static/current coordination evidence:** B's reported reader tip `8e83b7c6` and the independently tested compatibility commit `aed65fda` have divergent bases. A-side tests do not establish that B has consumed the fixes.
- **Not verified:** B positive Morale `GameplayReadAs` acceptance, complete M2-2/U7, integration application, full backend, Harness `all`, deployment, live Unreal, complete siege, and Architecture v2 completion.
- No B-owned files or `integration`/`main` refs were changed.
