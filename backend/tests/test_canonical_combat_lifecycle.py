from dataclasses import replace

import pytest

from app.gameplay.canonical_combat_authority import (
    CanonicalCombatThreatAuthority,
    CombatFactionRelationAuthority,
    EncounterAdmissionRequest,
    FactionRelationRequest,
)
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.services.websocket_session_auth_service import WebSocketSessionAuthService, WebSocketSessionEnrollment
from app.gameplay.settlement_plan import build_atomic_event_batch
from test_combat_settlement_threat_consumer import _sources, _owner, _attempt


def _begin(owner, source, attempt, receipt, **changes):
    values = dict(attempt=attempt, authority_result=receipt,
                  presence_event_ids=source.presence_source_event_ids,
                  life_event_ids=source.life_state_source_event_ids,
                  faction_event_id=source.faction_source_event_id,
                  world_ref=source.world_ref, timeline_ref=source.timeline_ref,
                  encounter_ref=source.encounter_ref,
                  actor_incarnation_ref=source.actor_incarnation_ref,
                  target_incarnation_ref=source.target_incarnation_ref,
                  command_id="begin:1", idempotency_key="begin:1", authorized_caller="backend:combat")
    values.update(changes)
    return owner.begin_encounter(**values)


def _hit(owner, source, attempt, receipt):
    return owner.record_confirmed_hit(
        attempt=attempt, authority_result=receipt,
        presence_event_ids=source.presence_source_event_ids, life_event_ids=source.life_state_source_event_ids,
        faction_event_id=source.faction_source_event_id, world_ref=source.world_ref,
        timeline_ref=source.timeline_ref, encounter_ref=source.encounter_ref,
        actor_incarnation_ref=source.actor_incarnation_ref, target_incarnation_ref=source.target_incarnation_ref,
        command_id="hit", idempotency_key="hit")


def _admission(source, **changes):
    values = dict(
        world_ref=source.world_ref, timeline_ref=source.timeline_ref,
        actor_ref="character:char_a", target_ref="character:char_b",
        actor_incarnation_ref=source.actor_incarnation_ref,
        target_incarnation_ref=source.target_incarnation_ref,
        presence_event_ids=source.presence_source_event_ids,
        life_event_ids=source.life_state_source_event_ids,
        faction_event_id=source.faction_source_event_id,
        session_ref="ws_session:test", principal_ref="player:test",
        allowed_actor_refs=("character:char_a",), connection_epoch=3,
        lease_expires_at=200, command_id="admit:1", idempotency_key="admit:1",
        causation_id="cause:admit", correlation_id="corr:admit", now=100,
    )
    values.update(changes)
    return EncounterAdmissionRequest(**values)


def _session_auth():
    auth = WebSocketSessionAuthService()
    credential = auth.create_trusted_local_launch_credential(
        principal_ref="player:test", allowed_actor_refs=("character:char_a",),
        issued_at=0, expires_at=200)
    result = auth.bind_session(
        WebSocketSessionEnrollment(
            credential_kind="trusted_local_launch", credential=credential, protocol_version=1),
        remote_host="127.0.0.1", now=100)
    assert result.accepted and result.binding is not None
    return auth, result.binding


def test_admitted_encounter_is_minted_from_session_and_replays_without_hit(tmp_path):
    store = DurableGameplayEventStore(tmp_path / "admission.db")
    source = _sources(store)
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))
    auth, binding = _session_auth()

    first = owner.begin_admitted_encounter(_admission(source, session_ref=binding.session_ref,
                                                       connection_epoch=binding.connection_epoch,
                                                       lease_expires_at=binding.lease_expires_at),
                                           authorized_caller="backend:combat", session_auth=auth)
    assert first.committed
    event = store.get_event(first.committed_event_ids[0])
    encounter_ref = event.payload["encounter_ref"]
    assert encounter_ref.startswith("encounter:")
    assert event.payload["session_ref"] == binding.session_ref
    assert owner.encounter_projection(world_ref=source.world_ref, timeline_ref=source.timeline_ref,
                                      encounter_ref=encounter_ref)["state"] == "active"
    replay = owner.begin_admitted_encounter(_admission(source, session_ref=binding.session_ref,
                                                        connection_epoch=binding.connection_epoch,
                                                        lease_expires_at=binding.lease_expires_at),
                                            authorized_caller="backend:combat", session_auth=auth)
    assert replay.committed and replay.idempotency_status == "duplicate_replayed"
    assert replay.committed_event_ids == first.committed_event_ids
    assert len(store.read_stream(f"gameplay:combat:encounter:{encounter_ref}")) == 1
    store.close()


def test_active_admitted_encounter_resolves_only_for_its_current_session_and_sources(tmp_path):
    store = DurableGameplayEventStore(tmp_path / "active-admission.db")
    source = _sources(store)
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))
    auth, binding = _session_auth()
    admission = _admission(
        source, session_ref=binding.session_ref,
        connection_epoch=binding.connection_epoch,
        lease_expires_at=binding.lease_expires_at,
    )
    result = owner.begin_admitted_encounter(
        admission, authorized_caller="backend:combat", session_auth=auth,
    )
    assert result.committed

    resolved = owner.resolve_active_admitted_encounter(
        session_ref=binding.session_ref,
        principal_ref=binding.principal_ref,
        connection_epoch=binding.connection_epoch,
        lease_expires_at=binding.lease_expires_at,
        now=100,
        actor_ref=admission.actor_ref,
        target_ref=admission.target_ref,
    )
    assert resolved is not None
    assert resolved["encounter_ref"] == store.get_event(result.committed_event_ids[0]).payload["encounter_ref"]
    assert resolved["source_event_ids"] == [
        *source.presence_source_event_ids,
        *source.life_state_source_event_ids,
        source.faction_source_event_id,
    ]

    assert owner.resolve_active_admitted_encounter(
        session_ref=binding.session_ref,
        principal_ref="player:other",
        connection_epoch=binding.connection_epoch,
        lease_expires_at=binding.lease_expires_at,
        now=100,
        actor_ref=admission.actor_ref,
        target_ref=admission.target_ref,
    ) is None
    assert owner.resolve_active_admitted_encounter(
        session_ref=binding.session_ref,
        principal_ref=binding.principal_ref,
        connection_epoch=binding.connection_epoch + 1,
        lease_expires_at=binding.lease_expires_at,
        now=100,
        actor_ref=admission.actor_ref,
        target_ref=admission.target_ref,
    ) is None
    assert owner.resolve_active_admitted_encounter(
        session_ref=binding.session_ref,
        principal_ref=binding.principal_ref,
        connection_epoch=binding.connection_epoch,
        lease_expires_at=binding.lease_expires_at,
        now=100,
        actor_ref=admission.actor_ref,
        target_ref="character:char_c",
    ) is None
    store.close()


def test_active_encounters_for_binding_are_scoped_and_recoverable(tmp_path):
    store = DurableGameplayEventStore(tmp_path / "binding-recovery.db")
    source = _sources(store)
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))
    auth, binding = _session_auth()
    admission = _admission(source, session_ref=binding.session_ref,
                            connection_epoch=binding.connection_epoch,
                            lease_expires_at=binding.lease_expires_at)
    result = owner.begin_admitted_encounter(admission, authorized_caller="backend:combat", session_auth=auth)
    assert result.committed

    rows = owner.active_encounters_for_binding(
        session_ref=binding.session_ref, principal_ref=binding.principal_ref,
        allowed_actor_refs=binding.allowed_actor_refs,
        connection_epoch=binding.connection_epoch,
        lease_expires_at=binding.lease_expires_at, now=100,
    )
    assert len(rows) == 1
    assert rows[0]["encounter_ref"] == store.get_event(result.committed_event_ids[0]).payload["encounter_ref"]
    assert owner.active_encounters_for_binding(
        session_ref=binding.session_ref, principal_ref="player:other",
        allowed_actor_refs=binding.allowed_actor_refs, connection_epoch=binding.connection_epoch,
        lease_expires_at=binding.lease_expires_at, now=100,
    ) == []
    store.close()


def test_active_admitted_encounter_resolution_rejects_ended_or_stale_source_cut(tmp_path):
    store = DurableGameplayEventStore(tmp_path / "ended-admission.db")
    source = _sources(store)
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))
    auth, binding = _session_auth()
    admission = _admission(
        source, session_ref=binding.session_ref,
        connection_epoch=binding.connection_epoch,
        lease_expires_at=binding.lease_expires_at,
    )
    result = owner.begin_admitted_encounter(
        admission, authorized_caller="backend:combat", session_auth=auth,
    )
    assert result.committed
    encounter = store.get_event(result.committed_event_ids[0])
    encounter_ref = encounter.payload["encounter_ref"]

    # A newer canonical faction owner event invalidates the admission source cut.
    faction_owner = CombatFactionRelationAuthority(
        store=store, authorized_callers=("backend:combat",),
    )
    changed = faction_owner.record(FactionRelationRequest(
        world_ref=source.world_ref, timeline_ref=source.timeline_ref,
        actor_ref="character:char_a", target_ref="character:char_b", hostile=False,
        command_id="faction:changed", idempotency_key="faction:changed",
        causation_id="cause:faction:changed", correlation_id="corr:faction:changed",
        authorized_caller="backend:combat",
    ))
    assert changed.committed
    assert owner.resolve_active_admitted_encounter(
        session_ref=binding.session_ref,
        principal_ref=binding.principal_ref,
        connection_epoch=binding.connection_epoch,
        lease_expires_at=binding.lease_expires_at,
        now=100,
        actor_ref=admission.actor_ref,
        target_ref=admission.target_ref,
    ) is None

    ended = owner.end_encounter(
        world_ref=source.world_ref, timeline_ref=source.timeline_ref,
        encounter_ref=encounter_ref, command_id="end:admission",
        idempotency_key="end:admission", authorized_caller="backend:combat",
        expected_revision=encounter.stream_revision, reason="finished",
    )
    assert ended.committed
    assert owner.resolve_active_admitted_encounter(
        session_ref=binding.session_ref,
        principal_ref=binding.principal_ref,
        connection_epoch=binding.connection_epoch,
        lease_expires_at=binding.lease_expires_at,
        now=100,
        actor_ref=admission.actor_ref,
        target_ref=admission.target_ref,
    ) is None
    store.close()


def test_target_reader_resolves_current_sources_without_caller_refs(tmp_path):
    store = DurableGameplayEventStore(tmp_path / "resolve.db")
    source = _sources(store)
    reader = CanonicalCombatThreatAuthority(store=store)

    resolved = reader.resolve_current_sources(
        actor_ref="character:char_a", target_ref="character:char_b",
        world_ref=source.world_ref, timeline_ref=source.timeline_ref,
    )

    assert resolved is not None
    assert resolved["eligible"] is True
    assert tuple(resolved["source_event_ids"]) == (
        *source.presence_source_event_ids,
        *source.life_state_source_event_ids,
        source.faction_source_event_id,
    )
    assert resolved["actor_incarnation_ref"] == source.actor_incarnation_ref
    assert resolved["target_incarnation_ref"] == source.target_incarnation_ref
    store.close()


def test_target_reader_returns_none_when_canonical_source_is_missing(tmp_path):
    store = DurableGameplayEventStore(tmp_path / "resolve-missing.db")
    source = _sources(store)
    reader = CanonicalCombatThreatAuthority(store=store)
    before = len(store.read_events())

    assert reader.resolve_current_sources(
        actor_ref="character:char_a", target_ref="character:char_b",
        world_ref=source.world_ref, timeline_ref="timeline:missing",
    ) is None
    assert len(store.read_events()) == before
    store.close()


@pytest.mark.parametrize("changes, code", [
    ({"allowed_actor_refs": ("character:other",)}, "encounter_admission_invalid"),
    ({"lease_expires_at": 99}, "encounter_session_expired"),
    ({"connection_epoch": 0}, "encounter_admission_invalid"),
    ({"world_ref": "world:other"}, "encounter_source_unavailable"),
])
def test_admitted_encounter_rejects_bad_binding_or_sources_without_write(tmp_path, changes, code):
    store = DurableGameplayEventStore(tmp_path / "reject.db")
    source = _sources(store)
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))
    auth, binding = _session_auth()
    changes = {"session_ref": binding.session_ref,
               "connection_epoch": binding.connection_epoch,
               "lease_expires_at": binding.lease_expires_at, **changes}
    before = len(store.read_events())
    result = owner.begin_admitted_encounter(_admission(source, **changes),
                                            authorized_caller="backend:combat",
                                            session_auth=auth)
    assert not result.committed and result.failure.error_code == code
    assert len(store.read_events()) == before
    store.close()


def test_encounter_end_clears_projection_and_rejects_new_hit_after_durable_restart(tmp_path):
    path = tmp_path / "lifecycle.db"
    store = DurableGameplayEventStore(path)
    source, attempt = _sources(store), _attempt()
    receipt = _owner(store).settle_street_combat(attempt)
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))
    begun = _begin(owner, source, attempt, receipt)
    assert begun.committed
    assert _hit(owner, source, attempt, receipt).committed
    before = owner.encounter_projection(world_ref=source.world_ref, timeline_ref=source.timeline_ref,
                                        encounter_ref=source.encounter_ref)
    assert before["state"] == "active"
    assert before["rows"] == [{"actor_ref": "character:char_a", "target_ref": "character:char_b", "threat": 20}]
    boundary = store.read_events()[-1].global_sequence
    end_args = dict(world_ref=source.world_ref, timeline_ref=source.timeline_ref, encounter_ref=source.encounter_ref,
                    command_id="end:1", idempotency_key="end:1", authorized_caller="backend:combat",
                    expected_revision=2, reason="combat-complete")
    ended = owner.end_encounter(**end_args)
    assert ended.committed
    assert owner.encounter_projection(world_ref=source.world_ref, timeline_ref=source.timeline_ref,
                                      encounter_ref=source.encounter_ref)["rows"] == []
    store.close()
    store = DurableGameplayEventStore(path)
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))
    assert owner.end_encounter(**end_args).transaction_id == ended.transaction_id
    assert not owner.end_encounter(**{**end_args, "reason": "changed"}).committed
    assert owner.encounter_projection(world_ref=source.world_ref, timeline_ref=source.timeline_ref,
                                      encounter_ref=source.encounter_ref, checkpoint_at=boundary) == before
    recovered_hit = _hit(owner, source, attempt, receipt)
    assert recovered_hit.committed and recovered_hit.idempotency_status == "duplicate_replayed"
    assert not _begin(owner, source, attempt, receipt, command_id="begin:2", idempotency_key="begin:2").committed
    # Exact receipt lookup is recovery; a fresh hit after end is forbidden.
    next_attempt = _attempt("next")
    next_receipt = _owner(store).settle_street_combat(next_attempt)
    assert not _hit(owner, source, next_attempt, next_receipt).committed
    assert len(store.read_stream(f"gameplay:combat:encounter:{source.encounter_ref}")) == 3
    store.close()


def test_encounter_replay_rejects_corrupted_transaction_payload_digest(tmp_path):
    store = GameplayEventStore()
    source, attempt = _sources(store), _attempt()
    receipt = _owner(store).settle_street_combat(attempt)
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))
    begun = _begin(owner, source, attempt, receipt)
    assert begun.committed
    transaction_index = next(index for index, tx in enumerate(store._transactions)
                             if tx.transaction_id == begun.transaction_id)
    original = store._transactions[transaction_index]
    store._transactions[transaction_index] = original.model_copy(
        update={
            "idempotency_record": original.idempotency_record.model_copy(
                update={"payload_digest": "sha256:" + "0" * 64}
            )
        },
        deep=True,
    )

    replay = _begin(owner, source, attempt, receipt)

    assert not replay.committed
    assert replay.failure.error_code == "encounter_idempotency_key_reused"
    assert len(store.read_stream(f"gameplay:combat:encounter:{source.encounter_ref}")) == 1


def test_threat_rejects_hit_before_encounter_is_begun(tmp_path):
    store = DurableGameplayEventStore(tmp_path / "unstarted.db")
    source, attempt = _sources(store), _attempt()
    receipt = _owner(store).settle_street_combat(attempt)
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))

    result = _hit(owner, source, attempt, receipt)

    assert not result.committed
    assert result.failure.error_code == "encounter_not_active"
    projection = owner.encounter_projection(world_ref=source.world_ref, timeline_ref=source.timeline_ref,
                                            encounter_ref=source.encounter_ref)
    assert projection["state"] == "unavailable"
    assert projection["rows"] == []
    store.close()


@pytest.mark.parametrize("change", ["caller", "world", "timeline", "incarnation", "receipt"])
def test_encounter_begin_rejects_untrusted_or_changed_sources_zero_write(tmp_path, change):
    store = DurableGameplayEventStore(tmp_path / f"{change}.db")
    source, attempt = _sources(store), _attempt()
    receipt = _owner(store).settle_street_combat(attempt)
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))
    changes = {"caller": {"authorized_caller": "untrusted"}, "world": {"world_ref": "world:other"},
               "timeline": {"timeline_ref": "timeline:other"}, "incarnation": {"target_incarnation_ref": "character:char_b@2"},
               "receipt": {"authority_result": receipt.model_copy(update={"transaction_id": "forged"})}}[change]
    count = len(store.read_events())
    assert not _begin(owner, source, attempt, receipt, **changes).committed
    assert len(store.read_events()) == count
    store.close()


def test_target_eligibility_is_read_only_and_rejects_superseded_life(tmp_path):
    store = DurableGameplayEventStore(tmp_path / "target.db")
    source, attempt = _sources(store), _attempt()
    owner = CanonicalCombatThreatAuthority(store=store)
    args = dict(attempt=attempt, presence_event_ids=source.presence_source_event_ids,
                life_event_ids=source.life_state_source_event_ids, faction_event_id=source.faction_source_event_id,
                world_ref=source.world_ref, timeline_ref=source.timeline_ref,
                actor_incarnation_ref=source.actor_incarnation_ref,
                target_incarnation_ref=source.target_incarnation_ref)
    before = len(store.read_events())
    assert owner.target_eligibility(**args)["eligible"]
    assert len(store.read_events()) == before
    life_stream = f"gameplay:character:life:{attempt.target_refs[0]}"
    store.append_batch(build_atomic_event_batch(
        command_id="life:despawn", principal_ref="authority:character:life-state:presence-admission",
        stream_id=life_stream, expected_revision=store.get_stream_head(life_stream), schema_version=2,
        event_specs=(("gameplay.character.life_state_changed", {"actor_ref": attempt.target_refs[0],
                       "world_ref": source.world_ref, "incarnation": 1, "from_state": "alive", "to_state": "despawned",
                       "policy_revision": "policy:character-life-state-presence-admission@1",
                       "source_presence_event_id": source.presence_source_event_ids[1],
                       "source_presence_revision": 1}),),
        idempotency_key="life:despawn", causation_id="life:despawn", correlation_id="life:despawn"))
    assert not owner.target_eligibility(**args)["eligible"]
    store.close()


@pytest.mark.parametrize("revision", [True, False, -1, 0])
def test_end_rejects_invalid_expected_revision_without_write(tmp_path, revision):
    store = DurableGameplayEventStore(tmp_path / f"revision-{revision}.db")
    owner = CanonicalCombatThreatAuthority(store=store, authorized_callers=("backend:combat",))
    before = len(store.read_events())
    result = owner.end_encounter(world_ref="world:demo", timeline_ref="timeline:main", encounter_ref="encounter:x",
                                 command_id="end", idempotency_key="end", authorized_caller="backend:combat",
                                 expected_revision=revision, reason="done")
    assert not result.committed
    assert len(store.read_events()) == before
    store.close()
