# M5-5 H7 Contract/Debt candidate reconciliation

Date: 2026-12-13
Scope: reconcile the seven persisted Contract/Debt/OGS event candidates identified in H-A-871 with the current H7 owner-input CSV, and add source evidence to the three existing generic Contract rows.
Classification: current A-worktree source/catalog/schema review with focused tests. No runtime, Pack, Owner declaration, common append boundary or ref changed.

## Candidate inventory correction

The 89-name candidate crosswalk did not include seven events already identified by H-A-871. The H7 owner-input CSV then grew from 89 to 120 rows when 31 additional Economy candidates were added. It still lacked the seven Contract/Debt/OGS candidates. This update adds those seven rows, bringing the CSV to 127 rows and 26 columns. Event names are unique.

The 127-row input now combines the original 89-name crosswalk, the seven omitted Contract/Debt/OGS candidates, and the 31 incremental Economy names needed to represent all 38 Economy batch candidates. This is reconciliation of the known source candidates, not proof that the 267 syntactic append sites form a complete persisted FactType writer set.

## Source classification

| Candidate | Current writer and replay evidence | Catalog/schema status | H7 row disposition |
| --- | --- | --- | --- |
| `gameplay.contract.record_terminated` | `ContractAuthorityService` chooses this type for termination with a reason and writes to `gameplay:contracts`; `ContractProjector` includes it in lifecycle replay. | No exact EventSchema, governed contract, Pack FactType or Stormnight registration. | Added as `unmapped` with bounded source evidence. |
| `gameplay.contract.simple_debt_created` | `DebtAuthorityService` emits it on `gameplay:contracts` in the multi-owner debt-issue transaction; `DebtProjector` replays it. | One `inf:simple-debt-settlement@1` catalog entry. No exact EventSchema or FactType mapping. | Added as `contract-only`. |
| `gameplay.contract.simple_debt_fulfilled` | Emitted when the debt claim is fully satisfied and replayed by `DebtProjector`. | One `inf:simple-debt-settlement@1` catalog entry. No exact EventSchema or FactType mapping. | Added as `contract-only`. |
| `gameplay.contract.simple_debt_cancelled` | Emitted in the debt cancellation transaction and replayed by `DebtProjector`. | One `inf:simple-debt-settlement@1` catalog entry. No exact EventSchema or FactType mapping. | Added as `contract-only`. |
| `gameplay.contract.simple_debt_reopened` | Emitted in the debt-reopen transaction and replayed by `DebtProjector`. | One `inf:simple-debt-settlement@1` catalog entry. No exact EventSchema or FactType mapping. | Added as `contract-only`. |
| `gameplay.contract.simple_debt_cancellation_reversed` | Emitted in the cancellation-reversal transaction and replayed by `DebtProjector`. | One `inf:simple-debt-settlement@1` catalog entry. No exact EventSchema or FactType mapping. | Added as `contract-only`. |
| `gameplay.contract.ogs_social_conflict_eligibility_accepted@1` | `ContractAuthorityService` writes it after validating a project-visible Social norm-conflict source. No matching `ContractProjector` branch was found. | Explicit v1 schema declaration in the general Economy platform bundle, absent from the current Stormnight factory. No Pack FactType or governed contract. | Added as `unmapped`; exact schema ref/version/digest recorded as schema evidence only. |

The simple-debt contract's `actor_gameplay.debt_domain` principal is implementation metadata. It does not establish the formal canonical Owner. The OGS schema-derived domain label likewise does not establish a canonical FactType/Owner mapping. Canonical Owner, FactType, primitive, stream/identity, scope/visibility, producer capability and transaction mapping fields remain blank for all seven rows.

The three existing `gameplay.contract.record_created`, `record_fulfilled` and `service_completion_recorded` rows retain `contract-only` and now link this source trace with `source-contract-evidence`. Their existing governed contract counts and canonical mapping fields remain unchanged.

## Verification and limits

The H7 CSV now has 127 rows and 26 columns, with 127 unique event names. All seven added names occur exactly once. Five remain `contract-only`; `record_terminated` and OGS eligibility remain `unmapped`. Their canonical mapping fields remain unset. The OGS row records its explicit schema declaration without claiming active-factory registration.

`backend/tests/test_contract_runtime.py`, `backend/tests/test_debt_runtime.py` and `backend/tests/test_organization_government_social_recipe_acceptance.py` returned `37 passed, 1 warning`. These tests exercise bounded writer/projector behavior. They do not close canonical Owner/FactType mapping, production graph dispatch, shared EventStore authorization, the remaining append candidates or M8.

H7 and the shared EventStore capability ruling remain open. The prior H-A-871 family trace is `docs/verification/m5-5-h7-contract-debt-family-20261212.md`.
