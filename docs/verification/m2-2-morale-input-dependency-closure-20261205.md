# M2-2 Morale input dependency closure for B

## Baseline

- A branch: `thread-a/ownership-bond-followup-20261121`
- Current A HEAD at verification: `69c576045f4d4b3578850df2d6e3db573bf633cd`
- `origin/integration`: `cd79102589670d64ac8d8b342dd91673c4d710e3`
- B branch inspected: `thread-b/m2-2-morale-read-20261129` at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`
- Required Python: `3.12.2`; SQLite: `3.43.1`.

## B-reported fixes and smallest independently based candidates

The independently based input foundation is the two-commit set below. Both commits directly parent `cd79102589670d64ac8d8b342dd91673c4d710e3` and are absent from `origin/integration`.

| SHA | Responsibility | Changed paths | Independent status |
| --- | --- | --- | --- |
| `9b7999289b4474f81d5802e134efd62f1803842a` | Pool foundation, production schema registration, OwnerCommitBuilder, timestamp-capable `PoolAuthorityService.initialize` | Pool runtime/schema, shared Owner base, registry and tests | Independently tested from its detached commit. Required as a runtime base for timestamped Morale input. |
| `9761ce2f836c134dd838a60f94ba70a301b10d4b` | Allow registered hierarchical Organization reference `organization:garrison:east@1` while rejecting malformed forms | Organization qualification runtime and tests | Independently tested from its detached commit. Requires the qualification runtime already present in the integration baseline. |

The current A branch has equivalent fixes in `d2db862f` and `7fa0ea22`, but those commits are descendants of A-only migration work and are not the narrow integration candidates listed above. The direct-base candidate pair is therefore the reviewable input fix set. It does not by itself implement the Morale reader.

## Fresh verification

### Current A branch combined interface regression

Command, from the A worktree `backend` directory, with `PYTHONPATH` set to that backend:

```powershell
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -c "import sys, sqlite3, app; print(sys.version); print(sqlite3.sqlite_version); print(app.__file__)"
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest tests/test_pool_runtime.py tests/test_organization_qualification_runtime.py -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\rb002-rb003-fresh-20261205-03\pytest-tmp
```

Raw result:

```text
3.12.2
3.43.1
F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py
63 passed, 2 warnings in 0.77s
exit code 0
```

Raw output directory: `F:\paralls-verification\thread-a\rb002-rb003-fresh-20261205-03\`.

### Detached Pool candidate

- Commit: `9b7999289b4474f81d5802e134efd62f1803842a`.
- `app.__file__`: `F:\codex-temp\verify-rb-pool-20261205\backend\app\__init__.py`.
- Command: `python -m pytest tests/test_pool_runtime.py -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\rb002-pool-20261205-03\pytest-tmp` using the required Python 3.12.2 executable and checkout `PYTHONPATH`.
- Result: `22 passed, 2 warnings in 0.27s`, exit `0`.
- Raw output: `F:\paralls-verification\thread-a\rb002-pool-20261205-03\`.

### Detached Organization reference candidate

- Commit: `9761ce2f836c134dd838a60f94ba70a301b10d4b`.
- `app.__file__`: `F:\codex-temp\verify-rb-org-20261205\backend\app\__init__.py`.
- Command: `python -m pytest tests/test_organization_qualification_runtime.py -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\rb003-org-20261205-03\pytest-tmp` using the required Python 3.12.2 executable and checkout `PYTHONPATH`.
- Result: `40 passed, 2 warnings in 0.35s`, exit `0`.
- Raw output: `F:\paralls-verification\thread-a\rb003-org-20261205-03\`.

The first attempt for each run returned pytest fixture setup errors because the requested `--basetemp` parent did not exist. Those attempts did not execute affected test bodies. The successful reruns used newly created, unique F-drive directories. Their original logs remain in the earlier `...-02` directories.

## B baseline and remaining integration dependencies

Static inspection of B SHA `8e83b7c63a135cf274e00d0220a9f05a802b39ed` found:

- `PoolAuthorityService.initialize` has no `event_time` parameter on B's current branch.
- B's branch has no `backend/app/gameplay/organization_qualification_runtime.py`.
- B's `read_as.py` has no positive Morale reader path. It only checks qualification for recipient-private Information facts.
- B therefore has not yet consumed an A Morale reader implementation or a complete positive Morale reader baseline.

For B to run its Morale acceptance tests on the shared baseline, the merge executor must first review the two direct-base candidate commits above, or an equivalent already merged closure. A reader-capable integration baseline additionally requires the A Morale input/runtime and reader dependencies. The reader dependencies are substantially broader than the two interface fixes and must be submitted as their own explicit, path-reviewed set. Do not use A's full branch tip as a substitute.

The qualification runtime contract is present in current `origin/integration`, while the hierarchical-reference adjustment is not. The Pool runtime is absent from `origin/integration`. No integration or main ref was changed during this work.

## Evidence levels and uncovered work

- **Verified:** Current A combined Pool/Organization interface suite and the two isolated direct-base candidate suites as recorded above.
- **Static only:** B branch inventory at SHA `8e83b7c6`; candidate ancestry and changed paths; absence of a positive Morale `GameplayReadAs` implementation on that B SHA.
- **Not verified:** Applying or merging candidates to integration; B's Morale reader after consuming them; cross-role and cross-faction matrix; real casualty `100 -> 75` through B's reader; session/authoritative-clock wiring; B's durable reopen and checkpoint-plus-tail reader acceptance; full backend; Harness `all`; deployment; live Unreal transport; complete siege.

The isolated A-side Morale reader and checkpoint-tail evidence remains in `m2-2-morale-read-as-20261205.md` and `m2-2-morale-reader-reopen-checkpoint-tail-20261205.md`. It does not constitute B's acceptance.

## P-1 credential scan

- Scope: this evidence file and the added lines in `board.md`, `handoff.md`, and `daily/2026-12-05.md` for this unit.
- References checked: `origin/main` and protocol base `3934bba6548300aee8489aacd938fa6d653de064`.
- Raw output:

```text
P-1 scan additions and new evidence file
References checked: origin/main and 3934bba6548300aee8489aacd938fa6d653de064
Matches: 0
```
