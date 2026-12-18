# M5-5 H7 Government candidate source-contract evidence

Date: 2026-12-13  
Scope: five existing Government `contract-only` candidates identified in the H7 owner-input CSV.  
Classification: current A-worktree source, governed-contract, reader and replay trace with focused regression tests. No runtime, Pack, Owner declaration, common append boundary or ref changed.

## Candidate paths

| Candidate | Writer and committed stream | Contract and projection scope | Reader and replay evidence |
| --- | --- | --- | --- |
| `gameplay.government.drought_advisory_issued` | `GovernmentAuthority.issue_drought_advisory` validates the committed Ecology weather-front event and revision pins, builds the Government command/batch, and appends it. Stream pattern: `gameplay:government:advisory:{jurisdiction_ref}`. | `inf:weather-front-government-drought-advisory@1` declares implementation principal `actor_gameplay.government_domain` and `project` scope. | `drought_advisory_view_for` and `drought_advisory_receipt_for`; Ecology consumer and Contract/Ownership paths also inspect this source event. |
| `gameplay.government.drought_assessment_acknowledged` | `GovernmentAuthority.acknowledge_municipal_drought_assessment_certificate` validates the Ownership certificate, advisory, Contract state and revision pins before appending to the same advisory stream pattern. | `inf:ownership-certificate-government-drought-assessment-acknowledgment@1` declares implementation principal `actor_gameplay.government_domain` and `authority_only` scope. | `drought_assessment_acknowledgment_view_for`; `test_inf3u_municipal_certificate_government_acknowledgment.py` checks authority projection and that the project advisory view is unchanged. |
| `gameplay.government.public_workshop_notice_recorded` | `GovernmentAuthority.record_public_workshop_notice` validates the completed Organization activity, fulfilled Contract and facility acquisition, then appends to `gameplay:government:public-notice:{jurisdiction_ref}`. | `inf:government-public-workshop-notice@1` declares implementation principal `actor_gameplay.government_domain` and `project` scope. | `public_workshop_notice_view_for`; Social knowledge source validation is a downstream reader. |
| `gameplay.government.public_milling_notice_recorded` | `GovernmentAuthority.record_public_milling_notice` validates the completed Organization activity, Contract created/fulfilled pair, facility acquisition and effective window, then appends to the public-notice stream pattern. | `inf:government-public-milling-notice@1` declares implementation principal `actor_gameplay.government_domain` and `project` scope. | `public_milling_notice_view_for`; Social delivery and Social knowledge paths are downstream readers. |
| `gameplay.government.public_project_execution_acknowledged` | `GovernmentAuthority.acknowledge_public_project_execution` validates the funded Organization execution, Economy budget consumption/reservation, facility acquisition and revision pins, then appends to `gameplay:government:public-project:{jurisdiction_ref}`. | `inf:government-public-project-execution-acknowledgment@1` declares implementation principal `actor_gameplay.government_domain` and `authority_only` scope. | `public_project_execution_acknowledgment_view_for`; the view revalidates execution, budget, reservation and acquisition provenance. |

The contract principal and stream declarations are recorded as implementation/source-contract evidence. They do not establish canonical v2 Owner, Pack FactType, EventSchema identity, producer capability or cross-owner transaction authority. All five CSV rows retain `contract-only`; no canonical mapping fields were populated. `GameplayEventStore.append_batch` is the observed persistence call after each event's command/batch construction. The application-wide EventStore capability ruling remains separate and open.

## Verification

Focused Government writer, receipt, duplicate/rejection, source privacy/revision and replay tests returned `30 passed, 1 warning` across:

- `backend/tests/test_infra_weather_front_government_drought_advisory.py`
- `backend/tests/test_inf3u_municipal_certificate_government_acknowledgment.py`
- `backend/tests/test_inf4ah_public_workshop_notice.py`
- `backend/tests/test_inf4am_public_milling_notice.py`
- `backend/tests/test_inf4ak_public_project_execution_acknowledgment.py`

This bounded suite does not close the remaining Government/Organization/Social candidate families, canonical Owner/FactType mappings, all 267 append-site writer families, shared EventStore capability enforcement, or M8.
