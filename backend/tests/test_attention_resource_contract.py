import pytest

from app.character_agent.models.attention import (
    AttentionLedgerSnapshot,
    AttentionReservation,
    CognitiveResourceProfile,
    RecoveryRateModifier,
)


def test_attention_resources_remain_unknown_without_calibrated_values() -> None:
    profile = CognitiveResourceProfile(actor_id="actor-a", revision="profile-r1")
    snapshot = AttentionLedgerSnapshot(actor_id="actor-a", revision=0)
    reservation = AttentionReservation(
        actor_id="actor-a",
        job_id="job-a",
        receipt_id="attention:actor-a:job-a",
        source_ref="source-a",
        task_class="laya_choice",
        profile_revision="profile-r1",
        policy_revision="policy-r1",
        status="admitted_test_only",
        test_only=True,
        cost_status="unknown",
        capacity_status="unknown",
        energy_status="unknown",
        priority="normal",
        effort="unknown",
        expires_at=100,
    )

    assert profile.fluid_reasoning is None
    assert profile.attention_capacity is None
    assert profile.max_concurrent_tasks is None
    assert profile.base_recovery_rate is None
    assert profile.task_cost_tendencies is None
    assert profile.experience_evidence_refs is None
    assert reservation.reserved_cost is None
    assert reservation.spent_cost is None
    assert reservation.released_cost is None
    assert snapshot.energy is None
    assert snapshot.capacity is None
    assert snapshot.ambient_load is None
    assert snapshot.energy_status == "unknown"
    assert snapshot.capacity_status == "unknown"
    assert snapshot.ambient_load_status == "unknown"
    assert "stamina" not in snapshot.model_fields
    assert "mana" not in snapshot.model_fields
    assert "action_points" not in snapshot.model_fields


def test_recovery_modifier_is_source_and_revision_bound_not_a_balance_command() -> None:
    modifier = RecoveryRateModifier(
        actor_id="actor-a",
        source_ref="rest-status-1",
        effect_ref="rest-effect-1",
        revision="effect-r2",
        multiplier=1.5,
        effective_from=100,
        effective_until=200,
    )

    assert modifier.actor_id == "actor-a"
    assert modifier.multiplier == 1.5
    assert "energy" not in modifier.model_fields
    assert "balance" not in modifier.model_fields


@pytest.mark.parametrize("field", ("actor_id", "source_ref", "effect_ref", "revision"))
def test_recovery_modifier_requires_nonempty_identity_fields(field: str) -> None:
    values = {
        "actor_id": "actor-a",
        "source_ref": "status-owner:effect-1",
        "effect_ref": "rest-effect-1",
        "revision": "effect-r1",
        "multiplier": 1.2,
        "effective_from": 100,
        "effective_until": 200,
    }
    values[field] = ""

    with pytest.raises(ValueError, match="recovery_rate_modifier_identity_invalid"):
        RecoveryRateModifier(**values)


@pytest.mark.parametrize(
    "values",
    (
        {"fluid_reasoning": float("nan")},
        {"attention_capacity": 0},
        {"max_concurrent_tasks": 0},
        {"base_recovery_rate": 1},
        {"task_cost_tendencies": {"deep_reasoning": float("inf")}},
    ),
)
def test_authored_resource_profile_rejects_invalid_numeric_policy(values: dict) -> None:
    with pytest.raises(ValueError, match="cognitive_resource_profile_invalid"):
        CognitiveResourceProfile(actor_id="actor-a", revision="profile-r1", **values)
