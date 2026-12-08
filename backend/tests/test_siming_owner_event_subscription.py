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
    _append(store, "gameplay.organization.commerce_commitment_accepted",
            {"population_owner_request_digest": "sha256:request"}, key="batch:one")
    runtime.tick([])
    runtime.tick([])
    assert runtime.completed_population_batches == 1
    assert runtime.completed_population_members == 1


def test_merge_and_conflict_events_produce_candidates():
    store = GameplayEventStore()
    runtime = SimingRuntime(event_store=store)
    _append(store, "gameplay.organization.commerce_commitment_accepted",
            {"population_owner_request_digest": "sha256:merge", "actor_ref": "character:one"},
            key="intent:merge:one")
    _append(store, "gameplay.social.norm_conflict_recorded@1",
            {"subject_refs": ["character:two"]}, key="conflict:one")
    runtime.tick([])
    assert [(item.obligation_type, item.actor_refs) for item in runtime._opportunity_graph.query_top_k()] == [
        ("conflict_detected", ["character:two"]), ("population_owner_intent_settled", ["character:one"]),
    ]


def test_custom_subscription_reads_history_without_resetting_existing_cursor():
    store = GameplayEventStore()
    runtime = SimingRuntime(event_store=store)
    _append(store, "population.owner.signal", {"actor_ref": "character:one"}, key="signal:one")
    _append(store, "gameplay.organization.commerce_commitment_accepted",
            {"population_owner_request_digest": "sha256:request"}, key="intent:batch:one")
    runtime.tick([])
    runtime.subscribe_to_owner_events(["population.owner.signal", "gameplay.organization.commerce_commitment_accepted"])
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


def test_default_owner_subscriptions_have_real_event_producers():
    from pathlib import Path
    app = Path(__file__).resolve().parents[1] / "app"
    producers = {
        "population.activation.committed": app / "population_continuity" / "activation.py",
        "gameplay.social.norm_conflict_recorded@1": app / "gameplay" / "p5" / "social_knowledge.py",
        "gameplay.government.inspection_recorded": app / "gameplay" / "organization_government_runtime.py",
        "gameplay.economy.wage_accrued": app / "gameplay" / "econ1_economy_runtime.py",
        "gameplay.organization.commerce_commitment_accepted": app / "gameplay" / "organization_government_runtime.py",
    }
    runtime = SimingRuntime(event_store=GameplayEventStore())
    assert set(runtime._owner_event_cursors) == set(producers)
    for event_type, source in producers.items():
        assert event_type in source.read_text(encoding="utf-8")
