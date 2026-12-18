# M5-5 H7 Social fact append-helper row reconciliation

Date: 2026-12-14  
Scope: SocialFactAuthority._append at social_knowledge.py:2087 and its _resolve_record/_resolve_revocation callsites, readers, and registry evidence.  
Classification: current-source writer and reader trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append selection and callsites

SocialFactAuthority._append materializes the bounded event_specs supplied by _resolve_record and _resolve_revocation. The fixed union contains gameplay.social.relationship_fact_recorded, gameplay.social.knowledge_observed, and gameplay.social.visibility_revoked. A record request selects relationship_fact_recorded and/or knowledge_observed from the validated request facts. A revocation request selects visibility_revoked. The relationship event is distinct from gameplay.social.identity_relationship_recorded@1, which belongs to a separate API path.

gameplay.social.knowledge_observed already exists as an H7 candidate from a separate writer path. This row adds no duplicate candidate for it. Its existing reader and schema evidence remain attached to that existing row.

The current backend/app caller of SocialFactAuthority.resolve is inside BakeryTheftInvestigationSlice, which has no current app-tree caller. The direct record and revocation APIs remain exercised by P5 tests.

## Reader and registry evidence

SocialFactAuthority.view_for reads relationship_fact_recorded and visibility_revoked while projecting recipient-visible facts. SocialDeliveryAuthority._revoked and InformationAuthority's visibility-revocation reader consume visibility_revoked. The world replay participant validates all three events. These references are consumers and do not add writer candidates.

The central Stormnight EventSchema factory has no exact registration for relationship_fact_recorded or visibility_revoked. Their exact governed-contract/descriptor and Pack FactType searches are empty. Both candidates remain unmapped with canonical fields unset. The separate P5 test registry supplies event schema pins, while the standard Stormnight Social registry lists only knowledge_observed.

## Snapshot reconciliation

Append snapshot 20261214-45 carries forward the 271 source keys from 20261214-44 and resolves only social_knowledge.py:2087 to the three fixed event types.

The paired owner-input snapshot grows from 380 to 382 unique events. Status counts are 14 canonical-evidence, 175 contract-only, and 193 unmapped. It adds relationship_fact_recorded and visibility_revoked. The existing knowledge_observed row is retained once.

- F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-45/append-payload-classification.csv
- F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-45/owner-input-template.csv

## Verification and limits

The focused P5 Social, BakeryTheft, cross-owner replay, world replay participant, Social Delivery, Information read, and EventSchema tests returned 110 passed, 5 warnings on Python 3.12.2.

This trace resolves one append row and adds two event candidates. It does not close the remaining append inventory, canonical Owner or FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness all, integration, deployment, or M8.
