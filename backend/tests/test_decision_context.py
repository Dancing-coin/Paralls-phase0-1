import json

from app.character_agent.models.decision_context import (
    CandidateAdmissionEvidence,
    DecisionContext,
    build_decision_context,
    project_laya_state,
)


def test_decision_context_freezes_inputs_and_projects_only_semantic_state():
    state = {"snapshot": {"visible_target_refs": ["char_b"]}, "dynamic_state": {"fear": None}}
    context = build_decision_context(
        actor_id="char_a",
        turn_id="turn:char_a:input-7",
        source_event_refs=["input-7", "input-8"],
        input_revision_pins={"perception": 4},
        memory_revision_pins={"memory": 2},
        visible_evidence={"snapshot": state["snapshot"]},
        available_actions=["guard", "retreat"],
        semantic_state=state,
    )
    state["snapshot"]["visible_target_refs"].append("hidden")

    assert context.source_event_refs == ("input-7", "input-8")
    assert context.available_actions == ("guard", "retreat")
    assert context.project_laya_state() == {
        "snapshot": {"visible_target_refs": ["char_b"]},
        "dynamic_state": {"fear": None},
    }
    assert context.goal_revision is None
    assert context.commitment_revision is None
    assert context.profile_revision_pin is None
    assert context.dynamic_revision_pin is None
    assert context.attention_revision_pin is None
    assert context.quality_status == "unverified"
    assert not context.permits_tactical_change
    assert context.quality_failure_disposition == "preserve_commitment_and_local_reaction"
    assert json.loads(context.memory_revision_pins_json) == {"memory": 2}
    assert project_laya_state(context) == context.project_laya_state()


def test_laya_reads_frozen_semantic_payload_without_host_governance_fields():
    context = DecisionContext.freeze(
        actor_id="char_a",
        turn_id="turn-1",
        source_event_refs=["event-1"],
        input_revision_pins={"private_stream": 12},
        memory_revision_pins={},
        visible_evidence={"event": {"text": "visible"}},
        available_actions=["observe"],
        semantic_state={"event": {"text": "visible"}, "dynamic_state": {"fear": None}},
    )
    envelope = context.model_dump(mode="json")

    from app.character_agent.gateway.laya_provider import LayaSystemOneProvider

    projected = json.loads(LayaSystemOneProvider._state({"decision_context": envelope}))

    assert projected == context.project_laya_state()
    assert "private_stream" not in json.dumps(projected)
    assert "input_revision_pins_json" not in json.dumps(projected)
    assert "quality_status" not in json.dumps(projected)


def test_laya_rejects_modified_frozen_state():
    context = DecisionContext.freeze(
        actor_id="char_a",
        turn_id="turn-1",
        source_event_refs=["event-1"],
        input_revision_pins={},
        memory_revision_pins={},
        visible_evidence={},
        available_actions=["observe"],
        semantic_state={"event": "visible"},
    )
    envelope = context.model_dump(mode="json")
    envelope["semantic_state_json"] = '{"event":"changed"}'

    from app.character_agent.gateway.laya_provider import LayaSystemOneProvider

    import pytest

    with pytest.raises(ValueError, match="digest mismatch"):
        LayaSystemOneProvider._state({"decision_context": envelope})


def test_laya_rejects_decision_context_with_different_candidates():
    from app.character_agent.gateway.laya_provider import LayaSystemOneProvider

    provider = LayaSystemOneProvider(endpoint="http://127.0.0.1:1")
    context = DecisionContext.freeze(
        actor_id="char_a",
        turn_id="turn-1",
        source_event_refs=["event-1"],
        input_revision_pins={},
        memory_revision_pins={},
        visible_evidence={},
        available_actions=["observe"],
        semantic_state={"event": "visible"},
    )
    request = {
        "task_kind": "l3_planning",
        "context": {
            "actor_id": "char_a",
            "turn_id": "turn-1",
            "candidate_intents": ["retreat"],
            "decision_context": context.model_dump(mode="json"),
        },
    }

    import pytest

    with pytest.raises(ValueError, match="pins do not match"):
        provider.build_wire_request(request)


def test_committed_cognition_can_seed_context_without_current_interpretation():
    context = DecisionContext.freeze(
        actor_id="char_a",
        turn_id="turn-2",
        source_event_refs=["event-2"],
        input_revision_pins={},
        memory_revision_pins={},
        visible_evidence={"snapshot": {"visible_target_refs": ["char_b"]}},
        available_actions=["continue_commitment", "guard", "retreat"],
        committed_cognition_revision="mind-frame:17",
        semantic_state={
            "committed_cognition": {"attention_target": "char_b", "risk_level": "high"},
            "snapshot": {"visible_target_refs": ["char_b"]},
        },
    )

    assert "interpretation" not in context.project_laya_state()
    assert context.project_laya_state()["committed_cognition"]["risk_level"] == "high"
    assert context.committed_cognition_revision == "mind-frame:17"


def test_decision_context_rejects_non_semantic_governance_fields():
    import pytest

    with pytest.raises(ValueError, match="unsupported semantic state fields: lease_token"):
        DecisionContext.freeze(
            actor_id="char_a",
            turn_id="turn-governance",
            source_event_refs=["event:1"],
            input_revision_pins={},
            visible_evidence={},
            available_actions=["observe"],
            semantic_state={"event": "visible", "lease_token": "secret"},
        )


def test_unverified_quality_admits_only_explicitly_low_risk_reversible_action():
    context = DecisionContext.freeze(
        actor_id="char_a",
        turn_id="turn-3",
        source_event_refs=["event-3"],
        input_revision_pins={},
        memory_revision_pins={},
        visible_evidence={},
        available_actions=["guard", "attack"],
        semantic_state={},
    )

    assert context.assess_action_admission(
        CandidateAdmissionEvidence(
            candidate_id="guard", risk_level="low", reversible=True,
            contract_ref="action-contract:guard:v1",
            contract_version="action-admission.v1", action_definition_revision="guard:1",
            candidate_revision_pins={"catalog": 1}, expires_at=100,
        ),
        action_definition_revision="guard:1", candidate_revision_pins={"catalog": 1}, now_ts=99,
    ) == "admit_limited"
    assert context.assess_action_admission(
        CandidateAdmissionEvidence(
            candidate_id="attack", risk_level="high", reversible=False,
            contract_ref="action-contract:attack:v1",
        ),
        current_commitment_candidate_id="attack",
    ) == "preserve_commitment"
    assert context.assess_action_admission(
        CandidateAdmissionEvidence(
            candidate_id="guard", risk_level="low", reversible=True,
            contract_ref="action-contract:guard:v1",
            contract_version="action-admission.v1", action_definition_revision="guard:1",
            candidate_revision_pins={"catalog": 1}, expires_at=100,
        ),
        current_commitment_candidate_id="attack",
        action_definition_revision="guard:1", candidate_revision_pins={"catalog": 1}, now_ts=99,
    ) == "preserve_commitment"
    assert context.assess_action_admission(
        CandidateAdmissionEvidence(
            candidate_id="guard", risk_level="low", reversible=True,
            preserves_commitment=True, contract_ref="action-contract:guard:v1",
            contract_version="action-admission.v1", action_definition_revision="guard:1",
            candidate_revision_pins={"catalog": 1}, expires_at=100,
        ),
        current_commitment_candidate_id="attack",
        action_definition_revision="guard:1", candidate_revision_pins={"catalog": 1}, now_ts=99,
    ) == "admit_limited"
    assert context.assess_action_admission(
        CandidateAdmissionEvidence(candidate_id="unknown"),
        current_commitment_candidate_id="attack",
    ) == "reject"
    assert context.assess_action_admission(CandidateAdmissionEvidence(candidate_id="guard")) == "reject"


def test_failed_quality_can_replace_commitment_only_after_passed_quality():
    context = DecisionContext.freeze(
        actor_id="char_a",
        turn_id="turn-4",
        source_event_refs=["event-4"],
        input_revision_pins={},
        memory_revision_pins={},
        visible_evidence={},
        available_actions=["attack"],
        semantic_state={},
        quality_status="failed",
    )

    candidate = CandidateAdmissionEvidence(
        candidate_id="attack", risk_level="low", reversible=True,
        contract_ref="action-contract:attack:v1",
        contract_version="action-admission.v1", action_definition_revision="attack:1",
        candidate_revision_pins={"catalog": 1}, expires_at=100,
    )
    assert context.assess_action_admission(
        candidate, current_commitment_candidate_id="guard",
        action_definition_revision="attack:1", candidate_revision_pins={"catalog": 1}, now_ts=99,
    ) == "preserve_commitment"
    passed = context.model_copy(update={"quality_status": "passed"})
    assert passed.assess_action_admission(
        CandidateAdmissionEvidence(
            candidate_id="attack", risk_level="high", reversible=False,
            contract_ref="action-contract:attack:v1",
        ),
        current_commitment_candidate_id="guard",
    ) == "admit"


def test_low_risk_reversible_evidence_requires_host_contract_reference():
    import pytest

    with pytest.raises(ValueError, match="versioned host admission contract"):
        CandidateAdmissionEvidence(
            candidate_id="guard", risk_level="low", reversible=True
        )


def test_host_admission_contract_is_bound_to_candidate_revision_and_expiry():
    evidence = CandidateAdmissionEvidence(
        candidate_id="guard",
        risk_level="low",
        reversible=True,
        preserves_commitment=True,
        contract_ref="action-admission:guard:v2",
        contract_version="action-admission.v1",
        action_definition_revision="guard:3",
        candidate_revision_pins={"capability": 7, "catalog": 9},
        expires_at=500,
    )

    assert evidence.validate_for(
        candidate_id="guard",
        action_definition_revision="guard:3",
        candidate_revision_pins={"capability": 7, "catalog": 9},
        now_ts=499,
    )
    assert not evidence.validate_for(
        candidate_id="guard",
        action_definition_revision="guard:3",
        candidate_revision_pins={"capability": 7, "catalog": 10},
        now_ts=499,
    )
    assert not evidence.validate_for(
        candidate_id="guard",
        action_definition_revision="guard:3",
        candidate_revision_pins={"capability": 7, "catalog": 9},
        now_ts=500,
    )


def test_unknown_action_evidence_cannot_be_promoted_by_contract_presence():
    evidence = CandidateAdmissionEvidence(
        candidate_id="guard",
        contract_ref="action-admission:guard:v2",
        contract_version="action-admission.v1",
        action_definition_revision="guard:3",
        candidate_revision_pins={"catalog": 9},
        expires_at=500,
    )

    assert evidence.validate_for(
        candidate_id="guard",
        action_definition_revision="guard:3",
        candidate_revision_pins={"catalog": 9},
        now_ts=499,
    )
    context = DecisionContext.freeze(
        actor_id="char_a", turn_id="turn-5", source_event_refs=[],
        input_revision_pins={}, visible_evidence={}, available_actions=["guard"],
        semantic_state={}, quality_status="failed",
    )
    assert context.assess_action_admission(
        evidence,
        action_definition_revision="guard:3",
        candidate_revision_pins={"catalog": 9}, now_ts=499,
    ) == "reject"
