import pytest

from app.character_agent.models.action_capability import ActionCapabilityProjection


def test_projection_only_exposes_actor_capabilities_with_current_realization():
    projection = ActionCapabilityProjection.model_validate({
        "actor_id": "char_a",
        "runtime_id": "godot-session:1",
        "revision": "capabilities:7",
        "expires_at": 100,
        "max_composite_steps": 3,
        "composition_operators": ["then", "parallel"],
        "capabilities": [
            {
                "capability_ref": "capability:observe",
                "semantic_action_id": "action:observe",
                "action_family": "observation",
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
                "realization_ref": "binding:observe:1",
                "claims": ["attention"],
                "parameters": {},
            },
            {
                "capability_ref": "capability:sword_guard",
                "semantic_action_id": "action:guard.sword",
                "action_family": "combat",
                "version": "1",
                "capability_revision": "capabilities:7",
                "activation_mode": "active",
                "effect_class": "gameplay",
                "trigger_conditions": [],
                "state_conditions": [],
                "target_refs": ["actor:char_a"],
                "availability": "unavailable",
                "availability_reason": "required_equipment_missing",
                "realization_status": "ready",
                "realization_ref": "binding:sword_guard:1",
                "claims": ["right_hand"],
                "parameters": {},
            },
            {
                "capability_ref": "capability:bound_emote",
                "semantic_action_id": "action:emote.brow_tension",
                "action_family": "expression",
                "version": "1",
                "capability_revision": "capabilities:7",
                "activation_mode": "passive",
                "effect_class": "presentation_only",
                "trigger_conditions": ["fear_changed"],
                "state_conditions": ["actor_uninterrupted"],
                "target_refs": ["actor:char_a"],
                "availability": "available",
                "availability_reason": "",
                "realization_status": "missing",
                "realization_ref": None,
                "claims": [],
                "parameters": {},
            },
        ],
    })

    assert [item.capability_ref for item in projection.available_capabilities] == [
        "capability:observe",
    ]
    assert projection.capabilities[2].effect_class == "presentation_only"
    refreshed_data = projection.model_dump(mode="json")
    refreshed_data["revision"] = "capabilities:8"
    refreshed = ActionCapabilityProjection.model_validate(refreshed_data)
    assert refreshed.available_capabilities == ()


def test_action_parameter_projection_rejects_an_invalid_range():
    with pytest.raises(ValueError, match="action_parameter_range_invalid"):
        ActionCapabilityProjection.model_validate({
            "actor_id": "char_a",
            "runtime_id": "godot-session:1",
            "revision": "capabilities:7",
            "expires_at": 100,
            "max_composite_steps": 3,
            "composition_operators": ["then"],
            "capabilities": [{
                "capability_ref": "capability:move",
                "semantic_action_id": "action:move",
                "action_family": "movement",
                "version": "1",
                "target_refs": ["actor:char_b"],
                "capability_revision": "capabilities:7",
                "activation_mode": "active",
                "effect_class": "gameplay",
                "trigger_conditions": [],
                "state_conditions": [],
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
                        "minimum": 3.0,
                        "maximum": 1.0,
                    },
                },
            }],
        })


def test_passive_capabilities_require_triggers_and_presentation_only_has_no_claims():
    base = {
        "capability_ref": "capability:emote",
        "semantic_action_id": "action:emote",
        "action_family": "expression",
        "version": "1",
        "capability_revision": "capabilities:7",
        "activation_mode": "passive",
        "effect_class": "presentation_only",
        "trigger_conditions": [],
        "state_conditions": [],
        "target_refs": [],
        "availability": "available",
        "availability_reason": "",
        "realization_status": "ready",
        "realization_ref": "binding:emote:1",
        "claims": [],
        "parameters": {},
    }
    projection = {
        "actor_id": "char_a",
        "runtime_id": "godot-session:1",
        "revision": "capabilities:7",
        "expires_at": 100,
        "max_composite_steps": 3,
        "composition_operators": ["then"],
    }

    with pytest.raises(ValueError, match="passive_action_trigger_required"):
        ActionCapabilityProjection.model_validate({**projection, "capabilities": [base]})
    with pytest.raises(ValueError, match="presentation_only_action_claims_forbidden"):
        ActionCapabilityProjection.model_validate({
            **projection,
            "capabilities": [{
                **base,
                "trigger_conditions": ["fear_changed"],
                "claims": ["upper_body"],
            }],
        })
