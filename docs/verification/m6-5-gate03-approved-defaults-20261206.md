# M6-5 Gate-03 approved default content profile

## Scope and decision

The project owner approved the existing Gate-03 values as the first formal content version on 2026-12-06. The implementation supplies those values as the application default while preserving `SIEGE_FACILITY_GATE_PROFILES_JSON` as an explicit deployment override.

The version-1 profile sets integrity to `0..100`, initial integrity to `100`, breach entry below `40`, breach exit above `45`, and battering-ram impact to `-20`. Durability and latch durability each use `0..100` with initial value `100`.

## Baseline and verification

- Worktree: `F:\codex-temp\a-morale-b-reader-compat-20261206`
- Branch: `thread-a/morale-b-reader-compat-20261206`
- Code baseline: `d50d66769159893908e57a6e1867f5f9f043b608`
- Code commit: `b23b3046`
- Python: `3.12.2` from `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\a-morale-b-reader-compat-20261206\backend`
- `app.__file__`: `F:\codex-temp\a-morale-b-reader-compat-20261206\backend\app\__init__.py`
- Focused result: `44 passed, 6 warnings`, exit code `0`.

Frozen selection results from `docs/verification/absorb-main-3bf3418e/compare_selection.py`:

| Selection | Result |
|---|---|
| `m6-5-gate-profile-contract.json` | `selected=19 problems=0 improvements=0` |
| `m6-5-impact-gate-layered-execution.json` | `selected=29 problems=0 improvements=0` |
| `m6-5-production-wiring.json` | `selected=6 problems=0 improvements=0` |

Raw output is retained at `F:\paralls-verification\thread-a\m6-5-gate03-approved-defaults-20261206-01\`. `focused.log` and the three selection logs contain the command output.

## Coverage and limits

- **Verified:** default settings instantiate the approved Gate-03 profile, layered Facility initialization, explicit environment override, and all three selections with zero problems and improvements.
- **Static:** profile values are supplied by application configuration and can be overridden by `SIEGE_FACILITY_GATE_PROFILES_JSON`.
- **Not verified:** full backend suite, Harness `all`, deployment environment loading, live Unreal transport, or a complete siege playthrough.
- M6-5 and Architecture v2 remain incomplete.
