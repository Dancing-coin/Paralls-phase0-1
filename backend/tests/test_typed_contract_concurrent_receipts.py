from contextlib import closing
import sqlite3

import pytest

from app.gameplay import contract_runtime as runtime
from app.gameplay.event_store import DurableGameplayEventStore, encode_durable_json
import test_contract_application_r3 as setup


CASES = [
    pytest.param("public-workshop-session", setup.workshop, setup.workshop_setup, setup.workshop._contracts,
        runtime.ContractAuthorityService.create_public_workshop_session_from_public_use,
        runtime.ContractAuthorityService.fulfill_public_workshop_session_by_policy,
        runtime.PublicWorkshopSessionFulfillmentIntentV1, "expected_public_use_revision", id="workshop"),
    pytest.param("public-milling-session", setup.milling_input, setup.milling_setup, setup.milling._contracts,
        runtime.ContractAuthorityService.create_public_milling_session_from_public_use,
        runtime.ContractAuthorityService.fulfill_public_milling_session_by_policy,
        runtime.PublicMillingSessionFulfillmentIntentV1, "expected_public_use_revision", id="milling"),
    pytest.param("facility-commissioning-review", setup.commissioning_input, setup.commissioning_setup, setup.commissioning._contracts,
        runtime.ContractAuthorityService.create_facility_commissioning_review_from_verification,
        runtime.ContractAuthorityService.fulfill_facility_commissioning_review_by_policy,
        runtime.FacilityCommissioningReviewFulfillmentIntentV1, "expected_operational_verification_revision", id="commissioning"),
    pytest.param("municipal-drought-assessment", setup.municipal.advisory_fixture, setup.municipal_setup, setup.municipal._contracts,
        runtime.ContractAuthorityService.create_municipal_drought_assessment_from_advisory,
        runtime.ContractAuthorityService.fulfill_municipal_drought_assessment_by_policy,
        None, None, id="municipal"),
]


@pytest.mark.parametrize("family, source_fixture, set_up, owner, create, fulfill, fulfillment_type, source_pin", CASES)
@pytest.mark.parametrize("stage", ["create", "fulfill"])
@pytest.mark.parametrize("race", ["contract-head", "projection", "append", "damaged-append"])
def test_typed_contract_concurrent_exact_retry(tmp_path, monkeypatch, family, source_fixture, set_up, owner, create, fulfill, fulfillment_type, source_pin, stage, race):
    path = tmp_path / "typed.sqlite3"
    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        with monkeypatch.context() as patch:
            patch.setattr(source_fixture, "GameplayEventStore", lambda: first)
            source, request = set_up(first)
        operation = create
        if stage == "fulfill":
            created = create(owner(first), request)
            assert created.committed, created.failure
            (event_id,) = created.committed_event_ids
            event = first.get_event(event_id)
            request = (
                setup.municipal_fulfill._request(first, event_id)
                if fulfillment_type is None
                else setup.facility_fulfill_request(fulfillment_type, family, source_pin, event, source)
            )
            operation = fulfill
        winner, snapshot = None, None
        method = {
            "contract-head": "get_stream_head",
            "projection": "read_events",
            "append": "append_batch",
            "damaged-append": "append_batch",
        }[race]
        original = getattr(first, method)

        def race_after_initial_lookup(*args, **kwargs):
            nonlocal winner, snapshot
            if race == "contract-head" and args != (setup.STREAM,):
                return original(*args, **kwargs)
            if winner is None:
                winner = operation(owner(second), request)
                assert winner.committed, winner.failure
                if race == "damaged-append":
                    changed = winner.model_copy(update={"committed_event_ids": winner.committed_event_ids[:-1]})
                    with closing(sqlite3.connect(path)) as connection, connection:
                        updated = connection.execute(
                            "UPDATE transactions SET result=? WHERE transaction_id=?",
                            (encode_durable_json(changed.model_dump_json()), winner.transaction_id),
                        )
                        assert updated.rowcount == 1
                snapshot = second.export_snapshot()
            return original(*args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(first, method, race_after_initial_lookup)
            result = operation(owner(first), request)
        assert winner is not None
        assert first.export_snapshot() == snapshot
    with closing(DurableGameplayEventStore(path)) as reopened:
        cold = operation(owner(reopened), request)
        assert reopened.export_snapshot() == snapshot
        if race == "damaged-append":
            assert not cold.committed and cold.failure is not None, cold
        else:
            expected = winner.model_copy(update={"idempotency_status": "duplicate_replayed"})
            assert cold == expected
        assert result == cold, (result.model_dump(), cold.model_dump())
