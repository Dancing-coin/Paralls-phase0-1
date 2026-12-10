import pytest

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.shared_contracts import GameplayCommandEnvelope
from app.models.mental_catalyst_contract import CatalystKind, CatalystReceipt, MentalCatalystRequest
from app.services.catalyst_command_adapter import CatalystCommandAdapter
from app.services.mental_catalyst_processor import MentalCatalystProcessor

from test_mental_catalyst_integration import catalyst_output
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.siming_event_producer import SimingEventProducer


def request(kind=CatalystKind.impulse):
    return MentalCatalystRequest(
        request_id="catalyst:test", target_ref="character:one", kind=kind,
        intensity=0.8, issued_at=12, source_ref="siming", reason="test",
    )


@pytest.mark.parametrize(("kind", "command_type"), [
    (CatalystKind.impulse, "survival.apply_impulse"),
    (CatalystKind.opportunity, "morale.apply_opportunity"),
    (CatalystKind.fact_reveal, "information.reveal_fact"),
])
def test_accepted_kind_maps_to_domain_command(kind, command_type):
    stimulus = request(kind)
    receipt = MentalCatalystProcessor().process(stimulus, 0.0, 12)
    command = CatalystCommandAdapter().convert_catalyst_to_command(stimulus, receipt, {"owner:state": 4})
    assert isinstance(command, GameplayCommandEnvelope)
    assert command.command_type == command_type
    assert command.actor_ref == stimulus.target_ref
    assert command.payload["effective_intensity"] == receipt.effective_intensity
    assert command.expected_revisions == {"owner:state": 4}


def test_resisted_and_expired_requests_leave_no_command():
    store = GameplayEventStore()
    processor = MentalCatalystProcessor(command_store=store)
    stimulus = request()
    assert processor.process(stimulus, 0.6, 12).receipt == CatalystReceipt.resisted
    assert processor.process(stimulus.model_copy(update={"expires_at": 12}), 0.0, 12).receipt == CatalystReceipt.immune
    assert store.list_outbox(topic="command") == []


def test_impulse_command_gets_default_expiry_and_preserves_explicit_expiry():
    processor = MentalCatalystProcessor()
    adapter = CatalystCommandAdapter()
    no_expiry = request()
    accepted = processor.process(no_expiry, 0.0, no_expiry.issued_at)
    command = adapter.convert_catalyst_to_command(no_expiry, accepted, {})
    assert command.payload["expires_at"] == no_expiry.issued_at + 86_400

    explicit = no_expiry.model_copy(update={"request_id": "catalyst:explicit", "expires_at": 500})
    explicit_receipt = processor.process(explicit, 0.0, explicit.issued_at)
    explicit_command = adapter.convert_catalyst_to_command(explicit, explicit_receipt, {})
    assert explicit_command.payload["expires_at"] == 500


def test_impulse_without_expiry_settles_with_default_owner_expiry():
    from app.gameplay.daily_rhythm_runtime import DailyRhythmRuntime
    from app.gameplay.survival_runtime import SurvivalAuthority
    from app.services.population_command_settlement import PopulationCommandSettlement

    store = GameplayEventStore()
    processor = MentalCatalystProcessor(command_store=store)
    stimulus = request()
    processor.process(stimulus, 0.0, stimulus.issued_at)
    entry, = store.list_outbox(topic="command")
    settlement = PopulationCommandSettlement(
        store=store, activation_authority=None, survival_authority=SurvivalAuthority(store=store),
        daily_rhythm=DailyRhythmRuntime(None, store=store),
    )

    assert settlement.process_pending() == [(entry.outbox_id, "delivered")]
    event, = store.read_events(event_type="gameplay.survival.state_applied")
    assert event.payload["state"]["expiry_obligation_id"]


def test_processor_replays_atomic_admission_without_duplicate():
    store = GameplayEventStore()
    processor = MentalCatalystProcessor(command_store=store)
    stimulus = request()
    processor.process(stimulus, 0.0, 12)
    MentalCatalystProcessor(command_store=store).process(stimulus, 0.0, 12)
    entry, = store.list_outbox(topic="command")
    committed = store.get_event(entry.event_id)
    assert committed.event_type == "siming.catalyst.command_admitted"
    assert entry.transaction_id == committed.transaction_id
    assert entry.payload_projection["command"]["idempotency_key"] == stimulus.request_id


def test_output_materialization_only_stages_after_accepted_publication():
    store = GameplayEventStore()
    bus = InMemoryAuthorityEventBus()
    producer = SimingEventProducer(bus, resistance_resolver=lambda _: 0.3, catalyst_command_store=store)
    events = producer.materialize_outputs([catalyst_output(intensity=0.8)])
    assert events and store.list_outbox(topic="command") == []
    event, = events
    recovered = SimingEventProducer(bus, resistance_resolver=lambda _: 0.3, catalyst_command_store=store)
    recovered.restore_prepared_catalyst(event, producer.prepared_catalyst(event))
    assert recovered.publish_events(events)
    entry, = store.list_outbox(topic="command")
    command = GameplayCommandEnvelope.model_validate(entry.payload_projection["command"])
    assert command.command_type == "survival.apply_impulse"
    assert command.payload["effective_intensity"] == 0.5
    assert entry.delivery_state == "pending"
