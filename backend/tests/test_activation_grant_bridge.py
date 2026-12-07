import pytest

from app.character_agent.profile.registry import CharacterProfileRegistry
from app.gameplay.event_store import GameplayEventStore
from app.models.gameplay_grant import GrantKind, GrantStatus
from app.population_continuity.activation import ProfileActivationAuthority
from app.services.activation_grant_bridge import ActivationGrantBridge
from app.services.gameplay_grant_pipeline import GameplayGrantPipeline
from app.services.json_grant_store import JsonGrantStore
from test_identity_continuity import PROFILE_DIR, _proposal


def _setup(*, grant_store=None, event_store=None):
    store = event_store if event_store is not None else GameplayEventStore()
    registry = CharacterProfileRegistry.from_directory(PROFILE_DIR)
    bridge = ActivationGrantBridge(world_ref="world:identity")
    authority = ProfileActivationAuthority(registry=registry, store=store, activation_grant_bridge=bridge)
    pipeline = GameplayGrantPipeline(grant_store=grant_store, activation_reader=bridge.is_activated)
    bridge.bind(authority=authority, pipeline=pipeline)
    return authority, pipeline


def _grant(pipeline, *extra, holder_ref="character:char_a"):
    return pipeline.grant(
        holder_ref, GrantKind.command, "command:lead", "1.0.0", "system", 100,
        prerequisites=["activation:character:char_a", *extra], suspend_if_unmet=True,
    )


def test_committed_activation_unlocks_suspended_grant():
    authority, pipeline = _setup()
    grant = _grant(pipeline)
    assert grant.status == GrantStatus.suspended
    assert authority.commit(_proposal()).committed
    assert grant.status == GrantStatus.active
    assert authority.is_activated("character:char_a", world_ref="world:identity")


def test_activation_does_not_skip_other_prerequisites():
    authority, pipeline = _setup()
    grant = _grant(pipeline, "ability:training")
    assert authority.commit(_proposal()).committed
    (pending, unmet), = pipeline.query_suspended(grant.holder_ref)
    assert pending is grant
    assert unmet == ["ability:training"]


def test_rejected_activation_cannot_unlock_grant():
    authority, pipeline = _setup()
    grant = _grant(pipeline)
    proposal = _proposal(expected_revisions={"population:world:identity": 2})
    assert not authority.commit(proposal).committed
    assert grant.status == GrantStatus.suspended


def test_replay_recovers_grant_persistence_failure(tmp_path, monkeypatch):
    store = JsonGrantStore(tmp_path)
    authority, pipeline = _setup(grant_store=store)
    grant = _grant(pipeline, holder_ref="organization:guard")
    save = store.save
    with monkeypatch.context() as patch:
        def fail_write(_grant):
            raise OSError("storage unavailable")
        patch.setattr(store, "save", fail_write)
        with pytest.raises(OSError, match="storage unavailable"):
            authority.commit(_proposal())
    assert authority.is_activated("character:char_a", world_ref="world:identity")
    assert grant.status == GrantStatus.suspended
    assert store.get(grant.grant_id).status == GrantStatus.suspended
    _setup(grant_store=store, event_store=authority.store)
    assert store.get(grant.grant_id).status == GrantStatus.active
    assert authority.commit(_proposal()).idempotency_status == "duplicate_replayed"
    assert store.get(grant.grant_id).status == GrantStatus.active
