# M1-3 Pool current-tip revalidation

## Baseline and environment

- Tested A code HEAD: `a526136fe9a24bfc4e535a01a3d2b0835eb78465`.
- Python `3.12.2`; SQLite `3.43.1`.
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`; `app.__file__` resolved to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- `TEMP`, `TMP`, `TMPDIR`, pytest basetemp, and verification output were placed under `F:/paralls-verification/thread-a/m1-3-pool-current-tip-a526136f-20261204-01/`; `PYTHONDONTWRITEBYTECODE=1` was set.
- The registered M1-3 Pool selection contains 50 test nodes and was invoked from the backend directory by `run-pool-selection.py`.

## Results

| Verification | Result |
|---|---|
| Registered M1-3 Pool selection | `50 passed, 6 warnings`, exit 0 |
| Frozen ownership | `selected=24 problems=0 improvements=0` |
| Frozen modifier | `selected=12 problems=0 improvements=0` |
| Frozen equipment | `selected=87 problems=0 improvements=0` |
| Frozen inventory | `selected=56 problems=0 improvements=0` |
| Frozen shared-replay | `selected=990 problems=0 improvements=0` |

The frozen groups used `docs/verification/absorb-main-3bf3418e/compare_selection.py`. Raw logs, batch outcomes, environment, and exit codes are under `F:/paralls-verification/thread-a/m1-3-pool-current-tip-a526136f-20261204-01/`.

## Scope and remaining work

- **Verified**: the current A Pool registered selection and all five frozen comparisons at the recorded A code tip.
- **Not verified**: full backend, Harness all, production Gate values, deploy-time Pool/Morale writer assembly, subject-facing `GameplayReadAs`, integration of Pool/Morale into the common baseline, complete siege, and M1-3 U1–U11 as a whole.
- Pool temporal production scheduling remains dependent on M1-5 scheduler and lifecycle contracts. M1-3 and Architecture v2 remain incomplete.

P-1 scanned the staged report and coordination additions across five credential-pattern families and found zero hits. Raw output is `F:/paralls-verification/thread-a/m1-3-pool-current-tip-a526136f-20261204-01/p1-scan.log`.
