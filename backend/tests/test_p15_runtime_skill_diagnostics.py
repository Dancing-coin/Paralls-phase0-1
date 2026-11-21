import json
import logging
from copy import deepcopy

import pytest

from app.character_agent.gateway.laya_provider import LayaSystemOneProvider
from app.character_agent.models.turn_context import CharacterTurnContext
from app.services.character_agent_runtime import CharacterAgentRuntime


def _turn(actor_id: str) -> CharacterTurnContext:
    source = f"auditory_fact:302:{actor_id}"
    return CharacterTurnContext.begin(
        actor_id,
        source,
        302,
        causation_id=source,
        correlation_id=source,
        input_revision_vector={"session": 0},
        memory_revision_vector={"memory": 0},
        policy_revision="policy:character-runtime:v1",
        snapshot_revision=302,
        branch_id="branch:main",
    )


def _contract(runtime: CharacterAgentRuntime, actor_id: str, profile: dict[str, object]):
    return runtime._freeze_turn_cognition_contract(
        actor_id,
        None,
        _turn(actor_id),
        effective_profile=profile,
        revision_pins={
            "dialogue_context_digest": runtime._cognition_digest(runtime._capture_cognition_pin(actor_id)),
        },
    )


def _wire_bytes(actor_id: str, profile: dict[str, object], contract: dict[str, object]) -> bytes:
    context = {
        "interpretation": {
            "actor_id": actor_id,
            "interpreted_summary": "auditory_fact/speaker_active",
            "interpretation_type": "ambiguous_event",
        },
        "snapshot": {"producer_ts": 302},
        "effective_profile": profile,
        "candidate_intents": ["observe"],
        "capability_envelope": contract["capability_envelope"],
        "cognition_policy": contract["cognition_policy"],
    }
    wire = LayaSystemOneProvider(endpoint="http://127.0.0.1:1").build_wire_request({
        "task_kind": "l3_planning",
        "context": context,
    })
    return json.dumps(wire, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def test_runtime_warns_when_authored_profile_skill_is_unresolved(tmp_path, caplog) -> None:
    runtime = CharacterAgentRuntime(storage_root=tmp_path / "runtime")
    try:
        profile = deepcopy(runtime._effective_profile_payload("char_a"))
        profile["capability_constraint_layer"]["skills"] = ["observation", "social probng"]

        with caplog.at_level(logging.WARNING):
            _contract(runtime, "char_a", profile)

        assert any(
            "char_a" in record.message and "social probng" in record.message
            for record in caplog.records
        )
    finally:
        runtime.close()


def test_runtime_envelope_records_each_unresolved_authored_profile_skill(tmp_path) -> None:
    runtime = CharacterAgentRuntime(storage_root=tmp_path / "runtime")
    try:
        profile = deepcopy(runtime._effective_profile_payload("char_a"))
        profile["capability_constraint_layer"]["skills"] = ["observation", "social probng"]

        contract = _contract(runtime, "char_a", profile)

        assert "profile_skill_unresolved:social probng" in contract["capability_envelope"]["degradation_reasons"]
    finally:
        runtime.close()


@pytest.mark.parametrize(
    "actor_id",
    [
        "char_a",
        "char_b",
    ],
)
def test_laya_wire_state_excludes_host_capability_and_policy_evidence(actor_id: str, tmp_path) -> None:
    runtime = CharacterAgentRuntime(storage_root=tmp_path / f"runtime-{actor_id}")
    try:
        profile = deepcopy(runtime._effective_profile_payload(actor_id))
        contract = _contract(runtime, actor_id, profile)
        raw_wire = _wire_bytes(actor_id, profile, contract)

        payload = json.loads(json.loads(raw_wire.decode("utf-8"))["state"])
        assert "capability_envelope" not in payload
        assert "cognition_policy" not in payload
        assert payload["effective_profile_summary"]
    finally:
        runtime.close()
