from dataclasses import replace
from decimal import Decimal

import pytest

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.fact_type_registry import FactTypeRegistry
from app.gameplay.information_runtime import (
    INFORMATION_KNOWLEDGE_FACT_TYPE,
    INFORMATION_REPORT_FACT_TYPE,
    InformationAuthority,
)
from app.gameplay.m6_5_siege_runtime import (
    FACILITY_V1_0_1_PACK,
    FACILITY_V1_0_2_PACK,
    M6_5_PACK,
    M6_5_RESOLVER_HANDLERS,
    MORALE_OWNER_DOMAINS,
    load_information_owner_pack,
)
from app.gameplay.morale_refold_runtime import MoraleRefoldAuthority
from app.gameplay.pool_runtime import PoolDefinition
from app.gameplay.pool_runtime import PoolAuthorityService
from app.gameplay.read_as import GameplayReadAs, GameplayReadAsError
from app.gameplay.organization_qualification_runtime import (
    OrganizationQualificationAuthority,
    QualificationCommand,
    qualification_collection_stream,
)
from app.gameplay.replay import GameplayProjectionReplay
from app.gameplay.rule_pack_validator import load_pack
from app.gameplay.settlement_plan import build_atomic_event_batch
from test_siege_information_runtime import _report_authority, _signed_report_receipt


ORGANIZATION = "organization:garrison:east@1"
ROLE = "role:garrison-defender@1"
FACTION = "faction:zhaoling-garrison"
PRINCIPAL = "character:garrison-reader"
MORALE_FACT = "fact:unit:garrison-east:morale"


def _reader(store: GameplayEventStore) -> tuple[GameplayReadAs, MoraleRefoldAuthority]:
    information = load_information_owner_pack().registry
    pack = load_pack(
        M6_5_PACK,
        handlers=M6_5_RESOLVER_HANDLERS,
        parent_packs={
            ("county_siege_facility", "1.0.1"): FACILITY_V1_0_1_PACK,
            ("county_siege_facility", "1.0.2"): FACILITY_V1_0_2_PACK,
        },
        owner_domains=MORALE_OWNER_DOMAINS,
        command_fact_outputs={
            "morale.refold": {MORALE_FACT},
            "presence.reevaluate": {"place:gate-03:passability"},
        },
    )
    morale = MoraleRefoldAuthority(
        store=store,
        definitions={
            (ORGANIZATION, ROLE): PoolDefinition(
                fact_type=MORALE_FACT,
                lower=Decimal("0"),
                upper=Decimal("100"),
                initial=Decimal("100"),
                aggregation_mode="distribution",
                refold_model_ref="morale_refold@1",
            ),
        },
    )
    reader = GameplayReadAs(
        authority=InformationAuthority(store=store),
        registry=FactTypeRegistry(
            facts={**pack.registry.facts, **information.facts},
            models={**pack.registry.models, **information.models},
            machines={**pack.registry.machines, **information.machines},
        ),
        morale=morale,
    )
    return reader, morale


def _append_initialized_pool(store: GameplayEventStore, *, event_time: int) -> None:
    batch = build_atomic_event_batch(
        command_id="morale:init:fixture",
        principal_ref="actor_gameplay.morale_domain",
        stream_id=MORALE_FACT,
        expected_revision=0,
        event_specs=(("gameplay.pool.initialized", {
            "fact_type": MORALE_FACT,
            "initial": "100",
            "bound_lower": "0",
            "bound_upper": "100",
        }),),
        idempotency_key="morale:init:fixture",
        causation_id="cause:morale:init:fixture",
        correlation_id="siege:garrison-east",
    )
    event = batch.events[0].model_copy(update={
        "event_time": event_time,
        "visibility_policy": "authority_only",
    }, deep=True)
    result = store.append_batch(batch.model_copy(update={"events": [event]}, deep=True))
    assert result.committed


def _record_qualification(
    store: GameplayEventStore,
    *,
    state: str = "granted",
    effective_from_tick: int = 5,
    effective_to_tick: int | None = None,
    expected_revision: int | None = None,
    supersedes_event_id: str | None = None,
    command_id: str = "morale-qualification:grant",
    subject_ref: str = PRINCIPAL,
    selector: str = FACTION,
):
    command = QualificationCommand(
        command_id=command_id,
        idempotency_key=command_id,
        organization_ref=ORGANIZATION,
        subject_ref=subject_ref,
        selector=selector,
        qualification_state=state,
        effective_from_tick=effective_from_tick,
        effective_to_tick=effective_to_tick,
        supersedes_event_id=supersedes_event_id,
        expected_revision=(store.get_stream_head(qualification_collection_stream(ORGANIZATION))
                           if expected_revision is None else expected_revision),
    )
    return OrganizationQualificationAuthority(
        store,
        current_tick=lambda: effective_from_tick,
    ).record(command)


def _read_morale(reader: GameplayReadAs, *, as_of_tick: int, role_ref: str = ROLE):
    return reader.read_as(
        principal=PRINCIPAL,
        scope={"organization_ref": ORGANIZATION, "role_ref": role_ref},
        as_of_tick=as_of_tick,
        authoritative_tick=as_of_tick,
        fact_types=(MORALE_FACT,),
    )


def _publish_morale_report(store, source_event, *, report_ref: str, tick: int, effective_to: int):
    receipt = _signed_report_receipt(
        source_event,
        receipt_id=f"receipt:{report_ref}",
        report_ref=report_ref,
        recipient_ref=PRINCIPAL,
        summary="Garrison morale report.",
        effective_from=0,
        effective_to=effective_to,
    )
    result = _report_authority(store).publish_siege_report(receipt=receipt, world_now=tick)
    assert result.committed, result.error_code
    return result


def _append_morale_adjustment(store: GameplayEventStore, *, event_time: int = 11):
    source_stream = "gameplay:character:life:character:defender-0"
    source = build_atomic_event_batch(
        command_id="life:alive:morale-reader",
        principal_ref="authority:character:life-state:presence-admission",
        stream_id=source_stream,
        expected_revision=0,
        event_specs=(("gameplay.character.life_state_changed", {
            "actor_ref": "character:defender-0",
            "from_state": "unknown",
            "to_state": "alive",
        }),),
        idempotency_key="life:alive:morale-reader",
        causation_id="cause:life:alive:morale-reader",
        correlation_id="siege:garrison-east",
    )
    assert store.append_batch(source).committed
    definition = PoolDefinition(
        fact_type=MORALE_FACT,
        lower=Decimal("0"),
        upper=Decimal("100"),
        initial=Decimal("100"),
        aggregation_mode="distribution",
        refold_model_ref="morale_refold@1",
    )
    result = PoolAuthorityService(
        store=store,
        definitions=(definition,),
        owner_ref="actor_gameplay.morale_domain",
        principal_ref="actor_gameplay.morale_domain",
    ).adjust(
        fact_type=MORALE_FACT,
        delta=Decimal("-25"),
        reason_code="manual_authority",
        command_id="morale:adjust:reader-tail",
        idempotency_key="morale:adjust:reader-tail",
        expected_revision=1,
        causation_id="event:life:alive:morale-reader:1",
        correlation_id="siege:garrison-east",
        model_ref="morale_refold@1",
        input_revision_vector={source_stream: 1},
        read_stream_revisions={source_stream: 1},
        event_time=event_time,
    )
    assert result.committed
    return next(
        store.get_event(event_id)
        for event_id in result.committed_event_ids
        if store.get_event(event_id).event_type == "gameplay.pool.adjusted"
    )


def test_morale_read_as_uses_latest_source_revision_delivered_to_principal():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    reader, morale = _reader(store)
    initialized = morale.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:init:delivery-aware-reader",
        idempotency_key="morale:init:delivery-aware-reader",
        event_time=5,
    )
    assert initialized.committed
    grant = _record_qualification(store, effective_from_tick=10)
    assert grant.committed
    initial_source = store.get_event(initialized.committed_event_ids[0])
    assert _read_morale(reader, as_of_tick=11).facts == ()

    _publish_morale_report(
        store, initial_source, report_ref="report:morale:revision-1", tick=12, effective_to=60,
    )
    adjusted_source = _append_morale_adjustment(store, event_time=42)
    before_second_delivery = _read_morale(reader, as_of_tick=44)
    assert len(before_second_delivery.facts) == 1
    assert before_second_delivery.facts[0].value["value"] == "100"
    assert before_second_delivery.facts[0].source_revision == 1
    assert before_second_delivery.facts[0].event_time == 5
    assert before_second_delivery.facts[0].known_time == 12
    assert before_second_delivery.facts[0].freshness == 32

    _publish_morale_report(
        store, adjusted_source, report_ref="report:morale:revision-2", tick=45, effective_to=60,
    )
    after_second_delivery = _read_morale(reader, as_of_tick=49)
    assert len(after_second_delivery.facts) == 1
    assert after_second_delivery.facts[0].value["value"] == "75"
    assert after_second_delivery.facts[0].source_revision == 2
    assert after_second_delivery.facts[0].event_time == 42
    assert after_second_delivery.facts[0].known_time == 45
    assert after_second_delivery.facts[0].freshness == 4

    assert _record_qualification(
        store,
        state="revoked",
        effective_from_tick=50,
        expected_revision=2,
        supersedes_event_id=grant.committed_event_ids[-1],
        command_id="morale-qualification:delivery-aware-revoke",
    ).committed
    before_reads = store.export_snapshot()
    assert _read_morale(reader, as_of_tick=50).facts == ()
    assert store.export_snapshot() == before_reads


def test_morale_read_as_returns_no_fact_without_historical_qualification():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    reader, _morale = _reader(store)
    before = store.export_snapshot()

    result = reader.read_as(
        principal=PRINCIPAL,
        scope={"organization_ref": ORGANIZATION, "role_ref": ROLE},
        as_of_tick=20,
        authoritative_tick=20,
        fact_types=(MORALE_FACT,),
    )

    assert result.facts == ()
    assert store.export_snapshot() == before


def test_morale_read_as_rejects_tick_beyond_authoritative_clock():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    reader, _morale = _reader(store)
    before = store.export_snapshot()

    with pytest.raises(ValueError, match="read_as_scope_invalid"):
        reader.read_as(
            principal=PRINCIPAL,
            scope={"organization_ref": ORGANIZATION, "role_ref": ROLE},
            as_of_tick=21,
            authoritative_tick=20,
            fact_types=(MORALE_FACT,),
        )
    assert store.export_snapshot() == before


def test_morale_read_as_returns_historical_pool_for_qualified_faction():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    reader, morale = _reader(store)

    initialized = morale.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:init:qualified-reader",
        idempotency_key="morale:init:qualified-reader",
        event_time=5,
    )
    assert initialized.committed
    grant = _record_qualification(store)
    assert grant.committed
    initial_source = store.get_event(initialized.committed_event_ids[0])
    _publish_morale_report(
        store, initial_source, report_ref="report:morale:qualified-reader", tick=8, effective_to=60,
    )
    adjusted_source = _append_morale_adjustment(store)

    before_adjustment = _read_morale(reader, as_of_tick=10)
    after_adjustment = _read_morale(reader, as_of_tick=11)
    assert before_adjustment.facts[0].known_time == 8
    assert after_adjustment.facts[0].value["value"] == "100"
    _publish_morale_report(
        store, adjusted_source, report_ref="report:morale:qualified-reader-revision-2",
        tick=12, effective_to=60,
    )
    before_reads = store.export_snapshot()
    after_delivery = _read_morale(reader, as_of_tick=12)

    assert before_adjustment.facts[0].value["value"] == "100"
    assert before_adjustment.facts[0].event_time == 5
    assert after_delivery.facts[0].value["value"] == "75"
    assert after_delivery.facts[0].event_time == 11
    assert after_delivery.facts[0].known_time == 12
    assert after_delivery.facts[0].source_revision == 2
    assert store.export_snapshot() == before_reads


def test_morale_read_as_isolates_role_and_faction_qualification():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    reader, morale = _reader(store)
    assert morale.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:init:scope-isolation",
        idempotency_key="morale:init:scope-isolation",
        event_time=5,
    ).committed
    assert _record_qualification(store).committed
    before = store.export_snapshot()

    wrong_role = _read_morale(reader, as_of_tick=10, role_ref="role:other-garrison@1")

    other_store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    other_reader, other_morale = _reader(other_store)
    assert other_morale.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:init:other-faction-only",
        idempotency_key="morale:init:other-faction-only",
        event_time=5,
    ).committed
    assert _record_qualification(
        other_store,
        selector="faction:other-garrison",
        command_id="qualification:other-faction",
    ).committed
    other_faction_only = _read_morale(other_reader, as_of_tick=10)

    assert wrong_role.facts == ()
    assert other_faction_only.facts == ()
    assert store.export_snapshot() == before
    assert other_store.read_stream(MORALE_FACT)
    assert other_store.export_snapshot()["events"]


def test_morale_read_as_survives_durable_reopen_with_checkpoint_tail_replay(tmp_path):
    database_path = tmp_path / "morale-reader-checkpoint-tail.db"
    registry = create_stormnight_event_schema_registry()
    store = DurableGameplayEventStore(database_path, event_schema_registry=registry)
    reader, morale = _reader(store)
    assert morale.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:init:checkpoint-tail",
        idempotency_key="morale:init:checkpoint-tail",
        event_time=5,
    ).committed
    grant = _record_qualification(store, effective_to_tick=None)
    assert grant.committed
    initial_source = store.get_event(store.read_stream(MORALE_FACT)[0].event_id)
    _publish_morale_report(
        store, initial_source, report_ref="report:morale:checkpoint-tail-revision-1",
        tick=8, effective_to=60,
    )

    replay = GameplayProjectionReplay(
        projector_id="test.morale-read-as",
        projector_version="1",
    )
    checkpoint = replay.create_checkpoint(store.read_events())
    store.save_projection_checkpoint(checkpoint)
    adjusted_source = _append_morale_adjustment(store)
    _publish_morale_report(
        store, adjusted_source, report_ref="report:morale:checkpoint-tail-revision-2",
        tick=12, effective_to=60,
    )
    assert _record_qualification(
        store,
        state="revoked",
        effective_from_tick=20,
        expected_revision=2,
        supersedes_event_id=grant.committed_event_ids[-1],
        command_id="morale-qualification:checkpoint-tail-revoke",
    ).committed
    store.close()

    reopened = DurableGameplayEventStore(database_path, event_schema_registry=registry)
    try:
        reopened_checkpoint = reopened.get_projection_checkpoint(checkpoint.checkpoint_id)
        assert reopened_checkpoint == checkpoint
        tail = [
            event for event in reopened.read_events()
            if event.global_sequence > reopened_checkpoint.last_global_sequence
        ]
        full = replay.full_replay(reopened.read_events())
        checkpoint_tail = replay.checkpoint_plus_tail_replay(reopened_checkpoint, tail)
        assert full.succeeded and checkpoint_tail.succeeded
        assert checkpoint_tail.state == full.state
        assert checkpoint_tail.source_revision_vector == full.source_revision_vector
        assert checkpoint_tail.applied_event_ids == full.applied_event_ids

        reopened_reader, _reopened_morale = _reader(reopened)
        before_reads = reopened.export_snapshot()
        historical = _read_morale(reopened_reader, as_of_tick=19)
        revoked = _read_morale(reopened_reader, as_of_tick=20)
        assert historical.facts[0].value["value"] == "75"
        assert revoked.facts == ()
        assert reopened.export_snapshot() == before_reads
        assert reopened.export_snapshot()["projection_checkpoints"] == [
            checkpoint.model_dump(mode="json")
        ]
    finally:
        reopened.close()


def test_morale_read_as_hides_expired_or_revoked_historical_qualification():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    reader, morale = _reader(store)
    assert morale.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:init:qualification-history",
        idempotency_key="morale:init:qualification-history",
        event_time=5,
    ).committed
    grant = _record_qualification(store, effective_to_tick=30)
    assert grant.committed
    initial_source = store.get_event(store.read_stream(MORALE_FACT)[0].event_id)
    _publish_morale_report(
        store, initial_source, report_ref="report:morale:qualification-expiry",
        tick=10, effective_to=60,
    )
    expired_or_revoked = _read_morale(reader, as_of_tick=30)
    still_active = _read_morale(reader, as_of_tick=29)

    assert still_active.facts
    assert expired_or_revoked.facts == ()
    revoked_store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    revoked_reader, revoked_morale = _reader(revoked_store)
    assert revoked_morale.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:init:revocation-history",
        idempotency_key="morale:init:revocation-history",
        event_time=5,
    ).committed
    perpetual_grant = _record_qualification(revoked_store, effective_to_tick=None)
    assert perpetual_grant.committed
    revoked_source = revoked_store.get_event(revoked_store.read_stream(MORALE_FACT)[0].event_id)
    _publish_morale_report(
        revoked_store, revoked_source, report_ref="report:morale:qualification-revocation",
        tick=10, effective_to=60,
    )
    assert _record_qualification(
        revoked_store,
        state="revoked",
        effective_from_tick=40,
        expected_revision=2,
        supersedes_event_id=perpetual_grant.committed_event_ids[-1],
        command_id="morale-qualification:revoke",
    ).committed
    assert _read_morale(revoked_reader, as_of_tick=39).facts
    assert _read_morale(revoked_reader, as_of_tick=40).facts == ()


def test_morale_projection_hides_pool_without_event_time():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    _reader_instance, morale = _reader(store)
    assert morale.initialize(
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        command_id="morale:init",
        idempotency_key="morale:init",
    ).committed
    before = store.export_snapshot()

    assert morale.projection_at(
        MORALE_FACT,
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        as_of_tick=20,
    ) is None
    assert store.export_snapshot() == before


def test_morale_projection_rebuilds_only_events_effective_by_requested_tick():
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    _append_initialized_pool(store, event_time=5)
    source_stream = "gameplay:character:life:character:defender-0"
    source = build_atomic_event_batch(
        command_id="life:alive:fixture",
        principal_ref="authority:character:life-state:presence-admission",
        stream_id=source_stream,
        expected_revision=0,
        event_specs=(("gameplay.character.life_state_changed", {
            "actor_ref": "character:defender-0",
            "from_state": "unknown",
            "to_state": "alive",
        }),),
        idempotency_key="life:alive:fixture",
        causation_id="cause:life:alive:fixture",
        correlation_id="siege:garrison-east",
    )
    assert store.append_batch(source).committed
    definition = PoolDefinition(
        fact_type=MORALE_FACT,
        lower=Decimal("0"),
        upper=Decimal("100"),
        initial=Decimal("100"),
        aggregation_mode="distribution",
        refold_model_ref="morale_refold@1",
    )
    PoolAuthorityService(
        store=store,
        definitions=(definition,),
        owner_ref="actor_gameplay.morale_domain",
        principal_ref="actor_gameplay.morale_domain",
    ).adjust(
        fact_type=MORALE_FACT,
        delta=Decimal("-25"),
        reason_code="manual_authority",
        command_id="morale:refold:fixture",
        idempotency_key="morale:refold:fixture",
        expected_revision=1,
        causation_id="event:life:alive:fixture:1",
        correlation_id="siege:garrison-east",
        model_ref="morale_refold@1",
        input_revision_vector={source_stream: 1},
        read_stream_revisions={source_stream: 1},
        event_time=11,
    )
    _reader_instance, morale = _reader(store)

    before_death = morale.projection_at(
        MORALE_FACT,
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        as_of_tick=10,
    )
    after_death = morale.projection_at(
        MORALE_FACT,
        organization_ref=ORGANIZATION,
        role_ref=ROLE,
        as_of_tick=11,
    )

    assert before_death is not None and before_death[0].value == Decimal("100")
    assert after_death is not None and after_death[0].value == Decimal("75")
    assert before_death[1] == 5
    assert after_death[1] == 11
    assert after_death[2] == {MORALE_FACT: 2, source_stream: 1}


def test_morale_read_as_reopens_and_preserves_checkpoint_tail_qualification_history(tmp_path):
    registry = create_stormnight_event_schema_registry()
    store_path = tmp_path / "morale-read-as.sqlite"
    store = DurableGameplayEventStore(store_path, event_schema_registry=registry)
    clock = [5]
    try:
        reader, morale = _reader(store)
        assert morale.initialize(
            organization_ref=ORGANIZATION,
            role_ref=ROLE,
            command_id="morale:init:qualified-reader",
            idempotency_key="morale:init:qualified-reader",
            event_time=5,
        ).committed

        authority = OrganizationQualificationAuthority(store, current_tick=lambda: clock[0])
        grant = QualificationCommand(
            command_id="qualification:grant:morale-reader",
            idempotency_key="qualification:grant:morale-reader",
            organization_ref=ORGANIZATION,
            subject_ref=PRINCIPAL,
            selector=FACTION,
            qualification_state="granted",
            effective_from_tick=5,
            effective_to_tick=None,
            expected_revision=0,
        )
        assert authority.record(grant).committed

        initial_source = store.get_event(store.read_stream(MORALE_FACT)[0].event_id)
        _publish_morale_report(
            store, initial_source, report_ref="report:morale:qualification-checkpoint",
            tick=8, effective_to=60,
        )

        replay = GameplayProjectionReplay(
            projector_id="test.morale-read-as-qualification",
            projector_version="1",
        )
        checkpoint = replay.create_checkpoint(store.read_events())
        store.save_projection_checkpoint(checkpoint)
        store.close()

        reopened = DurableGameplayEventStore(store_path, event_schema_registry=registry)
        try:
            reader, _morale = _reader(reopened)
            reopened_checkpoint = reopened.get_projection_checkpoint(checkpoint.checkpoint_id)
            assert reopened_checkpoint == checkpoint
            allowed = reader.read_as(
                principal=PRINCIPAL,
                scope={"organization_ref": ORGANIZATION, "role_ref": ROLE},
                as_of_tick=10,
                authoritative_tick=10,
                fact_types=(MORALE_FACT,),
            )
            assert len(allowed.facts) == 1
            assert allowed.facts[0].value["value"] == "100"

            clock[0] = 15
            grant_event_id = next(
                event.event_id for event in reopened.read_stream(qualification_collection_stream(ORGANIZATION))
                if event.event_type == "gameplay.organization.membership_qualification_recorded@2"
                and event.payload.get("subject_ref") == PRINCIPAL
                and event.payload.get("selector") == FACTION
            )
            revoke = grant.model_copy(update={
                "command_id": "qualification:revoke:morale-reader",
                "idempotency_key": "qualification:revoke:morale-reader",
                "qualification_state": "revoked",
                "effective_from_tick": 20,
                "expected_revision": 2,
                "supersedes_event_id": grant_event_id,
            })
            assert OrganizationQualificationAuthority(
                reopened, current_tick=lambda: clock[0]
            ).record(revoke).committed

            tail = [
                event for event in reopened.read_events()
                if event.global_sequence > reopened_checkpoint.last_global_sequence
            ]
            full = replay.full_replay(reopened.read_events())
            checkpoint_tail = replay.checkpoint_plus_tail_replay(reopened_checkpoint, tail)
            assert full.succeeded and checkpoint_tail.succeeded
            assert checkpoint_tail.state == full.state
            assert checkpoint_tail.source_revision_vector == full.source_revision_vector
            assert checkpoint_tail.applied_event_ids == full.applied_event_ids

            historical = reader.read_as(
                principal=PRINCIPAL,
                scope={"organization_ref": ORGANIZATION, "role_ref": ROLE},
                as_of_tick=19,
                authoritative_tick=20,
                fact_types=(MORALE_FACT,),
            )
            assert len(historical.facts) == 1

            denied = reader.read_as(
                principal=PRINCIPAL,
                scope={"organization_ref": ORGANIZATION, "role_ref": ROLE},
                as_of_tick=20,
                authoritative_tick=20,
                fact_types=(MORALE_FACT,),
            )
            assert denied.facts == ()
        finally:
            reopened.close()
    finally:
        store.close()


@pytest.mark.parametrize("kind", ["memory", "sqlite", "reopen"])
def test_morale_reader_consumes_pool_checkpoint_at_eligible_history(tmp_path, monkeypatch, kind):
    from app.gameplay.pool_runtime import PoolProjector

    path = tmp_path / "morale-pool-snapshots.db"
    schema = create_stormnight_event_schema_registry()
    store = (GameplayEventStore(event_schema_registry=schema) if kind == "memory"
             else DurableGameplayEventStore(path, event_schema_registry=schema))
    reader, morale = _reader(store)
    assert morale.initialize(
        organization_ref=ORGANIZATION, role_ref=ROLE, command_id="morale:init:pool-snapshot",
        idempotency_key="morale:init:pool-snapshot", event_time=5,
    ).committed
    grant = _record_qualification(store)
    assert grant.committed
    projector = PoolProjector()
    early = projector.create_checkpoint(store.read_stream(MORALE_FACT))
    store.save_projection_checkpoint(early)
    initial_source = store.get_event(store.read_stream(MORALE_FACT)[0].event_id)
    _publish_morale_report(
        store, initial_source, report_ref="report:morale:pool-checkpoint-revision-1",
        tick=6, effective_to=60,
    )
    adjusted_source = _append_morale_adjustment(store)
    _publish_morale_report(
        store, adjusted_source, report_ref="report:morale:pool-checkpoint-revision-2",
        tick=12, effective_to=60,
    )
    late = projector.create_checkpoint(store.read_stream(MORALE_FACT))
    store.save_projection_checkpoint(late)
    assert _record_qualification(
        store, state="revoked", effective_from_tick=20, expected_revision=2,
        supersedes_event_id=grant.committed_event_ids[-1], command_id="qualification:cp-revoke",
    ).committed
    if kind == "reopen":
        store.close()
        store = DurableGameplayEventStore(path, event_schema_registry=schema)
        reader, morale = _reader(store)
    seen = []
    original = PoolProjector._rebuild

    def observe(self, events, *, definitions=None, initial=None, previous_adjusted_value=None):
        if initial is not None:
            seen.append((initial.source_revision, tuple(event.stream_revision for event in events)))
        return original(
            self, events, definitions=definitions, initial=initial,
            previous_adjusted_value=previous_adjusted_value,
        )

    monkeypatch.setattr(PoolProjector, "_rebuild", observe)
    try:
        before = store.export_snapshot()
        early_read = _read_morale(reader, as_of_tick=8)
        assert early_read.facts[0].value["value"] == "100"
        assert seen == [(1, ())]
        current_read = _read_morale(reader, as_of_tick=15)
        assert current_read.facts[0].value["value"] == "75"
        assert seen[-1] == (2, ())
        assert _read_morale(reader, as_of_tick=20).facts == ()
        assert store.export_snapshot() == before
        restored = GameplayEventStore.from_snapshot({**before, "projection_checkpoints": []},
                                                  event_schema_registry=schema)
        full_reader, _ = _reader(restored)
        assert _read_morale(full_reader, as_of_tick=8) == early_read
        assert _read_morale(full_reader, as_of_tick=15) == current_read
        assert _read_morale(full_reader, as_of_tick=20).facts == ()
    finally:
        if kind != "memory":
            store.close()


@pytest.mark.parametrize("kind", ["memory", "sqlite"])
def test_morale_reader_hides_conflicting_pool_checkpoint_without_writes(tmp_path, kind):
    from app.gameplay.pool_runtime import PoolProjector

    schema = create_stormnight_event_schema_registry()
    store = (GameplayEventStore(event_schema_registry=schema) if kind == "memory"
             else DurableGameplayEventStore(tmp_path / "morale-conflict.db", event_schema_registry=schema))
    try:
        reader, morale = _reader(store)
        assert morale.initialize(
            organization_ref=ORGANIZATION, role_ref=ROLE,
            command_id="morale:init:conflicting-snapshot",
            idempotency_key="morale:init:conflicting-snapshot", event_time=5,
        ).committed
        assert _record_qualification(store).committed
        checkpoint = PoolProjector().create_checkpoint(store.read_stream(MORALE_FACT))
        checkpoint.state["value"] = "75"
        store.save_projection_checkpoint(checkpoint)
        before = store.export_snapshot()
        assert _read_morale(reader, as_of_tick=10).facts == ()
        assert store.export_snapshot() == before
    finally:
        if kind == "sqlite":
            store.close()


@pytest.mark.parametrize("requested", ["morale", "knowledge"])
@pytest.mark.parametrize("field", ["delay", "distortion"])
def test_report_dependent_reads_require_supported_visibility_model(requested, field):
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    reader, morale = _reader(store)
    _append_initialized_pool(store, event_time=5)
    assert _record_qualification(store, effective_from_tick=10).committed
    source, = store.read_stream(MORALE_FACT)
    _publish_morale_report(store, source, report_ref="report:morale:fixture", tick=12, effective_to=60)
    report, = store.read_events(event_type="gameplay.information.siege_report_published@1")
    delivery, = store.read_events(event_type="gameplay.social.delivery_recorded@2")
    authority = reader._authority
    assert authority.update_from_delivery(
        delivery=delivery, world_now=12, command_id="knowledge:fixture",
        idempotency_key="knowledge:fixture", correlation_id=delivery.correlation_id,
    ).committed

    def read(reader):
        if requested == "morale":
            return _read_morale(reader, as_of_tick=12)
        return reader.read_as(
            principal=PRINCIPAL, scope={"report_event_id": report.event_id}, as_of_tick=12,
            fact_types=[INFORMATION_KNOWLEDGE_FACT_TYPE],
        )

    before = store.export_snapshot()
    assert len(read(reader).facts) == 1
    declaration = reader._registry.facts[INFORMATION_REPORT_FACT_TYPE]
    facts = {
        **reader._registry.facts,
        INFORMATION_REPORT_FACT_TYPE: replace(
            declaration,
            visibility={**declaration.visibility, field: {"model_ref": "probe@1", "params": {}}},
        ),
    }
    scoped = GameplayReadAs(
        authority=authority, registry=FactTypeRegistry(facts, {}, {}), morale=morale,
    )
    with pytest.raises(GameplayReadAsError, match="^read_as_visibility_model_unavailable$"):
        read(scoped)
    assert store.export_snapshot() == before
