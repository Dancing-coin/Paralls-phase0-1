from contextlib import closing
from decimal import Decimal
from hashlib import sha256
import json
import sqlite3

import pytest

from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.morale_refold_runtime import (
    MoraleRefoldAuthority,
    calculate_morale_percentage,
)
from app.gameplay.pool_runtime import PoolDefinition, PoolProjector
from app.gameplay.settlement_plan import build_atomic_event_batch


ORGANIZATION = "organization:garrison:east@1"
ROLE = "role:garrison-defender@1"
MORALE_FACT = "fact:unit:garrison-east:morale"


def test_morale_percentage_without_package_precision_preserves_decimal_division():
    assert calculate_morale_percentage(2, 3) == Decimal(
        "66.66666666666666666666666667"
    )


def _append(store, *, principal, stream_id, event_type, payload, command_id, event_time=None):
    revision = store.get_stream_head(stream_id)
    batch = build_atomic_event_batch(
        command_id=command_id,
        principal_ref=principal,
        stream_id=stream_id,
        expected_revision=revision,
        event_specs=((event_type, payload),),
        idempotency_key=command_id,
        causation_id=f"cause:{command_id}",
        correlation_id="corr:siege-east",
    )
    if event_time is not None:
        batch = batch.model_copy(update={
            "events": [batch.events[0].model_copy(update={"event_time": event_time})]
        }, deep=True)
    result = store.append_batch(batch)
    assert result.committed
    return store.get_event(result.committed_event_ids[0])


def _seed_garrison(store, *, members):
    organization_stream = f"gameplay:organization:{ORGANIZATION}"
    for index, member in enumerate(members):
        _append(
            store,
            principal="actor_gameplay.organization_domain",
            stream_id=organization_stream,
            event_type="gameplay.organization.membership_delegation_recorded@1",
            payload={
                "organization_ref": ORGANIZATION,
                "member_ref": member,
                "role_ref": ROLE,
                "provenance_ref": f"provenance:appointment-{index}@1",
                "source_revision_pin": index,
                "delegation_state": "active",
            },
            command_id=f"garrison:{index}",
        )
        _append(
            store,
            principal="authority:character:life-state:presence-admission",
            stream_id=f"gameplay:character:life:{member}",
            event_type="gameplay.character.life_state_changed",
            payload={"actor_ref": member, "from_state": "unknown", "to_state": "alive"},
            command_id=f"life-alive:{index}",
        )


def _seed_roster_only(store, *, members):
    organization_stream = f"gameplay:organization:{ORGANIZATION}"
    for index, member in enumerate(members):
        _append(
            store,
            principal="actor_gameplay.organization_domain",
            stream_id=organization_stream,
            event_type="gameplay.organization.membership_delegation_recorded@1",
            payload={
                "organization_ref": ORGANIZATION,
                "member_ref": member,
                "role_ref": ROLE,
                "provenance_ref": f"provenance:appointment-{index}@1",
                "source_revision_pin": index,
                "delegation_state": "active",
            },
            command_id=f"garrison:{index}",
        )


def _authority(store):
    definition = PoolDefinition(
        fact_type=MORALE_FACT,
        lower=Decimal("0"),
        upper=Decimal("100"),
        initial=Decimal("100"),
        aggregation_mode="distribution",
        refold_model_ref="morale_refold@1",
    )
    return MoraleRefoldAuthority(
        store=store,
        definitions={(ORGANIZATION, ROLE): definition},
    )


@pytest.mark.parametrize("value", [
    pytest.param(Decimal("NaN"), id="non-finite"),
    pytest.param(Decimal("101"), id="out-of-bounds"),
])
def test_morale_invalid_resolver_value_leaves_pool_uninitialized(value):
    store = GameplayEventStore()
    member = "character:defender-0"
    _seed_garrison(store, members=(member,))
    casualty = _append(
        store,
        principal="authority:character:life-state",
        stream_id=f"gameplay:character:life:{member}",
        event_type="gameplay.character.life_state_changed",
        payload={"actor_ref": member, "from_state": "alive", "to_state": "dead"},
        command_id="life-dead:invalid-morale-value",
    )
    definition = PoolDefinition(
        fact_type=MORALE_FACT,
        lower=Decimal("0"),
        upper=Decimal("100"),
        initial=Decimal("100"),
        aggregation_mode="distribution",
        refold_model_ref="morale_refold@1",
    )
    authority = MoraleRefoldAuthority(
        store=store,
        definitions={(ORGANIZATION, ROLE): definition},
        refold_resolver=lambda _living, _members: value,
    )

    result = authority.refold_after_casualty(death_event_id=casualty.event_id)

    assert not result.committed
    assert result.failure.error_code == "morale_refold_output_invalid"
    assert store.read_stream(MORALE_FACT) == []


def test_morale_refold_uses_historical_roster_and_life_states_at_death():
    store = GameplayEventStore()
    members = tuple(f"character:defender-{index}" for index in range(4))
    _seed_garrison(store, members=members)
    death = _append(
        store,
        principal="authority:character:life-state",
        stream_id=f"gameplay:character:life:{members[0]}",
        event_type="gameplay.character.life_state_changed",
        payload={"actor_ref": members[0], "from_state": "alive", "to_state": "dead"},
        command_id="life-dead:defender-0",
        event_time=42,
    )
    _append(
        store,
        principal="authority:character:life-state:presence-admission",
        stream_id=f"gameplay:character:life:{members[1]}",
        event_type="gameplay.character.life_state_changed",
        payload={"actor_ref": members[1], "from_state": "unknown", "to_state": "alive"},
        command_id="life-late:defender-1",
    )

    authority = _authority(store)
    assert authority.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:init",
        idempotency_key="morale:init",
    ).committed
    result = authority.refold_after_casualty(death_event_id=death.event_id)

    assert result.committed
    projection = authority.projection(MORALE_FACT)
    assert projection.value == Decimal("75")
    transaction = store.get_transaction(result.transaction_id)
    assert transaction is not None
    assert transaction.read_stream_revisions[
        f"gameplay:character:life:{members[1]}"
    ] == 2
    assert transaction.pinned_revisions[
        f"input:gameplay:character:life:{members[1]}"
    ] == 1
    adjusted = store.get_event(result.committed_event_ids[0])
    assert adjusted.event_time == 42

    _append(
        store,
        principal="actor_gameplay.organization_domain",
        stream_id=f"gameplay:organization:{ORGANIZATION}",
        event_type="gameplay.organization.membership_delegation_recorded@1",
        payload={
            "organization_ref": ORGANIZATION,
            "member_ref": members[1],
            "role_ref": ROLE,
            "provenance_ref": "provenance:revocation@1",
            "source_revision_pin": 4,
            "delegation_state": "revoked",
        },
        command_id="garrison:later-revocation",
    )
    retry = authority.refold_after_casualty(death_event_id=death.event_id)
    assert retry.committed
    assert retry.idempotency_status == "duplicate_replayed"
    assert retry.committed_event_ids == result.committed_event_ids


def _morale_state_digest(projection):
    payload = {
        "fact_type": projection.fact_type,
        "lower": str(projection.lower),
        "upper": str(projection.upper),
        "value": str(projection.value),
        "reservations": sorted(projection.reservations),
        "integrated_windows": sorted(projection.integrated_windows),
        "active_thresholds": sorted(projection.active_thresholds),
        "source_revision": projection.source_revision,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + sha256(encoded).hexdigest()


def test_morale_pool_rebuild_digest_matches_after_durable_reopen_without_checkpoint(tmp_path):
    database_path = tmp_path / "morale-pool-rebuild.db"
    store = DurableGameplayEventStore(database_path)
    members = tuple(f"character:durable-defender-{index}" for index in range(4))
    _seed_garrison(store, members=members)
    death = _append(
        store,
        principal="authority:character:life-state",
        stream_id=f"gameplay:character:life:{members[0]}",
        event_type="gameplay.character.life_state_changed",
        payload={"actor_ref": members[0], "from_state": "alive", "to_state": "dead"},
        command_id="life-dead:durable-morale",
    )
    authority = _authority(store)
    result = authority.refold_after_casualty(death_event_id=death.event_id)
    assert result.committed
    before = authority.projection(MORALE_FACT)
    assert before.value == Decimal("75")
    assert store.export_snapshot()["projection_checkpoints"] == []
    store.close()

    reopened = DurableGameplayEventStore(database_path)
    try:
        after = _authority(reopened).projection(MORALE_FACT)

        assert _morale_state_digest(after) == _morale_state_digest(before)
        assert after == before
        assert after.value == Decimal("75")
    finally:
        reopened.close()


def test_morale_pool_rebuild_digest_matches_after_removing_durable_checkpoint(tmp_path, monkeypatch):
    database_path = tmp_path / "morale-checkpoint-loss.db"
    members = tuple(f"character:checkpoint-loss-defender-{index}" for index in range(4))
    projector = PoolProjector()
    casualties = []
    with closing(DurableGameplayEventStore(database_path)) as store:
        _seed_garrison(store, members=members)
        authority = _authority(store)
        for member, tick in zip(members[:2], (41, 42), strict=True):
            death = _append(
                store,
                principal="authority:character:life-state",
                stream_id=f"gameplay:character:life:{member}",
                event_type="gameplay.character.life_state_changed",
                payload={"actor_ref": member, "from_state": "alive", "to_state": "dead"},
                command_id=f"life-dead:checkpoint-loss:{tick}",
                event_time=tick,
            )
            receipt = authority.refold_after_casualty(death_event_id=death.event_id)
            assert receipt.committed
            casualties.append((death.event_id, receipt))
            if tick == 41:
                checkpoint = projector.create_checkpoint(store.read_stream(MORALE_FACT))
                assert checkpoint.source_revision_vector == {MORALE_FACT: 2}
                store.save_projection_checkpoint(checkpoint)

    with closing(DurableGameplayEventStore(database_path)) as store:
        assert store.get_projection_checkpoint(checkpoint.checkpoint_id) == checkpoint
        snapshot = store.export_snapshot()
        events = store.read_stream(MORALE_FACT)
        tail = [event.event_id for event in events if event.global_sequence > checkpoint.last_global_sequence]
        assert tail == casualties[-1][1].committed_event_ids
        used_checkpoints = []
        original_rebuild = PoolProjector.rebuild

        def observe_rebuild(self, events, *, definitions=None, checkpoint=None):
            used_checkpoints.append(checkpoint)
            return original_rebuild(self, events, definitions=definitions, checkpoint=checkpoint)

        with monkeypatch.context() as patch:
            patch.setattr(PoolProjector, "rebuild", observe_rebuild)
            before = _authority(store).projection(MORALE_FACT)
        assert used_checkpoints == [checkpoint]
        assert before.value == Decimal("50")
        assert before.source_revision == 3
        state_digest = _morale_state_digest(before)

    # Simulate checkpoint loss in the test-owned archive without changing any events.
    with closing(sqlite3.connect(database_path)) as connection, connection:
        deleted = connection.execute("DELETE FROM checkpoints WHERE id = ?", (checkpoint.checkpoint_id,))
        assert deleted.rowcount == 1

    with closing(DurableGameplayEventStore(database_path)) as store:
        assert store.get_projection_checkpoint(checkpoint.checkpoint_id) is None
        expected_snapshot = snapshot | {"projection_checkpoints": []}
        assert store.export_snapshot() == expected_snapshot
        authority = _authority(store)
        rebuilt = authority.projection(MORALE_FACT)
        assert rebuilt == before
        assert _morale_state_digest(rebuilt) == state_digest
        for death_event_id, receipt in casualties:
            retry = authority.refold_after_casualty(death_event_id=death_event_id)
            assert retry == receipt.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert store.export_snapshot() == expected_snapshot


def test_morale_refold_with_missing_member_life_state_writes_nothing():
    store = GameplayEventStore()
    _seed_roster_only(store, members=("character:defender-0", "character:defender-1"))
    death = _append(
        store,
        principal="authority:character:life-state",
        stream_id="gameplay:character:life:character:defender-0",
        event_type="gameplay.character.life_state_changed",
        payload={"actor_ref": "character:defender-0", "from_state": "alive", "to_state": "dead"},
        command_id="life-dead:defender-0",
    )
    authority = _authority(store)
    assert authority.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:init",
        idempotency_key="morale:init",
    ).committed
    before = store.export_snapshot()

    result = authority.refold_after_casualty(death_event_id=death.event_id)

    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "morale_input_unknown"
    assert store.export_snapshot() == before


def test_first_valid_casualty_initializes_and_refolds_morale_from_the_configured_baseline():
    store = GameplayEventStore()
    member = "character:defender-1"
    _seed_garrison(store, members=(member,))
    death = _append(
        store,
        principal="authority:character:life-state",
        stream_id=f"gameplay:character:life:{member}",
        event_type="gameplay.character.life_state_changed",
        payload={"actor_ref": member, "from_state": "alive", "to_state": "dead"},
        command_id="life-death:first",
        event_time=42,
    )

    result = _authority(store).refold_after_casualty(death_event_id=death.event_id)

    assert result.committed
    assert _authority(store).projection(MORALE_FACT).value == Decimal("0")
    events = store.read_stream(MORALE_FACT)
    assert [event.event_type for event in events] == [
        "gameplay.pool.initialized",
        "gameplay.pool.adjusted",
    ]
    assert [event.event_time for event in events] == [42, 42]


def test_morale_refold_consumes_saved_pool_checkpoint_for_current_projection(monkeypatch):
    store = GameplayEventStore()
    members = tuple(f"character:checkpoint-defender-{index}" for index in range(2))
    _seed_garrison(store, members=members)
    authority = _authority(store)

    first_death = _append(
        store,
        principal="authority:character:life-state",
        stream_id=f"gameplay:character:life:{members[0]}",
        event_type="gameplay.character.life_state_changed",
        payload={"actor_ref": members[0], "from_state": "alive", "to_state": "dead"},
        command_id="life-dead:checkpoint-0",
        event_time=10,
    )
    assert authority.refold_after_casualty(death_event_id=first_death.event_id).committed

    events = store.read_stream(MORALE_FACT)
    definition = PoolDefinition(
        fact_type=MORALE_FACT,
        lower=Decimal("0"),
        upper=Decimal("100"),
        initial=Decimal("100"),
        aggregation_mode="distribution",
        refold_model_ref="morale_refold@1",
    )
    checkpoint = PoolProjector().create_checkpoint(
        events, definitions={MORALE_FACT: definition},
    )
    store.save_projection_checkpoint(checkpoint)

    second_death = _append(
        store,
        principal="authority:character:life-state",
        stream_id=f"gameplay:character:life:{members[1]}",
        event_type="gameplay.character.life_state_changed",
        payload={"actor_ref": members[1], "from_state": "alive", "to_state": "dead"},
        command_id="life-dead:checkpoint-1",
        event_time=20,
    )

    observed = []
    original = PoolProjector.rebuild

    def observe(self, events, *, definitions=None, checkpoint=None):
        observed.append(checkpoint)
        return original(self, events, definitions=definitions, checkpoint=checkpoint)

    monkeypatch.setattr(PoolProjector, "rebuild", observe)
    result = authority.refold_after_casualty(death_event_id=second_death.event_id)

    assert result.committed
    assert observed[0] == checkpoint
    assert authority.projection(MORALE_FACT).value == Decimal("0")


def test_morale_duplicate_rejects_incomplete_committed_event_receipt():
    store = GameplayEventStore()
    member = "character:defender-1"
    _seed_garrison(store, members=(member,))
    death = _append(
        store,
        principal="authority:character:life-state",
        stream_id=f"gameplay:character:life:{member}",
        event_type="gameplay.character.life_state_changed",
        payload={"actor_ref": member, "from_state": "alive", "to_state": "dead"},
        command_id="life-death:duplicate-integrity",
    )
    authority = _authority(store)
    first = authority.refold_after_casualty(death_event_id=death.event_id)
    assert first.committed
    idempotency_key = f"morale-refold:{death.event_id}"
    result_key = ("actor_gameplay.morale_domain", idempotency_key)
    store._idempotency_results[result_key] = first.model_copy(
        update={"committed_event_ids": []}, deep=True
    )
    transaction_count = len(store.read_transactions())
    event_count = len(store.read_events())

    retry = authority.refold_after_casualty(death_event_id=death.event_id)

    assert not retry.committed
    assert retry.failure is not None
    assert retry.failure.error_code == "morale_replay_event_count_mismatch"
    assert len(store.read_transactions()) == transaction_count
    assert len(store.read_events()) == event_count
