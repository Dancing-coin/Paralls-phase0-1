# M8 Equipment prediction forwarding-store runtime reachability

Date: 2026-12-17  
Scope: Production `EquipmentPredictionService.confirm` with the registered resource modifier bridge.  
Classification: focused runtime regression and one-node U11 selection. No runtime source changed.

## Covered behavior

The test uses the normal Equipment prediction preview and confirmation entry points with the registered mana-focus content and resource modifier mapping. It records calls to the injected store's `read_stream` during confirmation and confirms that the actor resource stream is read. This exercises the nested `_PreviewReadStore` and `_AdmissionStoreView` forwarding path before the ResourceModifierBridge writes its resource receipt.

The service source fingerprints remained unchanged during verification. The test source changed only to add this runtime observation. The selection manifest is `docs/verification/selection/m8-equipment-prediction-proxy-runtime.json`.

## Verification

- Focused command: `python -m pytest -q backend/tests/test_equipment_prediction_service.py::test_prediction_confirm_reaches_resource_bridge_through_nested_store_proxy`.
- Result: `1 passed` with exit code `0` under Python 3.12.14 and SQLite 3.53.1.
- Focused evidence: `G:/paralls-verification/thread-a/equipment-prediction-proxy-runtime-20261217-01/focused.log`.
- U11 selection: `selected=1 problems=0 improvements=0` with exit code `0`.
- U11 results: `G:/paralls-verification/thread-a/equipment-prediction-proxy-runtime-20261217-02/selection/batch-0000/results.json`, SHA-256 `4FDBA1E9341255365188B62CC2C96CF878E60A92675CF79709156A87F8CD0B0D`.
- Selection log: `G:/paralls-verification/thread-a/equipment-prediction-proxy-runtime-20261217-02/selection.log`, SHA-256 `3A253559BAFE15077A688EDEA6D4B5EB600666A5A1674E30852D984E0148528B`.
- Focused log SHA-256: `10C61618F7978F671DF6D96729250750D65EBFAC16007629E0CCF15E657798DF`.
- Manifest SHA-256: `86D5BCE4AF392140E9D14B8221D7336ABCDEA2E2260418995C307650E154E846`.
- Test source SHA-256 after the edit: `5A665FDD09D7A8B51E01921452DE74E87FCD5015F5B32779586FD264736E6F89`.
- `backend/app/services/equipment_prediction_service.py` SHA-256: `0EB62EE4AA2AF92E30EC96A305175379B9E1D96B0EFEBAFBCA386146D5DB7B66`.
- `backend/app/services/equipment_command_service.py` SHA-256: `291E2F6C20E5FC2356304E15926575F43FC8ACFBA077330EC81B95F40D3A07C9`.
- Harness `docs` passed all six checks with exit code `0`, run ID `02464d5120554585a7ce2de2ab3ac4a8`, and cleanup passed. Exported evidence: `G:/paralls-verification/thread-a/architecture-v2-post-h1507-docs-gtemp-20261217-01/`. Harness report SHA-256 `FC94ECA2898A9D8718E484CE00CEF3D3A9942BCCE598266F848CB77055AC33F0`; docs report SHA-256 `FC8A0BE52171A75BD2E577B760B5921EBDDA7FEC317AFA05BAA92286586C5F16`.
- `git diff --check` exited `0` with existing CRLF conversion notices. `git status --short -- .harness` is clean and no `.harness` artifacts were added.

## Limits

This closes only runtime reachability for the Equipment prediction confirmation's nested resource-bridge `read_stream` path. It does not close Resource Conversion proxy callers, arbitrary external or dynamic callers, authorization semantics, ReadAs or known-time policy, H7 Economy owner inputs, M0-5 command-envelope semantics, Harness `all`, integration acceptance, or production Siming/Handoff gates.
