# Information canonical dataset commands — current A-worktree rerun

Date: 2026-12-12  
Source: mixed A worktree at `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`; no code changes were made for this rerun.  
Scope: verify the adopted canonical Pack command names and legacy `reference_data.*` runtime-input compatibility.

## Contract checked

The Information Pack declares `information.register_dataset`, `information.correct_dataset`, and `information.revoke_dataset` as canonical dataset commands. Existing `ReferenceDataAuthority.register/correct/revoke` entry points and `reference_data.*` runtime envelopes remain accepted. The implementation and Owner invariant design are described in `a-information-owner-ruling-followup-20261211.md` and `a-information-owner-composed-pack-20261211.md`.

## Verification

- Python `3.12.2`, SQLite `3.43.1`; `PYTHONPATH` pointed to the A worktree backend and `app.__file__` resolved to `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`.
- The interpreter executable was `D:\\python\\python.exe`. `TEMP`, `TMP`, and `TMPDIR` pointed to `F:\\paralls-verification\\thread-a\\information-canonical-command-current-20261212-01\\temp`; logs and selection outputs were written under that F-drive run directory.
- Nine-file Information/ReferenceData/M6-5 focused suite: `311 passed, 5 warnings`, exit `0`.
- `information-owner-closure`: `selected=6 problems=0 improvements=0`, exit `0`.
- `reference_data`: `selected=20 problems=0 improvements=0`, exit `0`.
- `siege_information`: `selected=28 problems=0 improvements=0`, exit `0`.

Focused pytest command:

```powershell
D:\python\python.exe -m pytest -p no:cacheprovider -q backend/tests/test_owner_declaration_registry.py backend/tests/test_reference_data_pack.py backend/tests/test_infra_reference_data_license_admission.py backend/tests/test_information_production_wiring.py backend/tests/test_information_source_report_read.py backend/tests/test_information_replay_checkpoint.py backend/tests/test_siege_information_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_rule_pack_validator.py
```

Raw environment, pytest, selection, and exit-code logs are under `F:/paralls-verification/thread-a/information-canonical-command-current-20261212-01/`.

## Scope limits

This is mixed-worktree evidence. It does not establish a commit, clean checkout, remote branch, integration, deployment, full backend, Harness `all`, dataset `GameplayReadAs`, or M8 result. The implementation was already present before the rerun. No commit, push, merge, or ref movement occurred.
