from app.gameplay.dispatcher import GameplayOutboxDispatcher
from app.gameplay.shared_contracts import GameplayCommandEnvelope
from app.population_continuity.batch import PopulationOwnerBoundIntent
from app.population_continuity.siming_contracts import PopulationProjection, PopulationReadSet
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.population_command_adapter import PopulationCommandAdapter

from test_population_durable_cadence_recovery import _publisher, _runtime


def _projection(cadence, kind, ref):
    return PopulationProjection(
        ref=ref,
        scope="public",
        revision_vector={"world:world": cadence.base_revision_vector["world:world"]},
        payload={"candidate_kind": kind, "actor_ref": "character:one",
                 "behavior_tier": "B2" if kind == "relationship_negotiation" else "B1"},
    )


def test_activation_candidate_requests_authority_without_claiming_grant(tmp_path):
    world = _runtime(tmp_path / "store.sqlite3", ("one",))
    cadence = world.build_population_cadence(window_start=0, window_end=60)
    projection = _projection(cadence, "relationship_negotiation", "test:activation")
    command = PopulationCommandAdapter().convert_activation_to_command(projection, cadence)
    assert isinstance(command, GameplayCommandEnvelope)
    assert command.command_type == "population.activate_character"
    assert command.actor_ref == "character:one"
    assert command.payload["candidate_ref"] == projection.ref
    assert "granted_at" not in command.payload


def test_owner_intent_preserves_domain_payload_and_revisions(tmp_path):
    world = _runtime(tmp_path / "store.sqlite3", ("one",))
    cadence = world.build_population_cadence(window_start=0, window_end=60)
    bound = PopulationOwnerBoundIntent(
        "test:custody", "character:one", "inventory_output_custody", "public",
        {"output_ref": "output:one"}, {"world:world": 1},
    )
    command = PopulationCommandAdapter().convert_owner_intent_to_command(bound, cadence)
    assert command.command_type == "population.schedule_intent"
    assert command.payload["intent_kind"] == "inventory_output_custody"
    assert command.payload["intent_payload"] == {"output_ref": "output:one"}
    assert command.expected_revisions == {"world:world": 1}


def test_rebuilding_activation_command_preserves_identity(tmp_path):
    world = _runtime(tmp_path / "store.sqlite3", ("one",))
    cadence = world.build_population_cadence(window_start=0, window_end=60)
    projection = _projection(cadence, "relationship_negotiation", "test:activation")
    adapter = PopulationCommandAdapter()
    first = adapter.convert_activation_to_command(projection, cadence)
    assert first == adapter.convert_activation_to_command(projection, cadence)
    assert first.correlation_id == cadence.cadence_id
    assert first.idempotency_key == f"activation:character:one:{cadence.cadence_id}"


def test_batch_does_not_convert_presentation_only_candidates(tmp_path):
    world = _runtime(tmp_path / "store.sqlite3", ("one",))
    cadence = world.build_population_cadence(window_start=0, window_end=60)
    projection = _projection(cadence, "routine_work", "test:routine")
    commands = PopulationCommandAdapter().convert_batch_plan_to_commands(
        PopulationReadSet.from_inputs(cadence, (projection,))
    )
    assert commands == ()


def test_batch_does_not_convert_stale_projection(tmp_path):
    world = _runtime(tmp_path / "store.sqlite3", ("one",))
    cadence = world.build_population_cadence(window_start=0, window_end=60)
    projection = _projection(cadence, "relationship_negotiation", "test:activation")
    stale = projection.model_copy(update={"revision_vector": {"world:world": 0}})
    assert PopulationCommandAdapter().convert_batch_plan_to_commands(
        PopulationReadSet.from_inputs(cadence, (stale,))
    ) == ()


def test_cadence_admission_stages_command_with_authoritative_anchor(tmp_path):
    world = _runtime(tmp_path / "store.sqlite3", ("one",))
    bus = InMemoryAuthorityEventBus()
    publisher = _publisher(world, bus)
    cadence = world.build_population_cadence(window_start=0, window_end=60)
    projection = _projection(cadence, "relationship_negotiation", "test:activation")
    assert publisher(cadence, population_projections=(projection,)) is not None
    assert world.latest_confirmation.cadence_id == cadence.cadence_id
    entry, = world.store.list_outbox(topic="command")
    event = world.store.get_event(entry.event_id)
    assert event.event_type == "population.cadence.admitted"
    assert entry.transaction_id == event.transaction_id
    assert entry.delivery_state == "pending"
    command = GameplayCommandEnvelope.model_validate(entry.payload_projection["command"])
    assert command.actor_ref == "character:one"
    assert command.expected_revisions == {
        **projection.revision_vector,
        f"population:{cadence.world_ref}": 0,
    }
    dispatcher = GameplayOutboxDispatcher(store=world.store, bus=bus)
    dispatcher.dispatch_pending()
    assert world.store.get_outbox(entry.outbox_id) == entry
    assert world.store.list_pending_projection_refresh() == []


def test_retry_and_reopen_do_not_duplicate_commands(tmp_path):
    path = tmp_path / "store.sqlite3"
    world = _runtime(path, ("one",))
    cadence = world.build_population_cadence(window_start=0, window_end=60)
    projection = _projection(cadence, "relationship_negotiation", "test:activation")
    assert _publisher(world, InMemoryAuthorityEventBus())(
        cadence, population_projections=(projection,)
    ) is not None
    before = world.store.list_outbox(topic="command")
    reopened = _runtime(path, ("one",))
    assert _publisher(reopened, InMemoryAuthorityEventBus())(cadence) is not None
    assert len(before) == 1
    assert reopened.store.list_outbox(topic="command") == before


def test_rejected_admission_leaves_command_outbox_empty(tmp_path):
    world = _runtime(tmp_path / "store.sqlite3", ("one",))
    publisher = _publisher(world, InMemoryAuthorityEventBus())
    cadence = world.build_population_cadence(window_start=0, window_end=60)
    projection = _projection(cadence, "relationship_negotiation", "test:activation")
    stale = projection.model_copy(update={"revision_vector": {"world:world": 0}})
    assert publisher(cadence, population_projections=(stale,)) is None
    assert world.store.list_outbox(topic="command") == []
