import pytest

from app.character_agent.models.action_capability import (
    ActionCapabilityProjection,
    CompositeActionPlan,
    CompositeActionStep,
    cancel_composite_action_plan,
    resolve_composite_action_fallback,
    validate_composite_action_plan,
    validate_composite_step_start,
)


def _projection():
    return ActionCapabilityProjection.model_validate({
        "actor_id": "char_a",
        "runtime_id": "godot-session:1",
        "revision": "capabilities:7",
        "expires_at": 100,
        "max_composite_steps": 3,
        "composition_operators": ["then", "parallel"],
        "capabilities": [
            {
                "capability_ref": "capability:move",
                "semantic_action_id": "action:move",
                "action_family": "movement",
                "version": "1",
                "capability_revision": "capabilities:7",
                "activation_mode": "active",
                "effect_class": "gameplay",
                "trigger_conditions": [],
                "state_conditions": [],
                "target_refs": ["actor:char_b"],
                "availability": "available",
                "availability_reason": "",
                "realization_status": "ready",
                "realization_ref": "binding:move:1",
                "claims": ["locomotion"],
                "parameters": {
                    "speed": {
                        "value_type": "number",
                        "required": True,
                        "unit": "m/s",
                        "minimum": 0.0,
                        "maximum": 2.0,
                    },
                },
            },
            {
                "capability_ref": "capability:guard",
                "semantic_action_id": "action:guard",
                "action_family": "defense",
                "version": "1",
                "capability_revision": "capabilities:7",
                "activation_mode": "active",
                "effect_class": "gameplay",
                "trigger_conditions": [],
                "state_conditions": [],
                "target_refs": ["actor:char_a"],
                "availability": "available",
                "availability_reason": "",
                "realization_status": "ready",
                "realization_ref": "binding:guard:1",
                "claims": ["upper_body"],
                "parameters": {},
            },
        ],
    })


def _plan(*, edges=None, speed=1.0):
    return CompositeActionPlan.model_validate({
        "plan_id": "plan:1",
        "actor_id": "char_a",
        "runtime_id": "godot-session:1",
        "capability_revision": "capabilities:7",
        "expires_at": 90,
        "cancellable_until": 80,
        "cancel_generation": 0,
        "steps": [
            {
                "step_id": "move",
                "capability_ref": "capability:move",
                "capability_revision": "capabilities:7",
                "target_refs": ["actor:char_b"],
                "parameters": {"speed": speed},
            },
            {
                "step_id": "guard",
                "capability_ref": "capability:guard",
                "capability_revision": "capabilities:7",
                "target_refs": ["actor:char_a"],
                "parameters": {},
                "fallback_step_id": "move",
            },
        ],
        "edges": edges if edges is not None else [
            {"source_step_id": "move", "target_step_id": "guard", "operator": "then"},
        ],
    })


def test_composite_action_rejects_plan_from_another_runtime():
    projection = _projection().model_copy(update={"runtime_id": "godot-session:2"})

    result = validate_composite_action_plan(
        _plan(), projection, now=20, cancellation_generation=0,
    )

    assert result.accepted is False
    assert "composite_action_runtime_mismatch" in result.errors


def test_composite_fallback_rejects_plan_from_another_runtime():
    projection = _projection().model_copy(update={"runtime_id": "godot-session:2"})

    result = resolve_composite_action_fallback(
        _plan(), projection, failed_step_id="guard", now=20,
        cancellation_generation=0,
    )

    assert result.accepted is False
    assert "composite_action_runtime_mismatch" in result.errors


def test_composite_action_allows_registered_sequential_capabilities():
    result = validate_composite_action_plan(
        _plan(), _projection(), now=20, cancellation_generation=0,
    )

    assert result.accepted is True
    assert result.errors == ()


def test_composite_action_rejects_passive_capabilities_as_explicit_steps():
    base_projection = _projection()
    base_plan = _plan()
    projection = base_projection.model_copy(update={
        "capabilities": (
            *base_projection.capabilities,
            base_projection.capabilities[0].model_copy(update={
                "capability_ref": "capability:micro_expression",
                "semantic_action_id": "action:micro_expression",
                "action_family": "expression",
                "activation_mode": "passive",
                "effect_class": "presentation_only",
                "trigger_conditions": ("fear_changed",),
                "target_refs": ("actor:char_a",),
                "claims": (),
                "parameters": {},
            }),
        ),
    })
    plan = base_plan.model_copy(update={
        "steps": (
            base_plan.steps[0],
            base_plan.steps[1].model_copy(update={
                "capability_ref": "capability:micro_expression",
                "target_refs": ("actor:char_a",),
                "parameters": {},
            }),
        ),
    })

    result = validate_composite_action_plan(
        plan, projection, now=20, cancellation_generation=0,
    )

    assert result.accepted is False
    assert "action_capability_passive_not_invocable:guard" in result.errors


def test_frozen_capability_and_plan_parameters_cannot_be_mutated_after_validation():
    capability = _projection().capabilities[0]
    step = _plan().steps[0]

    with pytest.raises(TypeError):
        capability.parameters["speed"] = capability.parameters["speed"]
    with pytest.raises(TypeError):
        step.parameters["speed"] = step.parameters["speed"]


def test_nested_plan_parameters_are_frozen_and_serialize_as_json():
    step = CompositeActionStep.model_validate({
        "step_id": "move",
        "capability_ref": "capability:move",
        "capability_revision": "capabilities:7",
        "parameters": {"route": {"nodes": ["start", "goal"]}},
    })

    with pytest.raises(TypeError):
        step.parameters["route"]["nodes"] = ("changed",)
    with pytest.raises(AttributeError):
        step.parameters["route"]["nodes"].append("changed")
    assert step.model_dump(mode="json")["parameters"] == {
        "route": {"nodes": ["start", "goal"]},
    }


def test_composite_action_rejects_parameters_outside_the_capability_range():
    result = validate_composite_action_plan(
        _plan(speed=2.5), _projection(), now=20, cancellation_generation=0,
    )

    assert result.accepted is False
    assert "action_parameter_out_of_range:move:speed" in result.errors


def test_parallel_claims_require_compatibility_and_report_runtime_check():
    plan = _plan(edges=[
        {"source_step_id": "move", "target_step_id": "guard", "operator": "parallel"},
    ])
    result = validate_composite_action_plan(
        plan, _projection(), now=20, cancellation_generation=0,
    )

    assert result.accepted is True
    assert "parallel_claims_require_runtime_check:move:guard" in result.warnings


def test_parallel_conflicting_claims_are_rejected():
    plan = _plan(edges=[
        {"source_step_id": "move", "target_step_id": "guard", "operator": "parallel"},
    ])
    projection = _projection().model_copy(update={
        "conflicting_claim_pairs": (("locomotion", "upper_body"),),
    })

    result = validate_composite_action_plan(
        plan, projection, now=20, cancellation_generation=0,
    )

    assert "composite_action_parallel_claim_conflict:move:guard" in result.errors


def test_unavailable_capability_is_rejected_without_raising_from_parallel_validation():
    plan = _plan(edges=[
        {"source_step_id": "move", "target_step_id": "guard", "operator": "parallel"},
    ]).model_copy(update={
        "steps": (_plan().steps[0].model_copy(update={"capability_ref": "capability:missing"}), _plan().steps[1]),
    })

    result = validate_composite_action_plan(
        plan, _projection(), now=20, cancellation_generation=0,
    )

    assert result.accepted is False
    assert "action_capability_missing:move" in result.errors


def test_unregistered_operators_and_dependency_cycles_are_rejected():
    projection = _projection()
    unregistered = validate_composite_action_plan(
        _plan(edges=[{"source_step_id": "move", "target_step_id": "guard", "operator": "loop"}]),
        projection, now=20, cancellation_generation=0,
    )
    plan = _plan()
    cycle_plan = CompositeActionPlan.model_validate({
        **plan.model_dump(mode="python"),
        "steps": [
            *plan.steps,
            plan.steps[0].model_copy(update={"step_id": "move_again", "fallback_step_id": None}),
        ],
        "edges": [
            {"source_step_id": "move", "target_step_id": "guard", "operator": "then"},
            {"source_step_id": "guard", "target_step_id": "move_again", "operator": "then"},
            {"source_step_id": "move_again", "target_step_id": "move", "operator": "then"},
        ],
    })
    cycle = validate_composite_action_plan(
        cycle_plan, projection, now=20, cancellation_generation=0,
    )

    assert "composite_action_operator_unregistered:loop" in unregistered.errors
    assert "composite_action_dependency_cycle" in cycle.errors


def test_step_pair_cannot_be_both_sequential_and_parallel():
    with pytest.raises(ValueError, match="composite_action_edge_conflict"):
        _plan(edges=[
            {"source_step_id": "move", "target_step_id": "guard", "operator": "then"},
            {"source_step_id": "move", "target_step_id": "guard", "operator": "parallel"},
        ])


def test_fallback_cycles_are_rejected_before_execution():
    plan = _plan().model_copy(update={
        "steps": (
            _plan().steps[0].model_copy(update={"fallback_step_id": "guard"}),
            _plan().steps[1].model_copy(update={"fallback_step_id": "move"}),
        ),
    })

    with pytest.raises(ValueError, match="composite_action_fallback_cycle"):
        CompositeActionPlan.model_validate(plan.model_dump(mode="python"))


def test_parallel_steps_cannot_have_an_indirect_sequential_dependency():
    payload = _plan().model_dump(mode="json")
    payload["steps"].append({**payload["steps"][0], "step_id": "finish"})
    payload["edges"].extend([
        {"source_step_id": "guard", "target_step_id": "finish", "operator": "then"},
        {"source_step_id": "finish", "target_step_id": "move", "operator": "parallel"},
    ])

    result = validate_composite_action_plan(
        CompositeActionPlan.model_validate(payload), _projection(),
        now=20, cancellation_generation=0,
    )

    assert not result.accepted
    assert "composite_action_parallel_dependency_conflict:finish:move" in result.errors


def test_fallback_must_be_declared_and_available():
    result = resolve_composite_action_fallback(
        _plan(edges=[]), _projection(), failed_step_id="guard", now=20,
        cancellation_generation=0,
    )

    assert result.accepted is True
    assert result.selected_fallback_step_id == "move"


def test_fallback_rejects_conflicting_outcomes_for_the_failed_step():
    result = resolve_composite_action_fallback(
        _plan(edges=[]), _projection(), failed_step_id="guard", now=20,
        cancellation_generation=0, completed_step_ids=("guard",),
    )

    assert result.errors == ("composite_step_outcome_conflict:guard",)
    assert result.selected_fallback_step_id is None


def test_fallback_cannot_repeat_an_already_completed_step():
    result = resolve_composite_action_fallback(
        _plan(), _projection(), failed_step_id="guard", now=20,
        cancellation_generation=0, completed_step_ids=("move",),
    )

    assert result.accepted is False
    assert "composite_fallback_already_completed:move" in result.errors


def test_composite_step_cannot_start_again_after_completion():
    result = validate_composite_step_start(
        _plan(), _projection(), step_id="move", completed_step_ids=("move",),
        now=20, cancellation_generation=0,
    )

    assert result.accepted is False
    assert "composite_step_already_completed:move" in result.errors


def test_fallback_rejects_unmet_step_dependencies():
    plan_data = _plan().model_dump(mode="python")
    plan_data["steps"][0]["fallback_step_id"] = "guard"
    plan_data["steps"][1]["fallback_step_id"] = None
    plan = CompositeActionPlan.model_validate(plan_data)

    result = resolve_composite_action_fallback(
        plan, _projection(), failed_step_id="move", now=20,
        cancellation_generation=0,
    )

    assert result.accepted is False
    assert "composite_fallback_dependencies_pending:guard" in result.errors

    source_plan = _plan()
    setup = source_plan.steps[0].model_copy(update={"step_id": "setup"})
    primary = source_plan.steps[1].model_copy(update={
        "step_id": "primary", "fallback_step_id": "safe",
    })
    safe = CompositeActionStep(
        step_id="safe",
        capability_ref="capability:guard",
        capability_revision="capabilities:7",
        target_refs=("actor:char_a",),
    )
    valid_plan = CompositeActionPlan.model_validate({
        **source_plan.model_dump(mode="python"),
        "steps": [setup, primary, safe],
        "edges": [
            {"source_step_id": "setup", "target_step_id": "primary", "operator": "then"},
            {"source_step_id": "setup", "target_step_id": "safe", "operator": "then"},
        ],
    })
    valid = resolve_composite_action_fallback(
        valid_plan, _projection(), failed_step_id="primary", now=20,
        cancellation_generation=0, completed_step_ids=("setup",),
    )

    assert valid.accepted is True
    assert valid.selected_fallback_step_id == "safe"


@pytest.mark.parametrize("operation", ["start", "fallback"])
def test_composite_rejects_completion_without_its_required_predecessor(operation):
    payload = _plan().model_dump(mode="json")
    payload["steps"][0]["fallback_step_id"] = "finish"
    payload["steps"][1]["fallback_step_id"] = None
    payload["steps"].append({**payload["steps"][1], "step_id": "finish"})
    payload["edges"].append({"source_step_id": "guard", "target_step_id": "finish", "operator": "then"})
    plan = CompositeActionPlan.model_validate(payload)

    if operation == "start":
        result = validate_composite_step_start(
            plan, _projection(), step_id="finish", completed_step_ids=("guard",),
            now=20, cancellation_generation=0,
        )
    else:
        result = resolve_composite_action_fallback(
            plan, _projection(), failed_step_id="move", completed_step_ids=("guard",),
            now=20, cancellation_generation=0,
        )

    assert not result.accepted
    assert "composite_step_completion_dependency_missing:guard" in result.errors


def test_fallback_rejects_failure_of_step_that_could_not_start():
    plan = _plan()
    result = resolve_composite_action_fallback(
        plan, _projection(), failed_step_id="guard", completed_step_ids=(),
        now=20, cancellation_generation=0,
    )

    assert not result.accepted
    assert result.selected_fallback_step_id is None
    assert "composite_step_dependencies_pending:guard" in result.errors


def test_cancellation_increments_only_inside_the_declared_window():
    cancelled = cancel_composite_action_plan(
        _plan(), now=40, cancellation_generation=0,
    )

    assert cancelled.cancel_generation == 1


def test_expired_and_cancelled_plans_cannot_start_steps():
    plan = _plan()
    projection = _projection()
    expired = validate_composite_action_plan(
        plan, projection, now=90, cancellation_generation=0,
    )
    cancelled = validate_composite_action_plan(
        plan, projection, now=20, cancellation_generation=1,
    )

    assert "composite_action_expired" in expired.errors
    assert "composite_action_cancelled" in cancelled.errors


def test_cancellation_is_rejected_after_expiry_or_cancel_window():
    plan = _plan()

    with pytest.raises(ValueError, match="composite_action_cancel_window_closed"):
        cancel_composite_action_plan(plan, now=80, cancellation_generation=0)
    with pytest.raises(ValueError, match="composite_action_expired"):
        cancel_composite_action_plan(plan, now=90, cancellation_generation=0)


def test_step_start_rechecks_revision_dependencies_and_cancellation():
    plan = _plan()
    projection = _projection()

    waiting = validate_composite_step_start(
        plan, projection, step_id="guard", completed_step_ids=(),
        now=20, cancellation_generation=0,
    )
    cancelled = validate_composite_step_start(
        plan, projection, step_id="move", completed_step_ids=(),
        now=20, cancellation_generation=1,
    )
    stale_projection = projection.model_copy(update={"revision": "capabilities:8"})
    stale = validate_composite_step_start(
        plan, stale_projection, step_id="move", completed_step_ids=(),
        now=20, cancellation_generation=0,
    )

    assert "composite_step_dependencies_pending:guard" in waiting.errors
    assert "composite_action_cancelled" in cancelled.errors
    assert "composite_action_capability_revision_stale" in stale.errors



def test_cancelled_plan_cannot_run_at_its_new_generation_after_round_trip():
    cancelled = cancel_composite_action_plan(_plan(), now=40, cancellation_generation=0)
    restored = CompositeActionPlan.model_validate_json(cancelled.model_dump_json())
    step = validate_composite_step_start(
        restored, _projection(), step_id="move", completed_step_ids=(),
        now=41, cancellation_generation=restored.cancel_generation,
    )
    fallback = resolve_composite_action_fallback(
        restored, _projection(), failed_step_id="guard", now=41,
        cancellation_generation=restored.cancel_generation,
    )

    assert "composite_action_cancelled" in step.errors
    assert "composite_action_cancelled" in fallback.errors
    assert fallback.selected_fallback_step_id is None
    with pytest.raises(ValueError, match="composite_action_cancelled"):
        cancel_composite_action_plan(restored, now=41, cancellation_generation=1)


@pytest.mark.parametrize("parallel_declared", [False, True])
def test_step_start_requires_declared_parallelism_with_an_active_step(parallel_declared):
    edges = [{"source_step_id": "move", "target_step_id": "guard", "operator": "parallel"}]
    result = validate_composite_step_start(
        _plan(edges=edges if parallel_declared else []), _projection(),
        step_id="guard", completed_step_ids=(), active_step_ids=("move",),
        now=20, cancellation_generation=0,
    )

    assert result.accepted is parallel_declared
    if not parallel_declared:
        assert result.errors == ("composite_step_parallel_not_declared:guard:move",)


def test_fallback_requires_declared_parallelism_with_an_active_step():
    source_plan = _plan(edges=[])
    active = source_plan.steps[1].model_copy(update={"step_id": "other", "fallback_step_id": None})
    plan = CompositeActionPlan.model_validate({
        **source_plan.model_dump(mode="python"),
        "steps": (*source_plan.steps, active),
    })

    result = resolve_composite_action_fallback(
        plan, _projection(), failed_step_id="guard", active_step_ids=("other",),
        now=20, cancellation_generation=0,
    )

    assert result.errors == ("composite_step_parallel_not_declared:move:other",)
    assert result.selected_fallback_step_id is None


def test_parallel_steps_cannot_share_the_same_exclusive_claim():
    plan = _plan(edges=[
        {"source_step_id": "move", "target_step_id": "guard", "operator": "parallel"},
    ])
    base = _projection()
    move, guard = base.capabilities[:2]
    projection = base.model_copy(update={"capabilities": (move, guard.model_copy(update={"claims": move.claims}))})

    result = validate_composite_action_plan(plan, projection, now=20, cancellation_generation=0)

    assert result.errors == ("composite_action_parallel_claim_conflict:move:guard",)


def test_start_and_fallback_recheck_live_claims_from_the_runtime_owner():
    plan = _plan(edges=[])
    projection = _projection().model_copy(update={"conflicting_claim_pairs": (("locomotion", "root_motion"),)})
    step = validate_composite_step_start(
        plan, projection, step_id="move", completed_step_ids=(),
        occupied_claims=("locomotion",), now=20, cancellation_generation=0,
    )
    fallback = resolve_composite_action_fallback(
        plan, projection, failed_step_id="guard", occupied_claims=("root_motion",),
        now=20, cancellation_generation=0,
    )
    free = validate_composite_step_start(
        plan, projection, step_id="move", completed_step_ids=(),
        occupied_claims=("voice_channel",), now=20, cancellation_generation=0,
    )

    assert step.errors == ("composite_step_claim_occupied:move",)
    assert fallback.errors == ("composite_step_claim_occupied:move",)
    assert fallback.selected_fallback_step_id is None
    assert free.accepted

@pytest.mark.parametrize(
    ("operator", "error"),
    [
        ("unregistered", "composite_action_operator_unregistered:unregistered"),
        ("then", "composite_action_dependency_cycle"),
    ],
)
def test_fallback_rejects_an_unadmitted_composition(operator, error):
    payload = _plan(edges=[]).model_dump(mode="json")
    payload["steps"].append({**payload["steps"][0], "step_id": "extra"})
    payload["edges"] = [
        {"source_step_id": "move", "target_step_id": "extra", "operator": "then"},
        {"source_step_id": "extra", "target_step_id": "guard", "operator": "then"},
        {"source_step_id": "guard", "target_step_id": "move", "operator": operator},
    ]
    plan = CompositeActionPlan.model_validate(payload)
    result = resolve_composite_action_fallback(
        plan, _projection(), failed_step_id="guard", now=20,
        cancellation_generation=0, completed_step_ids=("extra",),
    )

    assert error in result.errors
    assert result.selected_fallback_step_id is None


def test_declared_but_unimplemented_operator_cannot_admit_execution():
    projection = _projection().model_copy(update={"composition_operators": ("then", "parallel", "loop")})
    plan = _plan(edges=[{"source_step_id": "move", "target_step_id": "guard", "operator": "loop"}])
    scope = dict(now=20, cancellation_generation=0)
    results = [
        validate_composite_action_plan(plan, projection, **scope),
        validate_composite_step_start(plan, projection, step_id="guard", completed_step_ids=(), **scope),
        resolve_composite_action_fallback(plan, projection, failed_step_id="guard", **scope),
    ]
    for result in results:
        assert not result.accepted
        assert "composite_action_operator_unsupported:loop" in result.errors
        assert result.selected_fallback_step_id is None
