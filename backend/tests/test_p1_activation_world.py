import pytest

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
    runtime.set_activation_authority(authority, world_ref=mode.world_ref)
    handle, receipt = runtime.begin_actor_activation("char_a", active_dialogue_decision(), producer_ts=1)
    assert receipt.committed
    actual = authority.active_lock(world_ref="world:default", profile_ref="character:char_a")
    visible = authority.active_lock(world_ref=mode.world_ref, profile_ref="character:char_a")
    assert visible is not None, f"population lock={visible!r}; world:default lock={actual!r}"
    assert actual is None
    assert runtime.finish_actor_activation(handle, reason="completed").committed


@pytest.mark.parametrize("world_ref", ["", "bakery"])
def test_invalid_world_is_rejected(world_ref):
    with pytest.raises(ValueError):
        CharacterAgentRuntime(activation_world_ref=world_ref)
    runtime = CharacterAgentRuntime()
    authority = ProfileActivationAuthority(registry=runtime._profile_registry, store=GameplayEventStore())
    with pytest.raises(ValueError):
        runtime.set_activation_authority(authority, world_ref=world_ref)


def test_worlds_are_isolated_and_live_handle_prevents_world_change():
    runtime = CharacterAgentRuntime(activation_world_ref="world:bakery-district")
    authority = ProfileActivationAuthority(registry=runtime._profile_registry, store=GameplayEventStore())
    runtime.set_activation_authority(authority, world_ref="world:bakery-district")
    handle, receipt = runtime.begin_actor_activation("char_a", active_dialogue_decision(), producer_ts=1)
    assert receipt.committed
    other = authority.lock(world_ref="world:default", profile_ref="character:char_a", expected_revision=0)
    assert other.committed
    with pytest.raises(RuntimeError, match="activation cleanup is pending"):
        runtime.set_activation_authority(authority, world_ref="world:default")
    assert runtime.finish_actor_activation(handle, reason="completed").committed


def test_main_runtime_uses_population_world():
    from app import main

    main.reset_runtime_state()
    assert main.character_agent_runtime._activation_world_ref == main._bakery_population_mode().world_ref
