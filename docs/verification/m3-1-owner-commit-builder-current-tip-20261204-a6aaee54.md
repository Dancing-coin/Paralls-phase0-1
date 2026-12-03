# M3-1 OwnerCommitBuilder current-tip revalidation

## Tested source and environment

- Branch: `thread-a/ownership-bond-followup-20261121`
- Tested source-equivalent commit: `a6aaee54aa540334673af4cedb66069364da07ea`
- Code source SHA: `9edbbc17dad6c5a61d6d567f29f475c8fce72216`; `a6aaee54` changes documentation only.
- `owner_runtime_base.py` and `test_owner_commit_builder.py` have no code diff from the previous source SHA `7e114728d06ba575a26f5593970ae96e1d6460c7` used for the 2026-12-03 verification.
- Python `3.12.2`; SQLite `3.43.1`.
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`; `app.__file__` resolved to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- `TEMP`, `TMP`, `TMPDIR`, pytest basetemp, and outputs were on F:. `PYTHONDONTWRITEBYTECODE=1` was set. Inherited `GIT_CONFIG_*` variables were removed from test processes.
- Raw output root: `F:/paralls-verification/thread-a/m3-1-current-tip-a6aaee54-20261204-01/`; verification temp root: `F:/m3a-20261204-01/`.

## Focused consumers

Command:

```powershell
& D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q --basetemp F:\m3a-20261204-01\pytest backend/tests/test_owner_commit_builder.py backend/tests/test_ownership_runtime.py backend/tests/test_credential_runtime.py backend/tests/test_holdings_runtime.py backend/tests/test_pool_runtime.py
```

Result: `66 passed, 2 warnings in 1.00s`, exit code `0`. Raw output: `focused.log` in the output root.

## Frozen baseline and registered selections

The five frozen selections were run with `docs/verification/absorb-main-3bf3418e/compare_selection.py`:

| Selection | Selected | Problems | Improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

All 129 JSON selection manifests under `docs/verification/selection/` were run serially. They contain 801 selection occurrences in total. Every command exited `0` with `problems=0 improvements=0`. Frozen and registered batch logs, results, JUnit files, and the per-manifest summary are under the raw output root. The selection occurrences may overlap and do not represent 801 unique nodes.

## Full backend and failure scope

The source-equivalent full backend at `a6aaee54` is recorded in `docs/verification/full-backend-current-tip-20261204-ee29275d.md`. It returned `4 failed, 11,113 passed, 2 skipped, 2 xfailed, 228 warnings`, exit code `1`. Failures were missing local `tokenizers`, two Godot parser probes, and `test_cold_ready` resource bounds. The cold-ready check remained false with history 24→40 rows `394→458`, decoded entries `359→423`, payload bytes `277675→341038`, and ratio `1.228` versus `1.1` limit. This suite did not report an OwnerCommitBuilder or its four tested consumers failing.

## Scope and status

- **Verified**: shared builder unit and current Ownership, Credential, Holdings, and Pool consumers; all five frozen selections; all current selection manifests.
- **Static**: `OwnerCommitBuilder` remains unchanged since its earlier code verification. Focused consumers demonstrate current callers still pass through the existing builder contract.
- **Not changed**: no production runtime, event schema, owner declaration, reader behavior, or persisted payload changed during this revalidation.
- **Not verified**: Harness all, production Gate values, deployment, live Unreal transport, complete siege, and remaining G5 criteria.
- P-1 scanned the staged documentation additions across five credential-pattern families and found zero hits. Raw output: `F:/paralls-verification/thread-a/m3-1-current-tip-a6aaee54-20261204-01/p1-scan.log`.
- M3-1 remains `待门禁`. This revalidation does not claim M3-1 or Architecture v2 completion.
