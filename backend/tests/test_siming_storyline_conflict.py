import pytest

from app.services.siming_storyline import InMemoryNarrativeObligationLedger, InMemoryStorylineState
from test_siming_storyline_obligations import make_state_tree


def conflict_tree():
    tree = make_state_tree()
    tree.character.summary.update(is_alive=True, health=0.11)
    tree.environment.summary.update(hostile_unit_count=1, hostile_unit_refs=["bandit"])
    return tree


def test_conflict_creates_obligation_for_live_actor():
    story = InMemoryStorylineState().plan_from_state_tree(conflict_tree())
    assert story.markers[-1].entity_refs == ["char_b", "bandit"]
    obligation = InMemoryNarrativeObligationLedger().plan_from_storyline(story).obligations[-1]
    assert (obligation.obligation_type, obligation.actor_ref) == ("rising_conflict", "char_b")


@pytest.mark.parametrize("key,value", [("is_alive", False), ("health", 0.1), ("can_act", False)])
def test_conflict_requires_actor_able_to_respond(key, value):
    tree = conflict_tree()
    tree.character.summary[key] = value
    assert "conflict" not in [m.marker_type for m in InMemoryStorylineState().plan_from_state_tree(tree).markers]


def test_conflict_requires_hostile_units():
    tree = conflict_tree()
    tree.environment.summary["hostile_unit_count"] = 0
    assert "conflict" not in [m.marker_type for m in InMemoryStorylineState().plan_from_state_tree(tree).markers]


@pytest.mark.parametrize("branch", ["environment", "character"])
def test_stale_branch_cannot_create_actionable_markers(branch):
    tree = conflict_tree()
    getattr(tree, branch).status = "stale"
    assert InMemoryStorylineState().plan_from_state_tree(tree).markers == []
