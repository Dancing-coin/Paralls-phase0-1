"""Expression loop P1: communication candidate supply, audience gate, reservation."""
import hashlib
import json

import pytest

from test_character_social_target_catalog import social_catalog  # noqa: F401  (fixture)

COMM = ("speak_private", "share_info", "withhold")
LIMIT3 = {"cognitive_capability_layer": {"hard_limits": {"max_candidate_intents": 3}}}


def _comm_catalog(fixture):
    from app.character_agent.execution.communication_target_catalog import CharacterCommunicationTargetCatalog
    _, _, store, source, scopes, _, _, timeline = fixture
    return CharacterCommunicationTargetCatalog(store=store, source=source, scopes=scopes, timeline=lambda: timeline)


def _prepare(snapshot, *, catalog, attention_target, opportunity="low", profile=None):
    from app.character_agent.models.turn_context import CharacterTurnContext
    from app.character_agent.planning.l3_planner import CharacterAgentL3Service
    from app.models.character_agent_runtime import CharacterInterpretation

    snapshot.attention_targets = []
    snapshot.current_attention_targets = []
    snapshot.target_catalog = catalog
    interpretation = CharacterInterpretation(
        actor_id="char_a", interpreted_summary="ctx", interpretation_type="social",
        salience_score=0.5, ambiguity_level="low", risk_level="low",
        opportunity_level=opportunity, attention_target=attention_target)
    turn = CharacterTurnContext.begin(
        actor_id="char_a", source_event_ref="percept:private:a:10", producer_ts=10,
        causation_id="cause:x", correlation_id="corr:x",
        input_revision_vector={"session:char_a": 1}, memory_revision_vector={},
        policy_revision="policy:1", snapshot_revision=1, branch_id="main")
    profile = LIMIT3 if profile is None else profile
    return CharacterAgentL3Service().prepare_intent_plan(
        interpretation=interpretation, control_mode="agent_full_auto",
        snapshot=snapshot.model_dump(mode="json"), turn_context=turn, profile=profile)


def test_communication_catalog_declares_three_intents_with_dispatch_route(social_catalog):
    catalog, snapshot, *_ = social_catalog
    descriptors = _comm_catalog(social_catalog).project_character_targets(snapshot)
    assert {d["supported_intents"][0] for d in descriptors} == set(COMM)
    assert len({d["target_admission_digest"] for d in descriptors}) == 3
    assert descriptors == _comm_catalog(social_catalog).project_character_targets(snapshot)
    for d in descriptors:
        assert d["owner_route"] == "character_expression_dispatch"
        assert d["target_ref"] == "char_b" and d["target_refs"] == {"character": "char_b"}
        assert d["affordance_result"]["status"] == "available"
        assert d["target_provenance"] == ["percept:private:a:10"]


def test_communication_catalog_uses_same_admission_as_social_catalog(social_catalog):
    catalog, snapshot, *_ = social_catalog
    social_targets = {d["target_ref"] for d in catalog.project_character_targets(snapshot)}
    comm_targets = {d["target_ref"] for d in _comm_catalog(social_catalog).project_character_targets(snapshot)}
    assert social_targets == comm_targets == {"char_b"}


@pytest.mark.parametrize("case", ["hidden", "no_lineage", "empty_lineage", "self", "scope", "stale", "revoked", "timeline"])
def test_communication_catalog_without_admission_exposes_nothing(social_catalog, case):
    _, snapshot, store, source, scopes, clock, auth, timeline = social_catalog
    if case == "hidden":
        snapshot.visible_target_refs = []
    elif case == "no_lineage":
        snapshot.visible_target_sources = {}
    elif case == "empty_lineage":
        snapshot.visible_target_sources = {"char_b": [""]}
    elif case == "self":
        snapshot.visible_target_refs = ["char_a"]
        snapshot.visible_target_sources = {"char_a": ["percept:self"]}
    elif case == "scope":
        snapshot.scene_id = "foreign"
    elif case == "stale":
        clock[0] += 501
    elif case == "revoked":
        auth.revoke_controller_epoch(controller_instance_id="char_b", connection_epoch=1)
    else:
        timeline.status = "ended"
    assert _comm_catalog(social_catalog).project_character_targets(snapshot) == []


def test_communication_candidates_enter_presented_with_default_limit(social_catalog):
    catalog, snapshot, *_ = social_catalog
    full = catalog.project_character_targets(snapshot) + _comm_catalog(social_catalog).project_character_targets(snapshot)
    prepared = _prepare(snapshot, catalog=full, attention_target="char_b")
    comp = prepared.candidate_compilation if hasattr(prepared, "candidate_compilation") else None
    labels = list(prepared.candidate_mapping)
    comm_labels = [l for l in labels if l.split(":")[0] in COMM]
    assert len(labels) == 3, labels
    assert len(comm_labels) == 1, labels
    assert comm_labels[0].endswith(":char_b")
    assert labels[0] == "observe"


def test_reservation_zero_restores_previous_selection(social_catalog, monkeypatch):
    import app.character_agent.planning.l3_planner as planner
    monkeypatch.setattr(planner.settings, "character_communication_candidate_reservation", 0)
    catalog, snapshot, *_ = social_catalog
    full = catalog.project_character_targets(snapshot) + _comm_catalog(social_catalog).project_character_targets(snapshot)
    labels = list(_prepare(snapshot, catalog=full, attention_target="char_b").candidate_mapping)
    assert not [l for l in labels if l.split(":")[0] in COMM], labels


def test_speak_public_needs_audience_not_opportunity(social_catalog):
    catalog, snapshot, *_ = social_catalog
    social_only = catalog.project_character_targets(snapshot)
    with_audience = social_only + _comm_catalog(social_catalog).project_character_targets(snapshot)
    big = {"cognitive_capability_layer": {"hard_limits": {"max_candidate_intents": 20}}}
    without = list(_prepare(snapshot, catalog=social_only, attention_target="char_b", profile=big).candidate_mapping)
    audience = list(_prepare(snapshot, catalog=with_audience, attention_target="char_b", profile=big).candidate_mapping)
    assert "speak_public" not in without
    assert "speak_public" in audience


def test_no_communication_catalog_leaves_presented_set_unchanged(social_catalog, monkeypatch):
    """I2: with no communication descriptors the digest is independent of reservation."""
    import app.character_agent.planning.l3_planner as planner
    catalog, snapshot, *_ = social_catalog
    social_only = catalog.project_character_targets(snapshot)
    digests = set()
    for reservation in (0, 1, 2):
        monkeypatch.setattr(planner.settings, "character_communication_candidate_reservation", reservation)
        prepared = _prepare(snapshot, catalog=social_only, attention_target="char_b", opportunity="medium")
        digests.add(prepared.candidate_digest)
    assert len(digests) == 1


def test_untargeted_speak_public_never_takes_reserved_slot(social_catalog):
    from app.character_agent.planning.l3_planner import CandidateCompiler
    rec = lambda cid, fam, **kw: {"candidate_id": cid, "action_family": fam, "target_refs": {}, **kw}
    comp = CandidateCompiler().compile(
        candidates=[rec("observe", "observation"), rec("speak_public", "communication"),
                    rec("self_protect", "protection"), rec("pause", "observation")],
        envelope={"max_candidate_intents": 3}, communication_reservation=1)
    assert [c["candidate_id"] for c in comp.presented] == ["observe", "speak_public", "self_protect"]
    assert comp.pruned[0]["candidate_id"] == "pause"
