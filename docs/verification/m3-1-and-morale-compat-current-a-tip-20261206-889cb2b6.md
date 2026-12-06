# M3-1 and Morale compatibility current A-tip revalidation

## Code and environment

- Tested A branch tip: `889cb2b60c39ae20b6b9b40fea7c27048798ba39`.
- The backend and packs source tree is unchanged from `c246f195057f789ba6438eeeeed5af180203a25b`; commits since then contain coordination and verification documents only.
- Python: `3.12.2` at `F:\codex-temp\thread-a-python312\Scripts\python.exe`.
- SQLite: `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- New output roots: `F:\paralls-verification\thread-a\m31-current-889cb2b6-20261206-01\` and `F:\paralls-verification\thread-a\m31-current-889cb2b6-20261206-02\`.

## Focused M3-1 verification

The command ran `test_owner_commit_builder.py`, Ownership, Credential, Holdings, Pool, Organization qualification, Morale refold/read, and Production Process/receipt tests from the A worktree with `-p no:cacheprovider` and an F-drive `--basetemp`.

Result: `202 passed, 2 warnings in 4.19s`, exit `0`. Raw output is `F:\paralls-verification\thread-a\m31-current-889cb2b6-20261206-01\focused.log` and environment output is `environment.log` in the same directory.

## Registered M3-1 selection

Command:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe docs\verification\absorb-main-3bf3418e\compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\selection\m3-1-owner-commit-builder.json --output F:\paralls-verification\thread-a\m31-current-889cb2b6-20261206-02\selection
```

Result: `selected=7 problems=0 improvements=0`, exit `0`. Raw output is `F:\paralls-verification\thread-a\m31-current-889cb2b6-20261206-02\compare.log`.

All 133 registered selections (859 selected-node occurrences) were previously run at `c246f195` with zero problems or improvements. The A backend and packs tree is unchanged from that code tip. This entry does not claim a fresh rerun of all 133 manifests.

## R-B-002/R-B-003 delivery relationship

- The compatibility implementation is commit `a94f98bb10c0b3cb511ffbcf39d88ceb7182a19e`, whose parent is the fetched B reader tip `8e83b7c63a135cf274e00d0220a9f05a802b39ed`.
- It changes only `event_schema_registry.py`, Organization qualification schema/runtime, Pool runtime, and their tests. It is a direct child delivery and can be applied without selecting the rest of A's branch.
- A-side focused tests and selection results are recorded above and in earlier R-B evidence. B's reader branch remains at its parent until B consumes the commit. This evidence does not establish B reader acceptance.

## Gate status and limits

- M3-1's focused tests and its registered selection pass at the current A tip. Its broader gate remains pending because the full backend at code-equivalent commit `49a900dd` failed with `5 failed, 11164 passed, 2 skipped, 2 xfailed`, exit `1`. See `full-backend-current-tip-20261206-49a900dd.md` for triage.
- Harness `all`, U1-U10 full acceptance, integration application, deployment, live Unreal transport, complete siege, and B's positive Morale reader matrix were not verified here.
- No runtime source changed in this revalidation. `integration` and `main` were not modified.
