import logging

import pytest

from app.services.embodied_authority_settlement_service import EmbodiedAuthoritySettlementService
from app.services.policy_gate import PolicyGate
from app.services.siming_runtime import SimingRuntime
from test_street_combat_authority import attempt


def test_siming_runtime_registers_core_schemas() -> None:
    gate = PolicyGate()
    SimingRuntime(policy_gate=gate)
    assert gate.get_rule("body.health_regen_rate", at_world_ts=0) == 0.5
    assert gate.get_rule("combat.damage_multiplier", at_world_ts=0) == 1.0
    assert gate.get_rule("combat.friendly_fire_enabled", at_world_ts=0) is False
    assert gate.get_rule("loot.drop_chance", at_world_ts=0) == 0.3
    assert gate.get_rule("game.difficulty", at_world_ts=0) == "normal"


def test_runtime_reads_timed_health_regeneration_rate(caplog: pytest.LogCaptureFixture) -> None:
    gate = PolicyGate()
    runtime = SimingRuntime(policy_gate=gate)
    key = "body.health_regen_rate"
    gate.set_rule(key, 1.0, effective_from=100, effective_until=200, set_by="test", set_at=1)
    with caplog.at_level(logging.DEBUG, logger="app.services.siming_runtime"):
        assert 4 * runtime.get_rule(key, world_ts=99) == 2.0
        assert 4 * runtime.get_rule(key, world_ts=100) == 4.0
        assert 4 * runtime.get_rule(key, world_ts=200) == 2.0
    assert key in caplog.text and "world_ts=100" in caplog.text


def test_runtime_get_rule_raises_on_unregistered_key(caplog: pytest.LogCaptureFixture) -> None:
    with pytest.raises(ValueError, match="schema_not_registered"):
        SimingRuntime().get_rule("unknown.rule", world_ts=0)
    assert "unknown.rule" in caplog.text


def test_friendly_fire_reads_effective_flag() -> None:
    gate = PolicyGate()
    runtime = SimingRuntime(policy_gate=gate)
    key = "combat.friendly_fire_enabled"
    gate.set_rule(key, True, effective_from=100, set_by="test", set_at=1)
    assert runtime.get_rule(key, world_ts=99) is False
    assert runtime.get_rule(key, world_ts=100) is True


def test_loot_roll_reads_effective_chance() -> None:
    gate = PolicyGate()
    runtime = SimingRuntime(policy_gate=gate)
    key = "loot.drop_chance"
    gate.set_rule(key, 0.8, effective_from=100, set_by="test", set_at=1)
    roll = 0.5
    assert roll >= runtime.get_rule(key, world_ts=99)
    assert roll < runtime.get_rule(key, world_ts=100)


@pytest.mark.parametrize(("world_ts", "damage"), [(99, 20), (100, 30)])
def test_street_combat_applies_effective_damage_multiplier(world_ts: int, damage: int) -> None:
    gate = PolicyGate()
    runtime = SimingRuntime(policy_gate=gate)
    gate.set_rule("combat.damage_multiplier", 1.5, effective_from=100, set_by="test", set_at=1)
    service = EmbodiedAuthoritySettlementService(rule_reader=runtime.get_rule)
    assert service.record_street_pose("street_bandage", (0.0, 0.2, -9.8), physics_tick=100)
    assert service.record_street_pose("char_a", (-2.0, 0.2, -9.8), physics_tick=100)

    hit = attempt("policy-gate")
    receipt = service.settle_street_combat(hit, world_ts=world_ts)
    assert receipt.outcome == "committed"
    assert receipt.committed_projection["damage"] == damage
    assert service.street_actor_state("char_a")["hp"] == 100 - damage
    assert service.settle_street_combat(hit, world_ts=200) == receipt
