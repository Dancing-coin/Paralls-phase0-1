# A full backend suite with external tokenizer verification path — 2026-12-14

## Scope

Ran the complete `backend/tests` suite from A worktree `F:/codex-temp/paralls-v2-thread-a-bond-20261121`, branch `thread-a/ownership-bond-followup-20261121`, HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.

## Environment and result

Python was `3.12.2`. The run used the externally isolated `tokenizers==0.20.3` package at `F:/paralls-verification/thread-a/tokenizers-0.20.3-python312-verify` through `PYTHONPATH`. The repository's dependency and constraint files were not changed.

Command:

```powershell
D:\python\python.exe -m pytest -v backend/tests --basetemp F:\t\paralls-backend-with-tokenizer-20261214-01
```

Result: exit `0`, `11,535 passed, 2 skipped, 2 xfailed, 244 warnings` in `1658.76s`. The earlier optional-tokenizer calibration failure is included in the passing test count.

Raw output: `F:/paralls-verification/thread-a/full-backend-with-external-tokenizer-20261214-01.log`. SHA-256: `303CD7F055689D4685714389213F58BEBD734287B1C1D7DCB72BC2E62ED82D8A`.

The run-owned pytest temp directory was removed after completion. This verifies the full backend suite against the current dirty A worktree under the stated external verification environment. It does not establish a clean-checkout or integration-branch result, and it does not close the separate Harness `all` heavenly-Siming runtime prerequisite.
