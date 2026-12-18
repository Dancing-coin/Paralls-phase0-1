# M0-5 Debt/Contract current-A focused verification

Date: 2026-12-18  
Scope: revalidate the current A-worktree Debt and Contract runtime behavior while the M0-5 command-envelope boundary remains pending owner input.  
Classification: focused runtime tests. No runtime, test, shared-contract, Gateway, or catalog source changed in this verification.

## Source identity

| Source | SHA-256 |
| --- | --- |
| `backend/app/gameplay/debt_runtime.py` | `193274BA727578275B2E8EF62A98A01D81C40882C3F65B0D554F4945AED18C06` |
| `backend/app/gameplay/contract_runtime.py` | `FBCBB322D077A3B674E75F918C1343506C0F051EFA6C0C926275286818EF841B` |
| `backend/tests/test_debt_runtime.py` | `5E535DE3F9B5108192BEE2218B243F3065D52DF6F3FD006F057604921D8699A` |
| `backend/tests/test_contract_runtime.py` | `0DA8531AB8ACAC25BCC013875996ED145840A99727FA2F8EE070DB72D83BE837` |

## Verification

Command:

```text
python -m pytest backend/tests/test_debt_runtime.py backend/tests/test_contract_runtime.py -q --tb=short --junitxml=G:/paralls-verification/thread-a/m0-5-debt-contract-current-a-20261218-01/junit.xml
```

Result: `52 passed, 6 warnings, exit 0, 11.63s`.

Evidence:

- Pytest log: `G:/paralls-verification/thread-a/m0-5-debt-contract-current-a-20261218-01/pytest.log`, SHA-256 `18B5BCBB7ACFB6E1ED2055272CDF5A2BB38B864805BC73F362C4A8C47E1683BD`.
- JUnit: `G:/paralls-verification/thread-a/m0-5-debt-contract-current-a-20261218-01/junit.xml`, SHA-256 `39D21EEE632CDAC8B5448A47A20D79251BD0F3AB4735BCADC42D848A2196291C`.

The focused suite covers Debt issue, repayment, cancellation, correction, reopen, projection and application checkpoint rebuild, together with generic Contract creation, fulfilment, termination, typed service paths, receipts and application checkpoint rebuild. The warnings are existing FastAPI lifecycle and JUnit property warnings.

## Limits

This run verifies current runtime behavior only. It does not assign the canonical Contract/Debt Owner or FactType, decide whether `issue_simple_debt` is a Debt-only command boundary distinct from `create_contract`, define the Gateway/catalog envelope mapping, settle caller-fixed revision propagation, assign `shared_contracts.py`, or close C-A-003 and Architecture v2 acceptance.

## Boundary recommendation for owner review

Keep `DebtAuthorityService.issue_simple_debt` and `ContractAuthorityService.create_contract` as separate internal Owner operations. Debt issuance has debt-specific admission and atomically coordinates Debt/Contract facts with Economy account debit/credit effects. Generic Contract creation should not implicitly create a Debt claim or settle an account.

Admit external commands through the general Command Gateway/catalog. Use a distinct debt-issuance command identity routed to the Debt Owner operation, while retaining `create_contract` for generic Contract creation. Map the validated Envelope v1 ingress DTO explicitly to the internal `GameplayCommandEnvelope`, and propagate the caller-fixed revision vector through Owner admission unchanged to append CAS. This aligns with a single catalog-selected command/Owner route while preserving domain-specific transaction semantics.

This remains a recommendation pending lead acceptance. The lead still needs to define compatibility migration for the six current production call sites, the Gateway-to-Owner revision contract, and ownership of the currently unassigned A-side `shared_contracts.py` boundary. The current focused runtime tests do not validate this proposed ingress design.
