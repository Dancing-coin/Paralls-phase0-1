# M8 Equipment forwarding-store runtime reachability

Date: 2026-12-17  
Scope: Production `EquipmentCommandService` admission with the registered resource modifier bridge.  
Classification: focused runtime regression and one-node U11 selection. No runtime source changed.

## Covered behavior

The test uses the normal `EquipmentCommandService.submit` entry point with the registered mana-focus content and resource modifier mapping. It records calls to the injected store's `read_stream` and confirms that the actor resource stream is read after the Equipment transaction commits. This exercises the conditional ResourceModifierBridge path through `_AdmissionStoreView.__getattr__` rather than only checking a direct bridge invocation.

The command service source fingerprint remained unchanged during verification. The test source changed only to add this runtime observation. The selection manifest is `docs/verification/selection/m8-equipment-store-proxy-runtime.json`.

## Verification

- Focused command: `python -m pytest -q backend/tests/test_equipment_command_service.py::test_registered_mana_focus_content_uses_production_admission_and_resource_bridge`.
- Result: `1 passed` with exit code `0` under Python 3.12.14 and SQLite 3.53.1.
- Focused evidence: `G:/paralls-verification/thread-a/equipment-store-proxy-runtime-20261217-01/focused.log`, SHA-256 `9459A7D273F5DC2761DEE270A3ACE79B1C9ECCB1111157C448CDBD69B14743F3`.
- U11 selection: `selected=1 problems=0 improvements=0` with exit code `0`.
- U11 results: `G:/paralls-verification/thread-a/equipment-store-proxy-runtime-20261217-03/selection/batch-0000/results.json`, SHA-256 `683CABC86103100B6EC29AA8A7A08D5E1F532A1B2ADE5F3102C60CD5A8444528`.
- Selection log: `G:/paralls-verification/thread-a/equipment-store-proxy-runtime-20261217-03/selection.log`, SHA-256 `3A253559BAFE15077A688EDEA6D4B5EB600666A5A1674E30852D984E0148528B`.
- Manifest SHA-256: `C100F7910AF1770EC422545B1EAB3E8871B22A661AFF5E3F8387FDCD0F95F7B7`.
- Test source SHA-256 after the edit: `EBAFFFCA7FEA60449E9A15F2B08124EB73B842E2E64F705B35AD4A3BAB7A573D`.
- `backend/app/services/equipment_command_service.py` SHA-256: `291E2F6C20E5FC2356304E15926575F43FC8ACFBA077330EC81B95F40D3A07C9`.
- Harness `docs` passed all six checks with exit code `0`, run ID `c8ec6f072e4f43968cae52578a35d91e`, and cleanup passed. Exported evidence: `G:/paralls-verification/thread-a/architecture-v2-post-h1505-docs-gtemp-20261217-01/`. Harness report SHA-256 `AE681858F4A21D7B03DD43B353AE6EC81583A23DA381EF83510DAD2EC101ABF9`; docs report SHA-256 `3089C25DAEAD6E66BA4520D3891C1B45F07688C33BBD668325261955F4F685C0`.
- `git diff --check` exited `0` with the repository's existing CRLF conversion notices. `git status --short -- .harness` is clean and no `.harness` run artifacts were added.

## Limits

This closes only runtime reachability for the Equipment command's conditional resource-bridge `read_stream` path. It does not close prediction confirmation's nested forwarding path, arbitrary external or dynamic callers, authorization semantics, ReadAs or known-time policy, Resource Conversion proxy callers, H7 Economy owner inputs, M0-5 command-envelope semantics, Harness `all`, integration acceptance, or production Siming/Handoff gates.
