from __future__ import annotations

from contextlib import closing
from decimal import Decimal
import sqlite3
from types import MappingProxyType
from unittest.mock import Mock

import pytest

from app.gameplay.ability_runtime import AbilityDefinitionRegistry, AbilityPathDefinition, AbilitySkillDefinition, AbilityStateProjector
from app.gameplay.adventure_basic_reference import AdventureBasicScenario3
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.equipment_runtime import (
    EquipmentAuthorityService,
    EquipmentContainerAccessAuthority,
    EquipmentDefinitionRegistry,
    EquipmentProfile,
    EquipmentProjector,
    EquipmentRuntimeError,
    EquipmentSlotDefinition,
)
from app.gameplay.inventory_runtime import (
    ContainerSpec,
    InventoryAuthorityService,
    InventoryDefinitionRegistry,
    InventoryProjector,
    ItemDefinition,
)
from app.gameplay.effective_stats import EffectiveStatResolver, StatBaseline
from app.gameplay.modifier_runtime import ModifierDefinitionRegistry, ModifierStateProjector, ModifierTemplate
from app.gameplay.resource_body_runtime import BodyRuntimeProjection, FunctionalCapacity


ACTOR = "actor:equipment"


def _body(*, right_grip_available: bool = True) -> BodyRuntimeProjection:
    functions = {}
    if not right_grip_available:
        functions["grip.right"] = FunctionalCapacity("grip.right", 0, "unavailable", ())
    return BodyRuntimeProjection(
        ACTOR,
        MappingProxyType({}),
        MappingProxyType(functions),
        MappingProxyType({f"gameplay:body:{ACTOR}": 0}),
        "body:test",
    )


def _ability_registry() -> AbilityDefinitionRegistry:
    registry = AbilityDefinitionRegistry()
    registry.register_skill(AbilitySkillDefinition("skill:sword", "1"))
    registry.register_path(AbilityPathDefinition("path:sword-swing", "skill:sword", "action:sword-swing"))
    return registry


def _modifier_registry() -> ModifierDefinitionRegistry:
    registry = ModifierDefinitionRegistry()
    registry.register_template(
        ModifierTemplate(
            "modifier-template:sword-power",
            "combat.power",
            "additive",
            Decimal("2"),
            "sword-power",
        )
    )
    return registry


def _service(store: GameplayEventStore | None = None) -> tuple[GameplayEventStore, InventoryDefinitionRegistry, EquipmentAuthorityService]:
    if store is None:
        store = GameplayEventStore()
    inventory = InventoryDefinitionRegistry()
    inventory.register_item(ItemDefinition("item:sword", "1", 3, 2))
    inventory.register_item(ItemDefinition("item:greatsword", "1", 5, 3))
    inventory.register_item(ItemDefinition("item:helm", "1", 2, 2))
    equipment = EquipmentDefinitionRegistry()
    equipment.register_profile(
        "item:sword",
        EquipmentProfile(
            "profile:sword",
            ("right_hand", "left_hand"),
            (),
            ("path:sword-swing",),
            ("modifier-template:sword-power",),
        ),
    )
    equipment.register_profile(
        "item:greatsword",
        EquipmentProfile(
            "profile:greatsword",
            ("right_hand", "left_hand"),
            (),
            (),
            (),
            ("left_hand",),
        ),
    )
    equipment.register_profile(
        "item:helm",
        EquipmentProfile("profile:helm", ("head",), ()),
    )
    return store, inventory, EquipmentAuthorityService(
        store=store,
        inventory_registry=inventory,
        equipment_registry=equipment,
        ability_registry=_ability_registry(),
        modifier_registry=_modifier_registry(),
        slots=(
            EquipmentSlotDefinition("right_hand", ("grip.right",)),
            EquipmentSlotDefinition("left_hand", ("grip.left",)),
            EquipmentSlotDefinition("head"),
        ),
    )


def _inventory(store: GameplayEventStore, registry: InventoryDefinitionRegistry) -> InventoryAuthorityService:
    return InventoryAuthorityService(store=store, registry=registry)


def _create_sword(store: GameplayEventStore, registry: InventoryDefinitionRegistry) -> None:
    service = _inventory(store, registry)
    assert service.create_container(
        command_id="cmd:bag",
        actor_ref=ACTOR,
        spec=ContainerSpec("container:bag", 20, 20, 4),
        idempotency_key="bag",
        causation_id="cause",
        correlation_id="corr",
    ).committed
    assert service.create_container(
        command_id="cmd:hand",
        actor_ref=ACTOR,
        spec=ContainerSpec("container:hand", 20, 20, 4),
        idempotency_key="hand",
        causation_id="cause",
        correlation_id="corr",
    ).committed
    assert service.instantiate(
        command_id="cmd:sword",
        actor_ref=ACTOR,
        item_id="item:sword:1",
        definition_id="item:sword",
        quantity=1,
        container_id="container:bag",
        idempotency_key="sword",
        causation_id="cause",
        correlation_id="corr",
    ).committed


def _create_greatsword(store: GameplayEventStore, registry: InventoryDefinitionRegistry) -> None:
    service = _inventory(store, registry)
    assert service.instantiate(
        command_id="cmd:greatsword",
        actor_ref=ACTOR,
        item_id="item:greatsword:1",
        definition_id="item:greatsword",
        quantity=1,
        container_id="container:bag",
        idempotency_key="greatsword",
        causation_id="cause",
        correlation_id="corr",
    ).committed


def test_equip_changes_inventory_and_activation_streams_in_one_atomic_batch() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    event_count = len(store.read_events())

    result = service.equip(
        command_id="cmd:equip",
        actor_ref=ACTOR,
        item_id="item:sword:1",
        source_container_id="container:bag",
        slot_key="right_hand",
        body=_body(),
        idempotency_key="equip",
        causation_id="cause",
        correlation_id="corr",
    )

    assert result.committed
    assert len(store.read_events()) == event_count + 4
    transaction = store.read_transactions()[-1]
    assert {event.stream_id for event in transaction.events} == {
        f"gameplay:inventory:{ACTOR}",
        f"gameplay:equipment:{ACTOR}",
        f"gameplay:abilities:{ACTOR}",
        f"gameplay:modifiers:{ACTOR}",
    }
    inventory = InventoryProjector(inventory_registry).rebuild(ACTOR, store.read_events())
    loadout = EquipmentProjector().rebuild(ACTOR, store.read_events())
    assert inventory.locations == {"item:sword:1": "equipment:right_hand"}
    assert loadout.active_by_slot == {"right_hand": "activation:cmd:equip"}
    ability_state = AbilityStateProjector(_ability_registry()).rebuild(ACTOR, store.read_events())
    assert ability_state.learned == {}
    assert ability_state.grants["ability-grant:activation:cmd:equip:path:sword-swing"].source_ref == "activation:cmd:equip"
    modifier_state = ModifierStateProjector(_modifier_registry()).rebuild(ACTOR, store.read_events())
    resolved = EffectiveStatResolver().resolve(
        StatBaseline(stat_id="combat.power", value=10, source_ref="baseline:test"),
        list(modifier_state.active_modifiers.values()),
    )
    assert resolved.effective_value == 12


def test_incompatible_slot_rejects_before_any_stream_changes() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    before = store.read_events()

    with pytest.raises(EquipmentRuntimeError, match="equipment_slot_incompatible"):
        service.equip(
            command_id="cmd:bad-slot",
            actor_ref=ACTOR,
            item_id="item:sword:1",
            source_container_id="container:bag",
            slot_key="head",
            body=_body(),
            idempotency_key="bad-slot",
            causation_id="cause",
            correlation_id="corr",
        )

    assert store.read_events() == before


def test_unavailable_body_function_rejects_before_any_stream_changes() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    before = store.read_events()

    with pytest.raises(EquipmentRuntimeError, match="equipment_body_requirement_failed"):
        service.equip(
            command_id="cmd:injured",
            actor_ref=ACTOR,
            item_id="item:sword:1",
            source_container_id="container:bag",
            slot_key="right_hand",
            body=_body(right_grip_available=False),
            idempotency_key="injured",
            causation_id="cause",
            correlation_id="corr",
        )

    assert store.read_events() == before


def test_unequip_restores_inventory_placement_and_only_ends_that_activation() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    service.equip(
        command_id="cmd:equip",
        actor_ref=ACTOR,
        item_id="item:sword:1",
        source_container_id="container:bag",
        slot_key="right_hand",
        body=_body(),
        idempotency_key="equip",
        causation_id="cause",
        correlation_id="corr",
    )

    result = service.unequip(
        command_id="cmd:unequip",
        actor_ref=ACTOR,
        activation_id="activation:cmd:equip",
        destination_container_id="container:hand",
        body=_body(),
        idempotency_key="unequip",
        causation_id="cause",
        correlation_id="corr",
    )

    assert result.committed
    inventory = InventoryProjector(inventory_registry).rebuild(ACTOR, store.read_events())
    loadout = EquipmentProjector().rebuild(ACTOR, store.read_events())
    assert inventory.locations == {"item:sword:1": "container:hand"}
    assert loadout.activations == {}
    assert loadout.ended_activation_ids == ("activation:cmd:equip",)
    ability_state = AbilityStateProjector(_ability_registry()).rebuild(ACTOR, store.read_events())
    assert ability_state.learned == {}
    assert ability_state.grants["ability-grant:activation:cmd:equip:path:sword-swing"].status == "revoked"
    modifier_state = ModifierStateProjector(_modifier_registry()).rebuild(ACTOR, store.read_events())
    assert modifier_state.active_modifiers == {}


def test_equip_replays_the_same_idempotency_result_without_second_batch() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    first = service.equip(
        command_id="cmd:equip",
        actor_ref=ACTOR,
        item_id="item:sword:1",
        source_container_id="container:bag",
        slot_key="right_hand",
        body=_body(),
        idempotency_key="equip",
        causation_id="cause",
        correlation_id="corr",
    )
    event_count = len(store.read_events())

    replay = service.equip(
        command_id="cmd:equip",
        actor_ref=ACTOR,
        item_id="item:sword:1",
        source_container_id="container:bag",
        slot_key="right_hand",
        body=_body(),
        idempotency_key="equip",
        causation_id="cause",
        correlation_id="corr",
    )

    assert first.committed and replay.committed
    assert replay.idempotency_status == "duplicate_replayed"
    assert len(store.read_events()) == event_count


def test_equip_duplicate_rejects_corrupt_event_reference_without_writes() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    first = service.equip(
        command_id="cmd:equip", actor_ref=ACTOR, item_id="item:sword:1",
        source_container_id="container:bag", slot_key="right_hand", body=_body(),
        idempotency_key="equip", causation_id="cause", correlation_id="corr",
    )
    assert first.committed
    key = (service._PRINCIPAL, f"{ACTOR}:equip")
    store._idempotency_results[key] = first.model_copy(
        update={"committed_event_ids": [*first.committed_event_ids, "missing:event"]}, deep=True
    )
    before = store.export_snapshot()
    with pytest.raises(EquipmentRuntimeError, match="equipment_idempotency_receipt_invalid"):
        service.equip(
            command_id="cmd:equip", actor_ref=ACTOR, item_id="item:sword:1",
            source_container_id="container:bag", slot_key="right_hand", body=_body(),
            idempotency_key="equip", causation_id="cause", correlation_id="corr",
        )
    assert store.export_snapshot() == before


def test_equip_duplicate_rejects_changed_causal_identity_without_writes() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    assert service.equip(
        command_id="cmd:equip", actor_ref=ACTOR, item_id="item:sword:1",
        source_container_id="container:bag", slot_key="right_hand", body=_body(),
        idempotency_key="equip", causation_id="cause", correlation_id="corr",
    ).committed
    before = store.export_snapshot()
    with pytest.raises(EquipmentRuntimeError, match="equipment_idempotency_receipt_invalid"):
        service.equip(
            command_id="cmd:equip", actor_ref=ACTOR, item_id="item:sword:1",
            source_container_id="container:bag", slot_key="right_hand", body=_body(),
            idempotency_key="equip", causation_id="cause:changed", correlation_id="corr",
        )
    assert store.export_snapshot() == before


@pytest.mark.parametrize("fault", [
    "uncommitted", "empty_refs", "wrong_command", "duplicate_refs",
    "missing_transaction", "reordered_transaction", "missing_event",
    "event_command", "event_causation", "event_correlation", "event_transaction",
    "foreign_actor_stream", "foreign_stream", "visibility",
])
def test_equip_duplicate_rejects_each_invalid_receipt_boundary_without_writes(monkeypatch, fault: str) -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    command = dict(command_id="cmd:equip", actor_ref=ACTOR, item_id="item:sword:1",
                   source_container_id="container:bag", slot_key="right_hand", body=_body(),
                   idempotency_key="equip", causation_id="cause", correlation_id="corr")
    first = service.equip(**command)
    assert first.committed and len(first.committed_event_ids) > 1
    before = store.export_snapshot()
    bridge = Mock()
    service._resource_modifier_bridge = bridge
    if fault in {"uncommitted", "empty_refs", "wrong_command", "duplicate_refs"}:
        updates = {
            "uncommitted": {"committed": False},
            "empty_refs": {"committed_event_ids": []},
            "wrong_command": {"command_id": "cmd:other"},
            "duplicate_refs": {"committed_event_ids": [*first.committed_event_ids, first.committed_event_ids[0]]},
        }
        forged = first.model_copy(update=updates[fault], deep=True)
        monkeypatch.setattr(store, "get_by_idempotency", lambda *_: forged)
    elif fault in {"missing_transaction", "reordered_transaction"}:
        batch = store.get_transaction(first.transaction_id)
        forged = None if fault == "missing_transaction" else batch.model_copy(update={"events": list(reversed(batch.events))})
        monkeypatch.setattr(store, "get_transaction", lambda *_: forged)
    else:
        get_event = store.get_event
        event_id = first.committed_event_ids[0]
        updates = {
            "event_command": {"command_id": "cmd:other"},
            "event_causation": {"causation_id": "cause:other"},
            "event_correlation": {"correlation_id": "corr:other"},
            "event_transaction": {"transaction_id": "tx:other"},
            "foreign_actor_stream": {"stream_id": "gameplay:inventory:actor:other"},
            "foreign_stream": {"stream_id": "gameplay:other:actor:equipment"},
            "visibility": {"visibility_policy": "public"},
        }

        def read_event(ref: str):
            if ref != event_id:
                return get_event(ref)
            if fault == "missing_event":
                raise KeyError(ref)
            return get_event(ref).model_copy(update=updates[fault], deep=True)

        monkeypatch.setattr(store, "get_event", read_event)
    with pytest.raises(EquipmentRuntimeError, match="equipment_idempotency_receipt_invalid"):
        service.equip(**command)
    assert store.export_snapshot() == before
    bridge.sync_equipment_transaction.assert_not_called()


@pytest.mark.parametrize("operation", ["equip", "container-move"])
@pytest.mark.parametrize("history", ["intact", "sequence-range", "stream-revisions"])
def test_equipment_duplicate_verifies_durable_receipt_positions(tmp_path, operation, history):
    path = tmp_path / "equipment-retry.sqlite"
    with closing(DurableGameplayEventStore(path)) as store:
        if operation == "equip":
            _, registry, owner = _service(store)
            _create_sword(store, registry)
            request = dict(
                actor_ref=ACTOR, item_id="item:sword:1", source_container_id="container:bag",
                slot_key="right_hand", body=_body(),
            )
            execute = owner.equip
        else:
            scenario = AdventureBasicScenario3.create(store=store)
            assert scenario.equip_storage_ring().committed
            registry = scenario.inventory_registry
            request = dict(
                actor_ref=scenario.player_ref, activation_id=scenario.storage_ring_access().activation_id,
                item_id=scenario.cargo_item_id, from_container_id=scenario.player_backpack_id,
                to_container_id=scenario.storage_ring_container_id,
            )
            execute = EquipmentContainerAccessAuthority(store=store, inventory_registry=registry).move
        request.update(command_id="cmd:equipment-retry", idempotency_key="equipment-retry",
                       causation_id="cause", correlation_id="corr")
        original = execute(**request)
        assert original.committed

    if history != "intact":
        if history == "sequence-range":
            start, end = original.global_sequence_range
            changes = {"global_sequence_range": (start + 1, end + 1)}
        else:
            revisions = dict(original.resulting_stream_revisions)
            stream = next(iter(revisions))
            revisions[stream] += 1
            changes = {"resulting_stream_revisions": revisions}
        damaged = original.model_copy(update=changes)
        with closing(sqlite3.connect(path)) as db, db:
            assert db.execute(
                "UPDATE transactions SET result=? WHERE transaction_id=?",
                (damaged.model_dump_json(), original.transaction_id),
            ).rowcount == 1

    with closing(DurableGameplayEventStore(path)) as reopened:
        if operation == "equip":
            _, _, owner = _service(reopened)
            execute = owner.equip
            error = "equipment_idempotency_receipt_invalid"
        else:
            execute = EquipmentContainerAccessAuthority(store=reopened, inventory_registry=registry).move
            error = "equipment_container_idempotency_receipt_invalid"
        before = reopened.export_snapshot()
        if history == "intact":
            assert execute(**request) == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
        else:
            with pytest.raises(EquipmentRuntimeError, match=f"^{error}$"):
                execute(**request)
        assert reopened.export_snapshot() == before


def test_equip_duplicate_rejects_event_type_moved_to_wrong_stream_contract() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    first = service.equip(
        command_id="cmd:equip", actor_ref=ACTOR, item_id="item:sword:1",
        source_container_id="container:bag", slot_key="right_hand", body=_body(),
        idempotency_key="equip", causation_id="cause", correlation_id="corr",
    )
    assert first.committed
    event_id = first.committed_event_ids[0]
    original = store.get_event(event_id)
    forged = original.model_copy(update={"event_type": "gameplay.equipment.activation_ended"}, deep=True)
    store._events_by_id[event_id] = forged
    store._events[store._events.index(original)] = forged
    before = store.export_snapshot()
    with pytest.raises(EquipmentRuntimeError, match="equipment_idempotency_receipt_invalid"):
        service.equip(
            command_id="cmd:equip", actor_ref=ACTOR, item_id="item:sword:1",
            source_container_id="container:bag", slot_key="right_hand", body=_body(),
            idempotency_key="equip", causation_id="cause", correlation_id="corr",
        )
    assert store.export_snapshot() == before

    before = store.export_snapshot()
    with pytest.raises(EquipmentRuntimeError, match="idempotency_key_reused"):
        service.equip(
            command_id="cmd:equip",
            actor_ref=ACTOR,
            item_id="item:sword:1",
            source_container_id="container:bag",
            slot_key="left_hand",
            body=_body(),
            idempotency_key="equip",
            causation_id="cause",
            correlation_id="corr",
        )
    assert store.export_snapshot() == before


def test_stale_body_revision_rejects_before_any_stream_changes() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    assert store.append_batch(
        {
            "transaction_id": "tx:body-change",
            "command_id": "cmd:body-change",
            "expected_stream_revisions": {f"gameplay:body:{ACTOR}": 0},
            "pinned_revisions": {},
            "events": [
                {
                    "event_id": "evt:body-change",
                    "event_type": "gameplay.body.injury_applied",
                    "schema_version": 1,
                    "stream_id": f"gameplay:body:{ACTOR}",
                    "stream_revision": 0,
                    "global_sequence": 0,
                    "transaction_id": "tx:body-change",
                    "command_id": "cmd:body-change",
                    "causation_id": "cause",
                    "correlation_id": "corr",
                    "visibility_policy": "authority_only",
                    "payload": {"actor_ref": ACTOR, "injury_id": "injury:stale", "function_id": "grip.right", "capacity_ratio": 100},
                }
            ],
            "idempotency_record": {"principal_ref": "test", "idempotency_key": "body-change", "payload_digest": "body-change"},
            "outbox_entries": [],
            "result_digest": "body-change",
            "projection_refresh_hints": [],
        }
    ).committed
    before = store.read_events()

    with pytest.raises(EquipmentRuntimeError, match="revision_conflict"):
        service.equip(
            command_id="cmd:stale",
            actor_ref=ACTOR,
            item_id="item:sword:1",
            source_container_id="container:bag",
            slot_key="right_hand",
            body=_body(),
            idempotency_key="stale",
            causation_id="cause",
            correlation_id="corr",
        )

    assert store.read_events() == before


def test_multi_slot_equipment_occupies_each_slot_through_one_activation() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    _create_greatsword(store, inventory_registry)

    result = service.equip(
        command_id="cmd:equip-greatsword",
        actor_ref=ACTOR,
        item_id="item:greatsword:1",
        source_container_id="container:bag",
        slot_key="right_hand",
        body=_body(),
        idempotency_key="equip-greatsword",
        causation_id="cause",
        correlation_id="corr",
    )

    assert result.committed
    loadout = EquipmentProjector().rebuild(ACTOR, store.read_events())
    assert loadout.active_by_slot == {
        "left_hand": "activation:cmd:equip-greatsword",
        "right_hand": "activation:cmd:equip-greatsword",
    }


def test_multi_slot_conflict_in_a_secondary_slot_writes_nothing() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    _create_greatsword(store, inventory_registry)
    assert service.equip(
        command_id="cmd:equip-left-sword",
        actor_ref=ACTOR,
        item_id="item:sword:1",
        source_container_id="container:bag",
        slot_key="left_hand",
        body=_body(),
        idempotency_key="equip-left-sword",
        causation_id="cause",
        correlation_id="corr",
    ).committed
    before = store.read_events()

    with pytest.raises(EquipmentRuntimeError, match="equipment_slot_occupied"):
        service.equip(
            command_id="cmd:conflicted-greatsword",
            actor_ref=ACTOR,
            item_id="item:greatsword:1",
            source_container_id="container:bag",
            slot_key="right_hand",
            body=_body(),
            idempotency_key="conflicted-greatsword",
            causation_id="cause",
            correlation_id="corr",
        )

    assert store.read_events() == before


def test_swap_replaces_loadout_and_effect_sources_in_one_atomic_batch() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    _create_greatsword(store, inventory_registry)
    assert service.equip(
        command_id="cmd:equip-sword",
        actor_ref=ACTOR,
        item_id="item:sword:1",
        source_container_id="container:bag",
        slot_key="right_hand",
        body=_body(),
        idempotency_key="equip-sword",
        causation_id="cause",
        correlation_id="corr",
    ).committed

    result = service.swap(
        command_id="cmd:swap",
        actor_ref=ACTOR,
        outgoing_activation_id="activation:cmd:equip-sword",
        incoming_item_id="item:greatsword:1",
        incoming_source_container_id="container:bag",
        incoming_slot_key="right_hand",
        outgoing_destination_container_id="container:bag",
        body=_body(),
        idempotency_key="swap",
        causation_id="cause",
        correlation_id="corr",
    )

    assert result.committed
    inventory = InventoryProjector(inventory_registry).rebuild(ACTOR, store.read_events())
    loadout = EquipmentProjector().rebuild(ACTOR, store.read_events())
    assert inventory.locations == {
        "item:greatsword:1": "equipment:right_hand",
        "item:sword:1": "container:bag",
    }
    assert loadout.active_by_slot == {
        "left_hand": "activation:cmd:swap",
        "right_hand": "activation:cmd:swap",
    }
    ability_state = AbilityStateProjector(_ability_registry()).rebuild(ACTOR, store.read_events())
    assert ability_state.grants["ability-grant:activation:cmd:equip-sword:path:sword-swing"].status == "revoked"
    assert ModifierStateProjector(_modifier_registry()).rebuild(ACTOR, store.read_events()).active_modifiers == {}


def test_swap_rejects_before_mutating_the_current_loadout() -> None:
    store, inventory_registry, service = _service()
    _create_sword(store, inventory_registry)
    _create_greatsword(store, inventory_registry)
    assert service.equip(
        command_id="cmd:equip-sword",
        actor_ref=ACTOR,
        item_id="item:sword:1",
        source_container_id="container:bag",
        slot_key="right_hand",
        body=_body(),
        idempotency_key="equip-sword",
        causation_id="cause",
        correlation_id="corr",
    ).committed
    before = store.read_events()

    with pytest.raises(EquipmentRuntimeError, match="equipment_destination_rejected"):
        service.swap(
            command_id="cmd:bad-swap",
            actor_ref=ACTOR,
            outgoing_activation_id="activation:cmd:equip-sword",
            incoming_item_id="item:greatsword:1",
            incoming_source_container_id="container:bag",
            incoming_slot_key="right_hand",
            outgoing_destination_container_id="container:missing",
            body=_body(),
            idempotency_key="bad-swap",
            causation_id="cause",
            correlation_id="corr",
        )

    assert store.read_events() == before
