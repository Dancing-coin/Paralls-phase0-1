# M3-3 LifeState case-death current-tip recheck

## Baseline

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD before documentation commit: `91d497783c45ad3a8e3edeb3467f979aa010770a`
- Python: `3.12.2` from `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- SQLite: `3.43.1`

## Verification

The focused command was:

```text
python -m pytest -q backend/tests/test_life_state_case_death_caller.py backend/tests/test_life_state_replay_participant.py
```

Result: `27 passed, 2 warnings` with exit code 0.

This covers canonical case-death admission, malformed or forged source receipts, exact and changed retries, stale revisions, durable reopen, lost append response recovery, terminal-source checks, and replay reconstruction.

The registered selection `docs/verification/selection/m3-3-life-state-case-death-replay.json` was also run through `docs/verification/absorb-main-3bf3418e/compare_selection.py` against `F:\codex-temp\paralls-merge-baseline-20261119-m`.

Comparator result: `selected=1 problems=2 improvements=0`. The selected node was `passed -> missing` in the frozen baseline because that baseline lacks the test file. This is recorded as unverified and does not count as a zero-difference pass.

## Status

- **已验证**: current-tip focused LifeState case-death and replay tests, environment, import path, and SQLite version.
- **仅静态**: mapping of this result to the broader M3-3 replay inventory.
- **未验证**: frozen comparator equivalence, repository-wide M3-3 closure, full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege.

This recheck does not claim M3-3 or Architecture v2 completion.
