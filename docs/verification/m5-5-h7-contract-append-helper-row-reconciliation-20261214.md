# M5-5 H7 Contract append-helper row reconciliation

Date: 2026-12-14  
Scope: resolve `gameplay/contract_runtime.py:1446` against the event dictionaries constructed by the current `ContractAuthorityService` callers and reconcile existing H7 candidates.  
Classification: current-source, app-caller, and candidate-registry trace with focused tests.

## Source mapping

`ContractAuthorityService._append` persists event dictionaries supplied by its callers with the Contract stream revision, idempotency receipt, and result digest. It does not select the event set. Its callers supply five unique event types:

- `create_contract` supplies `gameplay.contract.record_created`.
- `complete_simple_service_by_policy` supplies `gameplay.contract.service_completion_recorded` and `gameplay.contract.record_fulfilled` in one batch.
- `_transition` selects `gameplay.contract.record_fulfilled` or `gameplay.contract.record_terminated` from the termination reason.
- `accept_ogs_social_conflict_eligibility` supplies `gameplay.contract.ogs_social_conflict_eligibility_accepted@1` after validating the Social source event and Contract revision.

The app tree calls `create_contract` through the Bakery reference runtime and Adventure Basic, and calls `complete_simple_service_by_policy` from the Adventure Basic contract path. No current app caller was found for the policy transition methods or the OGS eligibility acceptance method. `ContractProjector` reads and replays the event family. The OGS eligibility event has a source EventSchema declaration in the general Economy platform bundle. Its current Stormnight factory registration remains absent.

All five event types already exist in owner-input. Their canonical fields and evidence statuses were preserved. The source and caller notes now record the helper's event set and the current app-call boundary. No candidate row was added.

## Reconciliation and verification

Append snapshot `20261214-16` retains 271 unique source rows and changes only `gameplay/contract_runtime.py:1446` from `20261214-15`. The paired owner-input snapshot has 309 unique candidates across 26 columns and updates only five existing Contract evidence rows. Six-partition contract-count reconciliation found zero mismatches. Status counts remain 11 `canonical-evidence`, 155 `contract-only`, and 143 `unmapped`. The generic/helper append-resolution count fell from 45 to 44.

`test_contract_runtime.py` and `test_adventure_basic_scenario5.py` returned `14 passed, 2 warnings` on Python 3.12.

The H7 append-helper row is resolved. Canonical mapping gaps, the unmapped termination and OGS events, shared append-boundary enforcement, remaining source rows, full backend verification, Harness `all`, and M8 remain outstanding.
