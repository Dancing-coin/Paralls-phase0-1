import pytest

from app.models.mental_catalyst_contract import CatalystReceipt
from app.models.siming_event import SimingOutput
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.mental_catalyst_processor import MentalCatalystProcessor
from app.services.siming_event_producer import SimingEventProducer
from app.services.siming_event_pipeline import SimingEventPipeline
from app.services.siming_event_consumer import SimingEventConsumer
from app.services.siming_audit_writer import SimingAuditWriter
from app.services.siming_runtime import SimingRuntime


def catalyst_output(kind: str = "impulse", *, intensity: float = 0.7, producer_ts: int = 10,
                    expires_at: int | None = None) -> SimingOutput:
    payload: dict[str, object] = {
        "target_actor_id": "char_a",
        "intensity": intensity,
        "reason": "witnessed_danger",
        "impulse_axis": "narrative",
        "evidence_refs": ["public_fact:witnessed_danger"],
    }
    if expires_at is not None:
        payload["expires_at"] = expires_at
    return SimingOutput(
        output_type="dispatch_intent",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        causation_id=f"cause:{producer_ts}",
        correlation_id=f"correlation:{producer_ts}",
        producer_ts=producer_ts,
        selected_path="character_input_path",
        intervention_band=kind,
        payload=payload,
    )


def producer_with_resistance(resistance: float) -> tuple[SimingEventProducer, InMemoryAuthorityEventBus]:
    bus = InMemoryAuthorityEventBus()
    return SimingEventProducer(bus, resistance_resolver=lambda _target: resistance), bus


def test_impulse_with_zero_resistance_emits_full_intensity() -> None:
    producer, bus = producer_with_resistance(0.0)
    producer.publish_outputs([catalyst_output()])
    event = bus.list_events(event_type="siming.impulse")[0]
    assert event.payload["receipt"] == CatalystReceipt.accepted.value
    assert event.payload["intensity"] == pytest.approx(0.7)
    assert event.payload["effective_intensity"] == pytest.approx(0.7)
    assert event.payload["request_id"]


def test_impulse_with_high_resistance_emits_nothing() -> None:
    producer, bus = producer_with_resistance(0.7)
    assert producer.publish_outputs([catalyst_output()]) == []
    assert bus.list_events(event_type="siming.impulse") == []


def test_impulse_with_partial_resistance_emits_reduced_intensity() -> None:
    producer, bus = producer_with_resistance(0.4)
    producer.publish_outputs([catalyst_output()])
    event = bus.list_events(event_type="siming.impulse")[0]
    assert event.payload["receipt"] == CatalystReceipt.resisted.value
    assert event.payload["intensity"] == pytest.approx(0.3)
    assert event.payload["effective_intensity"] == pytest.approx(0.3)


def test_opportunity_respects_catalyst_contract() -> None:
    producer, bus = producer_with_resistance(0.4)
    producer.publish_outputs([catalyst_output("opportunity")])
    event = bus.list_events(event_type="siming.opportunity")[0]
    assert event.payload["receipt"] == CatalystReceipt.resisted.value
    assert event.payload["effective_intensity"] == pytest.approx(0.3)


def test_expired_catalyst_not_emitted() -> None:
    producer, bus = producer_with_resistance(0.0)
    assert producer.publish_outputs([catalyst_output(expires_at=10)]) == []
    assert bus.list_events(event_type="siming.impulse") == []


def test_catalyst_processor_accumulates_intensity_from_runtime_pipeline() -> None:
    bus = InMemoryAuthorityEventBus()
    runtime = SimingRuntime()
    producer = SimingEventProducer(bus, resistance_resolver=lambda _target: 0.4)
    SimingEventPipeline(
        bus=bus, consumer=SimingEventConsumer(), runtime=runtime, producer=producer,
        audit_writer=SimingAuditWriter(),
    )
    producer.publish_outputs([catalyst_output(producer_ts=10), catalyst_output(producer_ts=11)])
    assert runtime._catalyst_processor.get_accumulated_intensity("char_a", 10) == pytest.approx(0.6)
