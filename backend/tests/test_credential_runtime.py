from __future__ import annotations

import pytest

from app.gameplay.credential_runtime import CredentialAuthorityService, CredentialPresentationValidator, CredentialProjector, CredentialRuntimeError
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.credential_v2_event_schema import credential_holder_stream_id, credential_link_stream_id
from app.gameplay.inventory_runtime import ContainerSpec, InventoryAuthorityService, InventoryDefinitionRegistry, ItemDefinition
from app.gameplay.ownership_runtime import (
    OwnershipAuthorityService,
    OwnershipProjector,
    bond_fact_type_id,
)


ASSET = "land:observatory"
RIGHT = "right:observatory"


def _setup(store: GameplayEventStore | None = None) -> tuple[GameplayEventStore, InventoryDefinitionRegistry, CredentialAuthorityService]:
    store = GameplayEventStore() if store is None else store
    OwnershipAuthorityService(store=store).grant_initial_title(command_id="cmd:title", asset_ref=ASSET, holder_ref="actor:alice", right_id=RIGHT, idempotency_key="title", causation_id="cause", correlation_id="corr")
    registry = InventoryDefinitionRegistry()
    registry.register_item(ItemDefinition("item:land-deed", "1", 0, 0))
    inventory = InventoryAuthorityService(store=store, registry=registry)
    inventory.create_container(command_id="cmd:alice-bag", actor_ref="actor:alice", spec=ContainerSpec("container:alice-bag", 1, 1, 2), idempotency_key="alice-bag", causation_id="cause", correlation_id="corr")
    for item_id in ("item:deed:1", "item:deed:2"):
        inventory.instantiate(command_id=f"cmd:{item_id}", actor_ref="actor:alice", item_id=item_id, definition_id="item:land-deed", quantity=1, container_id="container:alice-bag", idempotency_key=item_id, causation_id="cause", correlation_id="corr")
    return store, registry, CredentialAuthorityService(store=store, inventory_registry=registry)


def _issue(service: CredentialAuthorityService, *, command_id: str = "cmd:issue", credential_id: str = "credential:deed:1", item_ref: str = "item:deed:1", idempotency_key: str = "issue"):
    return service.issue_credential(
        command_id=command_id,
        credential_id=credential_id,
        credential_item_ref=item_ref,
        credential_holder_ref="actor:alice",
        right_id=RIGHT,
        credential_kind="deed",
        proves="evidence_only",
        issuer_ref="authority:land-registry",
        idempotency_key=idempotency_key,
        causation_id="cause",
        correlation_id="corr",
    )


def test_credential_is_replayable_evidence_not_title_truth() -> None:
    store, _, service = _setup()
    issued = _issue(service)
    assert issued.committed
    OwnershipAuthorityService(store=store).transfer_title(command_id="cmd:title-transfer", asset_ref=ASSET, right_id=RIGHT, from_holder_ref="actor:alice", to_holder_ref="actor:bob", idempotency_key="title-transfer", causation_id="cause", correlation_id="corr")
    credentials = CredentialProjector().rebuild(store.read_events())
    assert credentials.links["credential:deed:1"].status == "active"
    assert credentials.links["credential:deed:1"].credential_item_ref == "item:deed:1"
    assert OwnershipProjector().rebuild(store.read_events()).rights[RIGHT].holder_ref == "actor:bob"


def test_credential_records_issuance_holder_attestation_without_becoming_current_holder_truth() -> None:
    store, _, service = _setup()
    _issue(service)
    link = CredentialProjector().rebuild(store.read_events()).links["credential:deed:1"]
    assert link.issued_holder_ref == "actor:alice"
    assert link.issued_holder_inventory_revision > 0

    OwnershipAuthorityService(store=store).transfer_title(
        command_id="cmd:title-transfer",
        asset_ref=ASSET,
        right_id=RIGHT,
        from_holder_ref="actor:alice",
        to_holder_ref="actor:bob",
        idempotency_key="title-transfer",
        causation_id="cause",
        correlation_id="corr",
    )
    replayed = CredentialProjector().rebuild(store.read_events()).links["credential:deed:1"]
    assert replayed.issued_holder_ref == "actor:alice"
    assert OwnershipProjector().rebuild(store.read_events()).rights[RIGHT].holder_ref == "actor:bob"


def test_supersede_credential_reads_one_event_snapshot(monkeypatch: pytest.MonkeyPatch) -> None:
    store, _, service = _setup()
    _issue(service)
    read_count = 0
    read_events = store.read_events

    def counted_read_events(*args, **kwargs):
        nonlocal read_count
        read_count += 1
        return read_events(*args, **kwargs)

    monkeypatch.setattr(store, "read_events", counted_read_events)
    result = service.supersede_credential(
        command_id="cmd:supersede",
        prior_credential_id="credential:deed:1",
        replacement_credential_id="credential:deed:2",
        replacement_item_ref="item:deed:2",
        replacement_holder_ref="actor:alice",
        issuer_ref="authority:land-registry",
        idempotency_key="supersede",
        causation_id="cause",
        correlation_id="corr",
    )

    assert result.committed
    assert read_count == 1


def test_revoke_and_supersede_change_only_credential_link_state() -> None:
    store, _, service = _setup()
    _issue(service)
    superseded = service.supersede_credential(
        command_id="cmd:reissue",
        prior_credential_id="credential:deed:1",
        replacement_credential_id="credential:deed:2",
        replacement_item_ref="item:deed:2",
        replacement_holder_ref="actor:alice",
        issuer_ref="authority:land-registry",
        idempotency_key="reissue",
        causation_id="cause",
        correlation_id="corr",
    )
    assert superseded.committed
    links = CredentialProjector().rebuild(store.read_events()).links
    assert links["credential:deed:1"].status == "superseded"
    assert links["credential:deed:2"].status == "active"
    assert links["credential:deed:2"].issued_holder_ref == "actor:alice"
    assert links["credential:deed:2"].issued_holder_inventory_revision > 0
    assert OwnershipProjector().rebuild(store.read_events()).rights[RIGHT].holder_ref == "actor:alice"

    revoked = service.revoke_credential(command_id="cmd:revoke", credential_id="credential:deed:2", issuer_ref="authority:land-registry", reason="lost", idempotency_key="revoke", causation_id="cause", correlation_id="corr")
    assert revoked.committed
    assert CredentialProjector().rebuild(store.read_events()).links["credential:deed:2"].status == "revoked"


def test_unknown_right_rejects_without_event_and_retry_is_idempotent() -> None:
    store, _, service = _setup()
    before = store.read_events()
    with pytest.raises(CredentialRuntimeError, match="ownership_right_missing"):
        service.issue_credential(command_id="cmd:missing", credential_id="credential:missing", credential_item_ref="item:missing", credential_holder_ref="actor:alice", right_id="right:missing", credential_kind="deed", proves="evidence_only", issuer_ref="authority:land-registry", idempotency_key="missing", causation_id="cause", correlation_id="corr")
    assert store.read_events() == before
    first = _issue(service)
    replay = _issue(service)
    assert first.committed and replay.committed
    assert replay.idempotency_status == "duplicate_replayed"


def test_credential_presentation_requires_item_presence_and_right_holder() -> None:
    store, registry, service = _setup()
    _issue(service)
    ownership = OwnershipAuthorityService(store=store)
    source_event_ref = store.read_events()[0].event_id
    bond_ref = "bond:observatory-deed"
    assert ownership.grant_bond(
        command_id="cmd:deed-bond",
        bond_ref=bond_ref,
        subject_ref="actor:alice",
        target_ref=ASSET,
        bond_type="ownership",
        scope="asset:title",
        term_expires_at=10,
        source_event_ref=source_event_ref,
        world_tick=1,
        expected_ownership_revision=store.get_stream_head(bond_fact_type_id("asset:title")),
        idempotency_key=bond_ref,
        causation_id="cause",
        correlation_id="corr",
    ).committed
    service.activate_v2_authority()
    bonded_args = dict(
        command_id="cmd:bonded-issue",
        credential_id="credential:deed:bonded",
        credential_item_ref="item:deed:2",
        credential_holder_ref="actor:alice",
        bond_ref=bond_ref,
        world_tick=2,
        credential_kind="deed",
        proves="evidence_only",
        issuer_ref="authority:land-registry",
        idempotency_key="bonded-issue",
        causation_id="cause",
        correlation_id="corr",
    )
    bonded_issue = service.issue_credential(**bonded_args)
    assert bonded_issue.committed
    assert service.issue_credential(**bonded_args) == bonded_issue.model_copy(
        update={"idempotency_status": "duplicate_replayed"}, deep=True
    )
    issued_event = store.get_transaction(bonded_issue.transaction_id).events[0]
    assert issued_event.schema_version == 3
    assert "bond_ref" in issued_event.payload and "right_id" not in issued_event.payload
    bonded_link = CredentialProjector().rebuild(store.read_events()).links["credential:deed:bonded"]
    assert bonded_link.bond_ref == bond_ref and not hasattr(bonded_link, "right_id")

    validator = CredentialPresentationValidator(store=store, inventory_registry=registry)
    present = validator.verify_right_holder_presentation(credential_id="credential:deed:1", presenter_ref="actor:alice")
    assert present.authorized
    assert present.credential_present and present.presenter_is_right_holder

    OwnershipAuthorityService(store=store).transfer_title(command_id="cmd:transfer", asset_ref=ASSET, right_id=RIGHT, from_holder_ref="actor:alice", to_holder_ref="actor:bob", idempotency_key="transfer", causation_id="cause", correlation_id="corr")
    stale_holder = validator.verify_right_holder_presentation(credential_id="credential:deed:1", presenter_ref="actor:alice")
    assert stale_holder.credential_present
    assert not stale_holder.presenter_is_right_holder
    assert not stale_holder.authorized
    assert stale_holder.error_code == "ownership_right_holder_mismatch"

    absent = validator.verify_right_holder_presentation(credential_id="credential:deed:1", presenter_ref="actor:bob")
    assert absent.presenter_is_right_holder
    assert not absent.credential_present
    assert not absent.authorized
    assert absent.error_code == "credential_not_present"

    bonded_present = validator.verify_right_holder_presentation(
        credential_id="credential:deed:bonded", presenter_ref="actor:alice", world_tick=9
    )
    assert bonded_present.authorized and bonded_present.bond_ref == bond_ref
    missing_tick = validator.verify_right_holder_presentation(
        credential_id="credential:deed:bonded", presenter_ref="actor:alice"
    )
    assert not missing_tick.authorized and missing_tick.error_code == "ownership_world_tick_required"
    expired = validator.verify_right_holder_presentation(
        credential_id="credential:deed:bonded", presenter_ref="actor:alice", world_tick=10
    )
    assert not expired.authorized and expired.error_code == "ownership_bond_expired"
    revoked = service.revoke_credential(
        command_id="cmd:bonded-revoke",
        credential_id="credential:deed:bonded",
        issuer_ref="authority:land-registry",
        reason="withdrawn",
        idempotency_key="bonded-revoke",
        causation_id="cause",
        correlation_id="corr",
    )
    assert revoked.committed
    revoked_link = CredentialProjector().rebuild(store.read_events()).links["credential:deed:bonded"]
    assert revoked_link.status == "revoked" and revoked_link.bond_ref == bond_ref


def test_issuance_rejects_item_not_currently_held_without_link_event() -> None:
    store, _, service = _setup()
    before = store.read_events()
    with pytest.raises(CredentialRuntimeError, match="credential_item_not_present"):
        _issue(service, command_id="cmd:missing-item", credential_id="credential:missing-item", item_ref="item:missing", idempotency_key="missing-item")
    assert store.read_events() == before


def _credential_command(service: CredentialAuthorityService, kind: str):
    common = dict(command_id=f"cmd:{kind}", idempotency_key=kind, causation_id="cause", correlation_id="corr")
    if kind == "issue":
        return service.issue_credential, common | dict(
            credential_id="credential:deed:1", credential_item_ref="item:deed:1",
            credential_holder_ref="actor:alice", right_id=RIGHT, credential_kind="deed",
            proves="evidence_only", issuer_ref="authority:land-registry",
        )
    if kind == "revoke":
        return service.revoke_credential, common | dict(
            credential_id="credential:deed:1", issuer_ref="authority:land-registry", reason="lost",
        )
    return service.supersede_credential, common | dict(
        prior_credential_id="credential:deed:1", replacement_credential_id="credential:deed:2",
        replacement_item_ref="item:deed:2", replacement_holder_ref="actor:alice",
        issuer_ref="authority:land-registry",
    )


def test_supersede_pins_inventory_head_from_the_event_snapshot(monkeypatch: pytest.MonkeyPatch) -> None:
    store, registry, service = _setup()
    assert _issue(service).committed
    read_events = store.read_events
    inventory = InventoryAuthorityService(store=store, registry=registry)

    def read_during_inventory_update():
        events = read_events()
        monkeypatch.setattr(store, "read_events", read_events)
        assert inventory.create_container(
            command_id="cmd:concurrent-bag", actor_ref="actor:alice",
            spec=ContainerSpec("container:concurrent-bag", 1, 1, 2),
            idempotency_key="concurrent-bag", causation_id="cause", correlation_id="corr",
        ).committed
        return events

    monkeypatch.setattr(store, "read_events", read_during_inventory_update)
    command, args = _credential_command(service, "supersede")
    result = command(**args)

    assert not result.committed
    assert result.failure.error_code == "revision_conflict"
    links = CredentialProjector().rebuild(read_events()).links
    assert links["credential:deed:1"].status == "active"
    assert "credential:deed:2" not in links


@pytest.mark.parametrize(
    ("durable", "reopen_before_retry"),
    [(False, False), (True, False), (True, True)],
    ids=["memory", "sqlite", "sqlite-reopen-before-retry"],
)
@pytest.mark.parametrize("schema_version", [1, 2, 3], ids=["legacy-v1", "right-v2", "bond-v3"])
def test_issue_pins_inventory_head_from_the_event_snapshot(
    tmp_path, monkeypatch, durable, reopen_before_retry, schema_version,
):
    database = tmp_path / "credential.sqlite"
    store = DurableGameplayEventStore(database) if durable else GameplayEventStore()
    try:
        _, registry, service = _setup(store)
        command, args = _credential_command(service, "issue")
        if schema_version == 3:
            bond_ref = "bond:observatory-deed"
            assert OwnershipAuthorityService(store=store).grant_bond(
                command_id="cmd:deed-bond", bond_ref=bond_ref,
                subject_ref="actor:alice", target_ref=ASSET, bond_type="ownership",
                scope="asset:title", term_expires_at=10,
                source_event_ref=store.read_events()[0].event_id, world_tick=1,
                expected_ownership_revision=store.get_stream_head(bond_fact_type_id("asset:title")),
                idempotency_key=bond_ref, causation_id="cause", correlation_id="corr",
            ).committed
            args.pop("right_id")
            args.update(bond_ref=bond_ref, world_tick=2)
        if schema_version > 1:
            service.activate_v2_authority()
            # Provision stream fences before measuring rejected-command state.
            for stream in (credential_link_stream_id(args["credential_id"]),
                           credential_holder_stream_id(args["credential_item_ref"])):
                store.register_authority_stream(
                    stream, service._AUTHORITY_SCOPE, service._V2_AUTHORITY_EPOCH,
                    service._V2_PRINCIPAL,
                )
        inventory = InventoryAuthorityService(store=store, registry=registry)
        read_events = store.read_events
        after_inventory_commit = None

        def read_during_inventory_update():
            nonlocal after_inventory_commit
            events = read_events()
            monkeypatch.setattr(store, "read_events", read_events)
            assert inventory.create_container(
                command_id="cmd:concurrent-bag", actor_ref="actor:alice",
                spec=ContainerSpec("container:concurrent-bag", 1, 1, 2),
                idempotency_key="concurrent-bag", causation_id="cause", correlation_id="corr",
            ).committed
            after_inventory_commit = store.export_snapshot()
            return events

        monkeypatch.setattr(store, "read_events", read_during_inventory_update)
        result = command(**args)
        assert not result.committed
        assert result.failure.error_code == "revision_conflict"
        assert after_inventory_commit is not None
        assert store.export_snapshot() == after_inventory_commit

        if reopen_before_retry:
            store.close()
            store = DurableGameplayEventStore(database)
            assert store.export_snapshot() == after_inventory_commit
            service = CredentialAuthorityService(store=store, inventory_registry=registry)
            if schema_version > 1:
                service.activate_v2_authority()
            assert store.export_snapshot() == after_inventory_commit
            command = service.issue_credential
            read_events = store.read_events

        issued = command(**args)
        assert issued.committed
        event = store.get_transaction(issued.transaction_id).events[0]
        assert event.schema_version == schema_version
        assert event.payload["issued_holder_inventory_revision"] == store.get_stream_head(
            "gameplay:inventory:actor:alice"
        )
        committed = store.export_snapshot()
        assert command(**args) == issued.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
        assert store.export_snapshot() == committed
        links = CredentialProjector().rebuild(read_events()).links
    finally:
        if durable:
            store.close()

    if durable:
        reopened = DurableGameplayEventStore(database)
        try:
            assert reopened.export_snapshot() == committed
            assert CredentialProjector().rebuild(reopened.read_events()).links == links
        finally:
            reopened.close()


@pytest.mark.parametrize(
    ("durable", "reopen_before_retry"),
    [(False, False), (True, False), (True, True)],
    ids=["memory", "sqlite", "sqlite-reopen-before-retry"],
)
@pytest.mark.parametrize("schema_version", [1, 2, 3], ids=["legacy-v1", "right-v2", "bond-v3"])
def test_issue_pins_ownership_head_from_the_event_snapshot(
    tmp_path, monkeypatch, durable, reopen_before_retry, schema_version,
):
    database = tmp_path / "credential.sqlite"
    store = DurableGameplayEventStore(database) if durable else GameplayEventStore()
    try:
        _, registry, service = _setup(store)
        command, args = _credential_command(service, "issue")
        if schema_version == 3:
            bond_ref = "bond:observatory-deed"
            assert OwnershipAuthorityService(store=store).grant_bond(
                command_id="cmd:deed-bond", bond_ref=bond_ref,
                subject_ref="actor:alice", target_ref=ASSET, bond_type="ownership",
                scope="asset:title", term_expires_at=10,
                source_event_ref=store.read_events()[0].event_id, world_tick=1,
                expected_ownership_revision=store.get_stream_head(bond_fact_type_id("asset:title")),
                idempotency_key=bond_ref, causation_id="cause", correlation_id="corr",
            ).committed
            args.pop("right_id")
            args.update(bond_ref=bond_ref, world_tick=2)
        if schema_version > 1:
            service.activate_v2_authority()
            # Provision stream fences before measuring rejected-command state.
            for stream in (credential_link_stream_id(args["credential_id"]),
                           credential_holder_stream_id(args["credential_item_ref"])):
                store.register_authority_stream(
                    stream, service._AUTHORITY_SCOPE, service._V2_AUTHORITY_EPOCH,
                    service._V2_PRINCIPAL,
                )
        ownership = OwnershipAuthorityService(store=store)
        read_events = store.read_events
        after_ownership_commit = None

        def read_during_ownership_update():
            nonlocal after_ownership_commit
            events = read_events()
            monkeypatch.setattr(store, "read_events", read_events)
            if schema_version == 3:
                assert ownership.grant_bond(
                    command_id="cmd:concurrent-bond-grant",
                    bond_ref="bond:concurrent-scope-update",
                    subject_ref="actor:bob",
                    target_ref="land:concurrent-scope-update",
                    bond_type="ownership",
                    scope="asset:title",
                    term_expires_at=None,
                    source_event_ref=store.read_events()[0].event_id,
                    world_tick=3,
                    expected_ownership_revision=1,
                    idempotency_key="bond:concurrent-scope-update",
                    causation_id="cause",
                    correlation_id="corr",
                ).committed
            else:
                assert ownership.transfer_title(
                    command_id="cmd:concurrent-title-transfer", asset_ref=ASSET,
                    right_id=RIGHT, from_holder_ref="actor:alice", to_holder_ref="actor:bob",
                    idempotency_key="concurrent-title-transfer", causation_id="cause", correlation_id="corr",
                ).committed
            after_ownership_commit = store.export_snapshot()
            return events

        monkeypatch.setattr(store, "read_events", read_during_ownership_update)
        result = command(**args)
        assert not result.committed
        assert result.failure.error_code == "revision_conflict"
        assert after_ownership_commit is not None
        assert store.export_snapshot() == after_ownership_commit

        if reopen_before_retry:
            store.close()
            store = DurableGameplayEventStore(database)
            assert store.export_snapshot() == after_ownership_commit
            service = CredentialAuthorityService(store=store, inventory_registry=registry)
            if schema_version > 1:
                service.activate_v2_authority()
            assert store.export_snapshot() == after_ownership_commit
            command = service.issue_credential
            read_events = store.read_events

        issued = command(**args)
        assert issued.committed
        event = store.get_transaction(issued.transaction_id).events[0]
        assert event.schema_version == schema_version
        assert event.payload["issued_holder_inventory_revision"] == store.get_stream_head(
            "gameplay:inventory:actor:alice"
        )
        committed = store.export_snapshot()
        assert command(**args) == issued.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
        assert store.export_snapshot() == committed
        links = CredentialProjector().rebuild(read_events()).links
        assert links[args["credential_id"]].status == "active"
        rights = OwnershipProjector().rebuild(read_events()).rights
        if schema_version == 3:
            assert rights[RIGHT].holder_ref == "actor:alice"
        else:
            assert rights[RIGHT].holder_ref == "actor:bob"
    finally:
        if durable:
            store.close()

    if durable:
        reopened = DurableGameplayEventStore(database)
        try:
            assert reopened.export_snapshot() == committed
            assert CredentialProjector().rebuild(reopened.read_events()).links == links
        finally:
            reopened.close()


@pytest.mark.parametrize(
    ("durable", "reopen_before_retry"),
    [(False, False), (True, False), (True, True)],
    ids=["memory", "sqlite", "sqlite-reopen-before-retry"],
)
@pytest.mark.parametrize("schema_version", [1, 2], ids=["legacy-v1", "right-v2"])
@pytest.mark.parametrize("kind", ["issue", "revoke"])
def test_credential_pins_own_head_from_the_event_snapshot(
    tmp_path, monkeypatch, durable, reopen_before_retry, schema_version, kind,
):
    database = tmp_path / "credential.sqlite"
    store = DurableGameplayEventStore(database) if durable else GameplayEventStore()
    try:
        _, registry, service = _setup(store)
        if schema_version == 2:
            service.activate_v2_authority()
            # Provision stream fences before measuring rejected-command state.
            for stream in (credential_link_stream_id("credential:deed:1"),
                           credential_holder_stream_id("item:deed:1")):
                store.register_authority_stream(
                    stream, service._AUTHORITY_SCOPE, service._V2_AUTHORITY_EPOCH,
                    service._V2_PRINCIPAL,
                )
        if kind == "revoke":
            assert _issue(service).committed
        command, args = _credential_command(service, kind)
        competing_args = args | {
            "command_id": "cmd:concurrent-" + kind,
            "idempotency_key": "concurrent-" + kind,
        }
        read_events = store.read_events
        after_competing_commit = None
        winner = None

        def read_during_competing_command():
            nonlocal after_competing_commit, winner
            events = read_events()
            monkeypatch.setattr(store, "read_events", read_events)
            winner = command(**competing_args)
            assert winner.committed
            after_competing_commit = store.export_snapshot()
            return events

        monkeypatch.setattr(store, "read_events", read_during_competing_command)
        result = command(**args)
        assert not result.committed
        assert result.failure.error_code == "revision_conflict"
        assert after_competing_commit is not None
        assert store.export_snapshot() == after_competing_commit

        if reopen_before_retry:
            store.close()
            store = DurableGameplayEventStore(database)
            assert store.export_snapshot() == after_competing_commit
            service = CredentialAuthorityService(store=store, inventory_registry=registry)
            if schema_version == 2:
                service.activate_v2_authority()
            assert store.export_snapshot() == after_competing_commit
            command, _ = _credential_command(service, kind)

        error = "credential_invalid" if kind == "issue" else "credential_not_active"
        with pytest.raises(CredentialRuntimeError, match="^" + error + "$"):
            command(**args)
        assert store.export_snapshot() == after_competing_commit
        assert command(**competing_args) == winner.model_copy(
            update={"idempotency_status": "duplicate_replayed"}, deep=True,
        )
        assert store.export_snapshot() == after_competing_commit
        links = CredentialProjector().rebuild(store.read_events()).links
        assert len(links) == 1
        assert links[args["credential_id"]].status == ("active" if kind == "issue" else "revoked")
    finally:
        if durable:
            store.close()

    if durable:
        reopened = DurableGameplayEventStore(database)
        try:
            assert reopened.export_snapshot() == after_competing_commit
            assert CredentialProjector().rebuild(reopened.read_events()).links == links
        finally:
            reopened.close()


@pytest.mark.parametrize("kind", ["issue", "revoke", "supersede"])
def test_credential_replay_boundaries_for_each_command(kind: str, monkeypatch: pytest.MonkeyPatch) -> None:
    store, _, service = _setup()
    if kind != "issue":
        _issue(service)
    command, args = _credential_command(service, kind)
    first = command(**args)
    assert first.committed
    before = store.read_events()
    replay = command(**args)
    assert replay == first.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
    with pytest.raises(CredentialRuntimeError, match="^idempotency_key_reused$"):
        command(**(args | {"command_id": "cmd:changed"}))
    monkeypatch.setattr(store, "get_by_idempotency", lambda *_: None)
    with pytest.raises(CredentialRuntimeError, match="^credential_idempotency_missing_result$"):
        command(**args)
    assert store.read_events() == before


@pytest.mark.parametrize("kind", ["issue", "revoke", "supersede"])
def test_credential_stale_commit_rejects_without_partial_writes(kind: str, monkeypatch: pytest.MonkeyPatch) -> None:
    store, _, service = _setup()
    if kind != "issue":
        _issue(service)
    command, args = _credential_command(service, kind)
    before = store.read_events()
    append = store.append_batch

    def append_with_stale_revision(batch, **kwargs):
        stream = "gameplay:ownership" if kind == "issue" else "gameplay:credentials"
        batch["expected_stream_revisions"][stream] -= 1
        return append(batch, **kwargs)

    monkeypatch.setattr(store, "append_batch", append_with_stale_revision)
    result = command(**args)
    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "revision_conflict"
    assert store.read_events() == before


def test_bond_credential_issue_pins_its_scope_stream_and_rejects_stale_revision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store, _, service = _setup()
    bond_ref = "bond:credential-cas"
    bond_stream = bond_fact_type_id("asset:title")
    assert OwnershipAuthorityService(store=store).grant_bond(
        command_id="cmd:credential-cas-bond",
        bond_ref=bond_ref,
        subject_ref="actor:alice",
        target_ref=ASSET,
        bond_type="ownership",
        scope="asset:title",
        term_expires_at=20,
        source_event_ref=store.read_events()[0].event_id,
        world_tick=1,
        expected_ownership_revision=store.get_stream_head(bond_stream),
        idempotency_key=bond_ref,
        causation_id="cause",
        correlation_id="corr",
    ).committed
    service.activate_v2_authority()
    command, args = _credential_command(service, "issue")
    args.pop("right_id")
    args.update(bond_ref=bond_ref, world_tick=2)
    before = store.read_events()
    append = store.append_batch

    def append_with_stale_bond_revision(batch, **kwargs):
        if batch["command_id"] == args["command_id"] and bond_stream in batch["expected_stream_revisions"]:
            batch["expected_stream_revisions"][bond_stream] -= 1
        return append(batch, **kwargs)

    monkeypatch.setattr(store, "append_batch", append_with_stale_bond_revision)
    result = command(**args)

    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "revision_conflict"
    assert store.read_events() == before


@pytest.mark.parametrize("checkpoint_stage", ["before-issue", "after-issue"])
@pytest.mark.parametrize("schema_version", [1, 2, 3], ids=["legacy-v1", "right-v2", "bond-v3"])
def test_credential_retry_and_presentation_across_checkpoint_tail(
    tmp_path, monkeypatch, schema_version, checkpoint_stage,
):
    from app.gameplay.replay import GameplayProjectionReplay

    database = tmp_path / "credential-recovery.sqlite"
    store = DurableGameplayEventStore(database)
    try:
        _, registry, service = _setup(store)
        command, issue_args = _credential_command(service, "issue")
        if schema_version == 3:
            bond_ref = "bond:observatory-recovery"
            assert OwnershipAuthorityService(store=store).grant_bond(
                command_id="cmd:recovery-bond", bond_ref=bond_ref,
                subject_ref="actor:alice", target_ref=ASSET, bond_type="ownership",
                scope="asset:title", term_expires_at=10,
                source_event_ref=store.read_events()[0].event_id, world_tick=1,
                expected_ownership_revision=store.get_stream_head(bond_fact_type_id("asset:title")),
                idempotency_key=bond_ref, causation_id="cause", correlation_id="corr",
            ).committed
            issue_args.pop("right_id")
            issue_args.update(bond_ref=bond_ref, world_tick=2)
        if schema_version > 1:
            service.activate_v2_authority()
            # Match the existing provisioned-fence rejection contract.
            for stream_id in (credential_link_stream_id(issue_args["credential_id"]),
                              credential_holder_stream_id(issue_args["credential_item_ref"])):
                store.register_authority_stream(
                    stream_id, service._AUTHORITY_SCOPE, service._V2_AUTHORITY_EPOCH,
                    service._V2_PRINCIPAL,
                )
        replay = GameplayProjectionReplay(
            projector_id="credential:captured-read-recovery", projector_version="1",
        )
        if checkpoint_stage == "before-issue":
            checkpoint = replay.create_checkpoint(store.read_events())
            store.save_projection_checkpoint(checkpoint)

        inventory = InventoryAuthorityService(store=store, registry=registry)
        read_events = store.read_events
        after_competing_commit = None

        def read_during_inventory_update():
            nonlocal after_competing_commit
            events = read_events()
            monkeypatch.setattr(store, "read_events", read_events)
            assert inventory.create_container(
                command_id="cmd:recovery-competing-bag", actor_ref="actor:alice",
                spec=ContainerSpec("container:recovery-competing-bag", 1, 1, 2),
                idempotency_key="recovery-competing-bag", causation_id="cause",
                correlation_id="corr",
            ).committed
            after_competing_commit = store.export_snapshot()
            return events

        monkeypatch.setattr(store, "read_events", read_during_inventory_update)
        rejected = command(**issue_args)
        assert not rejected.committed
        assert rejected.failure.error_code == "revision_conflict"
        assert after_competing_commit is not None
        assert store.export_snapshot() == after_competing_commit
        store.close()
        store = DurableGameplayEventStore(database)
        assert store.export_snapshot() == after_competing_commit
        service = CredentialAuthorityService(store=store, inventory_registry=registry)
        if schema_version > 1:
            service.activate_v2_authority()
        assert store.export_snapshot() == after_competing_commit
        issued = service.issue_credential(**issue_args)
        assert issued.committed
        assert store.get_transaction(issued.transaction_id).events[0].schema_version == schema_version
        if checkpoint_stage == "after-issue":
            checkpoint = replay.create_checkpoint(store.read_events())
            store.save_projection_checkpoint(checkpoint)

        active = CredentialProjector().rebuild(store.read_events())
        assert active.links[issue_args["credential_id"]].status == "active"
        validator = CredentialPresentationValidator(store=store, inventory_registry=registry)
        presented = validator.verify_right_holder_presentation(
            credential_id=issue_args["credential_id"], presenter_ref="actor:alice", world_tick=9,
        )
        assert presented.authorized
        if schema_version == 3:
            expired = validator.verify_right_holder_presentation(
                credential_id=issue_args["credential_id"], presenter_ref="actor:alice", world_tick=10,
            )
            assert not expired.authorized
            assert expired.error_code == "ownership_bond_expired"
        active_snapshot = store.export_snapshot()
        store.close()
        store = DurableGameplayEventStore(database)
        assert store.export_snapshot() == active_snapshot
        assert CredentialProjector().rebuild(store.read_events()) == active
        validator = CredentialPresentationValidator(store=store, inventory_registry=registry)
        assert validator.verify_right_holder_presentation(
            credential_id=issue_args["credential_id"], presenter_ref="actor:alice", world_tick=9,
        ) == presented
        assert store.export_snapshot() == active_snapshot

        service = CredentialAuthorityService(store=store, inventory_registry=registry)
        if schema_version > 1:
            service.activate_v2_authority()
        revoke, revoke_args = _credential_command(service, "revoke")
        revoked = revoke(**revoke_args)
        assert revoked.committed
        events = store.read_events()
        tail = [event for event in events if event.global_sequence > checkpoint.last_global_sequence]
        assert tail
        persisted = store.get_projection_checkpoint(checkpoint.checkpoint_id)
        assert persisted == checkpoint
        full = replay.full_replay(events)
        resumed = replay.checkpoint_plus_tail_replay(persisted, tail)
        assert full.succeeded and resumed.succeeded
        assert resumed.state == full.state
        assert resumed.source_revision_vector == full.source_revision_vector
        assert resumed.applied_event_ids == full.applied_event_ids
        assert resumed.last_global_sequence == full.last_global_sequence
        assert resumed.projection_hash == full.projection_hash
        projection = CredentialProjector().rebuild(events)
        assert projection.links[issue_args["credential_id"]].status == "revoked"
        committed = store.export_snapshot()
        store.close()
        store = DurableGameplayEventStore(database)
        assert store.export_snapshot() == committed
        assert CredentialProjector().rebuild(store.read_events()) == projection
        validator = CredentialPresentationValidator(store=store, inventory_registry=registry)
        denied = validator.verify_right_holder_presentation(
            credential_id=issue_args["credential_id"], presenter_ref="actor:alice", world_tick=9,
        )
        assert not denied.authorized
        assert denied.error_code == "credential_not_active"
        service = CredentialAuthorityService(store=store, inventory_registry=registry)
        if schema_version > 1:
            service.activate_v2_authority()
        assert service.issue_credential(**issue_args) == issued.model_copy(
            update={"idempotency_status": "duplicate_replayed"}, deep=True,
        )
        assert service.revoke_credential(**revoke_args) == revoked.model_copy(
            update={"idempotency_status": "duplicate_replayed"}, deep=True,
        )
        with pytest.raises(CredentialRuntimeError, match="^credential_not_active$"):
            service.revoke_credential(**(revoke_args | {
                "command_id": "cmd:recovery-fresh-revoke", "idempotency_key": "recovery-fresh-revoke",
            }))
        assert store.export_snapshot() == committed
    finally:
        store.close()
