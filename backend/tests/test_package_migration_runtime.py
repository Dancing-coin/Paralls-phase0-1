from __future__ import annotations

import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry, require_event_schema_ref
from app.gameplay.event_store import (
    DurableGameplayEventStore, GameplayEventStore, encode_durable_json,
)
from app.gameplay.fact_type_registry import FactTypeRegistry
from app.gameplay.package_migration_runtime import (
    PackageArchive,
    PackageMigrationAuthority,
    PackageMigrationError,
    PackageRef,
    load_package_archive,
    load_deployment_package_archive,
    resolve_package_set_at,
)
from app.gameplay.rule_pack_validator import LoadedPack, load_pack


FACILITY_PACK = Path(__file__).resolve().parents[2] / "packs/county_siege_facility"


def _pack(pack_id: str, version: str, content_hash: str | None = None) -> LoadedPack:
    return LoadedPack(
        pack_id=pack_id,
        version=version,
        content_hash=content_hash or f"sha256:{pack_id}:{version}",
        registry=FactTypeRegistry({}, {}, {}),
        legacy_rule={},
    )


def _archive(packages: list[LoadedPack]) -> PackageArchive:
    return PackageArchive(
        packages,
        expected_content_hashes={
            PackageRef(package.pack_id, package.version): package.content_hash
            for package in packages
        },
    )


def _authority(archive: PackageArchive) -> tuple[GameplayEventStore, PackageMigrationAuthority]:
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    return store, PackageMigrationAuthority(store, archive, "world:test")


def test_package_archive_resolves_immutable_package_identity() -> None:
    pack = _pack("rules", "1")
    archive = _archive([pack])

    assert archive.resolve(PackageRef("rules", "1")) is pack


def test_package_archive_rejects_conflicting_hash_for_same_identity() -> None:
    with pytest.raises(PackageMigrationError, match="package_archive_hash_conflict"):
        PackageArchive(
            [_pack("rules", "1", "sha256:first"), _pack("rules", "1", "sha256:second")],
            expected_content_hashes={PackageRef("rules", "1"): "sha256:first"},
        )


def test_package_archive_rejects_content_hash_changed_from_archive_pin() -> None:
    ref = PackageRef("rules", "1")
    with pytest.raises(PackageMigrationError, match="package_archive_content_hash_mismatch"):
        PackageArchive(
            [_pack("rules", "1", "sha256:changed")],
            expected_content_hashes={ref: "sha256:original"},
        )


def test_package_archive_bootstrap_loads_directory_against_trusted_hash_pin() -> None:
    ref = PackageRef("county_siege_facility", "1.0.0")
    trusted_hash = load_pack(FACILITY_PACK, handlers={}).content_hash

    archive = load_package_archive(
        {ref: FACILITY_PACK}, {ref: trusted_hash}, handlers={},
    )

    assert archive.resolve(ref).content_hash == trusted_hash


def test_ownership_bond_schema_v2_archive_cutover_preserves_v1_history() -> None:
    pack_root = FACILITY_PACK.parent
    legacy_ref = PackageRef("ownership_bonds", "1.0.0")
    migrated_ref = PackageRef("ownership_bonds", "2.0.0")
    legacy_directory = pack_root / "ownership_bonds"
    migrated_directory = pack_root / "ownership_bonds_2_0_0"
    owner_domains = {"Ownership": "ownership"}

    legacy = load_pack(legacy_directory, handlers={}, owner_domains=owner_domains)
    migrated = load_pack(migrated_directory, handlers={}, owner_domains=owner_domains)
    legacy_fact = legacy.registry.facts["fact:ownership:*:bonds"]
    migrated_fact = migrated.registry.facts["fact:ownership:*:bonds"]

    assert legacy_fact.invariant_refs == ()
    assert migrated_fact.invariant_refs == (
        "B1", "B2", "B3", "B4", "B5", "B6", "B7",
        "inv_transfer_needs_authority", "inv_distinct_rights_coexist",
    )

    archive = load_package_archive(
        {legacy_ref: legacy_directory, migrated_ref: migrated_directory},
        {legacy_ref: legacy.content_hash, migrated_ref: migrated.content_hash},
        handlers={},
        owner_domains=owner_domains,
    )
    store, authority = _authority(archive)
    result = authority.migrate(
        command_id="migrate-ownership-bond-schema-v2",
        idempotency_key="idem:migrate-ownership-bond-schema-v2",
        expected_revision=0,
        from_packages=[legacy_ref],
        to_packages=[migrated_ref],
        migration_ref="migration:ownership-bonds-schema-v2",
        affected_fact_types=["fact:ownership:*:bonds"],
    )

    assert result.committed
    before_cutover = resolve_package_set_at(
        store.read_stream("platform:rule-packs:world:test"), archive, 0,
    )
    after_cutover = resolve_package_set_at(
        store.read_stream("platform:rule-packs:world:test"), archive, result.global_sequence_range[1],
    )

    assert tuple((pack.pack_id, pack.version, pack.content_hash) for pack in before_cutover) == (
        (legacy.pack_id, legacy.version, legacy.content_hash),
    )
    assert tuple((pack.pack_id, pack.version, pack.content_hash) for pack in after_cutover) == (
        (migrated.pack_id, migrated.version, migrated.content_hash),
    )


def test_information_schema_v2_package_set_cutover_preserves_v1_archive() -> None:
    from app.gameplay.m6_5_siege_runtime import M6_5_RESOLVER_HANDLERS

    pack_root = FACILITY_PACK.parent
    old_reference_data = PackageRef("reference_data", "1.0.0")
    old_information = PackageRef("county_siege_information", "2.0.0")
    new_reference_data = PackageRef("reference_data", "2.0.0")
    new_information = PackageRef("county_siege_information", "2.1.0")
    directories = {
        old_reference_data: pack_root / "reference_data",
        old_information: pack_root / "county_siege_information_2_0_0",
        new_reference_data: pack_root / "reference_data_2_0_0",
        new_information: pack_root / "county_siege_information_2_1_0",
    }
    parent_directories = {
        (ref.pack_id, ref.pack_version): directory
        for ref, directory in directories.items()
    }
    owner_domains = {"Information": "information"}
    command_fact_outputs = {
        "information.publish_siege_report": {"fact:information:siege:report"},
        "information.update_knowledge": {"fact:information:siege:report_knowledge"},
    }
    packages = {
        ref: load_pack(
            directory,
            handlers=M6_5_RESOLVER_HANDLERS,
            parent_packs=parent_directories,
            owner_domains=owner_domains,
            command_fact_outputs=command_fact_outputs,
        )
        for ref, directory in directories.items()
    }
    archive = load_package_archive(
        directories,
        {ref: package.content_hash for ref, package in packages.items()},
        handlers=M6_5_RESOLVER_HANDLERS,
        owner_domains=owner_domains,
        command_fact_outputs=command_fact_outputs,
    )
    store, authority = _authority(archive)
    old_set = [old_reference_data, old_information]
    new_set = [new_reference_data, new_information]
    result = authority.migrate(
        command_id="migrate-information-schema-v2",
        idempotency_key="idem:migrate-information-schema-v2",
        expected_revision=0,
        from_packages=old_set,
        to_packages=new_set,
        migration_ref="migration:information-schema-v2",
        affected_fact_types=[
            "fact:information:*:dataset_status",
            "fact:information:siege:report",
            "fact:information:siege:report_knowledge",
        ],
    )

    assert result.committed
    events = store.read_stream("platform:rule-packs:world:test")
    before_cutover = resolve_package_set_at(events, archive, 0)
    after_cutover = resolve_package_set_at(events, archive, result.global_sequence_range[1])
    assert {(pack.pack_id, pack.version) for pack in before_cutover} == {
        ("reference_data", "1.0.0"), ("county_siege_information", "2.0.0"),
    }
    assert {(pack.pack_id, pack.version) for pack in after_cutover} == {
        ("reference_data", "2.0.0"), ("county_siege_information", "2.1.0"),
    }
    facts = {fact.fact_type_id: fact for pack in after_cutover for fact in pack.registry.facts.values()}
    assert facts["fact:information:*:dataset_status"].invariant_refs == (
        "M1", "M2", "M3", "M4", "M5", "information.dataset_lifecycle@1",
    )
    assert facts["fact:information:siege:report"].invariant_refs == (
        "M1", "M2", "M3", "M4", "M5", "information.report_source_pinned@1",
    )
    assert facts["fact:information:siege:report_knowledge"].invariant_refs == (
        "M1", "M2", "M3", "M4", "M5", "information.knowledge_after_delivery@1",
    )


def test_package_archive_bootstrap_requires_a_trusted_hash_for_every_directory() -> None:
    ref = PackageRef("county_siege_facility", "1.0.0")

    with pytest.raises(PackageMigrationError, match="package_archive_content_hash_mismatch"):
        load_package_archive({ref: FACILITY_PACK}, {}, handlers={})


def test_deployment_manifest_bootstrap_resolves_canonical_identity_keys() -> None:
    identity = "county_siege_facility@1.0.0"
    trusted_hash = load_pack(FACILITY_PACK, handlers={}).content_hash

    archive = load_deployment_package_archive(
        {identity: "packs/county_siege_facility"},
        {identity: trusted_hash},
        base_directory=FACILITY_PACK.parents[1],
        handlers={},
    )

    assert archive.resolve(PackageRef("county_siege_facility", "1.0.0")).content_hash == trusted_hash


def test_deployment_manifest_rejects_partial_identity_sets() -> None:
    with pytest.raises(PackageMigrationError, match="package_deployment_manifest_mismatch"):
        load_deployment_package_archive(
            {"county_siege_facility@1.0.0": "packs/county_siege_facility"},
            {},
            base_directory=FACILITY_PACK.parents[1],
            handlers={},
        )


def test_package_archive_bootstrap_rejects_directory_content_changed_after_pin(tmp_path) -> None:
    ref = PackageRef("county_siege_facility", "1.0.0")
    trusted_hash = load_pack(FACILITY_PACK, handlers={}).content_hash
    changed_pack = tmp_path / "facility"
    shutil.copytree(FACILITY_PACK, changed_pack)
    content = changed_pack / "pool_defs/gate_integrity.yaml"
    content.write_text(
        content.read_text(encoding="utf-8").replace('initial: "100"', 'initial: "99"'),
        encoding="utf-8",
    )

    with pytest.raises(PackageMigrationError, match="package_archive_content_hash_mismatch"):
        load_package_archive({ref: changed_pack}, {ref: trusted_hash}, handlers={})


def test_package_archive_bootstrap_resolves_and_pins_parent_overlay(tmp_path) -> None:
    parent_ref = PackageRef("county_siege_facility", "1.0.0")
    child_ref = PackageRef("facility_overlay", "2.0.0")
    child = tmp_path / "overlay"
    child.mkdir()
    (child / "pack.yaml").write_text(
        'pack_id: "facility_overlay"\n'
        'pack_version: "2.0.0"\n'
        'schema_version: 1\n'
        'parent_pack: {pack_id: "county_siege_facility", pack_version: "1.0.0"}\n',
        encoding="utf-8",
    )
    expected_hashes = {
        parent_ref: load_pack(FACILITY_PACK, handlers={}).content_hash,
        child_ref: load_pack(
            child,
            handlers={},
            parent_packs={(parent_ref.pack_id, parent_ref.pack_version): FACILITY_PACK},
        ).content_hash,
    }

    archive = load_package_archive(
        {parent_ref: FACILITY_PACK, child_ref: child}, expected_hashes, handlers={},
    )

    loaded_child = archive.resolve(child_ref)
    assert [pin.pack_id for pin in loaded_child.resolved_packs] == [
        "county_siege_facility", "facility_overlay",
    ]
    assert archive.resolve(parent_ref).content_hash == expected_hashes[parent_ref]


def test_replay_without_migrations_uses_initial_package_set() -> None:
    initial = _pack("rules", "1")
    archive = _archive([initial])

    assert resolve_package_set_at([], archive, 0, initial_packages=[PackageRef("rules", "1")]) == (initial,)


def test_replay_without_migrations_requires_an_initial_package_set() -> None:
    with pytest.raises(PackageMigrationError, match="package_migration_initial_set_required"):
        resolve_package_set_at([], _archive([]), 0)


def test_replay_uses_from_before_and_to_at_or_after_migration_sequence() -> None:
    old = _pack("rules", "1")
    new = _pack("rules", "2")
    archive = _archive([old, new])
    store, authority = _authority(archive)
    result = authority.migrate(
        command_id="migrate-1",
        idempotency_key="idem:migrate-1",
        expected_revision=0,
        from_packages=[PackageRef("rules", "1")],
        to_packages=[PackageRef("rules", "2")],
        migration_ref="migration:rules-2",
        affected_fact_types=["Ownership.Right"],
    )
    assert result.committed
    assert result.global_sequence_range is not None
    sequence = result.global_sequence_range[1]
    events = store.read_stream("platform:rule-packs:world:test")

    assert resolve_package_set_at(events, archive, sequence - 1) == (old,)
    assert resolve_package_set_at(events, archive, sequence) == (new,)
    assert resolve_package_set_at(events, archive, sequence + 1) == (new,)


def test_replay_resolves_history_before_multiple_committed_migrations() -> None:
    packs = tuple(_pack("rules", version) for version in ("1", "2", "3"))
    archive = _archive(packs)
    store, authority = _authority(archive)
    sequences = []
    for revision in range(2):
        result = authority.migrate(
            command_id=f"migrate-{revision}", idempotency_key=f"idem:migrate-{revision}",
            expected_revision=revision,
            from_packages=[PackageRef("rules", packs[revision].version)],
            to_packages=[PackageRef("rules", packs[revision + 1].version)],
            migration_ref=f"migration:rules-{revision + 2}", affected_fact_types=[],
        )
        assert result.committed and result.global_sequence_range is not None
        sequences.append(result.global_sequence_range[1])
    events = store.read_stream("platform:rule-packs:world:test")

    assert resolve_package_set_at(events, archive, sequences[0] - 1) == packs[:1]
    assert resolve_package_set_at(events, archive, sequences[0]) == packs[1:2]
    assert resolve_package_set_at(events, archive, sequences[1]) == packs[2:]


def test_replay_rejects_broken_from_chain() -> None:
    old = _pack("rules", "1")
    new = _pack("rules", "2")
    third = _pack("rules", "3")
    archive = _archive([old, new, third])
    store, authority = _authority(archive)
    first = authority.migrate(
        command_id="migrate-1", idempotency_key="idem:migrate-1", expected_revision=0,
        from_packages=[PackageRef("rules", "1")], to_packages=[PackageRef("rules", "2")],
        migration_ref="migration:rules-2", affected_fact_types=[],
    )
    assert first.committed
    second = authority.migrate(
        command_id="migrate-2", idempotency_key="idem:migrate-2", expected_revision=1,
        from_packages=[PackageRef("rules", "3")], to_packages=[PackageRef("rules", "1")],
        migration_ref="migration:rules-1", affected_fact_types=[],
    )
    assert not second.committed
    with pytest.raises(PackageMigrationError, match="package_migration_from_chain_invalid"):
        resolve_package_set_at(
            [*store.read_stream("platform:rule-packs:world:test"),
             _migration_event(3, PackageRef("rules", "3"), PackageRef("rules", "1"), revision=2)],
            archive,
            3,
        )


def test_replay_rejects_ambiguous_global_sequence() -> None:
    old = _pack("rules", "1")
    new = _pack("rules", "2")
    archive = _archive([old, new])
    event = _migration_event(1, PackageRef("rules", "1"), PackageRef("rules", "2"))

    with pytest.raises(PackageMigrationError, match="package_migration_sequence_ambiguous"):
        resolve_package_set_at([event, event.model_copy(update={"event_id": "event:duplicate"})], archive, 1)


def test_replay_rejects_malformed_package_identity_in_event_payload() -> None:
    old = _pack("rules", "1")
    new = _pack("rules", "2")
    archive = _archive([old, new])
    event = _migration_event(1, PackageRef("rules", "1"), PackageRef("rules", "2"))
    event.payload["from"] = [{"pack": 123, "version": "1"}]

    with pytest.raises(PackageMigrationError, match="package_migration_payload_invalid"):
        resolve_package_set_at([event], archive, 1)


def _migration_event(sequence: int, source: PackageRef, target: PackageRef, *, revision: int | None = None):
    from app.gameplay.models import GameplayEvent

    return GameplayEvent(
        event_id=f"event:fixture:{sequence}", event_type="pack.migrated", schema_version=1,
        stream_id="platform:rule-packs:world:test", stream_revision=sequence if revision is None else revision,
        global_sequence=sequence, transaction_id=f"transaction:fixture:{sequence}",
        command_id=f"fixture:{sequence}", causation_id=f"fixture:{sequence}",
        correlation_id=f"fixture:{sequence}", visibility_policy="project",
        payload={
            "from": [{"pack": source.pack_id, "version": source.pack_version}],
            "to": [{"pack": target.pack_id, "version": target.pack_version}],
            "migration_ref": "migration:fixture", "affected_fact_types": [],
        },
    )


def test_migration_commits_formal_payload_and_duplicate_replays_before_pin_check() -> None:
    old = _pack("rules", "1")
    new = _pack("rules", "2")
    store, authority = _authority(_archive([old, new]))
    args = dict(
        command_id="migrate-1", idempotency_key="idem:migrate-1", expected_revision=0,
        from_packages=[PackageRef("rules", "1")], to_packages=[PackageRef("rules", "2")],
        migration_ref="migration:rules-2", affected_fact_types=["Ownership.Right"],
    )
    result = authority.migrate(**args)
    retry = authority.migrate(**args)

    assert result.committed
    assert retry.idempotency_status == "duplicate_replayed"
    assert len(store.read_stream("platform:rule-packs:world:test")) == 1
    assert store.read_stream("platform:rule-packs:world:test")[0].payload == {
        "from": [{"pack": "rules", "version": "1"}],
        "to": [{"pack": "rules", "version": "2"}],
        "migration_ref": "migration:rules-2",
        "affected_fact_types": ["Ownership.Right"],
    }


def test_durable_migration_reopens_and_replays_at_historical_sequence(tmp_path) -> None:
    old = _pack("rules", "1")
    new = _pack("rules", "2")
    archive = _archive([old, new])
    path = tmp_path / "package-migration.db"
    args = dict(
        command_id="migrate-durable", idempotency_key="idem:migrate-durable", expected_revision=0,
        from_packages=[PackageRef("rules", "1")], to_packages=[PackageRef("rules", "2")],
        migration_ref="migration:rules-2", affected_fact_types=[],
    )
    store = DurableGameplayEventStore(
        path, event_schema_registry=create_stormnight_event_schema_registry()
    )
    result = PackageMigrationAuthority(store, archive, "world:test").migrate(**args)
    assert result.committed and result.global_sequence_range is not None
    sequence = result.global_sequence_range[1]
    store.close()

    reopened = DurableGameplayEventStore(path)
    try:
        events = reopened.read_stream("platform:rule-packs:world:test")
        assert resolve_package_set_at(events, archive, sequence - 1) == (old,)
        assert resolve_package_set_at(events, archive, sequence) == (new,)
        retry = PackageMigrationAuthority(reopened, archive, "world:test").migrate(**args)
        assert retry.idempotency_status == "duplicate_replayed"
        assert len(reopened.read_stream("platform:rule-packs:world:test")) == 1
    finally:
        reopened.close()


def test_migration_cannot_commit_against_an_unread_future_revision(tmp_path, monkeypatch) -> None:
    old, middle, new = (PackageRef("rules", str(version)) for version in (1, 2, 3))
    archive = _archive([_pack(ref.pack_id, ref.pack_version) for ref in (old, middle, new)])
    path = tmp_path / "migration-race.db"
    stream_id = "platform:rule-packs:world:test"
    registry = create_stormnight_event_schema_registry()
    first = DurableGameplayEventStore(path, event_schema_registry=registry)
    second = DurableGameplayEventStore(path, event_schema_registry=registry)
    try:
        first_owner = PackageMigrationAuthority(first, archive, "world:test")
        second_owner = PackageMigrationAuthority(second, archive, "world:test")
        read_stream = first.read_stream

        def read_then_commit(requested_stream_id: str):
            snapshot = read_stream(requested_stream_id)
            assert snapshot == []
            committed = second_owner.migrate(
                command_id="migrate-intervening", idempotency_key="idem:migrate-intervening",
                expected_revision=0, from_packages=[old], to_packages=[middle],
                migration_ref="migration:rules-2", affected_fact_types=[],
            )
            assert committed.committed
            return snapshot

        monkeypatch.setattr(first, "read_stream", read_then_commit)
        rejected = first_owner.migrate(
            command_id="migrate-future", idempotency_key="idem:migrate-future",
            expected_revision=1, from_packages=[old], to_packages=[new],
            migration_ref="migration:rules-3", affected_fact_types=[],
        )

        assert not rejected.committed
        assert rejected.failure is not None and rejected.failure.error_code == "revision_conflict"
        assert rejected.failure.expected_revision == 1
        assert rejected.failure.actual_revision == 0
        assert rejected.failure.stream_id == stream_id
    finally:
        second.close()
        first.close()

    reopened = DurableGameplayEventStore(path)
    try:
        events = reopened.read_stream(stream_id)
        assert len(events) == 1
        assert len(reopened.read_transactions()) == 1
        assert resolve_package_set_at(events, archive, events[0].global_sequence) == (archive.resolve(middle),)
    finally:
        reopened.close()


@pytest.mark.parametrize("receipt_state", ["intact", "invalid-position"])
def test_concurrent_package_migration_recovers_validated_receipt(tmp_path, monkeypatch, receipt_state):
    old, new = PackageRef("rules", "1"), PackageRef("rules", "2")
    archive = _archive([_pack("rules", "1"), _pack("rules", "2")])
    path = tmp_path / "migration-receipt.sqlite3"
    args = dict(
        command_id="migrate-concurrent", idempotency_key="idem:migrate-concurrent",
        expected_revision=0, from_packages=[old], to_packages=[new],
        migration_ref="migration:rules-2", affected_fact_types=[],
    )
    with closing(DurableGameplayEventStore(path)) as first, closing(DurableGameplayEventStore(path)) as second:
        original_append = first.append_batch
        expected_receipt = None
        expected_snapshot = None

        def commit_from_second_connection(batch):
            nonlocal expected_receipt, expected_snapshot
            result = PackageMigrationAuthority(second, archive, "world:test").migrate(**args)
            assert result.committed
            expected_receipt = result.model_copy(update={"idempotency_status": "duplicate_replayed"})
            if receipt_state == "invalid-position":
                with closing(sqlite3.connect(path)) as connection, connection:
                    broken = result.model_copy(update={"global_sequence_range": (2, 2)})
                    connection.execute(
                        "UPDATE transactions SET result=? WHERE transaction_id=?",
                        (encode_durable_json(broken.model_dump_json()), result.transaction_id),
                    )
            expected_snapshot = second.export_snapshot()
            return original_append(batch)

        monkeypatch.setattr(first, "append_batch", commit_from_second_connection)
        authority = PackageMigrationAuthority(first, archive, "world:test")
        if receipt_state == "intact":
            assert authority.migrate(**args) == expected_receipt
        else:
            with pytest.raises(PackageMigrationError, match="owner_replay_transaction_mismatch"):
                authority.migrate(**args)
        assert expected_snapshot is not None
        assert first.export_snapshot() == expected_snapshot

    with closing(DurableGameplayEventStore(path)) as reopened:
        authority = PackageMigrationAuthority(reopened, archive, "world:test")
        assert len(reopened.read_events()) == 1
        if receipt_state == "intact":
            assert authority.migrate(**args) == expected_receipt
        else:
            with pytest.raises(PackageMigrationError, match="owner_replay_transaction_mismatch"):
                authority.migrate(**args)
        assert reopened.export_snapshot() == expected_snapshot


def test_changed_duplicate_payload_is_rejected_without_writing() -> None:
    old = _pack("rules", "1")
    new = _pack("rules", "2")
    third = _pack("rules", "3")
    store, authority = _authority(_archive([old, new, third]))
    args = dict(
        command_id="migrate-1", idempotency_key="idem:migrate-1", expected_revision=0,
        from_packages=[PackageRef("rules", "1")], to_packages=[PackageRef("rules", "2")],
        migration_ref="migration:rules-2", affected_fact_types=[],
    )
    authority.migrate(**args)
    with pytest.raises(PackageMigrationError, match="idempotency_key_reused"):
        authority.migrate(**{**args, "to_packages": [PackageRef("rules", "3")]})
    assert len(store.read_stream("platform:rule-packs:world:test")) == 1


def test_stale_source_package_set_is_rejected_without_writing() -> None:
    old = _pack("rules", "1")
    new = _pack("rules", "2")
    store, authority = _authority(_archive([old, new]))
    committed = authority.migrate(
        command_id="migrate-first", idempotency_key="idem:migrate-first", expected_revision=0,
        from_packages=[PackageRef("rules", "1")], to_packages=[PackageRef("rules", "2")],
        migration_ref="migration:first", affected_fact_types=[],
    )
    assert committed.committed

    result = authority.migrate(
        command_id="migrate-stale", idempotency_key="idem:migrate-stale", expected_revision=1,
        from_packages=[PackageRef("rules", "1")], to_packages=[PackageRef("rules", "2")],
        migration_ref="migration:stale", affected_fact_types=[],
    )

    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "package_migration_source_set_stale"
    assert len(store.read_stream("platform:rule-packs:world:test")) == 1


@pytest.mark.parametrize(
    ("expected_revision", "from_packages", "to_packages", "error_code"),
    [
        (9, [PackageRef("rules", "1")], [PackageRef("rules", "2")], "revision_conflict"),
        (0, [PackageRef("rules", "1")], [PackageRef("missing", "1")], "package_archive_identity_unknown"),
    ],
)
def test_rejected_migration_writes_nothing(expected_revision, from_packages, to_packages, error_code) -> None:
    old = _pack("rules", "1")
    new = _pack("rules", "2")
    store, authority = _authority(_archive([old, new]))
    result = authority.migrate(
        command_id="migrate-rejected", idempotency_key="idem:migrate-rejected",
        expected_revision=expected_revision, from_packages=from_packages, to_packages=to_packages,
        migration_ref="migration:attempt", affected_fact_types=[],
    )

    assert not result.committed
    assert result.failure is not None and result.failure.error_code == error_code
    assert store.read_stream("platform:rule-packs:world:test") == []


def test_morale_presence_schema_v2_cutover_preserves_v1_archive() -> None:
    from app.gameplay.m6_5_siege_runtime import (
        M6_5_OWNER_DOMAINS,
        M6_5_RESOLVER_HANDLERS,
    )

    pack_root = FACILITY_PACK.parent
    legacy_ref = PackageRef("county_siege_morale_presence", "1.0.3")
    migrated_ref = PackageRef("county_siege_morale_presence", "1.0.4")
    legacy_directory = pack_root / "county_siege_morale_presence_1_0_3"
    migrated_directory = pack_root / "county_siege_morale_presence_1_0_4"
    parent_packs = {
        ("county_siege_facility", "1.0.1"): pack_root / "county_siege_facility_1_0_1",
    }
    command_fact_outputs = {
        "morale.refold": {"fact:unit:garrison-east:morale"},
        "presence.reevaluate": {"place:gate-03:passability"},
    }
    legacy = load_pack(
        legacy_directory,
        handlers=M6_5_RESOLVER_HANDLERS,
        parent_packs=parent_packs,
        owner_domains=M6_5_OWNER_DOMAINS,
        command_fact_outputs=command_fact_outputs,
    )
    migrated = load_pack(
        migrated_directory,
        handlers=M6_5_RESOLVER_HANDLERS,
        parent_packs=parent_packs,
        owner_domains=M6_5_OWNER_DOMAINS,
        command_fact_outputs=command_fact_outputs,
    )

    assert legacy.registry.facts["fact:unit:garrison-east:morale"].invariant_refs == ()
    assert migrated.registry.facts["fact:unit:garrison-east:morale"].invariant_refs == (
        "P1", "P2", "P3", "P4", "P5", "P6", "P7", "MORALE_D8_NARROW@1",
    )
    assert migrated.registry.facts["fact:place:gate-03:passability"].invariant_refs == (
        "L1", "L2", "L3", "L4", "L5",
    )

    archive = _archive([legacy, migrated])
    store, authority = _authority(archive)
    result = authority.migrate(
        command_id="migrate-morale-presence-schema-v2",
        idempotency_key="idem:migrate-morale-presence-schema-v2",
        expected_revision=0,
        from_packages=[legacy_ref],
        to_packages=[migrated_ref],
        migration_ref="migration:morale-presence-schema-v2",
        affected_fact_types=[
            "fact:unit:garrison-east:morale",
            "fact:place:gate-03:passability",
        ],
    )

    assert result.committed
    events = store.read_stream("platform:rule-packs:world:test")
    assert tuple(
        (pack.pack_id, pack.version) for pack in resolve_package_set_at(events, archive, 0)
    ) == ((legacy.pack_id, legacy.version),)
    assert tuple(
        (pack.pack_id, pack.version)
        for pack in resolve_package_set_at(events, archive, result.global_sequence_range[1])
    ) == ((migrated.pack_id, migrated.version),)


def test_facility_schema_v2_partial_cutover_preserves_unregistered_threshold_v1(tmp_path):
    from app.gameplay.m6_5_siege_runtime import (
        M6_5_OWNER_DOMAINS,
        M6_5_RESOLVER_HANDLERS,
        load_m6_5_package,
    )

    pack_root = FACILITY_PACK.parent
    legacy_ref = PackageRef("county_siege_morale_presence", "1.0.4")
    migrated_ref = PackageRef("county_siege_morale_presence", "1.0.5")
    parent_packs = {
        ("county_siege_facility", "1.0.1"): pack_root / "county_siege_facility_1_0_1",
        ("county_siege_facility", "1.0.2"): pack_root / "county_siege_facility_1_0_2",
    }
    command_fact_outputs = {
        "morale.refold": {"fact:unit:garrison-east:morale"},
        "presence.reevaluate": {"place:gate-03:passability"},
    }
    legacy = load_pack(
        pack_root / "county_siege_morale_presence_1_0_4",
        handlers=M6_5_RESOLVER_HANDLERS,
        parent_packs=parent_packs,
        owner_domains=M6_5_OWNER_DOMAINS,
        command_fact_outputs=command_fact_outputs,
    )
    migrated = load_pack(
        pack_root / "county_siege_morale_presence_1_0_5",
        handlers=M6_5_RESOLVER_HANDLERS,
        parent_packs=parent_packs,
        owner_domains=M6_5_OWNER_DOMAINS,
        command_fact_outputs=command_fact_outputs,
    )

    assert legacy.registry.facts["fact:facility:gate-03:durability"].invariant_refs == ()
    assert migrated.registry.facts["fact:facility:gate-03:durability"].invariant_refs == (
        "P1", "P2", "P3", "P4", "P5", "P6", "P7",
    )
    assert migrated.registry.facts["fact:facility:gate-03:latch-durability"].invariant_refs == (
        "P1", "P2", "P3", "P4", "P5", "P6", "P7",
    )
    assert migrated.registry.facts["fact:facility:gate-03:latch"].invariant_refs == (
        "M1", "M2", "M3", "M4", "M5",
    )
    assert migrated.registry.facts["fact:facility:gate-03:integrity"].invariant_refs == ()
    assert load_m6_5_package().version == "1.0.5"

    archive = _archive([legacy, migrated])
    database_path = tmp_path / "facility-package-cutover.db"
    store = DurableGameplayEventStore(
        database_path,
        event_schema_registry=create_stormnight_event_schema_registry(),
    )
    authority = PackageMigrationAuthority(store, archive, "world:test")
    result = authority.migrate(
        command_id="migrate-facility-schema-v2-partial",
        idempotency_key="idem:migrate-facility-schema-v2-partial",
        expected_revision=0,
        from_packages=[legacy_ref],
        to_packages=[migrated_ref],
        migration_ref="migration:facility-schema-v2-partial",
        affected_fact_types=[
            "fact:facility:gate-03:durability",
            "fact:facility:gate-03:latch-durability",
            "fact:facility:gate-03:latch",
        ],
    )

    assert result.committed and result.global_sequence_range is not None
    cutover_sequence = result.global_sequence_range[1]
    store.close()

    reopened = DurableGameplayEventStore(database_path)
    try:
        events = reopened.read_stream("platform:rule-packs:world:test")
        assert len(events) == 1
        assert events[0].event_type == "pack.migrated"
        assert events[0].schema_version == 1
        assert tuple(
            (pack.pack_id, pack.version, pack.content_hash)
            for pack in resolve_package_set_at(events, archive, 0)
        ) == ((legacy.pack_id, legacy.version, legacy.content_hash),)
        after_cutover = resolve_package_set_at(events, archive, cutover_sequence)
        assert tuple(
            (pack.pack_id, pack.version, pack.content_hash) for pack in after_cutover
        ) == ((migrated.pack_id, migrated.version, migrated.content_hash),)
        retry = PackageMigrationAuthority(reopened, archive, "world:test").migrate(
            command_id="migrate-facility-schema-v2-partial",
            idempotency_key="idem:migrate-facility-schema-v2-partial",
            expected_revision=0,
            from_packages=[legacy_ref],
            to_packages=[migrated_ref],
            migration_ref="migration:facility-schema-v2-partial",
            affected_fact_types=[
                "fact:facility:gate-03:durability",
                "fact:facility:gate-03:latch-durability",
                "fact:facility:gate-03:latch",
            ],
        )
        assert retry.idempotency_status == "duplicate_replayed"
        assert len(reopened.read_stream("platform:rule-packs:world:test")) == 1
    finally:
        reopened.close()


def test_life_state_schema_v2_package_cutover_preserves_v1_archive():
    pack_root = FACILITY_PACK.parent
    legacy_ref = PackageRef("life_state", "1.0.0")
    migrated_ref = PackageRef("life_state", "2.0.0")
    legacy_directory = pack_root / "life_state"
    migrated_directory = pack_root / "life_state_2_0_0"
    owner_domains = {"LifeState": "lifestate"}
    legacy = load_pack(legacy_directory, handlers={}, owner_domains=owner_domains)
    migrated = load_pack(migrated_directory, handlers={}, owner_domains=owner_domains)

    assert legacy.registry.facts["fact:character:*:lifestate"].invariant_refs == ()
    assert migrated.registry.facts["fact:character:*:lifestate"].invariant_refs == (
        "M1", "M2", "M3", "M4", "M5",
        "inv_death_requires_basis", "inv_health_zero_not_dead",
    )
    fact = migrated.registry.facts["fact:character:*:lifestate"]
    assert migrated.registry.fact_types_for_event("gameplay.character.life_state_changed", 1) == (fact,)
    assert migrated.registry.fact_types_for_event("gameplay.character.life_state_changed", 2) == (fact,)
    assert migrated.registry.fact_types_for_event("gameplay.machine.transitioned", 2) == (fact,)
    assert fact.event_schema_ref == "life_state@v2"
    require_event_schema_ref(create_stormnight_event_schema_registry(), "life_state@v2")

    archive = _archive([legacy, migrated])
    store, authority = _authority(archive)
    result = authority.migrate(
        command_id="migrate-life-state-schema-v2",
        idempotency_key="idem:migrate-life-state-schema-v2",
        expected_revision=0,
        from_packages=[legacy_ref],
        to_packages=[migrated_ref],
        migration_ref="migration:life-state-schema-v2",
        affected_fact_types=["fact:character:*:lifestate"],
    )

    assert result.committed
    events = store.read_stream("platform:rule-packs:world:test")
    assert tuple((pack.pack_id, pack.version) for pack in resolve_package_set_at(events, archive, 0)) == (
        (legacy.pack_id, legacy.version),
    )
    assert tuple(
        (pack.pack_id, pack.version)
        for pack in resolve_package_set_at(events, archive, result.global_sequence_range[1])
    ) == ((migrated.pack_id, migrated.version),)
