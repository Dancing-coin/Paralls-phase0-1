# M5-5 H7 Social household-membership append-row reconciliation

Date: 2026-12-14  
Scope: SocialFactAuthority.record_household_membership at social_knowledge.py:546 and its command-envelope-to-batch conversion.  
Classification: current-source writer, outbox, and reader trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Event selection and callsites

record_household_membership creates a GameplayCommandEnvelope with command_type gameplay.social.record_household_membership and a separate payload event_type value from the fixed _HOUSEHOLD_MEMBERSHIP_EVENT constant, gameplay.social.household_membership_recorded. EventStoreSettlementPlan.from_command_envelope selects the payload event type and removes event_type from the persisted event payload. The row therefore resolves to one gameplay event. The command_type is an ingress label.

The method adds a world.household.scoped_projection outbox entry to the batch. This entry drives projection delivery and does not add another gameplay event. household_view_for reads the persisted membership event.

The current backend/app tree has no caller to record_household_membership. Its exercised callsites are tests.

## Candidate and registry evidence

The exact central EventSchema factory has no registration for gameplay.social.household_membership_recorded. GovernedAuthorityContractCatalog.contracts() and its OwnerOperationDescriptor catalog have no exact match. Exact Pack FactType searches found no mapping. The candidate remains unmapped with canonical Owner, FactType, primitive, schema identity, stream identity, visibility, and producer capability unset.

## Snapshot reconciliation

Append snapshot 20261214-44 carries forward the 271 source keys from 20261214-43 and resolves only social_knowledge.py:546.

The paired owner-input snapshot grows from 379 to 380 unique events. Status counts are 14 canonical-evidence, 175 contract-only, and 191 unmapped. It adds gameplay.social.household_membership_recorded.

- F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-44/append-payload-classification.csv
- F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-44/owner-input-template.csv

## Verification and limits

test_infra_household_org_source_projection.py returned 14 passed, 1 warning on Python 3.12.2.

This trace resolves one append row and adds one event candidate. It does not close the remaining append inventory, canonical Owner or FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness all, integration, deployment, or M8.
