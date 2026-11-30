from app.models.siming_influence_contract import (
    InfluenceKind,
    InfluenceRequest,
    InfluenceVerdict,
)
from app.models.siming_event import SimingOutput
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.siming_event_producer import SimingEventProducer
from app.services.siming_influence_gate import InfluenceGate


def make_request(**updates):
    values = {
        "request_id": "request:1",
        "kind": InfluenceKind.impulse,
        "room_id": "room:1",
        "source_system": "siming.dispatcher",
        "initiator_id": "siming",
        "causation_id": "cause:1",
        "correlation_id": "correlation:1",
        "target_refs": ["actor:1"],
        "issued_at": 10,
        "authority_claim": "siming.catalyst",
    }
    values.update(updates)
    return InfluenceRequest(**values)


def test_accepted_request_passes():
    receipt = InfluenceGate().check(make_request(), current_ts=10)
    assert receipt.verdict == InfluenceVerdict.accepted
    assert receipt.accepted_target_refs == ["actor:1"]


def test_duplicate_request_id_returns_cached_receipt():
    gate = InfluenceGate()
    first = gate.check(make_request(), current_ts=10)
    second = gate.check(make_request(target_refs=["actor:2"]), current_ts=10)
    assert second == first


def test_expired_request_is_rejected():
    receipt = InfluenceGate().check(make_request(expires_at=10), current_ts=10)
    assert receipt.verdict == InfluenceVerdict.rejected
    assert "expired" in receipt.reason


def test_future_issued_at_is_rejected():
    receipt = InfluenceGate().check(make_request(issued_at=11), current_ts=10)
    assert receipt.verdict == InfluenceVerdict.rejected
    assert "issued_in_future" in receipt.reason


def test_empty_target_refs_is_rejected():
    receipt = InfluenceGate().check(make_request(target_refs=[]), current_ts=10)
    assert receipt.verdict == InfluenceVerdict.rejected
    assert receipt.reason == "target_refs_empty"


def test_disallowed_source_system_is_rejected():
    receipt = InfluenceGate().check(make_request(source_system="other.system"), current_ts=10)
    assert receipt.verdict == InfluenceVerdict.rejected
    assert "source_not_allowed" in receipt.reason


def test_all_targets_unknown_is_rejected():
    receipt = InfluenceGate().check(
        make_request(), current_ts=10, known_target_refs=frozenset({"actor:2"})
    )
    assert receipt.verdict == InfluenceVerdict.rejected
    assert receipt.reason == "all_targets_unknown"


def test_partial_targets_unknown_gives_degraded():
    receipt = InfluenceGate().check(
        make_request(target_refs=["actor:1", "actor:2"]),
        current_ts=10,
        known_target_refs=frozenset({"actor:1"}),
    )
    assert receipt.verdict == InfluenceVerdict.degraded
    assert receipt.accepted_target_refs == ["actor:1"]
    assert receipt.rejected_target_refs == ["actor:2"]
    assert receipt.reason == "unknown_targets:actor:2"


def test_no_known_targets_accepts_all():
    receipt = InfluenceGate().check(make_request(), current_ts=10)
    assert receipt.verdict == InfluenceVerdict.accepted
    assert receipt.accepted_target_refs == ["actor:1"]


def test_idempotency_cache_lru_eviction():
    gate = InfluenceGate(idempotency_cache_size=2)
    gate.check(make_request(request_id="request:1"), current_ts=10)
    gate.check(make_request(request_id="request:2"), current_ts=10)
    gate.check(make_request(request_id="request:1"), current_ts=10)
    gate.check(make_request(request_id="request:3"), current_ts=10)
    assert "request:2" not in gate._seen
    assert "request:1" in gate._seen


def test_wrong_contract_version_is_rejected():
    receipt = InfluenceGate().check(make_request(contract_version=2), current_ts=10)
    assert receipt.verdict == InfluenceVerdict.rejected
    assert receipt.reason == "unsupported_contract_version:2"


def test_non_siming_authority_claim_is_rejected():
    receipt = InfluenceGate().check(make_request(authority_claim="actor:1"), current_ts=10)
    assert receipt.verdict == InfluenceVerdict.rejected
    assert receipt.reason == "authority_claim_not_allowed:actor:1"


def test_missing_room_identity_is_rejected():
    receipt = InfluenceGate().check(make_request(room_id=""), current_ts=10)
    assert receipt.verdict == InfluenceVerdict.rejected
    assert receipt.reason == "room_id_empty"


def test_producer_does_not_publish_unknown_actor_target():
    bus = InMemoryAuthorityEventBus()
    producer = SimingEventProducer(bus)
    producer._known_actor_refs = frozenset({"actor:known"})
    output = SimingOutput(
        output_type="dispatch_intent",
        room_id="room:1",
        scene_id="scene:1",
        zone_id="zone:1",
        causation_id="cause:1",
        correlation_id="correlation:1",
        producer_ts=10,
        selected_path="character_input_path",
        intervention_band="impulse",
        payload={"target_actor_id": "actor:unknown", "impulse_axis": "action", "evidence_refs": ["fact:1"]},
    )
    assert producer.publish_outputs([output]) == []
    assert bus.list_events(event_type="siming.impulse") == []


def test_producer_publishes_known_actor_target():
    bus = InMemoryAuthorityEventBus()
    producer = SimingEventProducer(bus)
    producer._known_actor_refs = frozenset({"actor:known"})
    output = SimingOutput(
        output_type="dispatch_intent",
        room_id="room:1",
        scene_id="scene:1",
        zone_id="zone:1",
        causation_id="cause:1",
        correlation_id="correlation:1",
        producer_ts=10,
        selected_path="character_input_path",
        intervention_band="fact_reveal",
        payload={"target_actor_id": "actor:known"},
    )
    published = producer.publish_outputs([output])
    assert len(published) == 1
    assert published[0].routing.target_ids == ["actor:known", "frontend_projector"]
