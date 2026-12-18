# M8 Equipment admission actor-scoped source filtering

Date: 2026-12-17  
Scope: Equipment admission projection of a requesting actor's loadout.  
Classification: focused regression and one-node U11 selection. No runtime or schema source changed in this slice.

## Covered behavior

The test equips `char_a`, appends a valid Equipment activation event for `char_b`, and submits a real `char_a` unequip command through `EquipmentCommandService`. Admission succeeds and the resulting activation-ended event remains scoped to `char_a`. This exercises `_AdmissionStoreView.read_events` filtering before the loadout projection.

The test source and `backend/app/services/equipment_command_service.py` fingerprints matched before and after the focused run. The selection manifest is `docs/verification/selection/m8-equipment-admission-source-filter.json`.

## Verification

- Focused command: `python -m pytest -q backend/tests/test_equipment_command_service.py::test_admission_filters_other_actor_equipment_events_before_projection`.
- Result: `1 passed` with exit code `0` under Python `3.12.14` and SQLite `3.53.1`.
- U11 selection: `selected=1 problems=0 improvements=0` with exit code `0`.
- Focused evidence: `G:/paralls-verification/thread-a/equipment-admission-source-filter-20261217-02/focused.log`, SHA-256 `CD48478728159C01704E30B5A85864AAA8ADBB19AE0182904BAFC830D7D10B54`; JUnit `focused.xml`, SHA-256 `DAE2D57F15B8B328AB703486155F10143E1ABA860AF0F62B8BA00FB60D18F844`.
- U11 evidence: `G:/paralls-verification/thread-a/equipment-admission-source-filter-20261217-02/selection/batch-0000/results.json`, SHA-256 `F4F8101B340F45E1499AFA35F7EE502481A55E41D5BE392258AB590A36106559`; selection log SHA-256 `BCD7EBC433C7A44D4FFEFBC1A163D057C52017130FEAB09DF41F3021164AE91E`.
- Manifest SHA-256 `A90A28C6C920757D88E61B13B2440A48FE05A81FE69055892BC04C74A1DCB75F`.

The first selection attempt ran the test successfully but inherited damaged `GIT_CONFIG_*` variables and failed while collecting Git status. A clean-environment rerun produced the recorded passing result above and supersedes that attempt. The environment issue does not change the test outcome.

## Limits

This slice verifies actor filtering on the admission `read_events` path. It does not close H-A-1492's conditional `read_stream` forwarding, `_PreviewReadStore` dynamic reachability, external or dynamic callers, authorization, or ReadAs and known-time semantics. It also does not establish Architecture v2 completion, Harness `all`, integration acceptance, or production Siming/Handoff gates.

