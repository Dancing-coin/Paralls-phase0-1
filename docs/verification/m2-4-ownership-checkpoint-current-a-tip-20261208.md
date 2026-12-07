# M2-4 Ownership checkpoint current A-tip verification — 2026-12-08

## Scope and source

- A worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Source HEAD: `039c025cb3fd7c9ee8a15910bc767abc97e6496e`
- This is current-tip verification for the existing Ownership checkpoint implementation. No runtime source was changed in this unit.

## Environment

- Python: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`, version `3.12.2`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- SQLite: `3.43.1`
- `TEMP`, `TMP`, and `TMPDIR` used F-drive paths under `F:\paralls-verification\thread-a\tmp`.

## Verified commands and results

Focused command:

```text
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests/test_ownership_checkpoint.py
```

Raw output: `F:\paralls-verification\thread-a\m24-ownership-checkpoint-current-a-tip-039c025c-20261208-04\pytest.log`

Result:

```text
40 passed, 2 warnings in 0.86s
EXIT=0
```

Frozen Ownership selection command:

```text
F:\codex-temp\paralls-g0-py312\Scripts\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\absorb-main-3bf3418e\ownership.json --output F:\paralls-verification\thread-a\m24-ownership-checkpoint-current-a-tip-039c025c-20261208-07
```

Raw output: `F:\paralls-verification\thread-a\m24-ownership-checkpoint-current-a-tip-039c025c-20261208-07\compare.log`

Result:

```text
selected=24 problems=0 improvements=0
EXIT=0
```

Frozen shared-replay selection command:

```text
F:\codex-temp\paralls-g0-py312\Scripts\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\absorb-main-3bf3418e\shared-replay.json --output F:\paralls-verification\thread-a\m24-ownership-checkpoint-current-a-tip-039c025c-20261208-08
```

Raw output: `F:\paralls-verification\thread-a\m24-ownership-checkpoint-current-a-tip-039c025c-20261208-08\compare.log`

Result:

```text
selected=990 problems=0 improvements=0
EXIT=0
```

An earlier attempt created the selection output directory before invoking the comparison script. The script correctly rejected that pre-existing directory with `FileExistsError` and exit `1`. It is retained as a process diagnostic at `F:\paralls-verification\thread-a\m24-ownership-checkpoint-current-a-tip-039c025c-20261208-05\`. It is not counted as verification evidence.

## Status

- **已验证**: current-tip focused Ownership checkpoint tests, frozen Ownership selection, frozen shared-replay selection, F-drive Python/import/SQLite environment.
- **仅静态**: completeness of aliased, dynamic, and external checkpoint consumers. The selection and focused tests cover registered paths only.
- **未验证**: full backend, Harness all, deployment, live Unreal, complete siege, full U7/U9, independent integration transplant, automatic checkpoint scheduling and production D6 budget.
- B Morale remains outside this unit. B must publish a reachable combined SHA with the required production session/actor, principal propagation, Pool full-stream and checkpoint-tail evidence before A counts it as a shared baseline.

## Rollback

No source code changed in this unit. There is no new runtime commit to revert.
