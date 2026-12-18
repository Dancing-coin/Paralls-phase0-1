# M5-5 H7 ReferenceData append-row reconciliation

Date: 2026-12-14  
Scope: resolve `ReferenceDataAuthority._append` at `backend/app/gameplay/reference_data_runtime.py:238` against its typed callers and current H7 evidence.  
Classification: current-source append-row reconciliation. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Writer and event selection

`_append` accepts an `operation` constrained to `dataset_registered`, `dataset_corrected`, or `dataset_revoked`. The `register` and `correct` methods reach it through `_write_record`, which passes their fixed operation values. `revoke` supplies its own fixed value after owner, identity, and lifecycle checks. The writer combines the operation with `_EVENT_PREFIX`, producing these three persisted event types:

| Operation | Persisted event |
| --- | --- |
| `dataset_registered` | `gameplay.reference_data.dataset_registered` |
| `dataset_corrected` | `gameplay.reference_data.dataset_corrected` |
| `dataset_revoked` | `gameplay.reference_data.dataset_revoked` |

An outdated expected stream revision rejects before append. Envelope/fragment validation failures also return a rejected receipt. A successful batch contains one domain event on the dataset stream with `authority_only` visibility. Its `world.reference_data.scoped_projection` outbox entry is delivery metadata, not another domain event. `view_for`, `_project_authority`, and `replay` are read-side consumers.

## H7 mapping and paired snapshots

All three event candidates already exist in owner-input as `unmapped`, with Information ownership and the `reference_data_dataset_status_v1` Pack schema alias recorded as alias evidence. Exact event-name-to-Pack FactType mapping, central Stormnight factory registration, governed-contract matches, and producer capability evidence are absent. The alias evidence does not supply an exact event-name mapping, so the existing candidate dispositions remain unchanged.

Append snapshot `20261214-57` carries forward all 271 rows from `20261214-56` and resolves only `gameplay/reference_data_runtime.py:238`. The paired owner-input snapshot is byte-identical to snapshot `20261214-56` and retains 417 candidates with status counts of 19 `canonical-evidence`, 176 `contract-only`, and 222 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-57/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-57/owner-input-template.csv`

## Verification

- `python -m pytest -q --basetemp=F:\paralls-verification\thread-a\h7-reference-data-append-row-tests-20261214-01 -o tmp_path_retention_policy=none -o tmp_path_retention_count=0 backend/tests/test_infra_reference_data_license_admission.py backend/tests/test_information_production_wiring.py backend/tests/test_config_runtime_modes.py backend/tests/test_reference_data_pack.py` returned `59 passed, 5 warnings`.
- `python scripts/verification/harness.py --profile docs` passed all six checks and cleaned up with run ID `1b2afa61d94b44829225842f11db9ea1`.
- The snapshot check confirmed 271 append rows, one changed source key, and a byte-identical paired owner-input file.
- This run's pytest temporary directory remains at `F:\paralls-verification\thread-a\h7-reference-data-append-row-tests-20261214-01`. Cleanup was not attempted after automatic approval review rejected removal of the prior run's `h7-activation-append-row-tests-20261214-01` directory.

The broader H7 append inventory, shared append-boundary enforcement, full backend, Harness `all`, and Architecture v2 acceptance remain open.
