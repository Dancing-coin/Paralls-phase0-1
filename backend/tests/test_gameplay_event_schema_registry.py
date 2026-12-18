from __future__ import annotations

import sqlite3

import pytest

from app.gameplay.event_schema_registry import (
    EventSchemaRegistration,
    EventSchemaRegistry,
    EventSchemaRegistryError,
    create_stormnight_event_schema_registry,
    gameplay_schema_event_types,
    require_event_schema_ref,
    resolve_event_schema_ref,
)
from app.gameplay.ownership_event_schema import OWNERSHIP_EVENT_TYPES
from app.models.fact_type import FACT_TYPE_REGISTRY, FactTypeRegistry
from app.gameplay.event_store import (
    DurableGameplayEventStore,
    GameplayEventStore,
    GameplayEventStoreSnapshotError,
)

from test_gameplay_event_store_contract import _batch, _event, _outbox


def test_optional_registry_rejects_unregistered_event_without_mutation() -> None:
    registry = EventSchemaRegistry()
    store = GameplayEventStore(event_schema_registry=registry)
    result = store.append_batch(_batch(events=[_event("evt:registry", stream_id="stream:registry")], outbox_entries=[_outbox("evt:registry")], expected={"stream:registry": 0}))
    assert not result.committed
    assert result.failure is not None and result.failure.error_code == "event_schema_unregistered"
    assert store.read_events() == []


def test_registered_event_version_commits_while_default_store_remains_compatible() -> None:
    registry = EventSchemaRegistry()
    registry.register(EventSchemaRegistration("gameplay.session_reserved", 1, "sha256:fixture-v1"))
    guarded = GameplayEventStore(event_schema_registry=registry)
    assert guarded.append_batch(_batch(events=[_event("evt:registered", stream_id="stream:registered")], outbox_entries=[_outbox("evt:registered")], expected={"stream:registered": 0})).committed
    assert GameplayEventStore().append_batch(_batch(events=[_event("evt:default", stream_id="stream:default")], outbox_entries=[_outbox("evt:default")], expected={"stream:default": 0})).committed


def test_schema_registration_identity_is_immutable_and_snapshot_round_trips() -> None:
    registry = EventSchemaRegistry()
    registration = EventSchemaRegistration("gameplay.session_reserved", 1, "sha256:fixture-v1")
    registry.register(registration)

    with pytest.raises(EventSchemaRegistryError, match="event_schema_registration_duplicate"):
        registry.register(registration)
    with pytest.raises(EventSchemaRegistryError, match="event_schema_digest_conflict"):
        registry.register(EventSchemaRegistration("gameplay.session_reserved", 1, "sha256:changed"))

    restored = EventSchemaRegistry.from_snapshot(registry.export_snapshot())
    assert restored.get("gameplay.session_reserved", 1) == registration


def test_stormnight_case_schema_bundle_is_registered() -> None:
    registry = create_stormnight_event_schema_registry()
    for event_type in (
        "gameplay.p5.mystery.case_opened@1",
        "gameplay.p5.mystery.statement_recorded@1",
        "gameplay.p5.mystery.accusation_submitted@1",
        "gameplay.p5.mystery.case_outcome_resolved@1",
    ):
        registry.require(event_type, 1)


def test_ownership_event_schemas_are_registered_in_production_factory() -> None:
    registry = create_stormnight_event_schema_registry()

    for event_type in OWNERSHIP_EVENT_TYPES:
        registry.require(event_type, 1)
        fact_type = FACT_TYPE_REGISTRY.from_event_type(event_type)
        assert fact_type is not None
        assert FACT_TYPE_REGISTRY.domain_for(fact_type) == "ownership"


def test_platform_package_migration_schema_is_registered_outside_gameplay_discovery() -> None:
    registry = create_stormnight_event_schema_registry()

    registration = registry.get("pack.migrated", 1)
    assert registration is not None
    assert registration.schema_digest == "sha256:platform:pack-migrated:v1"
    assert "pack.migrated" not in gameplay_schema_event_types()


def test_stormnight_case_schema_bundle_includes_pool_write_events() -> None:
    registry = create_stormnight_event_schema_registry()

    for event_type in (
        "gameplay.pool.initialized",
        "gameplay.pool.adjusted",
        "gameplay.pool.reserved",
        "gameplay.pool.released",
        "gameplay.pool.consumed",
        "gameplay.pool.bound_changed",
        "gameplay.pool.threshold_crossed",
    ):
        registry.require(event_type, 1)


def test_stormnight_explicit_world_death_confirmation_schemas_are_registered() -> None:
    registry = create_stormnight_event_schema_registry()
    for event_type in (
        "gameplay.conflict.world_death_commit_confirmed",
        "gameplay.conflict.world_death_commit_rejected",
    ):
        registry.require(event_type, 1)


def test_machine_event_schemas_are_registered_and_visible_to_fact_type_registry() -> None:
    registry = create_stormnight_event_schema_registry()
    fact_type_registry = FactTypeRegistry()
    event_types = (
        "gameplay.machine.transitioned",
        "gameplay.machine.pending",
        "gameplay.machine.locked",
    )

    assert resolve_event_schema_ref("machine@v1") == tuple((event_type, 1) for event_type in event_types)
    assert registry.get("gameplay.machine.transitioned", 1).schema_digest == (
        "sha256:facility:machine-transitioned:v1"
    )
    assert registry.get("gameplay.machine.transitioned", 2).schema_digest == (
        "sha256:machine:transitioned:v2-state-fields"
    )
    assert resolve_event_schema_ref("gameplay.machine.transitioned@1") == (
        ("gameplay.machine.transitioned", 1),
    )
    assert resolve_event_schema_ref("gameplay.machine.transitioned@2") == (
        ("gameplay.machine.transitioned", 2),
    )
    for event_type in event_types:
        registry.require(event_type, 1)
        assert event_type in gameplay_schema_event_types()
        fact_type = fact_type_registry.from_event_type(event_type)
        assert fact_type is not None
        assert fact_type_registry.domain_for(fact_type) == "machine"


def test_machine_transition_v1_and_v2_survive_durable_reopen(tmp_path) -> None:
    path = tmp_path / "machine-event-versions.sqlite"
    registry = create_stormnight_event_schema_registry()
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    stream_id = "gameplay:machine:gate-east"
    versioned_events = (
        (1, "tx:machine:v1", "evt:machine:v1", {"from": "secured", "to": "damaged"}),
        (2, "tx:machine:v2", "evt:machine:v2", {"from_state": "damaged", "to_state": "broken"}),
    )

    for revision, (schema_version, transaction_id, event_id, payload) in enumerate(versioned_events):
        event = _event(
            event_id,
            stream_id=stream_id,
            tx=transaction_id,
            command_id=f"cmd:machine:v{schema_version}",
        )
        event["event_type"] = "gameplay.machine.transitioned"
        event["schema_version"] = schema_version
        event["stream_revision"] = revision
        event["payload"] = payload
        result = store.append_batch(_batch(
            tx=transaction_id,
            command_id=f"cmd:machine:v{schema_version}",
            key=f"key:machine:v{schema_version}",
            events=[event],
            outbox_entries=[_outbox(event_id, tx=transaction_id)],
            expected={stream_id: revision},
        ))
        assert result.committed, result.failure

    store.close()

    reopened = DurableGameplayEventStore(path, event_schema_registry=registry)
    events = reopened.read_stream(stream_id)
    assert [(event.schema_version, event.payload) for event in events] == [
        (1, {"from": "secured", "to": "damaged"}),
        (2, {"from_state": "damaged", "to_state": "broken"}),
    ]
    reopened.close()


def test_place_fact_type_schema_reference_resolves_registered_place_events() -> None:
    registry = create_stormnight_event_schema_registry()

    require_event_schema_ref(registry, "place@v1")

    for event_type in (
        "gameplay.presence.place_passability_changed",
        "gameplay.presence.place_passability_confirmed",
    ):
        assert registry.get(event_type, 1) is not None


def test_event_schema_reference_resolves_exact_event_type_and_version_keys() -> None:
    assert resolve_event_schema_ref("place@v1") == (
        ("gameplay.presence.place_passability_changed", 1),
        ("gameplay.presence.place_passability_confirmed", 1),
    )
    assert resolve_event_schema_ref("gameplay.information.knowledge_updated@1") == (
        ("gameplay.information.knowledge_updated@1", 1),
    )


def test_event_schema_reference_rejects_unknown_aliases() -> None:
    with pytest.raises(EventSchemaRegistryError, match="event_schema_unregistered"):
        resolve_event_schema_ref("gameplay.presence.place_passability_changed")


def test_durable_snapshot_restores_opt_in_write_gate(tmp_path) -> None:
    path = tmp_path / "guarded-store.json"
    registry = EventSchemaRegistry()
    registry.register(EventSchemaRegistration("gameplay.session_reserved", 1, "sha256:fixture-v1"))
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    assert store.append_batch(
        _batch(
            events=[_event("evt:guarded", stream_id="stream:guarded")],
            outbox_entries=[_outbox("evt:guarded")],
            expected={"stream:guarded": 0},
        )
    ).committed

    restored = DurableGameplayEventStore(path)
    unregistered_event = _event(
        "evt:unregistered",
        stream_id="stream:unregistered",
        tx="tx:unregistered",
        command_id="cmd:unregistered",
    )
    unregistered_event["schema_version"] = 2
    rejected = restored.append_batch(
        _batch(
            tx="tx:unregistered",
            command_id="cmd:unregistered",
            key="key:unregistered",
            digest="digest:unregistered",
            events=[unregistered_event],
            outbox_entries=[_outbox("evt:unregistered", tx="tx:unregistered")],
            expected={"stream:unregistered": 0},
        )
    )
    assert not rejected.committed
    assert rejected.failure is not None and rejected.failure.error_code == "event_schema_unregistered"


def _registry_batch(suffix: str, *, schema_version: int = 1):
    tx = f"tx:registry:{suffix}"
    command = f"cmd:registry:{suffix}"
    stream = f"stream:registry:{suffix}"
    event = _event(f"evt:registry:{suffix}", stream_id=stream, tx=tx, command_id=command)
    event["schema_version"] = schema_version
    return _batch(
        tx=tx,
        command_id=command,
        key=f"key:registry:{suffix}",
        digest=f"digest:registry:{suffix}",
        events=[event],
        outbox_entries=[_outbox(event["event_id"], tx=tx)],
        expected={stream: 0},
    )


def test_durable_writes_reuse_unchanged_registry_serialization(tmp_path, monkeypatch) -> None:
    registry = EventSchemaRegistry()
    registry.register(EventSchemaRegistration("gameplay.session_reserved", 1, "sha256:fixture-v1"))
    store = DurableGameplayEventStore(tmp_path / "registry-reuse.db", event_schema_registry=registry)
    exports = []
    export_snapshot = registry.export_snapshot

    def export():
        value = export_snapshot()
        exports.append(value)
        return value

    monkeypatch.setattr(registry, "export_snapshot", export)
    try:
        for suffix in ("first", "second", "third"):
            assert store.append_batch(_registry_batch(suffix)).committed
        assert exports == []
        reopened = DurableGameplayEventStore(store._snapshot_path)
        try:
            assert [event.event_id for event in reopened.read_events()] == [
                "evt:registry:first", "evt:registry:second", "evt:registry:third",
            ]
            assert reopened.export_snapshot()["event_schema_registry"] == {
                "registry_schema_version": 1,
                "registrations": [{"event_type": "gameplay.session_reserved", "schema_version": 1,
                                   "schema_digest": "sha256:fixture-v1"}],
            }
        finally:
            reopened.close()
    finally:
        store.close()


def test_durable_registry_rebuilds_only_after_successful_registration(tmp_path, monkeypatch) -> None:
    registry = EventSchemaRegistry()
    v1 = EventSchemaRegistration("gameplay.session_reserved", 1, "sha256:fixture-v1")
    registry.register(v1)
    store = DurableGameplayEventStore(tmp_path / "registry-change.db", event_schema_registry=registry)
    exports = []
    export_snapshot = registry.export_snapshot

    def export():
        value = export_snapshot()
        exports.append(value)
        return value

    monkeypatch.setattr(registry, "export_snapshot", export)
    try:
        with pytest.raises(EventSchemaRegistryError, match="event_schema_registration_duplicate"):
            registry.register(v1)
        with pytest.raises(EventSchemaRegistryError, match="event_schema_digest_conflict"):
            registry.register(EventSchemaRegistration("gameplay.session_reserved", 1, "sha256:conflict"))
        assert store.append_batch(_registry_batch("unchanged")).committed
        assert exports == []
        registry.register(EventSchemaRegistration("gameplay.session_reserved", 2, "sha256:fixture-v2"))
        assert store.append_batch(_registry_batch("changed", schema_version=2)).committed
        assert store.append_batch(_registry_batch("changed-again", schema_version=2)).committed
        assert len(exports) == 1
        # 对外导出的可变副本不能污染后续持久化身份。
        snapshot = export_snapshot()
        snapshot["registrations"][0]["schema_digest"] = "sha256:tampered"
        assert store.append_batch(_registry_batch("isolated", schema_version=2)).committed
        assert len(exports) == 1
        reopened = DurableGameplayEventStore(store._snapshot_path)
        try:
            assert reopened.export_snapshot()["event_schema_registry"] == {
                "registry_schema_version": 1,
                "registrations": [
                    {"event_type": "gameplay.session_reserved", "schema_version": 1,
                     "schema_digest": "sha256:fixture-v1"},
                    {"event_type": "gameplay.session_reserved", "schema_version": 2,
                     "schema_digest": "sha256:fixture-v2"},
                ],
            }
        finally:
            reopened.close()
    finally:
        store.close()


def test_registry_change_survives_group_rollback_and_retry(tmp_path) -> None:
    path = tmp_path / "registry-group-rollback.db"
    registry = EventSchemaRegistry()
    registry.register(EventSchemaRegistration("gameplay.session_reserved", 1, "sha256:fixture-v1"))
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    try:
        with pytest.raises(RuntimeError, match="interrupt registry group"):
            with store.group_commit():
                assert store.append_batch(_registry_batch("first")).committed
                registry.register(EventSchemaRegistration("gameplay.session_reserved", 2, "sha256:fixture-v2"))
                assert store.append_batch(_registry_batch("second", schema_version=2)).committed
                raise RuntimeError("interrupt registry group")
        reopened = DurableGameplayEventStore(path)
        try:
            assert reopened.read_events() == []
            rejected = reopened.append_batch(_registry_batch("second", schema_version=2))
            assert rejected.failure.error_code == "event_schema_unregistered"
        finally:
            reopened.close()
        with store.group_commit():
            assert store.append_batch(_registry_batch("second", schema_version=2)).committed
            assert store.append_batch(_registry_batch("third", schema_version=2)).committed
        store.close()
        reopened = DurableGameplayEventStore(path)
        try:
            assert [event.event_id for event in reopened.read_events()] == [
                "evt:registry:second", "evt:registry:third",
            ]
            assert reopened.append_batch(_registry_batch("second", schema_version=2)).idempotency_status == "duplicate_replayed"
            assert reopened.export_snapshot()["event_schema_registry"]["registrations"][1] == {
                "event_type": "gameplay.session_reserved", "schema_version": 2,
                "schema_digest": "sha256:fixture-v2",
            }
        finally:
            reopened.close()
    finally:
        store.close()


def test_registry_change_retries_after_later_sql_write_failure(tmp_path) -> None:
    path = tmp_path / "registry-sql-rollback.db"
    registry = EventSchemaRegistry()
    registry.register(EventSchemaRegistration("gameplay.session_reserved", 1, "sha256:fixture-v1"))
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    try:
        registry.register(EventSchemaRegistration("gameplay.session_reserved", 2, "sha256:fixture-v2"))
        batch = _registry_batch("retry", schema_version=2)
        with sqlite3.connect(path) as connection:
            connection.execute("CREATE TRIGGER reject_outbox BEFORE INSERT ON outbox BEGIN SELECT RAISE(ABORT, 'injected'); END")
        assert store.append_batch(batch).failure.error_code == "durable_persistence_failed"
        reopened = DurableGameplayEventStore(path)
        try:
            assert reopened.read_events() == []
            assert reopened.append_batch(batch).failure.error_code == "event_schema_unregistered"
        finally:
            reopened.close()
        with sqlite3.connect(path) as connection:
            connection.execute("DROP TRIGGER reject_outbox")
        assert store.append_batch(batch).committed
        reopened = DurableGameplayEventStore(path)
        try:
            assert reopened.append_batch(batch).idempotency_status == "duplicate_replayed"
            assert reopened.export_snapshot()["event_schema_registry"]["registrations"][1] == {
                "event_type": "gameplay.session_reserved", "schema_version": 2,
                "schema_digest": "sha256:fixture-v2",
            }
        finally:
            reopened.close()
    finally:
        store.close()


def test_registration_during_snapshot_export_is_not_cached_as_current(tmp_path, monkeypatch) -> None:
    registry = EventSchemaRegistry()
    registry.register(EventSchemaRegistration("gameplay.session_reserved", 1, "sha256:fixture-v1"))
    export_snapshot = registry.export_snapshot

    def register_after_export():
        value = export_snapshot()
        registry.register(EventSchemaRegistration("gameplay.session_reserved", 2, "sha256:fixture-v2"))
        monkeypatch.setattr(registry, "export_snapshot", export_snapshot)
        return value

    monkeypatch.setattr(registry, "export_snapshot", register_after_export)
    path = tmp_path / "registry-export-change.db"
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    try:
        assert store.append_batch(_registry_batch("changed", schema_version=2)).committed
        reopened = DurableGameplayEventStore(path)
        try:
            assert reopened.append_batch(_registry_batch("next", schema_version=2)).committed
        finally:
            reopened.close()
    finally:
        store.close()


def test_durable_store_reopens_with_strictly_additive_schema_registry(tmp_path) -> None:
    path = tmp_path / "registry-additive-reopen.db"
    old_registry = EventSchemaRegistry()
    old_registry.register(EventSchemaRegistration(
        "gameplay.session_reserved", 1, "sha256:fixture-v1",
    ))
    store = DurableGameplayEventStore(path, event_schema_registry=old_registry)
    assert store.append_batch(_registry_batch("additive-old")).committed
    store.close()

    extended_registry = EventSchemaRegistry.from_snapshot(old_registry.export_snapshot())
    extended_registry.register(EventSchemaRegistration(
        "gameplay.session_reserved", 2, "sha256:fixture-v2",
    ))
    reopened = DurableGameplayEventStore(path, event_schema_registry=extended_registry)
    try:
        assert [event.event_id for event in reopened.read_events()] == ["evt:registry:additive-old"]
        assert reopened.append_batch(_registry_batch("additive-new", schema_version=2)).committed
    finally:
        reopened.close()

    verified = DurableGameplayEventStore(path, event_schema_registry=extended_registry)
    try:
        assert [event.schema_version for event in verified.read_events()] == [1, 2]
        assert len(verified.export_snapshot()["event_schema_registry"]["registrations"]) == 2
    finally:
        verified.close()


def test_durable_store_rejects_changed_digest_in_saved_schema_registry(tmp_path) -> None:
    path = tmp_path / "registry-changed-digest.db"
    old_registry = EventSchemaRegistry()
    old_registry.register(EventSchemaRegistration(
        "gameplay.session_reserved", 1, "sha256:fixture-v1",
    ))
    store = DurableGameplayEventStore(path, event_schema_registry=old_registry)
    assert store.append_batch(_registry_batch("immutable-old")).committed
    store.close()

    incompatible_registry = EventSchemaRegistry()
    incompatible_registry.register(EventSchemaRegistration(
        "gameplay.session_reserved", 1, "sha256:changed-v1",
    ))
    with pytest.raises(GameplayEventStoreSnapshotError, match="gameplay_snapshot_event_schema_registry_mismatch"):
        DurableGameplayEventStore(path, event_schema_registry=incompatible_registry)


def test_durable_store_rejects_removed_registration_from_saved_schema_registry(tmp_path) -> None:
    path = tmp_path / "registry-removed-entry.db"
    old_registry = EventSchemaRegistry()
    old_registry.register(EventSchemaRegistration(
        "gameplay.session_reserved", 1, "sha256:fixture-v1",
    ))
    store = DurableGameplayEventStore(path, event_schema_registry=old_registry)
    assert store.append_batch(_registry_batch("removed-entry-old")).committed
    store.close()

    with pytest.raises(GameplayEventStoreSnapshotError, match="gameplay_snapshot_event_schema_registry_mismatch"):
        DurableGameplayEventStore(path, event_schema_registry=EventSchemaRegistry())


def test_snapshot_reopens_with_strictly_additive_schema_registry() -> None:
    old_registry = EventSchemaRegistry()
    old_registry.register(EventSchemaRegistration(
        "gameplay.session_reserved", 1, "sha256:fixture-v1",
    ))
    store = GameplayEventStore(event_schema_registry=old_registry)
    assert store.append_batch(_registry_batch("snapshot-additive-old")).committed
    snapshot = store.export_snapshot()

    extended_registry = EventSchemaRegistry.from_snapshot(old_registry.export_snapshot())
    extended_registry.register(EventSchemaRegistration(
        "gameplay.session_reserved", 2, "sha256:fixture-v2",
    ))
    restored = GameplayEventStore.from_snapshot(snapshot, event_schema_registry=extended_registry)

    assert [event.schema_version for event in restored.read_events()] == [1]
    assert restored.append_batch(_registry_batch("snapshot-additive-new", schema_version=2)).committed
