from decimal import Decimal

import pytest

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.facility_integrity_runtime import FacilityIntegrityAuthority
from app.gameplay.pool_runtime import PoolDefinition, PoolThreshold
from app.gameplay.place_passability_runtime import (
    PlacePassabilityAssessment,
    PlacePassabilityAuthority,
)
from app.gameplay.settlement_plan import build_atomic_event_batch
from app.gameplay.information_runtime import InformationAuthority
from app.gameplay.m6_5_siege_runtime import (
    DEFAULT_MORALE_DEFINITIONS,
    build_m6_5_siege_runtime,
    load_m6_5_package,
)
from app.gameplay.organization_qualification_runtime import (
    OrganizationQualificationAuthority,
    QualificationCommand,
    qualification_stream,
)
from app.gameplay.read_as import GameplayReadAs
from app.gameplay.replay import GameplayProjectionReplay
from test_siege_information_runtime import REPORT_AUTHORITY, REPORT_SECRET, _signed_report_receipt


GATE = "gate-03"
INTEGRITY = "fact:facility:gate-03:integrity"
PLACE_STREAM = "place:gate-03:passability"
PLACE_FACT = "fact:place:gate-03:passability"
ORGANIZATION = "organization:garrison:east@1"
PRINCIPAL = "character:garrison-reader"
FACTION = "faction:zhaoling-garrison"


def _reader(store):
    return GameplayReadAs(
        authority=InformationAuthority(store=store),
        registry=load_m6_5_package().registry,
        presence=PlacePassabilityAuthority(store=store),
    )


def _read_presence(store, *, tick=20, principal=PRINCIPAL, place_ref=GATE):
    before = store.export_snapshot()
    result = _reader(store).read_as(
        principal=principal,
        scope={"place_ref": place_ref, "organization_ref": ORGANIZATION},
        as_of_tick=tick,
        authoritative_tick=40,
        fact_types=(PLACE_FACT,),
    )
    assert store.export_snapshot() == before
    return result


def _grant(store, *, selector=FACTION, effective_to_tick=None):
    command = QualificationCommand(
        command_id="qualification:presence-reader",
        idempotency_key="qualification:presence-reader",
        organization_ref=ORGANIZATION,
        subject_ref=PRINCIPAL,
        selector=selector,
        qualification_state="granted",
        effective_from_tick=5,
        effective_to_tick=effective_to_tick,
        expected_revision=0,
    )
    assert OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(command).committed
    return command


def _commit_presence(store, *, event_time=20, state="blocked", breach=None, expected_revision=0):
    breach = breach or _breach(store)
    evidence = _presence_evidence(store)
    authority = _authority(
        store,
        PlacePassabilityAssessment(
            state=state,
            assessment_ref="resolver:gate-clearance@1",
            read_stream_revisions={
                breach.stream_id: breach.stream_revision,
                evidence.stream_id: evidence.stream_revision,
            },
            source_event_ids=(breach.event_id, evidence.event_id),
        ),
        evidence_event_principals={"population.presence.spawned": "population.presence_authority"},
    )
    assert authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=expected_revision,
        event_time=event_time,
    ).committed


def test_presence_read_as_returns_qualified_historical_fact_without_writes():
    store = _store()
    _grant(store)
    _commit_presence(store)
    assert _read_presence(store, tick=19).facts == ()
    fact, = _read_presence(store, tick=22).facts
    assert fact.value == {"place_ref": GATE, "state": "blocked"}
    assert fact.source_owner_ref == "Presence"
    assert (fact.source_revision, fact.event_time, fact.freshness) == (1, 20, 2)
    assert _read_presence(store, principal="character:other-reader").facts == ()


@pytest.mark.parametrize("qualification", ["missing", "wrong_faction", "expired", "revoked", "unknown"])
def test_presence_read_as_hides_fact_without_current_historical_qualification(qualification):
    store = _store()
    _commit_presence(store)
    if qualification == "wrong_faction":
        _grant(store, selector="faction:other-garrison")
    elif qualification == "expired":
        _grant(store, effective_to_tick=21)
        assert len(_read_presence(store, tick=20).facts) == 1
        assert _read_presence(store, tick=21).facts == ()
        return
    elif qualification in {"revoked", "unknown"}:
        grant = _grant(store)
        grant_event = store.read_stream(qualification_stream(ORGANIZATION, PRINCIPAL, FACTION))[0]
        update = grant.model_copy(update={
            "command_id": "qualification:presence-reader:update",
            "idempotency_key": "qualification:presence-reader:update",
            "qualification_state": qualification,
            "effective_from_tick": 20,
            "expected_revision": 1,
            "supersedes_event_id": grant_event.event_id,
        })
        assert OrganizationQualificationAuthority(store, current_tick=lambda: 15).record(update).committed
    assert _read_presence(store).facts == ()


def test_presence_read_as_rejects_place_outside_fact_type_scope():
    store = _store()
    _grant(store)
    _commit_presence(store)
    before = store.export_snapshot()
    with pytest.raises(ValueError, match="read_as_scope_invalid"):
        _read_presence(store, place_ref="gate-04")
    assert store.export_snapshot() == before


def test_presence_read_as_rejects_future_tick():
    store = _store()
    before = store.export_snapshot()
    with pytest.raises(ValueError, match="read_as_scope_invalid"):
        _reader(store).read_as(
            principal=PRINCIPAL,
            scope={"place_ref": GATE, "organization_ref": ORGANIZATION},
            as_of_tick=41,
            authoritative_tick=40,
            fact_types=(PLACE_FACT,),
        )
    assert store.export_snapshot() == before


def test_presence_read_as_hides_legacy_untimed_event():
    store = _store()
    _grant(store)
    _commit_presence(store, event_time=None)
    assert PlacePassabilityAuthority(store=store).state(GATE) == "blocked"
    assert _read_presence(store).facts == ()


@pytest.mark.parametrize("owner", ["Presence", "Morale"])
def test_siege_runtime_reader_uses_both_registered_domain_fact_types(owner):
    store = _store()
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        information_report_authority_secrets={REPORT_AUTHORITY: REPORT_SECRET},
    )
    _grant(store)
    if owner == "Presence":
        _commit_presence(store)
        scope = {"organization_ref": ORGANIZATION, "place_ref": GATE}
        fact_type = PLACE_FACT
    else:
        initialized = runtime.morale.initialize(
            organization_ref=ORGANIZATION, role_ref="role:garrison-defender@1",
            command_id="morale:init:reader", idempotency_key="morale:init:reader", event_time=20,
        )
        assert initialized.committed
        source_event = store.get_event(initialized.committed_event_ids[0])
        receipt = _signed_report_receipt(
            source_event, receipt_id="receipt:runtime-reader", report_ref="report:runtime-reader",
            recipient_ref=PRINCIPAL, effective_from=20, effective_to=60,
        )
        assert runtime.information.publish_siege_report(receipt=receipt, world_now=20).committed
        scope = {"organization_ref": ORGANIZATION, "role_ref": "role:garrison-defender@1"}
        fact_type = "fact:unit:garrison-east:morale"
    before = store.export_snapshot()
    fact, = runtime.read_as.read_as(
        principal=PRINCIPAL, scope=scope, as_of_tick=20,
        authoritative_tick=20, fact_types=(fact_type,),
    ).facts
    assert fact.source_owner_ref == owner
    assert store.export_snapshot() == before


def test_presence_read_as_hides_fact_with_incomplete_receipt():
    store = _store()
    _grant(store)
    _commit_presence(store)
    event = store.read_stream(PLACE_STREAM)[0]
    transaction = store.get_transaction(event.transaction_id)
    key = (transaction.idempotency_record.principal_ref, transaction.idempotency_record.idempotency_key)
    result = store.get_by_idempotency(*key)
    store._idempotency_results[key] = result.model_copy(update={"resulting_stream_revisions": {}}, deep=True)
    assert _read_presence(store).facts == ()


def test_presence_read_as_reopens_and_rebuilds_nonempty_checkpoint_tail(tmp_path):
    registry = create_stormnight_event_schema_registry()
    path = tmp_path / "presence.sqlite"
    store = DurableGameplayEventStore(path, event_schema_registry=registry)
    try:
        grant = _grant(store)
        _commit_presence(store)
        expected = _read_presence(store)
        replay = GameplayProjectionReplay(projector_id="test.presence-read-as", projector_version="1")
        checkpoint = replay.create_checkpoint(store.read_events())
        store.save_projection_checkpoint(checkpoint)
    finally:
        store.close()

    reopened = DurableGameplayEventStore(path, event_schema_registry=registry)
    try:
        assert _read_presence(reopened) == expected
        facility = _integrity_authority(reopened)
        for revision, delta, command in [(3, Decimal("61"), "repair"), (5, Decimal("-61"), "damage-again")]:
            result = facility.apply_delta(
                gate_ref=GATE, delta=delta, reason_code="damage",
                command_id=command, idempotency_key=command, expected_revision=revision,
                causation_id=f"impact:{command}", correlation_id="corr:gate",
            )
            assert result.committed
        breach = reopened.get_event(result.committed_event_ids[-1])
        _commit_presence(reopened, event_time=30, state="passable", breach=breach, expected_revision=1)
        assert _read_presence(reopened, tick=29).facts[0].value["state"] == "blocked"
        assert _read_presence(reopened, tick=30).facts[0].value["state"] == "passable"

        grant_event = reopened.read_stream(qualification_stream(ORGANIZATION, PRINCIPAL, FACTION))[0]
        revoke = grant.model_copy(update={
            "command_id": "qualification:presence-reader:revoke",
            "idempotency_key": "qualification:presence-reader:revoke",
            "qualification_state": "revoked",
            "effective_from_tick": 35,
            "expected_revision": 1,
            "supersedes_event_id": grant_event.event_id,
        })
        assert OrganizationQualificationAuthority(reopened, current_tick=lambda: 32).record(revoke).committed
        assert len(_read_presence(reopened, tick=34).facts) == 1
        assert _read_presence(reopened, tick=35).facts == ()
        saved = reopened.get_projection_checkpoint(checkpoint.checkpoint_id)
        assert saved == checkpoint
        tail = [event for event in reopened.read_events() if event.global_sequence > saved.last_global_sequence]
        assert tail
        full = replay.full_replay(reopened.read_events())
        recovered = replay.checkpoint_plus_tail_replay(saved, tail)
        assert full.succeeded and recovered.succeeded
        assert recovered.state == full.state
        assert recovered.source_revision_vector == full.source_revision_vector
        assert recovered.applied_event_ids == full.applied_event_ids
    finally:
        reopened.close()


def _store():
    return GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())


def _integrity_authority(store):
    return FacilityIntegrityAuthority(store=store, definitions={
        GATE: PoolDefinition(
            fact_type=INTEGRITY,
            lower=Decimal("0"),
            upper=Decimal("100"),
            initial=Decimal("100"),
            thresholds=(PoolThreshold("breach", Decimal("40"), Decimal("45")),),
        ),
    })


def _breach(store):
    authority = _integrity_authority(store)
    assert authority.initialize(
        gate_ref=GATE, command_id="gate:init", idempotency_key="gate:init",
        causation_id="cause:init", correlation_id="corr:gate",
    ).committed
    result = authority.apply_delta(
        gate_ref=GATE, delta=Decimal("-61"), reason_code="damage",
        command_id="gate:damage", idempotency_key="gate:damage", expected_revision=1,
        causation_id="impact:gate", correlation_id="corr:gate",
    )
    return store.get_event(result.committed_event_ids[-1])


def _presence_evidence(store):
    result = store.append_batch(build_atomic_event_batch(
        command_id="presence:gate-evidence",
        principal_ref="population.presence_authority",
        stream_id="presence:gate-03:clearance",
        expected_revision=0,
        event_specs=(("population.presence.spawned", {
            "world_ref": "gate-03",
            "gate_ref": GATE,
            "clearance": "open",
        }),),
        idempotency_key="presence:gate-evidence",
        causation_id="presence:assessment-input",
        correlation_id="corr:gate",
    ))
    assert result.committed
    return store.get_event(result.committed_event_ids[0])


def _authority(store, assessment, *, evidence_event_principals=None):
    return PlacePassabilityAuthority(
        store=store,
        resolver=lambda _gate_ref, _breach: assessment,
        evidence_event_principals=evidence_event_principals,
    )


def test_breach_does_not_write_passability_until_presence_commits_its_decision():
    store = _store()
    breach = _breach(store)
    presence_input = _presence_evidence(store)
    assert store.read_stream(PLACE_STREAM) == []
    decision = PlacePassabilityAssessment(
        state="passable",
        assessment_ref="resolver:gate-clearance@1",
        read_stream_revisions={
            INTEGRITY: store.get_stream_head(INTEGRITY),
            presence_input.stream_id: presence_input.stream_revision,
        },
        source_event_ids=(breach.event_id, presence_input.event_id),
    )
    authority = PlacePassabilityAuthority(
        store=store,
        resolver=lambda _gate_ref, _breach: decision,
        evidence_event_principals={
            "population.presence.spawned": "population.presence_authority",
        },
    )

    result = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
    )

    assert result.committed
    assert authority.state(GATE) == "passable"
    event = store.read_stream(PLACE_STREAM)[0]
    assert event.visibility_policy == "project"
    assert store.transaction_owns_event(
        transaction_id=event.transaction_id,
        event_id=event.event_id,
        principal_ref="population.presence_authority",
    )
    assert event.payload["source_event_ids"] == [breach.event_id, presence_input.event_id]

    later_impact = _integrity_authority(store).apply_delta(
        gate_ref=GATE, delta=Decimal("-1"), reason_code="damage",
        command_id="gate:later-impact", idempotency_key="gate:later-impact", expected_revision=3,
        causation_id="impact:gate:later", correlation_id="corr:gate",
    )
    retry = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
    )
    assert later_impact.committed
    assert retry.committed and retry.idempotency_status == "duplicate_replayed"
    assert retry.committed_event_ids == result.committed_event_ids
    restored = GameplayEventStore.from_snapshot(store.export_snapshot())
    assert PlacePassabilityAuthority(store=restored).state(GATE) == "passable"


def test_place_state_rejects_incomplete_durable_receipt():
    store = _store()
    breach = _breach(store)
    presence_input = _presence_evidence(store)
    decision = PlacePassabilityAssessment(
        state="passable",
        assessment_ref="resolver:gate-clearance@1",
        read_stream_revisions={
            INTEGRITY: store.get_stream_head(INTEGRITY),
            presence_input.stream_id: presence_input.stream_revision,
        },
        source_event_ids=(breach.event_id, presence_input.event_id),
    )
    authority = _authority(
        store,
        decision,
        evidence_event_principals={
            "population.presence.spawned": "population.presence_authority",
        },
    )
    result = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
    )
    assert result.committed

    event = store.read_stream(PLACE_STREAM)[0]
    transaction = store.get_transaction(event.transaction_id)
    assert transaction is not None
    idempotency = transaction.idempotency_record
    receipt_key = (idempotency.principal_ref, idempotency.idempotency_key)
    original_result = store.get_by_idempotency(*receipt_key)
    assert original_result is not None
    store._idempotency_results[receipt_key] = original_result.model_copy(
        update={"resulting_stream_revisions": {}}, deep=True
    )

    with pytest.raises(ValueError, match="^place_passability_history_invalid$"):
        authority.state(GATE)


def test_legacy_presence_retry_rejects_incomplete_receipt_without_writing():
    store = _store()
    breach = _breach(store)
    presence_input = _presence_evidence(store)
    decision = PlacePassabilityAssessment(
        state="passable",
        assessment_ref="resolver:gate-clearance@1",
        read_stream_revisions={
            INTEGRITY: store.get_stream_head(INTEGRITY),
            presence_input.stream_id: presence_input.stream_revision,
        },
        source_event_ids=(breach.event_id, presence_input.event_id),
    )
    authority = PlacePassabilityAuthority(
        store=store,
        resolver=lambda _gate_ref, _breach: decision,
        evidence_event_principals={
            "population.presence.spawned": "population.presence_authority",
        },
    )
    first = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
    )
    assert first.committed
    store._idempotency_results[("population.presence_authority", first.command_id)] = (
        first.model_copy(update={"committed_event_ids": []}, deep=True)
    )
    before = store.export_snapshot()

    replay = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
    )

    assert not replay.committed
    assert replay.failure.error_code == "presence_replay_event_count_mismatch"
    assert store.export_snapshot() == before


def test_place_assessment_rejects_incomplete_breach_transaction_receipt_without_writing():
    store = _store()
    breach = _breach(store)
    presence_input = _presence_evidence(store)
    transaction = store.get_transaction(breach.transaction_id)
    assert transaction is not None
    assert len(transaction.events) == 2
    idempotency = transaction.idempotency_record
    receipt_key = (idempotency.principal_ref, idempotency.idempotency_key)
    original_result = store.get_by_idempotency(*receipt_key)
    assert original_result is not None
    store._idempotency_results[receipt_key] = original_result.model_copy(
        update={"committed_event_ids": [breach.event_id]}, deep=True
    )
    decision = PlacePassabilityAssessment(
        state="passable",
        assessment_ref="resolver:gate-clearance@1",
        read_stream_revisions={
            INTEGRITY: store.get_stream_head(INTEGRITY),
            presence_input.stream_id: presence_input.stream_revision,
        },
        source_event_ids=(breach.event_id, presence_input.event_id),
    )
    authority = _authority(
        store,
        decision,
        evidence_event_principals={
            "population.presence.spawned": "population.presence_authority",
        },
    )
    before = store.export_snapshot()

    result = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
    )

    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "place_breach_source_invalid"
    assert store.export_snapshot() == before


def test_place_assessment_rejects_incomplete_presence_evidence_receipt_without_writing():
    store = _store()
    breach = _breach(store)
    presence_input = _presence_evidence(store)
    transaction = store.get_transaction(presence_input.transaction_id)
    assert transaction is not None
    idempotency = transaction.idempotency_record
    receipt_key = (idempotency.principal_ref, idempotency.idempotency_key)
    original_result = store.get_by_idempotency(*receipt_key)
    assert original_result is not None
    store._idempotency_results[receipt_key] = original_result.model_copy(
        update={"committed_event_ids": []}, deep=True
    )
    decision = PlacePassabilityAssessment(
        state="passable",
        assessment_ref="resolver:gate-clearance@1",
        read_stream_revisions={
            INTEGRITY: store.get_stream_head(INTEGRITY),
            presence_input.stream_id: presence_input.stream_revision,
        },
        source_event_ids=(breach.event_id, presence_input.event_id),
    )
    authority = _authority(
        store,
        decision,
        evidence_event_principals={
            "population.presence.spawned": "population.presence_authority",
        },
    )
    before = store.export_snapshot()

    result = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
    )

    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "place_assessment_evidence_invalid"
    assert store.export_snapshot() == before


def test_missing_presence_assessment_returns_unknown_without_writing():
    store = _store()
    breach = _breach(store)
    authority = _authority(store, None)
    before = store.export_snapshot()

    result = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
    )

    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "place_assessment_unknown"
    assert store.export_snapshot() == before


def test_breach_without_independent_presence_evidence_returns_unknown():
    store = _store()
    breach = _breach(store)
    decision = PlacePassabilityAssessment(
        state="passable",
        assessment_ref="resolver:gate-clearance@1",
        read_stream_revisions={INTEGRITY: store.get_stream_head(INTEGRITY)},
        source_event_ids=(breach.event_id,),
    )
    authority = _authority(store, decision)
    before = store.export_snapshot()

    result = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
    )

    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "place_assessment_unknown"
    assert store.export_snapshot() == before


def test_presence_assessment_rejects_stale_integrity_revision_without_writing():
    store = _store()
    breach = _breach(store)
    presence_input = _presence_evidence(store)
    decision = PlacePassabilityAssessment(
        state="blocked",
        assessment_ref="resolver:gate-clearance@1",
        read_stream_revisions={
            INTEGRITY: breach.stream_revision,
            presence_input.stream_id: presence_input.stream_revision,
        },
        source_event_ids=(breach.event_id, presence_input.event_id),
    )
    authority = _authority(
        store,
        decision,
        evidence_event_principals={
            "population.presence.spawned": "population.presence_authority",
        },
    )
    _integrity_authority(store).apply_delta(
        gate_ref=GATE, delta=Decimal("-1"), reason_code="damage",
        command_id="gate:later-impact", idempotency_key="gate:later-impact", expected_revision=3,
        causation_id="impact:gate:later", correlation_id="corr:gate",
    )
    before = store.export_snapshot()

    result = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
    )

    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "place_assessment_source_stale"
    assert store.export_snapshot() == before


def test_place_passability_event_is_registered_in_factory_and_graph_registry():
    from app.gameplay.event_schema_registry import gameplay_schema_event_types
    from app.models.fact_type import FACT_TYPE_REGISTRY

    registry = create_stormnight_event_schema_registry()
    event_type = "gameplay.presence.place_passability_changed"
    assert registry.get(event_type, 1) is not None
    assert event_type in set(gameplay_schema_event_types())
    assert FACT_TYPE_REGISTRY.domain_for(FACT_TYPE_REGISTRY.from_event_type(event_type)) == "presence"


def test_place_passability_state_at_rebuilds_only_events_at_or_before_tick():
    store = _store()
    breach = _breach(store)
    evidence = _presence_evidence(store)
    authority = _authority(
        store,
        PlacePassabilityAssessment(
            state="blocked",
            assessment_ref="resolver:gate-clearance@1",
            read_stream_revisions={
                breach.stream_id: breach.stream_revision,
                evidence.stream_id: evidence.stream_revision,
            },
            source_event_ids=(breach.event_id, evidence.event_id),
        ),
        evidence_event_principals={"population.presence.spawned": "population.presence_authority"},
    )
    result = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=breach.event_id,
        expected_revision=0,
        event_time=20,
    )
    assert result.committed
    assert authority.state_at(GATE, 19) == ("unknown", 0, 0)
    assert authority.state_at(GATE, 20) == ("blocked", 20, 1)


def test_place_passability_rejects_unowned_breach_source_without_writing():
    store = _store()
    source = store.append_batch(build_atomic_event_batch(
        command_id="untrusted:breach",
        principal_ref="actor:untrusted",
        stream_id=INTEGRITY,
        expected_revision=0,
        event_specs=(("gameplay.pool.threshold_crossed", {
            "fact_type": INTEGRITY,
            "threshold_ref": "breach",
            "direction": "enter",
            "value": "39",
        }),),
        idempotency_key="untrusted:breach",
        causation_id="untrusted:impact",
        correlation_id="corr:gate",
    ))
    source_event = store.get_event(source.committed_event_ids[0])
    decision = PlacePassabilityAssessment(
        state="passable",
        assessment_ref="resolver:gate-clearance@1",
        read_stream_revisions={INTEGRITY: 1},
        source_event_ids=(source_event.event_id,),
    )
    authority = _authority(store, decision)
    before = store.export_snapshot()

    result = authority.commit_assessment(
        gate_ref=GATE,
        breach_event_id=source_event.event_id,
        expected_revision=0,
    )

    assert not result.committed
    assert result.failure is not None
    assert result.failure.error_code == "place_breach_source_invalid"
    assert store.export_snapshot() == before
