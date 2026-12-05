from decimal import Decimal

import pytest

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.information_runtime import InformationAuthority
from app.gameplay.m6_5_siege_runtime import (
    FACILITY_V1_0_1_PACK,
    M6_5_PACK,
    M6_5_RESOLVER_HANDLERS,
    MORALE_OWNER_DOMAINS,
)
from app.gameplay.morale_refold_runtime import MoraleRefoldAuthority
from app.gameplay.pool_runtime import PoolDefinition
from app.gameplay.pool_runtime import PoolAuthorityService
from app.gameplay.read_as import GameplayReadAs
from app.gameplay.organization_qualification_runtime import (
    OrganizationQualificationAuthority,
    QualificationCommand,
    qualification_stream,
)
from app.gameplay.rule_pack_validator import load_pack
from app.gameplay.replay import GameplayProjectionReplay
from app.gameplay.settlement_plan import build_atomic_event_batch


ORGANIZATION = "organization:garrison:east@1"
ROLE = "role:garrison-defender@1"
FACTION = "faction:zhaoling-garrison"
PRINCIPAL = "character:garrison-reader"
MORALE_FACT = "fact:unit:garrison-east:morale"


def _reader(store: GameplayEventStore) -> tuple[GameplayReadAs, MoraleRefoldAuthority]:
    pack = load_pack(
        M6_5_PACK,
        handlers=M6_5_RESOLVER_HANDLERS,
        parent_packs={("county_siege_facility", "1.0.1"): FACILITY_V1_0_1_PACK},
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
        registry=pack.registry,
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
            grant_event_id = reopened.read_stream(
                qualification_stream(ORGANIZATION, PRINCIPAL, FACTION)
            )[0].event_id
            revoke = grant.model_copy(update={
                "command_id": "qualification:revoke:morale-reader",
                "idempotency_key": "qualification:revoke:morale-reader",
                "qualification_state": "revoked",
                "effective_from_tick": 20,
                "expected_revision": 1,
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
