# Machine declaration validation — exact A commit

## Commit and environment

- A commit: `09bb97f2cbcce943aa70ff2aa1f89c4e24940047`
- Parent: `693e5466c9686abd6d9d839f5191ff388134180e`
- Commit scope: `rule_pack_validator.py`, its tests, and the 13-node Machine selection manifest.
- Verification used a clean detached checkout at the exact commit in `F:\codex-temp\machine-09bb97f2-verify`. The focused test command ran with that directory as its current working directory.
- Python: `3.12.2`, executable `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`.
- SQLite: `3.43.1`.
- `app.__file__`: `F:\codex-temp\machine-09bb97f2-verify\backend\app\__init__.py`.
- `PYTHONPATH` pointed to that checkout's `backend`; pytest temp and selection outputs were on F.

## Focused tests

Command:

```text
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest -q --basetemp F:\paralls-verification\thread-a\machine-definition-validation-09bb97f2-20261209-03\pytest-temp backend/tests/test_rule_pack_validator.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_life_state_case_death_caller.py backend/tests/test_life_state_replay_participant.py backend/tests/test_credential_pack_schema_boundary.py backend/tests/test_siege_information_runtime.py
```

Result: `240 passed, 6 warnings`, exit 0. The suite covers generic declaration rejection/acceptance, Facility Gate and LifeState domain paths, Credential pack validation, and Information package loading.

Raw pytest output and exit code are in `F:/paralls-verification/thread-a/machine-definition-validation-09bb97f2-20261209-03/pytest-temp/`. Exact-SHA import/environment confirmation is in `F:/paralls-verification/thread-a/machine-definition-validation-09bb97f2-20261209-04/`. An earlier invocation did not run from the detached checkout and is excluded from this evidence.

## Frozen selections

| Selection | Result | Exit |
|---|---|---:|
| `machine-definition-consistency.json` | `selected=13 problems=0 improvements=0` | 0 |
| `m5-5-facttype-refold.json` | `selected=38 problems=0 improvements=0` | 0 |

Raw comparison outputs are in `F:/paralls-verification/thread-a/machine-definition-validation-09bb97f2-20261209-01/machine-definition-consistency/` and `.../m5-5-facttype-refold/`. `compare_selection.py` passed `--repo` for the exact detached commit, and its runner sets the pytest working directory to that repo's backend. Environment confirmation is in the adjacent `...-04/` directory.

## Scope and open work

- **Branch verified**: yes, exact commit and listed tests/selections.
- **Entered integration and reverified**: no.
- **Accepted by the other thread on this baseline**: not verified.
- The change validates package declaration consistency only. It does not implement generic state evaluation, condition truth/unknown handling, pending/locked lifecycle production, revision-triggered reevaluation, or durable Machine event replay. LifeState and Gate runtime evidence remains domain-specific.
- Full backend, Harness all, U9, integration composition, deployment, live Unreal, complete siege, and overall six-primitive acceptance were not run by this verification.
