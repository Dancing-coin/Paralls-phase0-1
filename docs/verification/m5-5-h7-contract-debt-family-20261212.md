# M5-5 H7 Contract/Debt event-family source trace

Date: 2026-12-12  
Scope: A mixed worktree at `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`; static source/registry trace plus focused Contract/Debt tests.  
Classification: current worktree tests verified; event-family and registry mapping statically verified; canonical Owner/FactType classification unresolved.

## Finding

The 89-name current-A candidate crosswalk omitted seven persisted Contract/Debt-family event names. `ContractProjector._EVENT_TYPES` includes `gameplay.contract.record_terminated`, while `DebtAuthorityService` writes five `gameplay.contract.simple_debt_*` event types to `gameplay:contracts`. A separate schema-declared event, `gameplay.contract.ogs_social_conflict_eligibility_accepted@1`, is also persisted but did not appear in that crosswalk. These add seven identified names to the prior 89-name candidate list, for 96 names identified so far. This is still a candidate set, not a complete writer inventory.

## Source mapping

| Event family | Writer / stream | Replay or read participants | Schema / FactType result |
|---|---|---|---|
| `record_created`, `record_fulfilled`, `record_terminated`, `service_completion_recorded` | `ContractAuthorityService` uses `actor_gameplay.contract_domain` and `gameplay:contracts`; event constructors and command paths are in `contract_runtime.py:298-321, 1307-1333`. | `ContractProjector._EVENT_TYPES` and checkpoint-prefix/suffix rebuild at `contract_runtime.py:185-216`; readers include `economy_runtime.py`, `organization_government_runtime.py`, `p5/social_knowledge.py`, `p5/social_delivery_caller.py`, `bakery_mirror_source.py`, and `ownership_runtime.py`. | The four generic event names have no exact EventSchema declaration, no Stormnight factory registration, and `FACT_TYPE_REGISTRY.from_event_type()` returns `None`. No canonical Owner or Pack FactType mapping was inferred. |
| Five `simple_debt_*` lifecycle events | `DebtAuthorityService` uses `actor_gameplay.debt_domain`; emits all five event types on `gameplay:contracts` inside multi-stream debt/economy/commerce operations. Writer lines include `debt_runtime.py:560-561,619-620,659-660,777-778,846-847`. | `DebtProjector` declares and reduces the five events at `debt_runtime.py:268-329`; readers include `phase4_commerce.py:768,800-802` and debt/economy settlement paths. | No exact EventSchema declaration, Stormnight registration, or FactType mapping. The runtime principal string does not establish the formal Owner. |
| `ogs_social_conflict_eligibility_accepted@1` | `ContractAuthorityService` appends the event in `contract_runtime.py:1356` and following lines. | Exact test at `test_organization_government_social_recipe_acceptance.py:58`; no matching ContractProjector branch was found. | Declared in the schema source and maps to the `contract` domain via schema-derived `FACT_TYPE_REGISTRY`, but is absent from `create_stormnight_event_schema_registry()`. Its production reader/replay closure and canonical Owner/FactType remain unverified. |

The focused A-worktree tests `backend/tests/test_contract_runtime.py backend/tests/test_debt_runtime.py` returned `34 passed, 1 warning in 0.48s`, exit `0`. Python was `3.12.2`, `PYTHONPATH` pointed to the A backend, and `app.__file__` resolved inside A. This verifies the existing focused writer/projector contracts, not H7 enforcement or production graph dispatch. Raw log and F-rooted pytest temp are under `F:/paralls-verification/thread-a/contract-h7-current-20261212-01/`.

Registry probe raw output: `F:/paralls-verification/thread-a/contract-h7-current-20261212-01/registry-probe.log`. Source search output: `F:/paralls-verification/thread-a/contract-h7-current-20261212-01/contract-family-rg.log`. The probe used `gameplay_schema_event_types()`, `create_stormnight_event_schema_registry()`, and `FACT_TYPE_REGISTRY.from_event_type()` from the A worktree.

## H7 disposition

The generic Contract and simple-debt events cannot yet be bound to a canonical Owner/FactType/EventSchema capability from current declarations. The seven omissions improve the scanner candidate inventory but do not establish producer closure. The OGS eligibility event has a schema/domain declaration but lacks active factory registration and a located production replay/reader path. No persistent event semantics or Owner declarations were changed. The common `event_store.py` capability gate remains pending the project-lead staged-migration ruling recorded in `m5-5-h7-principal-boundary-decision-20261212.md`.

## Scope limits

This trace covers source-visible Contract and Debt classes and the listed production callsites. It does not prove every dynamically dispatched caller, every checkpoint/archive consumer, non-application writers, complete H7 authorization, clean checkout, integration, full backend, Harness `all`, deployment, or M8.
