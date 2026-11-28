from app.models.authority_event import AuthorityEvent
from app.models.siming_event import SimingInput
from app.models.siming_runtime_state import ProjectionRunSnapshot
from app.services.siming_intervention_guardrails import GuardrailResult
from app.services.siming_runtime import SimingRuntime


def make_visual_fact_event(
    *,
    event_type: str = "visual_fact_event",
    payload_overrides: dict[str, object] | None = None,
    **event_overrides: object,
) -> AuthorityEvent:
    payload = {
        "event_id": "visual_fact:300:char_c:light_level_drop",
        "event_type": event_type,
        "producer_ts": 300,
        "room_id": "room_demo",
        "scene_id": "scene_demo",
        "zone_id": "zone_focus",
        "source": {"layer": "L1", "system": "visual_fact", "actor_id": "char_c"},
        "routing": {"audience_mode": "room", "routing_mode": "event_type", "target_ids": ["siming"]},
        "priority": "p2",
        "ttl": 5000,
        "durability": "replayable",
        "causation_id": "visual_fact:300",
        "correlation_id": "visual_fact:300",
        "payload": {
            "fact_type": "light_level_drop",
            "established_fact_id": "visual_fact:300:char_c:light_level_drop",
            "target_environment_id": "env_lamp",
            "target_actor_id": "char_b",
        },
    }
    payload["payload"].update(payload_overrides or {})  # type: ignore[index, union-attr]
    payload.update(event_overrides)
    return AuthorityEvent.model_validate(payload)


class StubProjection:
    def project(self, *, state_tree, fairness, storyline, ledger) -> ProjectionRunSnapshot:  # type: ignore[no-untyped-def]
        return ProjectionRunSnapshot(
            projection_id=f"projection:{state_tree.room_id}:{state_tree.sim_tick_ts}",
            schema_version=1,
            producer_system="siming.projection.stub",
            room_id=state_tree.room_id,
            world_ts=state_tree.world_ts,
            sim_tick_ts=state_tree.sim_tick_ts,
            causation_id=state_tree.causation_id,
            correlation_id=state_tree.correlation_id,
            status="fresh",
            basis_state_tree_ref=state_tree.snapshot_id,
            basis_fairness_snapshot_ref=fairness.snapshot_id,
            candidate_hints=[],
            summary={"mode": "stubbed"},
        )


class RejectingGuardrails:
    def evaluate_seed(self, seed, *, snapshot):  # type: ignore[no-untyped-def]
        return GuardrailResult(seed=seed, accepted=False, reasons=["phase2_projection_required"])


def test_tick_projects_trade_opportunity_for_the_observed_actor() -> None:
    runtime = SimingRuntime()
    arrival = make_visual_fact_event(payload_overrides={"is_alive": True})
    runtime.tick([SimingInput(input_type=arrival.event_type, source_event=arrival)])
    event = make_visual_fact_event(event_id="visual_fact:301:merchant", producer_ts=301, payload_overrides={
        "interactive_objects": ["merchant"],
        "interactive_object_refs": ["merchant"],
        "hostile_unit_count": 0,
    })

    result = runtime.tick([SimingInput(input_type=event.event_type, source_event=event)])

    ledger = runtime._obligation_ledger.latest_snapshot
    assert ledger is not None
    assert [(item.obligation_type, item.actor_ref) for item in ledger.obligations] == [
        ("unresolved_reveal", None), ("open_opportunity", "char_b")
    ]
    assert result.read_model is not None
    assert result.read_model.narrative_surface["active_phase"] == "rising"
    assert result.read_model.narrative_surface["candidate_hint_count"] == 2


def test_tick_returns_state_tree_storyline_checkpoint_and_read_model() -> None:
    runtime = SimingRuntime()

    result = runtime.tick(
        [SimingInput(input_type="visual_fact_event", source_event=make_visual_fact_event())]
    )

    assert result.checkpoints
    assert result.read_model is not None
    assert result.checkpoints[0].state_tree_snapshot_ref is not None
    assert result.checkpoints[0].storyline_snapshot_ref is not None
    assert result.read_model.derived_from_snapshot_ref is not None
    assert result.read_model.derived_from_snapshot_ref.startswith("fairness:")
    assert any(output.output_type == "fairness_snapshot" for output in result.outputs)
    assert any(output.output_type == "intervention_candidate" for output in result.outputs)
    assert any(output.output_type == "intervention_decision" for output in result.outputs)
    assert any(output.output_type == "dispatch_intent" for output in result.outputs)


def test_tick_falls_back_to_minimum_fairness_chain_when_projection_is_stubbed() -> None:
    runtime = SimingRuntime(storyline_projection=StubProjection())

    result = runtime.tick(
        [SimingInput(input_type="visual_fact_event", source_event=make_visual_fact_event())]
    )

    assert result.read_model is not None
    assert result.read_model.narrative_surface["projection_status"] == "fresh"
    assert any(audit.status == "recorded" for audit in result.audit_records)


def test_no_action_still_has_audit_checkpoint_and_read_model() -> None:
    runtime = SimingRuntime()
    event = make_visual_fact_event(
        event_type="world_fact_event",
        payload_overrides={"fact_type": "unrelated", "established_fact_id": None},
    )

    result = runtime.tick([SimingInput(input_type="world_fact_event", source_event=event)])

    assert any(output.output_type == "no_action" for output in result.outputs)
    assert any(audit.status == "no_action" for audit in result.audit_records)
    assert result.checkpoints
    assert result.read_model is not None


def test_fact_veto_returns_no_action_audit_and_no_runtime_finalize() -> None:
    runtime = SimingRuntime()
    event = make_visual_fact_event(payload_overrides={"locked_fact_conflict": True})

    result = runtime.tick([SimingInput(input_type="visual_fact_event", source_event=event)])

    assert any(output.output_type == "no_action" for output in result.outputs)
    assert any(audit.reason == "fact_veto:locked_fact_conflict" for audit in result.audit_records)
    assert result.checkpoints == []
    assert result.read_model is None


def test_tick_places_narrative_seed_quality_and_guardrail_summaries_in_read_model() -> None:
    runtime = SimingRuntime()

    result = runtime.tick(
        [SimingInput(input_type="visual_fact_event", source_event=make_visual_fact_event())]
    )

    assert result.read_model is not None
    assert result.read_model.narrative_surface["active_phase"] == "pressure"
    assert result.read_model.current_state["active_phase_marker"] == "pressure"
    assert result.read_model.narrative_surface["intervention_seed_count"] >= 1
    assert result.read_model.narrative_surface["obligations"] == [
        {
            "obligation_type": "unresolved_reveal",
            "source_event_id": "visual_fact:300:char_c:light_level_drop",
            "target_refs": ["char_b", "env_lamp"],
            "status": "open",
        }
    ]
    assert result.read_model.narrative_surface["intervention_seeds"] == [
        {
            "seed_type": "fact_reveal",
            "basis_obligation_refs": [
                "obligation:room_demo:r1:e1:visual_fact:300:char_c:light_level_drop:unresolved_reveal"
            ],
            "basis_fact_refs": ["visual_fact:300:char_c:light_level_drop"],
            "target_refs": ["char_b", "env_lamp"],
            "suggested_band": "fact_reveal",
        }
    ]
    assert result.read_model.intervention_surface["quality_signal_count"] >= 0
    assert isinstance(result.read_model.intervention_surface["guardrail_statuses"], list)
    assert "quality" not in result.read_model.intervention_surface
    assert "guardrails" not in result.read_model.intervention_surface


def test_guardrail_rejection_blocks_narrative_dispatch_and_records_rejection() -> None:
    runtime = SimingRuntime(intervention_guardrails=RejectingGuardrails())
    event = make_visual_fact_event()

    result = runtime.tick([SimingInput(input_type="visual_fact_event", source_event=event)])

    output_types = [output.output_type for output in result.outputs]
    assert "intervention_candidate" not in output_types
    assert "intervention_decision" not in output_types
    assert "dispatch_intent" not in output_types
    assert "no_action" in output_types
    assert any(
        audit.status == "no_action" and "phase2_projection_required" in audit.reason
        for audit in result.audit_records
    )
    assert result.read_model is not None
    assert result.read_model.intervention_surface["guardrail_statuses"] == ["rejected"]
    assert result.read_model.intervention_surface["guardrail_reasons"] == ["phase2_projection_required"]


def test_tick_records_multi_stage_checkpoints() -> None:
    runtime = SimingRuntime()

    result = runtime.tick(
        [SimingInput(input_type="visual_fact_event", source_event=make_visual_fact_event())]
    )

    checkpoint_types = {checkpoint.checkpoint_type for checkpoint in result.checkpoints}
    assert checkpoint_types == {"pre_decision", "post_decision", "post_dispatch"}
    assert "fairness_after" not in checkpoint_types


def test_locked_fact_conflict_still_does_not_update_narrative_core() -> None:
    runtime = SimingRuntime()
    event = make_visual_fact_event(payload_overrides={"locked_fact_conflict": True})

    result = runtime.tick([SimingInput(input_type="visual_fact_event", source_event=event)])

    assert any(audit.reason == "fact_veto:locked_fact_conflict" for audit in result.audit_records)
    assert result.checkpoints == []
    assert result.read_model is None


def test_derived_snapshots_plan_without_installing_runtime_state():
    runtime = SimingRuntime()
    observed = runtime._observe_pipeline.observe([make_visual_fact_event()])
    state_tree = runtime._state_tree.plan_from_observed(observed, sim_tick_ts=301)
    storyline = runtime._storyline_state.plan_from_state_tree(state_tree)
    ledger = runtime._obligation_ledger.plan_from_storyline(storyline)
    assert runtime._state_tree.latest_snapshot is None
    assert runtime._storyline_state.latest_snapshot is None
    assert runtime._obligation_ledger.latest_snapshot is None
    for service, snapshot in ((runtime._state_tree, state_tree), (runtime._storyline_state, storyline),
                              (runtime._obligation_ledger, ledger)):
        restored = type(snapshot).model_validate_json(snapshot.model_dump_json())
        service.install_snapshot(restored)
        service.install_snapshot(restored)
        assert service.latest_snapshot == snapshot
    assert runtime._state_tree.update_from_observed(observed, sim_tick_ts=301) == state_tree
    assert runtime._storyline_state.update_from_state_tree(state_tree) == storyline
    assert runtime._obligation_ledger.update_from_storyline(storyline) == ledger
