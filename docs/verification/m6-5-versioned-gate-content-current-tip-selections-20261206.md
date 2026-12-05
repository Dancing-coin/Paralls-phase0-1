# M6-5 versioned Facility Gate content current-tip selections

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- Tested A tip: `d6f4c81d9a4cf4d72ca29565d07966e2697660a9`
- Backend source is unchanged from the focused M6-5 run at `09eb8e783680a660c999115aaf9b3043e719542c`; the intervening commits contain documentation updates.
- Python `3.12.2`, SQLite `3.43.1`
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- Raw comparer logs: `F:/paralls-verification/thread-a/m6-5-current-tip-selections-20261206-01/`

## Verified selections

Each manifest was run serially through `docs/verification/absorb-main-3bf3418e/compare_selection.py`. Every command returned exit code `0`.

| Selection | Selected | Problems | Improvements |
|---|---:|---:|---:|
| M6-5 Facility integrity | 5 | 0 | 0 |
| M6-5 Gate profile contract | 19 | 0 | 0 |
| M6-5 layered Gate execution | 29 | 0 | 0 |
| M6-5 Information report source | 26 | 0 | 0 |
| M6-5 Organization roster | 3 | 0 | 0 |
| M6-5 Place output types | 3 | 0 | 0 |
| M6-5 Presence passability | 8 | 0 | 0 |
| M6-5 production wiring | 6 | 0 | 0 |
| Frozen Ownership | 24 | 0 | 0 |
| Frozen Modifier | 12 | 0 | 0 |
| Frozen Equipment | 87 | 0 | 0 |
| Frozen Inventory | 56 | 0 | 0 |
| Frozen shared-replay | 990 | 0 | 0 |

Raw per-selection summaries are in `01-m6-5-facility-integrity.log` through `13-shared-replay.log` in the output directory above.

## Conclusion and limits

- The approved versioned Facility Gate content and these registered selections are verified on the A branch at the stated depth.
- The focused test result remains `267 passed, 6 warnings`, exit `0`, from the same backend source tree, recorded in `docs/verification/m6-5-versioned-gate-content-current-tip-20261206.md`.
- This is A-branch evidence. It does not establish integration or deployment activation, a full siege run, full backend success, Harness `all`, live Unreal transport, M6-5 completion, or Architecture v2 completion.
- No `integration` or `main` ref was changed.
