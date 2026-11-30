from types import SimpleNamespace

from app.models.siming_event import SimingOutput
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.siming_event_producer import SimingEventProducer


class StubOwnerQuery:
    def __init__(self, value=None, error=None):
        self.value = value
        self.error = error
        self.calls = []

    def query_facts(self, fact_types, *, actor_refs=None, **_kwargs):
        self.calls.append((list(fact_types), list(actor_refs or [])))
        if self.error:
            raise self.error
        return [SimpleNamespace(payload={"mind.willpower": self.value})]


def catalyst_output(*, intensity=0.7):
    return SimingOutput(
        output_type="dispatch_intent",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        causation_id="cause:test",
        correlation_id="correlation:test",
        producer_ts=10,
        selected_path="character_input_path",
        intervention_band="impulse",
        payload={
            "target_actor_id": "char_a",
            "intensity": intensity,
            "reason": "test",
            "impulse_axis": "narrative",
            "evidence_refs": ["fact:test"],
        },
    )


def test_get_resistance_reads_from_owner_query():
    query = StubOwnerQuery(value=0.6)
    producer = SimingEventProducer(InMemoryAuthorityEventBus(), owner_query=query)

    assert producer._get_resistance("char_a", 10) == 0.6
    assert query.calls == [(["mind.willpower"], ["char_a"])]


def test_get_resistance_falls_back_on_query_failure(caplog):
    query = StubOwnerQuery(error=RuntimeError("query failed"))
    producer = SimingEventProducer(InMemoryAuthorityEventBus(), owner_query=query)

    assert producer._get_resistance("char_a", 10) == 0.3
    assert "catalyst.resistance_query_failed" in caplog.text


def test_get_resistance_falls_back_when_no_owner_query(caplog):
    producer = SimingEventProducer(InMemoryAuthorityEventBus())

    assert producer._get_resistance("char_a", 10) == 0.3
    assert "fallback=0.3" in caplog.text


def test_get_resistance_clamps_to_zero_one():
    query = StubOwnerQuery(value=1.5)
    producer = SimingEventProducer(InMemoryAuthorityEventBus(), owner_query=query)

    assert producer._get_resistance("char_a", 10) == 1.0


def test_catalyst_uses_queried_resistance():
    bus = InMemoryAuthorityEventBus()
    query = StubOwnerQuery(value=0.7)
    producer = SimingEventProducer(bus, owner_query=query)

    assert producer.publish_outputs([catalyst_output()]) == []
    assert bus.list_events(event_type="siming.impulse") == []
