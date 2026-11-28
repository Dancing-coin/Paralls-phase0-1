import pytest

from app.services.siming_storyline import InMemoryStorylineState
from test_siming_storyline_obligations import make_state_tree


def test_phase_starts_at_setup():
    tree = make_state_tree()
    tree.environment.summary.clear()
    assert InMemoryStorylineState().plan_from_state_tree(tree).active_phase == "setup"


def test_phase_transitions_to_pressure_when_fact_established():
    assert InMemoryStorylineState().plan_from_state_tree(make_state_tree()).active_phase == "pressure"


@pytest.mark.parametrize("signal", [{"hostile_unit_count": 1}, {"interactive_objects": ["cart"]}])
def test_rising_phase_is_retained_per_room_and_planning_has_no_side_effect(signal):
    state = InMemoryStorylineState()
    tree = make_state_tree()
    tree.character.summary["is_alive"] = True
    tree.environment.summary.update(signal)
    assert state.update_from_state_tree(tree).active_phase == "rising"
    tree.room_id = "other"
    tree.environment.summary.clear()
    assert state.update_from_state_tree(tree).active_phase == "setup"
    tree.room_id = "room_demo"
    assert state.plan_from_state_tree(tree).active_phase == "rising"
    tree.character.summary["is_alive"] = False
    assert state.plan_from_state_tree(tree).active_phase == "epilogue"
    tree.character.summary["is_alive"] = True
    assert state.plan_from_state_tree(tree).active_phase == "rising"


@pytest.mark.parametrize("trigger", ["goal_near", "health"])
def test_resolution_and_explicit_conflict_end_are_idempotent(trigger):
    tree = make_state_tree()
    state = InMemoryStorylineState()
    tree.character.summary["is_alive"] = True
    tree.environment.summary["hostile_unit_count"] = 1
    assert state.update_from_state_tree(tree).active_phase == "rising"
    if trigger == "goal_near":
        tree.environment.summary["goal_near"] = True
    else:
        tree.character.summary["health"] = 0.1
    assert state.update_from_state_tree(tree).active_phase == "resolution"
    tree.environment.summary.clear()
    tree.character.summary.pop("health", None)
    assert state.update_from_state_tree(tree).active_phase == "resolution"
    tree.environment.summary["conflict_resolved"] = True
    assert state.update_from_state_tree(tree).active_phase == "epilogue"
    assert state.update_from_state_tree(tree).active_phase == "epilogue"


def test_only_fresh_death_transitions_to_epilogue():
    tree = make_state_tree()
    tree.character.summary["is_alive"] = False
    tree.character.status = "stale"
    state = InMemoryStorylineState()
    assert state.update_from_state_tree(tree).active_phase == "pressure"
    tree.character.status = "fresh"
    assert state.update_from_state_tree(tree).active_phase == "epilogue"
    tree.character.summary["is_alive"] = True
    assert state.update_from_state_tree(tree).active_phase == "epilogue"
