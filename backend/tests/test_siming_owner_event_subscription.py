from app.character_agent.profile.registry import CharacterProfileRegistry
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.settlement_plan import build_atomic_event_batch
from app.population_continuity.activation import ProfileActivationAuthority
from app.services.siming_runtime import SimingRuntime
from test_identity_continuity import PROFILE_DIR, _proposal


def _append(store, event_type, payload, *, key, visibility="project"):
    batch = build_atomic_event_batch(
        command_id=key, principal_ref="owner:test", stream_id=key, expected_revision=0,
        event_specs=[(event_type, payload)], idempotency_key=key,
        causation_id=key, correlation_id=key,
    )
    batch.events[0] = batch.events[0].model_copy(update={"visibility_policy": visibility})
    assert store.append_batch(batch).committed


def test_real_activation_event_produces_a_story_opportunity():
    store = GameplayEventStore()
    runtime = SimingRuntime(event_store=store)
    owner = ProfileActivationAuthority(registry=CharacterProfileRegistry.from_directory(PROFILE_DIR), store=store)
    assert owner.commit(_proposal()).committed
    runtime.tick([])
    opportunity, = runtime._opportunity_graph.query_top_k(obligation_type="character_activated")
    assert opportunity.actor_refs == ["character:char_a"]


def test_batch_completion_is_counted_once_per_event():
    store = GameplayEventStore()
    runtime = SimingRuntime(event_store=store)
    _append(store, "batch.completed", {"batch_ref": "batch:one", "completed_count": 3}, key="batch:one")
    runtime.tick([])
    runtime.tick([])
    assert runtime.completed_population_batches == 1
    assert runtime.completed_population_members == 3


def test_merge_and_conflict_events_produce_candidates():
    store = GameplayEventStore()
    runtime = SimingRuntime(event_store=store)
    _append(store, "continuity.merged", {"actor_ref": "character:one"}, key="merge:one")
    _append(store, "conflict.detected", {"actor_ref": "character:two"}, key="conflict:one")
    runtime.tick([])
    assert [(item.obligation_type, item.actor_refs) for item in runtime._opportunity_graph.query_top_k()] == [
        ("conflict_detected", ["character:two"]), ("continuity_merged", ["character:one"]),
    ]


def test_custom_subscription_reads_history_without_resetting_existing_cursor():
    store = GameplayEventStore()
    runtime = SimingRuntime(event_store=store)
    _append(store, "population.owner.signal", {"actor_ref": "character:one"}, key="signal:one")
    _append(store, "batch.completed", {"completed_count": 1}, key="batch:one")
    runtime.tick([])
    runtime.subscribe_to_owner_events(["population.owner.signal", "batch.completed"])
    runtime.tick([])
    assert runtime.completed_population_batches == 1
    item, = runtime._opportunity_graph.query_top_k()
    assert item.obligation_type == "population.owner.signal"


def test_private_owner_event_does_not_enter_story_graph():
    store = GameplayEventStore()
    runtime = SimingRuntime(event_store=store)
    _append(store, "conflict.detected", {"actor_ref": "character:one"}, key="private:conflict", visibility="actor:self")
    runtime.tick([])
    assert runtime._opportunity_graph.query_top_k() == []
