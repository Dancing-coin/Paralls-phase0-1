# M5-5 H7 Government treasury collector append-row reconciliation

Date: 2026-12-14  
Scope: `GovernmentTreasuryCollectorAuthority.admit_collector_account` at `government_treasury_runtime.py:317`, its command-envelope batch construction, governed contract, source event, and current app-tree call sites.  
Classification: current-source and catalog trace with focused tests. No runtime, EventSchema, Pack, Owner declaration, or shared append-boundary code changed.

## Source and caller mapping

`admit_collector_account` places the fixed `gameplay.government_treasury.collector_account_admitted` type and payload in a `GameplayCommandEnvelope`. `SettlementPlan.from_command_envelope` converts that one type into an atomic batch and the authority appends it. The event writes to `gameplay:government_treasury:{jurisdiction_ref}` with authority-only visibility and an authority-scoped outbox entry.

The previously committed Economy `account_opened` event is validated as source input. It is not appended by this call. Economy projection matches and `collector_identity_projection` are readers. The current `backend/app` search found no caller to `GovernmentTreasuryCollectorAuthority.admit_collector_account`; the focused test exercises this public authority method.

## Contract and candidate evidence

The exact governed contract is `inf:government-treasury-collector@1`. It declares the collector admission event on `gameplay:government_treasury:{jurisdiction_ref}` with `authority_only` scope. The candidate had no H7 row before this reconciliation. Exact searches found no EventSchema declaration, Stormnight factory registration, or Pack FactType mapping. The input source account and catalog Owner metadata do not establish a canonical v2 Owner or producer capability. The candidate is added as `contract-only`, with canonical Owner, FactType, primitive, identity, and producer capability left blank.

## Snapshot reconciliation

Append snapshot `20261214-34` carries forward all 271 rows from `20261214-33` and updates only `gameplay/government_treasury_runtime.py:317`. Owner-input carries forward 363 candidates and adds one, reaching 364 unique event rows across 26 columns. Status counts are 14 `canonical-evidence`, 175 `contract-only`, and 175 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-34/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-34/owner-input-template.csv`

## Verification and limits

`test_infra_economy_tax_payment_owner_admission.py` and `test_governed_contract_catalog_lookup.py` returned `22 passed, 1 warning` on Python 3.12.2. Repository `run_scope` cleaned the run, exit `0`, run ID `6f35b6702df740baab8904ed5b0f5c5e`.

The append row and one H7 candidate are reconciled. Canonical v2 Owner/FactType mapping, authenticated producer authority, shared append-boundary enforcement, full 267-call inventory closure, full backend, Harness `all`, integration, deployment, and M8 remain open.
