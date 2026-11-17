"""Catch false admission, treating default affect as relation, and private-policy spillover."""
import importlib.util

import pytest


def api():
    name = "app.character_agent.expression.information_eligibility"
    assert importlib.util.find_spec(name) is not None, "P3 pure eligibility is missing"
    return __import__(name, fromlist=["information_eligibility"])


def inputs(**changes):
    m = api()
    actor = m.InformationParticipant("char_a", ("r", "s", "z", "s:1", 1), True, ("life:a", "spatial:a"))
    receiver = m.InformationParticipant("char_b", ("r", "s", "z", "s:1", 1), True, ("life:b", "spatial:b"))
    situation = m.InformationSituation(intent="speak_private", receiver_visible=True,
        receiver_present=True, evidence_refs=("visual:a:b",),
        relation_trust=0.7, private_talk_threshold=0.66, relation_evidence_refs=("social:a:b",))
    from dataclasses import replace
    return actor, receiver, replace(situation, **changes)


def test_qualified_listener_is_admitted_with_auditable_relation():
    m = api()
    result = m.information_eligibility(*inputs())
    assert result.eligible and result.reason_code == "eligible"
    assert result.relation_tier == 0.7
    assert set(result.evidence_refs) == {"life:a", "life:b", "spatial:a", "spatial:b", "visual:a:b", "social:a:b"}


@pytest.mark.parametrize(("field", "value", "reason"), [
    ("scope", ("r", "s", "z", "other", 1), "scene_mismatch"),
    ("scope", ("r", "s", "z", "s:1", 2), "scene_mismatch"),
    ("scope", None, "scene_unknown"),
    ("alive", False, "participant_not_alive"),
    ("alive", None, "life_unknown"),
    ("actor_id", "char_a", "self_receiver"),
])
def test_missing_or_ineligible_participant_never_defaults_to_admitted(field, value, reason):
    from dataclasses import replace
    m = api()
    actor, receiver, situation = inputs()
    result = m.information_eligibility(actor, replace(receiver, **{field: value}), situation)
    assert not result.eligible and result.reason_code == reason


@pytest.mark.parametrize(("visible", "present", "eligible", "reason"), [
    (False, False, False, "receiver_not_observed"),
    (None, None, False, "audience_unknown"),
    (False, True, True, "eligible"),
    (True, False, True, "eligible"),
])
def test_visible_or_present_requires_actual_evidence(visible, present, eligible, reason):
    m = api()
    result = m.information_eligibility(*inputs(receiver_visible=visible, receiver_present=present))
    assert result.eligible is eligible and result.reason_code == reason


def test_low_private_relation_is_rejected_but_exact_threshold_passes():
    m = api()
    low = m.information_eligibility(*inputs(relation_trust=0.65))
    equal = m.information_eligibility(*inputs(relation_trust=0.66))
    assert not low.eligible and low.reason_code == "relation_threshold_unmet"
    assert equal.eligible


@pytest.mark.parametrize("changes", [
    {"relation_trust": None}, {"relation_evidence_refs": ()}, {"private_talk_threshold": None},
])
def test_unknown_relation_is_unrestricted_and_explicit(changes):
    m = api()
    result = m.information_eligibility(*inputs(**changes))
    assert result.eligible and result.reason_code == "relation_unknown"
    assert result.relation_tier == "unknown"


@pytest.mark.parametrize("intent", ["share_info", "withhold", "speak_public"])
def test_private_threshold_does_not_block_other_speech_intents(intent):
    m = api()
    result = m.information_eligibility(*inputs(intent=intent, relation_trust=0.0))
    assert result.eligible


def test_unknown_relation_never_overrides_missing_physical_eligibility():
    m = api()
    result = m.information_eligibility(*inputs(relation_trust=None,
        receiver_visible=False, receiver_present=False))
    assert not result.eligible and result.reason_code == "receiver_not_observed"
