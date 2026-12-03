# M1-5 Process selections at current A tip

## Source and environment

- Tested A HEAD `891c55c532d3fb2bca254670153aadd81ca6c93b`. Its only changes after the full-backend source HEAD `6a18f5ef982a92299cbdab52966d766c48611df5` are documentation and evidence files.
- Python `3.12.2`, SQLite `3.43.1`; `app.__file__` resolves to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- Raw output: `F:/paralls-verification/thread-a/m1-5-current-tip-891c55c5-20261204-01/`.

## Selection results

| Selection | Result |
|---|---|
| `m1-5-production-process-adapter.json` | `selected=28 problems=0 improvements=0` |
| `m1-5-temporal-process.json` | `selected=9 problems=0 improvements=0` |

Both runs used `docs/verification/absorb-main-3bf3418e/compare_selection.py`. This revalidates the production @2 adapter and shared temporal selection contracts against their registered expected outcomes at the latest code tree. It does not execute every registered selection.

P-1 scanned five credential-pattern families across the staged additions and returned `credential_pattern_hits=0`. Output: `F:/paralls-verification/thread-a/m1-5-current-tip-891c55c5-20261204-01/p1-doc-additions.log`.

## Status

The exact source tree was also covered by the current-tip full backend run recorded in `a-full-backend-current-tip-20261204-6a18f5ef.md`, which exited 1 with five failures. One failure was an inherited Git configuration defect and passed in isolation without those environment variables. Four other failures remain unmodified. M1-5 remains incomplete because Status lacks an authoritative production tick-effect policy and Process still lacks a complete temporal domain migration across three families, durable scheduler dispatch, Pool settlement and remaining lifecycle adoption. Harness all, production Gate, deployment and live engine transport remain unverified.
