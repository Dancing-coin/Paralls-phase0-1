import pytest

from app.services.siming_storyline import InMemoryNarrativeObligationLedger, InMemoryStorylineState
from test_siming_storyline_obligations import make_state_tree


def opportunity_tree():
    tree = make_state_tree()
    tree.character.summary.update(is_alive=True, can_act=True)
    tree.environment.summary.update(interactive_objects=["cart"], interactive_object_refs=["cart"])
    return tree


def test_opportunity_creates_obligation_for_actor_alongside_reveal():
    story = InMemoryStorylineState().plan_from_state_tree(opportunity_tree())
    assert story.markers[-1].entity_refs == ["char_b", "cart"]
    ledger = InMemoryNarrativeObligationLedger().plan_from_storyline(story)
    assert [(o.obligation_type, o.actor_ref) for o in ledger.obligations] == [
        ("unresolved_reveal", None), ("open_opportunity", "char_b")
    ]


@pytest.mark.parametrize("key,value", [("is_alive", False), ("can_act", False), ("target_actor_id", "")])
def test_opportunity_requires_actionable_actor(key, value):
    tree = opportunity_tree()
    tree.character.summary[key] = value
    assert "opportunity" not in [m.marker_type for m in InMemoryStorylineState().plan_from_state_tree(tree).markers]


@pytest.mark.parametrize("environment", [{"hostile_unit_count": 1}, {"interactive_objects": []}])
def test_opportunity_requires_peaceful_interaction(environment):
    tree = opportunity_tree()
    tree.environment.summary.update(environment)
    assert "opportunity" not in [m.marker_type for m in InMemoryStorylineState().plan_from_state_tree(tree).markers]
