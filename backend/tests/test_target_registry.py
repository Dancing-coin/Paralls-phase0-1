from app.models.siming_influence_contract import (
    InfluenceKind,
    InfluenceRequest,
    InfluenceVerdict,
)
from app.services.siming_influence_gate import InfluenceGate
from app.services.siming_runtime import SimingRuntime
from app.services.target_registry import TargetRegistry, TargetType


def make_request(*target_refs: str) -> InfluenceRequest:
    return InfluenceRequest(
        request_id="request:target-registry",
        kind=InfluenceKind.opportunity,
        room_id="room:1",
        source_system="siming.dispatcher",
        initiator_id="siming",
        causation_id="cause:1",
        correlation_id="correlation:1",
        target_refs=list(target_refs),
        issued_at=10,
        authority_claim="siming.narrative",
    )


def test_register_adds_target() -> None:
    registry = TargetRegistry()
    registry.register("env:lamp", TargetType.environment)
    assert registry.exists("env:lamp")


def test_unregister_removes_target() -> None:
    registry = TargetRegistry()
    registry.register("env:lamp", TargetType.environment)
    registry.unregister("env:lamp")
    assert not registry.exists("env:lamp")


def test_get_type_returns_correct_type() -> None:
    registry = TargetRegistry()
    registry.register("visual:letter", TargetType.visual_object)
    assert registry.get_type("visual:letter") == TargetType.visual_object


def test_list_by_type_filters_correctly() -> None:
    registry = TargetRegistry()
    registry.register("env:lamp", TargetType.environment)
    registry.register("visual:letter", TargetType.visual_object)
    registry.register("env:door", TargetType.environment)
    assert registry.list_by_type(TargetType.environment) == ["env:lamp", "env:door"]


def test_influence_gate_uses_target_registry_for_environment() -> None:
    registry = TargetRegistry()
    registry.register("env:lamp", TargetType.environment)
    receipt = InfluenceGate(target_registry=registry).check(
        make_request("env:lamp"), current_ts=10
    )
    assert receipt.verdict == InfluenceVerdict.accepted
    assert receipt.accepted_target_refs == ["env:lamp"]


def test_influence_gate_rejects_unregistered_target() -> None:
    registry = TargetRegistry()
    receipt = InfluenceGate(target_registry=registry).check(
        make_request("env:missing"), current_ts=10
    )
    assert receipt.verdict == InfluenceVerdict.rejected
    assert receipt.reason == "all_targets_unknown"


def test_influence_gate_degrades_partial_unregistered() -> None:
    registry = TargetRegistry()
    registry.register("env:lamp", TargetType.environment)
    receipt = InfluenceGate(target_registry=registry).check(
        make_request("env:lamp", "env:missing"), current_ts=10
    )
    assert receipt.verdict == InfluenceVerdict.degraded
    assert receipt.accepted_target_refs == ["env:lamp"]
    assert receipt.rejected_target_refs == ["env:missing"]


def test_known_actor_refs_take_priority_over_registry() -> None:
    registry = TargetRegistry()
    registry.register("actor:registered", TargetType.actor)
    registry.register("env:lamp", TargetType.environment)
    receipt = InfluenceGate(target_registry=registry).check(
        make_request("actor:registered", "env:lamp"),
        current_ts=10,
        known_target_refs=frozenset({"actor:registered"}),
    )
    assert receipt.verdict == InfluenceVerdict.degraded
    assert receipt.accepted_target_refs == ["actor:registered"]
    assert receipt.rejected_target_refs == ["env:lamp"]


def test_runtime_environment_lifecycle_updates_registry() -> None:
    runtime = SimingRuntime()
    assert runtime._influence_gate._target_registry is None
    runtime.create_environment("env:lamp")
    assert runtime._target_registry.get_type("env:lamp") == TargetType.environment
    assert runtime._influence_gate._target_registry is runtime._target_registry
    runtime.destroy_environment("env:lamp")
    assert not runtime._target_registry.exists("env:lamp")
