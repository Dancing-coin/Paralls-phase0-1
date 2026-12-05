from __future__ import annotations

import pytest

from app.gameplay.credential_runtime import CredentialPresentationValidator
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.land_right_runtime import (
    LandRightRuntimeError,
    LandRightTransferAuthority,
    LandRightTransferPolicy,
)
from app.gameplay.ownership_runtime import OwnershipProjector
from g3_credential_fixture import command, setup_reference


@pytest.fixture(params=["memory", "durable"])
def reference(request, tmp_path):
    store = (
        DurableGameplayEventStore(tmp_path / "land-right.sqlite")
        if request.param == "durable"
        else GameplayEventStore()
    )
    _, registry, chain = setup_reference(store=store)
    assert chain.execute("issue_credential", **command("issue_credential")).committed
    yield store, registry, chain
    if isinstance(store, DurableGameplayEventStore):
        store.close()


def authority(store, registry):
    return LandRightTransferAuthority(
        store=store,
        inventory_registry=registry,
        policies=(LandRightTransferPolicy(
            asset_ref="land:g3",
            credential_presence_container_ids=("container:g3:bag",),
        ),),
    )


def transfer(service, *, command_id="cmd:snapshot:transfer"):
    return service.transfer(
        command_id=command_id,
        asset_ref="land:g3",
        right_id="right:g3",
        from_holder_ref="actor:g3",
        to_holder_ref="actor:g4",
        credential_id="credential:g3:1",
        expected_ownership_revision=1,
        idempotency_key=f"key:{command_id}",
        causation_id="cause:g3",
        correlation_id="corr:g3",
    )


def revoke(chain):
    return chain.execute("revoke_credential", **(
        command("revoke_credential") | {"credential_id": "credential:g3:1"}
    ))


def test_transfer_uses_one_event_prefix_for_every_projector(reference, monkeypatch):
    store, registry, _ = reference
    service = authority(store, registry)
    cuts = []
    reads = []
    read_events = store.read_events

    def capture_read(*args, **kwargs):
        reads.append(kwargs)
        return read_events(*args, **kwargs)

    def capture_projector(projector):
        rebuild = projector.rebuild

        def capture(*args):
            cuts.append(args[-1])
            return rebuild(*args)

        monkeypatch.setattr(projector, "rebuild", capture)

    for owner in (service, service._credential_validator):
        for name in ("_ownership_projector", "_credential_projector", "_inventory_projector"):
            capture_projector(getattr(owner, name))
    monkeypatch.setattr(store, "read_events", capture_read)

    assert transfer(service).committed
    assert len(reads) == 1
    assert len(cuts) == 6
    assert isinstance(cuts[0], tuple)
    assert all(cut is cuts[0] for cut in cuts)


def test_revocation_after_capture_rejects_transfer_without_transfer_writes(reference, monkeypatch):
    store, registry, chain = reference
    service = authority(store, registry)
    rebuild = service._credential_projector.rebuild
    after_revoke = []

    def revoke_after_capture(events):
        projection = rebuild(events)
        assert revoke(chain).committed
        after_revoke.extend(store.read_events())
        return projection

    monkeypatch.setattr(service._credential_projector, "rebuild", revoke_after_capture)
    result = transfer(service)

    assert not result.committed
    assert result.failure.error_code == "revision_conflict"
    assert store.read_events() == after_revoke
    assert OwnershipProjector().rebuild(after_revoke).rights["right:g3"].holder_ref == "actor:g3"


def test_same_service_refreshes_after_revocation(reference):
    store, registry, chain = reference
    service = authority(store, registry)
    service._read_snapshot.read_events()
    assert revoke(chain).committed
    before = store.read_events()

    with pytest.raises(LandRightRuntimeError, match="^land_right_credential_required$"):
        transfer(service)

    assert store.read_events() == before


def test_duplicate_transfer_does_not_read_snapshot(reference, monkeypatch):
    store, registry, chain = reference
    service = authority(store, registry)
    first = transfer(service)
    assert first.committed
    assert revoke(chain).committed
    before = store.read_events()

    def unexpected_read(*args, **kwargs):
        pytest.fail("duplicate transfer read event history")

    monkeypatch.setattr(store, "read_events", unexpected_read)
    duplicate = transfer(service)
    assert duplicate.committed
    assert duplicate.idempotency_status == "duplicate_replayed"
    assert duplicate.transaction_id == first.transaction_id
    monkeypatch.undo()
    assert store.read_events() == before


def test_presentation_can_evaluate_supplied_prefix_after_revocation(reference):
    store, registry, chain = reference
    validator = CredentialPresentationValidator(store=store, inventory_registry=registry)
    events = tuple(store.read_events())
    assert revoke(chain).committed
    before = store.read_events()

    prior = validator.verify_right_holder_presentation_from_events(
        events=events, credential_id="credential:g3:1", presenter_ref="actor:g3",
    )
    current = validator.verify_right_holder_presentation(
        credential_id="credential:g3:1", presenter_ref="actor:g3",
    )

    assert prior.authorized
    assert not current.authorized
    assert current.error_code == "credential_not_active"
    assert store.read_events() == before


def test_transfer_and_duplicate_survive_durable_reopen(tmp_path):
    path = tmp_path / "reopen.sqlite"
    store = DurableGameplayEventStore(path)
    _, registry, chain = setup_reference(store=store)
    assert chain.execute("issue_credential", **command("issue_credential")).committed
    store.close()

    store = DurableGameplayEventStore(path)
    try:
        assert transfer(authority(store, registry)).committed
    finally:
        store.close()

    store = DurableGameplayEventStore(path)
    try:
        before = store.read_events()
        assert OwnershipProjector().rebuild(before).rights["right:g3"].holder_ref == "actor:g4"
        assert transfer(authority(store, registry)).idempotency_status == "duplicate_replayed"
        assert store.read_events() == before
    finally:
        store.close()
