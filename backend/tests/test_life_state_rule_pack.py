from pathlib import Path

from app.gameplay.life_state_runtime import _FACT, life_state_transition
from app.gameplay.machine_runtime import evaluate_machine_transition
from app.gameplay.event_schema_registry import (
    create_stormnight_event_schema_registry,
    require_event_schema_ref,
)
from app.gameplay.rule_pack_validator import load_pack


PACK = Path(__file__).resolve().parents[2] / "packs/life_state"


def test_life_state_pack_uses_machine_definition_without_owner_resolver():
    pack = load_pack(
        PACK,
        handlers={},
        owner_domains={"LifeState": "lifestate"},
    )

    fact = pack.registry.facts[_FACT]
    assert fact.owner_ref == "LifeState"
    assert fact.primitive == "machine"
    assert fact.visibility["class"] == "private"
    assert fact.event_schema_ref == "life_state@v2"
    assert pack.registry.fact_types_for_event(
        "gameplay.character.life_state_changed", 1
    ) == (fact,)
    assert pack.registry.fact_types_for_event(
        "gameplay.character.life_state_changed", 2
    ) == (fact,)
    assert pack.registry.fact_types_for_event(
        "gameplay.machine.transitioned", 2
    ) == (fact,)
    require_event_schema_ref(
        create_stormnight_event_schema_registry(), fact.event_schema_ref
    )
    assert pack.registry.models == {}
    declaration = pack.registry.owner_declarations["LifeState"]
    assert declaration.kind == "stewarded"
    assert declaration.resolvers == ()

    decision = evaluate_machine_transition(
        fact_type_ref="fact:character:char-01:lifestate",
        machine=pack.registry.machines["machine_def/life_state@1"],
        current_state="unknown",
        target_state="alive",
        condition_ref="condition:presence-admission@1",
        condition_revision=1,
        condition_result="true",
    )
    assert decision.outcome == "transitioned"
    assert decision.next_state == "alive"
    assert decision.event_type == "gameplay.machine.transitioned"


def test_legacy_life_state_transition_adapter_keeps_its_rejection_code():
    assert life_state_transition(
        {"life_state_command@1": {"from_state": "dead", "to_state": "alive"}},
        {"transitions": [("unknown", "alive"), ("unknown", "dead"), ("alive", "dead")]},
    ) == "life_state_transition_invalid"
