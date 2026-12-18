"""Replay legacy Contract Owner histories on the durable application store."""
import asyncio

import pytest

from app.gameplay import contract_runtime as runtime
from app.gameplay.event_store import DurableGameplayEventStore
from test_status_application_lifecycle import application
from test_world_batch_settlement_application import inputs, submit
from test_world_replay_checkpoint_application import _rebuild_after_checkpoint_deletion, capture, tail_call

import test_inf2ag_public_workshop_service_contract as workshop
import test_inf2al_public_milling_session as milling
import test_inf2ae_facility_commissioning_review_contract as commissioning
import test_inf1ai_facility_operational_verification as commissioning_input
import test_infra_construction_mill_reinforcement as milling_input
import test_inf3s_government_drought_assessment_contract as municipal
import test_inf3t_municipal_drought_assessment_fulfillment as municipal_fulfill


STREAM = "gameplay:contracts"
PRINCIPAL = "actor_gameplay.contract_domain"


def workshop_setup(store):
    _, _, source = workshop._source()
    return source, workshop._request(store, source.event_id)


def milling_setup(store):
    _, _, source = milling._source()
    return source, runtime.PublicMillingSessionContractIntentV1(
        public_use_event_id=source.event_id,
        expected_public_use_revision=source.stream_revision,
        expected_contract_revision=0,
        command_id="probe:milling:create",
        idempotency_key=f"contract:public-milling-session:{source.event_id}:{source.stream_revision}:0:v1",
        causation_id=source.event_id,
        correlation_id="probe:milling",
        submitted_at="2026-08-28T00:02:00Z",
    )


def commissioning_setup(store):
    _, _, source_id = commissioning._source()
    return store.get_event(source_id), commissioning._request(store, source_id)


def municipal_setup(store):
    _, _, government, weather_id = municipal._setup()
    advisory = government.issue_drought_advisory(municipal._intent(store, weather_id))
    assert advisory.committed, advisory.failure
    (source_id,) = advisory.committed_event_ids
    return store.get_event(source_id), municipal._request(store, source_id)


def facility_fulfill_request(intent_type, family, source_pin, created, source):
    return intent_type(
        contract_created_event_id=created.event_id,
        expected_contract_created_revision=created.stream_revision,
        expected_contract_head=created.stream_revision,
        command_id=f"probe:{family}:fulfill",
        idempotency_key=f"contract:{family}:fulfillment:{created.event_id}:{created.stream_revision}:{source.stream_revision}:{created.stream_revision}:v1",
        causation_id=created.event_id,
        correlation_id=f"probe:{family}",
        submitted_at="2026-08-28T00:03:00Z",
        **{source_pin: source.stream_revision},
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "family, source_fixture, set_up, owner, create, fulfill, fulfillment_type, source_pin",
    [
        ("public-workshop-session", workshop, workshop_setup, workshop._contracts,
         runtime.ContractAuthorityService.create_public_workshop_session_from_public_use, runtime.ContractAuthorityService.fulfill_public_workshop_session_by_policy,
         runtime.PublicWorkshopSessionFulfillmentIntentV1, "expected_public_use_revision"),
        ("public-milling-session", milling_input, milling_setup, milling._contracts,
         runtime.ContractAuthorityService.create_public_milling_session_from_public_use, runtime.ContractAuthorityService.fulfill_public_milling_session_by_policy,
         runtime.PublicMillingSessionFulfillmentIntentV1, "expected_public_use_revision"),
        ("facility-commissioning-review", commissioning_input, commissioning_setup, commissioning._contracts,
         runtime.ContractAuthorityService.create_facility_commissioning_review_from_verification, runtime.ContractAuthorityService.fulfill_facility_commissioning_review_by_policy,
         runtime.FacilityCommissioningReviewFulfillmentIntentV1, "expected_operational_verification_revision"),
        ("municipal-drought-assessment", municipal.advisory_fixture, municipal_setup, municipal._contracts,
         runtime.ContractAuthorityService.create_municipal_drought_assessment_from_advisory, runtime.ContractAuthorityService.fulfill_municipal_drought_assessment_by_policy,
         None, None),
    ],
    ids=["workshop", "milling", "commissioning-review", "municipal-drought"],
)
async def test_contract_history_after_physical_deletion(
    application, monkeypatch, family, source_fixture, set_up, owner, create,
    fulfill, fulfillment_type, source_pin,
):
    main, start, advance = application

    async def execute(operation):
        return await asyncio.wrap_future(main.runtime_execution.submit(operation))

    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)
    store = main.gameplay_event_store
    assert isinstance(store, DurableGameplayEventStore)

    with monkeypatch.context() as setup_patch:
        setup_patch.setattr(source_fixture, "GameplayEventStore", lambda: store)
        source, create_request = await execute(lambda: set_up(store))

    created = await execute(lambda: create(owner(store), create_request))
    assert created.committed, created.failure
    assert created.resulting_stream_revisions == {STREAM: 1}
    (created_id,) = created.committed_event_ids
    created_event = store.get_event(created_id)
    assert created_event.event_type == "gameplay.contract.record_created"
    contract_id = created_event.payload["contract_id"]
    projector = runtime.ContractProjector()
    assert projector.rebuild(store.read_stream(STREAM)).contracts[contract_id].status == "active"

    checkpoint_ref = f"replay:contract-r3:{family}"
    cut = await capture(main, ref=checkpoint_ref)
    assert cut.status == "consistent", cut.diagnostics
    assert cut.checkpoint.last_global_sequence == created_event.global_sequence
    assert cut.checkpoint.source_revision_vector[STREAM] == 1

    if fulfillment_type is None:
        fulfill_request = municipal_fulfill._request(store, created_id)
    else:
        fulfill_request = facility_fulfill_request(fulfillment_type, family, source_pin, created_event, source)
    fulfilled = await execute(lambda: fulfill(owner(store), fulfill_request))
    assert fulfilled.committed, fulfilled.failure
    assert fulfilled.resulting_stream_revisions == {STREAM: 3}
    transactions = tuple(store.get_transaction(result.transaction_id) for result in (created, fulfilled))
    assert all(tx.idempotency_record.principal_ref == PRINCIPAL for tx in transactions)
    assert all(tx.read_stream_revisions == {source.stream_id: source.stream_revision} for tx in transactions)
    assert [event.event_id for event in transactions[1].events] == fulfilled.committed_event_ids
    assert [event.event_type for event in transactions[1].events] == [
        "gameplay.contract.service_completion_recorded", "gameplay.contract.record_fulfilled",
    ]
    assert all(event.visibility_policy == "authority_only" for tx in transactions for event in tx.events)
    projected = projector.rebuild(store.read_stream(STREAM))
    assert projected.source_revision_vector == {STREAM: 3}
    assert projected.contracts[contract_id].status == "fulfilled"
    assert projected.contracts[contract_id].completion_evidence_ref == transactions[1].events[0].payload["completion_evidence_ref"]
    assert projected == projector.rebuild(store.read_stream(STREAM), checkpoint_at=cut.checkpoint.last_global_sequence)

    await main._stop_population_runtime_on_shutdown()
    await start()
    assert main.gameplay_event_store is not store
    tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert tail.status == "verified", tail.diagnostics
    assert [event["event_id"] for event in tail.payload["events"]] == fulfilled.committed_event_ids
    assert tail.payload["from_revisions"][STREAM] == 1
    assert tail.payload["to_revisions"][STREAM] == 3
    await _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref)
    reopened = main.gameplay_event_store
    rebuilt = await tail_call(main, checkpoint_ref=f"{checkpoint_ref}:rebuilt")
    assert rebuilt.status == "verified", rebuilt.diagnostics
    assert reopened.get_last_global_sequence() == rebuilt.payload["to_sequence"] == tail.payload["to_sequence"]
    assert await execute(lambda: projector.rebuild(reopened.read_stream(STREAM))) == projected
    assert reopened.get_event(source.event_id) == source
    assert tuple(reopened.get_transaction(tx.transaction_id) for tx in transactions) == transactions

    before_retry = await execute(reopened.export_snapshot)
    for method, request, receipt in ((create, create_request, created), (fulfill, fulfill_request, fulfilled)):
        retry = await execute(lambda: method(owner(reopened), request))
        assert retry == receipt.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert reopened.get_by_idempotency(PRINCIPAL, request.idempotency_key) == receipt
    assert await execute(reopened.export_snapshot) == before_retry
