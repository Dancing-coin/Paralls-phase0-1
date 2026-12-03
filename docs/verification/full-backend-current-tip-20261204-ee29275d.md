# Full backend at A current source tip

## Tested source and environment

- Branch: `thread-a/ownership-bond-followup-20261121`
- Tested commit: `ee29275dbe21f7da98b81dd7b74cc253245831b6`
- Code source equivalent: `9edbbc17dad6c5a61d6d567f29f475c8fce72216`; `git diff 9edbbc17..ee29275d -- backend` was empty.
- Python: `3.12.2`; SQLite: `3.43.1`
- `PYTHONPATH`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- `TEMP`, `TMP`, `TMPDIR`, pytest basetemp, and output were on F:. `PYTHONDONTWRITEBYTECODE=1` was set. Twenty-one inherited `GIT_CONFIG_*` variables were removed from the test process to avoid the previously observed malformed child-process Git configuration.

## Effective full run

Command:

```powershell
& D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q --basetemp F:\pvta-full-20261204-02\pytest backend/tests
```

Raw output: `F:/paralls-verification/thread-a/a-full-current-9edbbc17-shorttemp-20261204-02/full.log`; environment record and exit code are in the same directory.

Result: `4 failed, 11,113 passed, 2 skipped, 2 xfailed, 228 warnings in 1372.16s`; exit code `1`.

The four failures were:

| Node | Observed cause |
|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | The local Python environment lacks the optional `tokenizers` package while the external tokenizer and sealed fixture are present. |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot cannot resolve `CharacterMotor`, followed by dependent type-inference parse errors. |
| `test_population_cold_ready_gate.py::test_cold_ready` | Its diagnostic `resource_bounds` assertion remains false. At history 24→40, rows were `394→458`, decoded entries `359→423`, and payload bytes `277,675→341,038`, for a payload ratio of `1.228` against a `1.1` limit. This was reproduced with a short temporary root. |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Godot cannot resolve `CharacterEmbodimentAssetRegistry`. |

The other two skipped and two xfailed nodes are recorded by the raw pytest log. This full-suite failure does not identify a Bond, Ownership, Pool, Organization qualification, or Morale input failure. The cold-ready gate is an independently failing whole-backend check and is not evidence of Architecture v2 completion.

P-1 scanned the staged documentation additions across assignment-shaped secrets, AWS access keys, GitHub tokens, JWTs, and private-key headers: `patterns-scanned=5 credential-pattern-hits=0`. Raw output: `F:/paralls-verification/thread-a/a-full-current-9edbbc17-shorttemp-20261204-02/p1-scan.log`.

## Corrected temporary-path attempt

The first full invocation used a long F: pytest temporary root and reported `18 failed, 11,099 passed, 2 skipped, 2 xfailed`. Fourteen nested gameplay-evidence cases raised `FileNotFoundError` under deeply nested paths. The same fourteen node IDs passed when rerun with temporary root `F:/pvta-20261204-01`; the cold-ready test still failed with the resource metrics above. Raw first-run and rerun logs are `F:/paralls-verification/thread-a/a-full-current-9edbbc17-20261204-01/full.log` and `.../short-temp-triage.log`. The full run was repeated with a short temporary root, and only that result is treated as the current full-backend result.

## Limits

This is a failed full backend run, not a passing gate. Harness all, production Gate values, deployment, live Unreal transport, and complete siege were not run. The A branch and `integration`/`main` refs were not changed by this verification.
