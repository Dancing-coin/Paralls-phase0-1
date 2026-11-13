from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
from app.gameplay.event_store import GameplayEventStore
from app.population_continuity.activation import ProfileActivationAuthority
from app.population_continuity.models import WorldModeProfile
from test_character_agent_activation_handoff import active_dialogue_decision


def test_runtime_activation_lock_is_visible_in_population_world():
    mode = WorldModeProfile(world_ref="world:bakery-district", mode="simulation", revision="1",
        cadence_class="population", batch_limit=3, wake_budget=1, catch_up_limit=1, degraded_threshold=3)
    runtime = CharacterAgentRuntime()
    authority = ProfileActivationAuthority(registry=runtime._profile_registry, store=GameplayEventStore())
    runtime.set_activation_authority(authority)
    handle, receipt = runtime.begin_actor_activation("char_a", active_dialogue_decision(), producer_ts=1)
    assert receipt.committed
    actual = authority.active_lock(world_ref="world:default", profile_ref="character:char_a")
    visible = authority.active_lock(world_ref=mode.world_ref, profile_ref="character:char_a")
    assert visible is not None, f"population lock={visible!r}; world:default lock={actual!r}"
    assert actual is None
    assert runtime.finish_actor_activation(handle, reason="completed").committed
