# M5-5 H7 Economy dynamic quote source-contract evidence

Date: 2026-12-13  
Scope: `gameplay.economy.dynamic_quote_published` in the current A worktree.  
Classification: bounded source and focused-test evidence. No canonical FactType or EventSchema mapping is inferred.

## Persisted writer paths

`EconomyAuthorityService.publish_dynamic_quote` creates a one-event `SettlementPlan`, converts it to an atomic batch, attaches an `OwnerAuthorizedFragment`, assigns project visibility and appends the batch. It validates quote reference, version, status, privacy-sensitive account/payment fields, duplicate identity and the current Economy stream revision. The quote payload is projected by `quote_ref`.

The Ecology single-quote path, `settle_weather_front_quote`, validates an opaque admission against a current project-visible weather-front source and the exact Ecology stream revision. It verifies the `inf:weather-front-economy-quote@1` contract, revises one existing quote and delegates to `publish_dynamic_quote`. The generic publisher is also called by the current Phase Four commerce runtime for supplier and customer quote publication.

The Ecology fan-out path, `settle_weather_front_quote_fanout`, validates its corresponding two-quote admission and source revision, reads both target quote states, and emits two `dynamic_quote_published` event specs in one owner fragment and atomic batch. Both entries carry the same source weather event and Economy stream revision while each event identifies its own quote through `quote_ref`.

## Observed contract and replay facts

The governed catalog contains two consumer contracts for this event literal, one for single-quote publication and one for fan-out. Both declare `actor_gameplay.economy_domain`, `gameplay:economy`, project scope, `GameplayEventStore.append_batch` as receipt reader and `EconomyProjector` as replay reader. The source event visibility is `project` for both paths. The fan-out contract admits exactly two canonically ordered quote references.

These paths show one generic single-quote append helper and one direct two-event fan-out batch. The persisted entries remain quote-specific state updates projected by `quote_ref`. The available evidence does not require different event identities solely because the fan-out batch contains two quote updates.

The H7 registry crosswalk reports no exact Pack FactType and no exact Stormnight factory registration for this event. The current EventSchema bundles inspected here do not declare this literal. The governed contract's `owner_ref` is recorded as implementation metadata. It does not by itself establish the canonical v2 Owner mapping, producer capability or a Pack schema binding.

## H7 row disposition

The owner-input row remains `contract-only`. Record the shared source owner metadata, stream, scope, visibility, quote/source revision participants and bounded projection/replay references as source evidence. Leave canonical Owner, FactType, EventSchema identity, canonical stream identity and producer capability unset where the authoritative mapping is absent. This is source-contract evidence, not a semantic-ruling-required finding.

## Verification

Focused existing Economy and Ecology quote tests returned `43 passed, 1 warning` on Python 3.13.5. The selected tests were `test_infra_economy_dynamic_quote_formal_spine.py`, `test_infra_ecology_weather_front_economy_quote_edge.py`, `test_infra_ecology_weather_front_economy_quote_fanout.py`, `test_phase4_dynamic_quote_clearing.py` and `test_infra_governed_authority_contract_catalog.py`. Raw output: `F:/paralls-verification/thread-a/h7-economy-dynamic-quote-source-tests-20261213-01/pytest.log`.

This verifies selected source, admission, idempotency, projection and replay paths. It does not close the wider H7 append-capability or event-to-FactType mapping requirements.
