import hashlib
import hmac
import json
import sqlite3
from contextlib import closing
from decimal import Decimal

import pytest
from starlette.testclient import TestClient

from app import main
from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.facility_integrity_runtime import FacilityIntegrityAuthority
from app.gameplay.impact_gate_obligation import rebuild_impact_gate_obligations
from app.gameplay.place_event_schema import PLACE_ASSESSMENT_CONFIRMED_EVENT
from app.gameplay.facility_gate_layered_runtime import (
    FACILITY_PRINCIPAL,
    FacilityGateLayeredAuthority,
)
from app.gameplay.m6_5_siege_runtime import (
    DEFAULT_MORALE_DEFINITIONS,
    M6_5_RESOLVER_HANDLERS,
    build_m6_5_siege_runtime,
)
from app.gameplay.l5_pipeline import Pipeline
from app.gameplay.pool_runtime import PoolDefinition, PoolError, PoolProjector, PoolThreshold
from app.gameplay.replay import GameplayProjectionReplay
from app.gameplay.siege_physical_input_runtime import (
    GateImpactReceiptV2,
    PresenceAssessmentReceiptV2,
    SiegePhysicalInputAuthority,
)


AUTHORITY = "ue:stormnight-physics"
SECRET = "fixture-key"
GATE = "gate-03"
LAYERS = ("durability", "latch-durability", "integrity")


def _pool(layer: str, initial: str) -> PoolDefinition:
    thresholds = (
        (PoolThreshold("breach", Decimal("40"), Decimal("45")),)
        if layer == "integrity"
        else ()
    )
    return PoolDefinition(
        fact_type=FacilityGateLayeredAuthority.fact_type_for(GATE, layer),
        lower=Decimal("0"),
        upper=Decimal("100"),
        initial=Decimal(initial),
        thresholds=thresholds,
    )


def _receipt(
    receipt_id: str,
    revisions: dict[str, int] | None = None,
    *,
    impact_kind_ref: str = "impact_kind:battering-ram@1",
):
    unsigned = GateImpactReceiptV2(
        authority_ref=AUTHORITY,
        receipt_id=receipt_id,
        gate_ref=GATE,
        impact_kind_ref=impact_kind_ref,
        physics_tick=501,
        target_incarnation_ref="gate-03:incarnation-2",
        contact_source_digest="sha256:" + "a" * 64,
        expected_layer_revisions=revisions or {
            FacilityGateLayeredAuthority.fact_type_for(GATE, layer): 1
            for layer in LAYERS
        },
        signature="0" * 64,
    )
    return unsigned.model_copy(update={
        "signature": hmac.new(
            SECRET.encode(), unsigned.canonical_bytes(), hashlib.sha256
        ).hexdigest(),
    })


def _authorities(
    initials: tuple[str, str, str] = ("100", "100", "100"),
    *,
    magnitude: str = "20",
):
    store = GameplayEventStore(
        event_schema_registry=create_stormnight_event_schema_registry()
    )
    inputs = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
    )
    definitions = {
        FacilityGateLayeredAuthority.fact_type_for(GATE, layer): _pool(layer, initial)
        for layer, initial in zip(LAYERS, initials, strict=True)
    }
    authority = FacilityGateLayeredAuthority(
        store=store,
        definitions={GATE: definitions},
        impact_magnitudes={
            GATE: {"impact_kind:battering-ram@1": Decimal(magnitude)}
        },
    )
    authority.initialize(
        gate_ref=GATE,
        command_prefix="facility:init:gate-03",
        causation_id="siege:setup",
        correlation_id="siege:east",
    )
    return store, inputs, authority


def test_layered_initialize_persists_event_time_on_each_pool() -> None:
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    definitions = {
        FacilityGateLayeredAuthority.fact_type_for(GATE, layer): _pool(layer, "100")
        for layer in LAYERS
    }
    authority = FacilityGateLayeredAuthority(
        store=store,
        definitions={GATE: definitions},
        impact_magnitudes={GATE: {"impact_kind:battering-ram@1": Decimal("20")}},
    )
    results = authority.initialize(
        gate_ref=GATE,
        command_prefix="facility:init:historical",
        causation_id="siege:setup",
        correlation_id="siege:east",
        event_time=120,
    )

    assert all(result.committed for result in results)
    assert {
        event.event_time
        for layer in LAYERS
        for event in store.read_stream(FacilityGateLayeredAuthority.fact_type_for(GATE, layer))
    } == {120}


def test_layered_initialize_consumes_saved_pool_checkpoints(monkeypatch):
    store, _, authority = _authorities()
    checkpoints = []
    projector = PoolProjector()
    for layer in LAYERS:
        fact_type = authority.fact_type_for(GATE, layer)
        definition = _pool(layer, "100")
        checkpoint = projector.create_checkpoint(
            store.read_stream(fact_type), definitions={fact_type: definition},
        )
        store.save_projection_checkpoint(checkpoint)
        checkpoints.append(checkpoint)

    consumed = []
    rebuild = PoolProjector.rebuild

    def observe(self, events, *, definitions=None, checkpoint=None):
        consumed.append(checkpoint)
        return rebuild(self, events, definitions=definitions, checkpoint=checkpoint)

    monkeypatch.setattr(PoolProjector, "rebuild", observe)

    assert authority.initialize(
        gate_ref=GATE,
        command_prefix="facility:reopen:gate-03",
        causation_id="siege:setup",
        correlation_id="siege:east",
    ) == ()
    assert consumed == checkpoints


def test_layered_impact_consumes_saved_pool_checkpoints(monkeypatch):
    store, inputs, authority = _authorities()
    checkpoints = []
    projector = PoolProjector()
    for layer in LAYERS:
        fact_type = authority.fact_type_for(GATE, layer)
        definition = _pool(layer, "100")
        checkpoint = projector.create_checkpoint(
            store.read_stream(fact_type), definitions={fact_type: definition},
        )
        store.save_projection_checkpoint(checkpoint)
        checkpoints.append(checkpoint)

    receipt = _receipt("impact:layered-checkpoints")
    assert inputs.record_gate_impact_v2(receipt).committed

    consumed = []
    rebuild = PoolProjector.rebuild

    def observe(self, events, *, definitions=None, checkpoint=None):
        consumed.append(checkpoint)
        return rebuild(self, events, definitions=definitions, checkpoint=checkpoint)

    monkeypatch.setattr(PoolProjector, "rebuild", observe)
    result = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )

    assert result.committed
    assert consumed == checkpoints


def test_layered_impact_applies_to_first_available_durability_layer():
    store, inputs, authority = _authorities(("100", "75", "100"))
    receipt = _receipt("impact:layered-1")
    assert inputs.record_gate_impact_v2(receipt).committed

    result = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )

    assert result.committed
    assert store.read_stream("fact:facility:gate-03:durability")[-1].payload["next"] == "80"
    assert len(store.read_stream("fact:facility:gate-03:latch-durability")) == 1
    assert len(store.read_stream("fact:facility:gate-03:integrity")) == 1
    assert store.read_stream("fact:facility:gate-03:latch") == []
    obligation, = rebuild_impact_gate_obligations(store)
    assert obligation.status == "open"
    assert obligation.pipeline_ref == "impact_gate"
    assert obligation.completed_steps == ("impact", "facility")
    assert obligation.pending_steps == ("presence_input", "passability")
    assert obligation.pending_reason == "unknown"
    assert obligation.owner_refs == ("Presence",)
    assert obligation.recovery_action == "reconcile"
    assert obligation.deadline_world_tick is None
    assert obligation.step_receipts[0] == ("impact", (
        store.read_events(event_type="gameplay.facility.gate_impact_input_received@2")[0].event_id,
    ))
    assert obligation.step_receipts[1] == ("facility", tuple(
        event.event_id for event in store.read_events()
        if event.causation_id == obligation.step_receipts[0][1][0]
        and event.event_type == "gameplay.pool.adjusted"
    ))


def test_layered_impact_rejects_an_incomplete_physical_input_receipt_without_writes():
    store, inputs, authority = _authorities()
    receipt = _receipt("impact:corrupt-input-receipt")
    input_result = inputs.record_gate_impact_v2(receipt)
    assert input_result.committed
    transaction = store.get_transaction(input_result.transaction_id)
    assert transaction is not None
    idempotency = transaction.idempotency_record
    key = (idempotency.principal_ref, idempotency.idempotency_key)
    store._idempotency_results[key] = input_result.model_copy(
        update={"resulting_stream_revisions": {}}, deep=True
    )
    before = store.export_snapshot()

    result = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )

    assert not result.committed
    assert result.failure.error_code == "facility_impact_input_unknown"
    assert store.export_snapshot() == before


def test_impact_gate_rebuild_ignores_an_incomplete_impact_receipt():
    store, inputs, authority = _authorities()
    receipt = _receipt("impact:corrupt-obligation-input")
    result = inputs.record_gate_impact_v2(receipt)
    assert result.committed
    transaction = store.get_transaction(result.transaction_id)
    assert transaction is not None
    idempotency = transaction.idempotency_record
    key = (idempotency.principal_ref, idempotency.idempotency_key)
    store._idempotency_results[key] = result.model_copy(
        update={"resulting_stream_revisions": {}}, deep=True
    )

    assert rebuild_impact_gate_obligations(store) == ()


def test_impact_gate_rebuild_pins_the_shared_input_revision_vector(tmp_path):
    database_path = tmp_path / "impact-gate-input-vector.db"
    store = DurableGameplayEventStore(
        database_path,
        event_schema_registry=create_stormnight_event_schema_registry(),
    )
    _, _, facility = _authorities_for_store(store)
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        physical_authority_secrets={AUTHORITY: SECRET},
        layered_facility=facility,
    )

    evidence, impact_result, _ = runtime.record_gate_impact_v2(
        _receipt("impact:shared-input-vector")
    )
    assert impact_result.committed
    impact = store.get_event(evidence.committed_event_ids[0])
    obligation, = runtime.impact_gate_obligations()

    assert dict(obligation.input_revision_vector) == {
        **{
            FacilityGateLayeredAuthority.fact_type_for(GATE, layer): 1
            for layer in LAYERS
        },
        runtime.presence.stream_id(GATE): 0,
    }

    assessment = PresenceAssessmentReceiptV2.model_validate(
        _presence_input(store, impact, "presence:shared-input-vector")
    )
    _, assessment_result = runtime.record_presence_assessment(assessment)
    assert assessment_result.committed, assessment_result.failure
    store.close()
    reopened = DurableGameplayEventStore(
        database_path,
        event_schema_registry=create_stormnight_event_schema_registry(),
    )
    try:
        rebuilt, = rebuild_impact_gate_obligations(reopened)
        assert rebuilt.input_revision_vector == obligation.input_revision_vector
    finally:
        reopened.close()


def test_impact_pipeline_binds_the_durable_input_snapshot(monkeypatch):
    store, _, facility = _authorities()
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        physical_authority_secrets={AUTHORITY: SECRET},
        layered_facility=facility,
    )
    observed = []
    original_bind_inputs = Pipeline.bind_inputs

    def observe_binding(pipeline, *, scopes, revision_vectors):
        observed.append((
            bool(store.read_events(event_type="gameplay.facility.gate_impact_input_received@2")),
            dict(revision_vectors[0]),
        ))
        return original_bind_inputs(
            pipeline, scopes=scopes, revision_vectors=revision_vectors,
        )

    monkeypatch.setattr(Pipeline, "bind_inputs", observe_binding)
    evidence, impact_result, _ = runtime.record_gate_impact_v2(
        _receipt("impact:pipeline-input-snapshot")
    )

    assert evidence.committed and impact_result.committed
    obligation, = runtime.impact_gate_obligations()
    revision_vector = dict(obligation.input_revision_vector)
    impact = store.get_event(evidence.committed_event_ids[0])
    assessment = PresenceAssessmentReceiptV2.model_validate(
        _presence_input(store, impact, "presence:pipeline-input-snapshot")
    )
    _, place_result = runtime.record_presence_assessment(assessment)

    assert place_result.committed
    assert observed == [(True, revision_vector), (True, revision_vector)]


def test_presence_owner_rejects_pipeline_plan_that_disagrees_with_signed_input(monkeypatch):
    def conflicting_presence_plan(inputs, _params):
        return {
            "state": "blocked",
            "source_event_ids": inputs["source_event_ids"],
        }

    monkeypatch.setitem(
        M6_5_RESOLVER_HANDLERS,
        "presence_assessment@1",
        conflicting_presence_plan,
    )
    store, _, facility = _authorities(magnitude="270")
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        physical_authority_secrets={AUTHORITY: SECRET},
        layered_facility=facility,
    )
    evidence, impact_result, _ = runtime.record_gate_impact_v2(
        _receipt("impact:pipeline-presence-plan")
    )
    assert evidence.committed and impact_result.committed
    impact = store.get_event(evidence.committed_event_ids[0])
    assessment = PresenceAssessmentReceiptV2.model_validate(
        _presence_input(store, impact, "presence:resolver-disagreement")
    )
    place_before = store.read_stream("place:gate-03:passability")

    signed_input, place_result = runtime.record_presence_assessment(assessment)

    assert signed_input.committed
    assert place_result.failure.error_code == "place_assessment_resolver_output_invalid"
    assert store.read_stream("place:gate-03:passability") == place_before


def test_facility_owner_rejects_pipeline_plan_without_writing_pool_facts():
    store, inputs, authority = _authorities()
    receipt = _receipt("impact:resolver-plan-disagreement")
    assert inputs.record_gate_impact_v2(receipt).committed
    before = {
        stream: store.read_stream(stream)
        for stream in (
            *(FacilityGateLayeredAuthority.fact_type_for(GATE, layer) for layer in LAYERS),
            FacilityGateLayeredAuthority.latch_fact_type_for(GATE),
        )
    }

    def conflicting_plan(*, fact_type, **_inputs):
        return {
            "fact_type": fact_type,
            "applied": "19",
            "next_value": "81",
            "remaining_damage": "1",
        }

    result = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
        resolver=conflicting_plan,
    )

    assert result.failure.error_code == "facility_gate_resolver_output_invalid"
    assert {
        stream: store.read_stream(stream)
        for stream in before
    } == before


def test_layered_initialization_reuses_existing_integrity_stream():
    store = GameplayEventStore()
    definition = _pool("integrity", "100")
    legacy = FacilityIntegrityAuthority(
        store=store, definitions={GATE: definition}, impact_profiles={},
    )
    assert legacy.initialize(
        gate_ref=GATE,
        command_id="legacy:initialize",
        idempotency_key="legacy:initialize",
        causation_id="siege:setup",
        correlation_id="siege:east",
    ).committed
    before = store.read_stream(definition.fact_type)

    _authorities_for_store(store)

    assert store.read_stream(definition.fact_type) == before
    for layer in ("durability", "latch-durability"):
        assert len(store.read_stream(FacilityGateLayeredAuthority.fact_type_for(GATE, layer))) == 1


def test_layered_impact_carries_residual_damage_and_updates_latch_machine():
    store, inputs, authority = _authorities(("10", "5", "100"))
    receipt = _receipt("impact:layered-residual")
    assert inputs.record_gate_impact_v2(receipt).committed

    result = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )

    assert result.committed
    assert store.read_stream("fact:facility:gate-03:durability")[-1].payload["next"] == "0"
    assert store.read_stream("fact:facility:gate-03:latch-durability")[-1].payload["next"] == "0"
    assert store.read_stream("fact:facility:gate-03:integrity")[-1].payload["next"] == "95"
    latch_events = store.read_stream("fact:facility:gate-03:latch")
    assert latch_events[-1].schema_version == 2
    assert latch_events[-1].payload["to_state"] == "broken"
    for event in store.read_stream("fact:facility:gate-03:latch"):
        assert store.transaction_owns_event(
            transaction_id=event.transaction_id,
            event_id=event.event_id,
            principal_ref=FACILITY_PRINCIPAL,
        )


def test_layered_impact_writes_machine_v2_transition_and_keeps_v1_replay_compatibility():
    store, inputs, authority = _authorities(("10", "5", "100"))
    receipt = _receipt("impact:machine-v2")
    assert inputs.record_gate_impact_v2(receipt).committed

    result = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )

    assert result.committed
    latch_event = store.read_stream("fact:facility:gate-03:latch")[-1]
    assert latch_event.event_type == "gameplay.machine.transitioned"
    assert latch_event.schema_version == 2
    assert latch_event.payload == {
        "fact_type": "fact:facility:gate-03:latch",
        "from_state": "secured",
        "to_state": "broken",
        "condition_ref": "facility_latch_durability@1",
        "condition_revision": 2,
        "evidence_refs": ["event:" + result.command_id + ":fact:facility:gate-03:latch-durability:1"],
    }
    assert authority._latch_state(
        "fact:facility:gate-03:latch",
        authority._definitions["gate-03"]["fact:facility:gate-03:latch-durability"],
    )[0] == "broken"


def test_facility_latch_reader_replays_historical_machine_v1_payload():
    from app.gameplay.settlement_plan import build_multi_stream_atomic_event_batch

    store, _, authority = _authorities()
    latch_stream = "fact:facility:gate-03:latch"
    condition_stream = "fact:facility:gate-03:latch-durability"
    command_id = "command:legacy-gate-transition"
    batch = build_multi_stream_atomic_event_batch(
        command_id=command_id,
        principal_ref=FACILITY_PRINCIPAL,
        expected_revisions={latch_stream: 0, condition_stream: 1},
        event_specs={
            condition_stream: (("gameplay.pool.adjusted", {
                "fact_type": condition_stream,
                "previous": "100",
                "delta": "-20",
                "next": "80",
                "reason_code": "damage",
            }),),
            latch_stream: (("gameplay.machine.transitioned", {
                "fact_type": latch_stream,
                "from": "secured",
                "to": "damaged",
                "condition_ref": "facility_latch_durability@1",
                "condition_revision": 2,
            }),),
        },
        idempotency_key=command_id,
        causation_id="cause:legacy-gate-transition",
        correlation_id="corr:legacy-gate-transition",
        event_visibility_policies={
            condition_stream: ("authority_only",),
            latch_stream: ("authority_only",),
        },
    )
    assert store.append_batch(batch).committed

    state, revision = authority._latch_state(
        latch_stream,
        authority._definitions["gate-03"][condition_stream],
    )

    assert state == "damaged"
    assert revision == 1


def test_layered_impact_rejects_corrupt_latch_source_receipt():
    store, inputs, authority = _authorities(("10", "5", "100"))
    first_receipt = _receipt("impact:latch-source")
    assert inputs.record_gate_impact_v2(first_receipt).committed
    first_result = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=first_receipt.receipt_id,
    )
    assert first_result.committed
    latch_stream = FacilityGateLayeredAuthority.latch_fact_type_for(GATE)
    latch_event, = store.read_stream(latch_stream)
    transaction = store.get_transaction(latch_event.transaction_id)
    assert transaction is not None
    idempotency = transaction.idempotency_record
    key = (idempotency.principal_ref, idempotency.idempotency_key)
    result = store.get_by_idempotency(*key)
    assert result is not None
    store._idempotency_results[key] = result.model_copy(
        update={"resulting_stream_revisions": {}}, deep=True
    )

    with pytest.raises(PoolError, match="facility_gate_latch_history_invalid"):
        authority._latch_state(
            latch_stream,
            _pool("latch-durability", "100"),
        )


def test_layered_impact_exact_retry_replays_after_pool_revisions_advance():
    store, inputs, authority = _authorities()
    receipt = _receipt("impact:layered-retry")
    assert inputs.record_gate_impact_v2(receipt).committed

    first = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )
    retry = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )

    assert first.committed
    assert retry.idempotency_status == "duplicate_replayed"
    assert store.read_stream("fact:facility:gate-03:durability")[-1].payload["next"] == "80"


def test_layered_impact_rejects_incomplete_replay_receipt_without_writing():
    store, inputs, authority = _authorities(magnitude="270")
    receipt = _receipt("impact:layered-corrupt-replay")
    assert inputs.record_gate_impact_v2(receipt).committed
    first = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )
    assert first.committed and len(first.committed_event_ids) > 1
    key = (FACILITY_PRINCIPAL, first.command_id)
    store._idempotency_results[key] = first.model_copy(
        update={"committed_event_ids": first.committed_event_ids[:-1]}, deep=True
    )
    before = store.export_snapshot()

    replay = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )

    assert not replay.committed
    assert replay.failure.error_code == "facility_replay_event_count_mismatch"
    assert store.export_snapshot() == before


def test_stale_layer_vector_rejects_without_writing_facility_facts():
    store, inputs, authority = _authorities()
    receipt = _receipt(
        "impact:layered-stale",
        revisions={
            FacilityGateLayeredAuthority.fact_type_for(GATE, layer): 0
            for layer in LAYERS
        },
    )
    assert inputs.record_gate_impact_v2(receipt).committed

    result = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )

    assert not result.committed
    assert result.failure.error_code == "facility_impact_revision_conflict"
    assert all(
        len(store.read_stream(FacilityGateLayeredAuthority.fact_type_for(GATE, layer))) == 1
        for layer in LAYERS
    )


def test_second_impact_with_stale_vector_does_not_apply_again():
    store, inputs, authority = _authorities()
    first_receipt = _receipt("impact:layered-concurrent-1")
    second_receipt = _receipt("impact:layered-concurrent-2")
    assert inputs.record_gate_impact_v2(first_receipt).committed
    assert inputs.record_gate_impact_v2(second_receipt).committed

    first = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=first_receipt.receipt_id,
    )
    second = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=second_receipt.receipt_id,
    )

    assert first.committed
    assert second.failure.error_code == "facility_impact_revision_conflict"
    assert len(store.read_stream("fact:facility:gate-03:durability")) == 2
    assert store.read_stream("fact:facility:gate-03:durability")[-1].payload["next"] == "80"


def test_unknown_impact_kind_rejects_without_writing_facility_facts():
    store, inputs, authority = _authorities()
    receipt = _receipt(
        "impact:layered-unknown-kind",
        impact_kind_ref="impact_kind:unknown@1",
    )
    assert inputs.record_gate_impact_v2(receipt).committed

    result = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )

    assert result.failure.error_code == "facility_impact_profile_unknown"
    assert all(
        len(store.read_stream(FacilityGateLayeredAuthority.fact_type_for(GATE, layer))) == 1
        for layer in LAYERS
    )


def test_breach_does_not_write_place_facts():
    store, inputs, authority = _authorities(magnitude="270")
    receipt = _receipt("impact:layered-breach")
    assert inputs.record_gate_impact_v2(receipt).committed

    result = authority.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )

    assert result.committed
    integrity_events = store.read_stream("fact:facility:gate-03:integrity")
    integrity_adjustment = next(
        event for event in integrity_events
        if event.event_type == "gameplay.pool.adjusted"
    )
    assert integrity_adjustment.payload["next"] == "30"
    assert any(
        event.event_type == "gameplay.pool.threshold_crossed"
        and event.payload["threshold_ref"] == "breach"
        and event.payload["direction"] == "enter"
        for event in integrity_events
    )
    assert store.read_stream("place:gate-03:passability") == []


def test_committed_gate_breach_dispatches_presence_and_keeps_unknown_unwritten():
    store, inputs, authority = _authorities(magnitude="270")
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        physical_authority_secrets={AUTHORITY: SECRET},
        layered_facility=authority,
    )
    receipt = _receipt("impact:layered-l5-breach")

    evidence, facility_result, dispatch_results = runtime.record_gate_impact_v2(receipt)

    assert evidence.committed
    assert facility_result.committed
    assert len(dispatch_results) == 1
    assert dispatch_results[0].failure.error_code == "place_assessment_unknown"
    assert store.read_stream("place:gate-03:passability") == []


def _presence_input(store, impact, receipt_id, **overrides):
    body = {
        "authority_ref": AUTHORITY,
        "receipt_id": receipt_id,
        "gate_ref": GATE,
        "impact_event_id": impact.event_id,
        "target_incarnation_ref": impact.payload["receipt"]["target_incarnation_ref"],
        "physics_tick": 502,
        "assessment_ref": "assessment:gate-clearance@1",
        "state": "passable",
        "expected_layer_revisions": {
            stream: store.get_stream_head(stream)
            for stream in impact.payload["receipt"]["expected_layer_revisions"]
        },
        "expected_place_revision": store.get_stream_head("place:gate-03:passability"),
        **overrides,
    }
    data = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return {**body, "signature": hmac.new(SECRET.encode(), data, hashlib.sha256).hexdigest()}


@pytest.mark.parametrize("magnitude", ["20", "270"])
def test_signed_impact_presence_gateway_settles_without_requiring_breach(monkeypatch, magnitude):
    store, _, facility = _authorities(magnitude=magnitude)
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        physical_authority_secrets={AUTHORITY: SECRET},
        layered_facility=facility,
    )
    evidence, result, _ = runtime.record_gate_impact_v2(_receipt("impact:presence-v2"))
    assert result.committed
    impact = store.get_event(evidence.committed_event_ids[0])
    assert runtime.impact_gate_obligations()[0].status == "open"
    assert runtime.presence.state(GATE) == "unknown"
    monkeypatch.setattr(main, "m6_5_siege_runtime", runtime)
    monkeypatch.setattr(main, "runtime_execution", None)
    client = TestClient(main.component_app)
    body = _presence_input(store, impact, "presence:v2")

    response = client.post("/api/v2/siege/presence-assessment-input", json=body)

    assert response.status_code == 200
    data = response.json()
    assert data["evidence"]["committed"] and data["place"]["committed"]
    assert runtime.presence.state(GATE) == "passable"
    place_event = store.get_event(data["place"]["committed_event_ids"][0])
    assert place_event.payload["read_stream_revisions"][impact.stream_id] == impact.stream_revision
    obligation, = runtime.impact_gate_obligations()
    assert obligation.status == "settled"
    assert obligation.pipeline_ref == "impact_gate"
    assert obligation.completed_steps == ("impact", "facility", "presence_input", "passability")
    assert obligation.pending_steps == ()
    assert obligation.pending_reason is None
    assert obligation.owner_refs == ()
    assert obligation.recovery_action is None
    assert obligation.deadline_world_tick is None
    assert dict(obligation.step_receipts)["presence_input"] == tuple(
        data["evidence"]["committed_event_ids"]
    )
    assert dict(obligation.step_receipts)["passability"] == tuple(
        data["place"]["committed_event_ids"]
    )
    facility_events = [
        store.get_event(event_id)
        for event_id in dict(obligation.step_receipts)["facility"]
    ]
    has_breach = any(
        event.event_type == "gameplay.pool.threshold_crossed"
        and event.payload.get("threshold_ref") == "breach"
        and event.payload.get("direction") == "enter"
        for event in facility_events
    )
    assert has_breach is (magnitude == "270")
    replay = client.post("/api/v2/siege/presence-assessment-input", json=body).json()
    assert replay["evidence"]["idempotency_status"] == "duplicate_replayed"
    assert replay["place"]["idempotency_status"] == "duplicate_replayed"


def test_m6_5_owner_facts_keep_the_first_authoritative_world_tick_on_retry():
    store, _, facility = _authorities(magnitude="20")
    world_ticks = []

    def next_world_tick():
        tick = 700 + len(world_ticks)
        world_ticks.append(tick)
        return tick

    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        physical_authority_secrets={AUTHORITY: SECRET},
        layered_facility=facility,
        world_tick_provider=next_world_tick,
    )
    impact_receipt = _receipt("impact:event-time")

    evidence, facility_result, _ = runtime.record_gate_impact_v2(impact_receipt)
    impact = store.get_event(evidence.committed_event_ids[0])
    facility_events = store.get_transaction(facility_result.transaction_id).events

    assert impact.event_time == 700
    assert facility_events
    assert all(event.event_time == 700 for event in facility_events)
    assert world_ticks == [700]

    replayed_evidence, replayed_facility, _ = runtime.record_gate_impact_v2(impact_receipt)
    assert replayed_evidence.idempotency_status == "duplicate_replayed"
    assert replayed_facility.idempotency_status == "duplicate_replayed"
    assert all(
        store.get_event(event_id).event_time == 700
        for event_id in replayed_facility.committed_event_ids
    )
    assert world_ticks == [700]

    assessment = PresenceAssessmentReceiptV2.model_validate(
        _presence_input(store, impact, "presence:event-time")
    )
    input_result, place_result = runtime.record_presence_assessment(assessment)
    presence_input = store.get_event(input_result.committed_event_ids[0])
    place_event = store.get_event(place_result.committed_event_ids[0])

    assert presence_input.event_time == 701
    assert place_event.event_time == 701
    assert world_ticks == [700, 701]

    replayed_input, replayed_place = runtime.record_presence_assessment(assessment)
    assert replayed_input.idempotency_status == "duplicate_replayed"
    assert replayed_place.idempotency_status == "duplicate_replayed"
    assert store.get_event(replayed_place.committed_event_ids[0]).event_time == 701
    assert world_ticks == [700, 701]


def test_presence_assessment_uses_signed_revisions_and_confirms_unchanged_state():
    store, _, facility = _authorities()
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        physical_authority_secrets={AUTHORITY: SECRET},
        layered_facility=facility,
    )
    place_stream = runtime.presence.stream_id(GATE)
    evidence, result, _ = runtime.record_gate_impact_v2(_receipt("impact:presence-first"))
    assert result.committed
    first = store.get_event(evidence.committed_event_ids[0])
    stale = _presence_input(store, first, "presence:stale")
    next_revisions = {
        stream: store.get_stream_head(stream)
        for stream in first.payload["receipt"]["expected_layer_revisions"]
    }
    evidence, result, _ = runtime.record_gate_impact_v2(_receipt("impact:presence-second", next_revisions))
    assert result.committed
    second = store.get_event(evidence.committed_event_ids[0])

    rejected, place = runtime.record_presence_assessment(PresenceAssessmentReceiptV2.model_validate(stale))
    assert rejected.failure.error_code == "siege_presence_evidence_invalid"
    assert place is None
    wrong_target = _presence_input(store, first, "presence:wrong-target", target_incarnation_ref="gate-03:other")
    rejected, place = runtime.record_presence_assessment(PresenceAssessmentReceiptV2.model_validate(wrong_target))
    assert rejected.failure.error_code == "siege_presence_evidence_invalid"
    assert place is None
    assert store.read_stream(place_stream) == []

    # A fresh evaluation can still settle an earlier outstanding impact.
    first_assessment = PresenceAssessmentReceiptV2.model_validate(_presence_input(store, first, "presence:first"))
    pending = PresenceAssessmentReceiptV2.model_validate(_presence_input(store, second, "presence:old-place"))
    assert runtime.record_presence_assessment(first_assessment)[1].committed
    evidence, rejected_place = runtime.record_presence_assessment(pending)
    assert evidence.committed
    assert rejected_place.failure.error_code == "place_assessment_source_stale"
    assert [entry.status for entry in runtime.impact_gate_obligations()] == ["settled", "open"]

    second_assessment = PresenceAssessmentReceiptV2.model_validate(_presence_input(store, second, "presence:fresh"))
    _, confirmation = runtime.record_presence_assessment(second_assessment)

    assert confirmation.committed
    event = store.get_event(confirmation.committed_event_ids[0])
    assert event.event_type == PLACE_ASSESSMENT_CONFIRMED_EVENT
    assert event.visibility_policy == "authority_only"
    assert store.get_stream_head(place_stream) == 1
    assert [entry.status for entry in runtime.impact_gate_obligations()] == ["settled", "settled"]


def test_presence_input_rejects_corrupt_facility_receipt_without_writing():
    store, _, facility = _authorities()
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        physical_authority_secrets={AUTHORITY: SECRET},
        layered_facility=facility,
    )
    evidence, facility_result, _ = runtime.record_gate_impact_v2(
        _receipt("impact:corrupt-facility-result")
    )
    assert facility_result.committed
    impact = store.get_event(evidence.committed_event_ids[0])
    facility_key = (FACILITY_PRINCIPAL, facility_result.command_id)
    store._idempotency_results[facility_key] = facility_result.model_copy(
        update={"committed_event_ids": []}, deep=True
    )
    before = store.export_snapshot()
    assessment = PresenceAssessmentReceiptV2.model_validate(
        _presence_input(store, impact, "presence:corrupt-facility-result")
    )

    input_result, place_result = runtime.record_presence_assessment(assessment)

    assert not input_result.committed
    assert input_result.failure.error_code == "siege_presence_evidence_invalid"
    assert place_result is None
    assert store.export_snapshot() == before


@pytest.mark.parametrize("unchanged", [False, True])
def test_presence_rejects_corrupt_replay_receipt_without_writing(unchanged):
    store, _, facility = _authorities()
    runtime = build_m6_5_siege_runtime(
        store=store,
        morale_definitions=DEFAULT_MORALE_DEFINITIONS,
        physical_authority_secrets={AUTHORITY: SECRET},
        layered_facility=facility,
    )
    evidence, damage, _ = runtime.record_gate_impact_v2(_receipt("impact:presence-corrupt-1"))
    assert damage.committed
    impact = store.get_event(evidence.committed_event_ids[0])
    assessment = PresenceAssessmentReceiptV2.model_validate(
        _presence_input(store, impact, "presence:corrupt-1")
    )
    if unchanged:
        _, changed = runtime.record_presence_assessment(assessment)
        assert changed.committed
        revisions = {
            stream: store.get_stream_head(stream)
            for stream in impact.payload["receipt"]["expected_layer_revisions"]
        }
        evidence, damage, _ = runtime.record_gate_impact_v2(
            _receipt("impact:presence-corrupt-2", revisions)
        )
        assert damage.committed
        impact = store.get_event(evidence.committed_event_ids[0])
        assessment = PresenceAssessmentReceiptV2.model_validate(
            _presence_input(store, impact, "presence:corrupt-2")
        )
    _, first = runtime.record_presence_assessment(assessment)
    assert first.committed
    key = ("population.presence_authority", first.command_id)
    store._idempotency_results[key] = first.model_copy(
        update={"committed_event_ids": []}, deep=True
    )
    before = store.export_snapshot()

    _, replay = runtime.record_presence_assessment(assessment)

    assert not replay.committed
    assert replay.failure.error_code == "presence_replay_event_count_mismatch"
    assert store.export_snapshot() == before


def test_impact_presence_recovery_settles_durable_assessment_without_double_damage(tmp_path):
    database_path = tmp_path / "impact-presence.db"
    registry = create_stormnight_event_schema_registry()
    replay = GameplayProjectionReplay(
        projector_id="test.presence-source", projector_version="1", event_schema_registry=registry,
    )
    store = DurableGameplayEventStore(database_path, event_schema_registry=registry)
    try:
        _, inputs, facility = _authorities_for_store(store, magnitude="270")
        runtime = build_m6_5_siege_runtime(
            store=store,
            morale_definitions=DEFAULT_MORALE_DEFINITIONS,
            physical_authority_secrets={AUTHORITY: SECRET},
            layered_facility=facility,
            world_tick_provider=lambda: 700,
        )
        evidence, damage, _ = runtime.record_gate_impact_v2(_receipt("impact:restart-assessment"))
        assert evidence.committed and damage.committed
        impact = store.get_event(evidence.committed_event_ids[0])
        breach, = store.read_events(event_type="gameplay.pool.threshold_crossed")
        assert impact.event_time == breach.event_time == 700
        assert breach.event_id in damage.committed_event_ids
        assert runtime.presence.state(GATE) == "unknown"

        checkpoint = replay.create_checkpoint(store.read_events())
        store.save_projection_checkpoint(checkpoint)
        assessment = PresenceAssessmentReceiptV2.model_validate(
            _presence_input(store, impact, "presence:restart")
        )
        recorded = inputs.record_presence_assessment(assessment, event_time=701)
        assert recorded.committed
        assert runtime.impact_gate_obligations()[0].status == "open"
    finally:
        store.close()

    reopened = DurableGameplayEventStore(database_path, event_schema_registry=registry)
    try:
        _, _, recovered_facility = _authorities_for_store(reopened, magnitude="270")
        restored = build_m6_5_siege_runtime(
            store=reopened,
            morale_definitions=DEFAULT_MORALE_DEFINITIONS,
            physical_authority_secrets={AUTHORITY: SECRET},
            layered_facility=recovered_facility,
            world_tick_provider=lambda: 900,
        )
        recovered = restored.recover_physical_input_obligations()
        assert recovered[0][1].idempotency_status == "duplicate_replayed"
        settled = recovered[1][1]
        assert settled.committed
        assert restored.impact_gate_obligations()[0].status == "settled"
        assert restored.presence.state(GATE) == "passable"
        assert reopened.get_stream_head(facility.fact_type_for(GATE, "durability")) == 2
        assert reopened.get_stream_head(restored.presence.stream_id(GATE)) == 1

        assessment_event = reopened.get_event(recorded.committed_event_ids[0])
        place = reopened.get_event(settled.committed_event_ids[0])
        assert assessment_event.event_time == place.event_time == 701
        assert place.payload["source_event_ids"] == [impact.event_id, assessment_event.event_id]
        pins = reopened.get_transaction(settled.transaction_id).read_stream_revisions
        assert pins == place.payload["read_stream_revisions"]
        assert pins[breach.stream_id] == breach.stream_revision

        restored_checkpoint = reopened.get_projection_checkpoint(checkpoint.checkpoint_id)
        assert restored_checkpoint == checkpoint
        events = reopened.read_events()
        tail = [event for event in events if event.global_sequence > checkpoint.last_global_sequence]
        assert [event.event_id for event in tail] == [assessment_event.event_id, place.event_id]
        full = replay.full_replay(events)
        replayed = replay.checkpoint_plus_tail_replay(restored_checkpoint, tail)
        assert full.succeeded and replayed.succeeded
        assert replayed.state == full.state
        assert replayed.source_revision_vector == full.source_revision_vector
        assert replayed.applied_event_ids == full.applied_event_ids
        assert replayed.projection_hash == full.projection_hash

        before = reopened.export_snapshot()
        assert all(
            result.idempotency_status == "duplicate_replayed"
            for _, result in restored.recover_physical_input_obligations()
        )
        assert reopened.export_snapshot() == before
    finally:
        reopened.close()


def test_layered_impact_recovers_after_durable_store_restart(tmp_path, monkeypatch):
    database_path = tmp_path / "layered-siege.db"
    registry = create_stormnight_event_schema_registry()
    receipt = _receipt("impact:layered-durable-recovery")
    definitions = {
        FacilityGateLayeredAuthority.fact_type_for(GATE, layer): _pool(layer, "100")
        for layer in LAYERS
    }
    with closing(DurableGameplayEventStore(database_path, event_schema_registry=registry)) as store:
        _, inputs, _ = _authorities_for_store(store)
        checkpoints = {
            fact_type: PoolProjector().create_checkpoint(
                store.read_stream(fact_type), definitions=definitions,
            )
            for fact_type in definitions
        }
        for checkpoint in checkpoints.values():
            store.save_projection_checkpoint(checkpoint)
        assert inputs.record_gate_impact_v2(receipt).committed

    with closing(DurableGameplayEventStore(database_path, event_schema_registry=registry)) as store:
        _, _, authority = _authorities_for_store(store)
        runtime = build_m6_5_siege_runtime(
            store=store,
            morale_definitions=DEFAULT_MORALE_DEFINITIONS,
            physical_authority_secrets={AUTHORITY: SECRET},
            layered_facility=authority,
        )
        _, original = runtime.recover_physical_input_obligations()[0]
        assert original.committed
        _, retry = runtime.recover_physical_input_obligations()[0]
        assert retry == original.model_copy(update={"idempotency_status": "duplicate_replayed"})

    observed = []
    rebuild = PoolProjector.rebuild

    def observe(self, events, *, definitions=None, checkpoint=None):
        projection = rebuild(self, events, definitions=definitions, checkpoint=checkpoint)
        observed.append((checkpoint, projection))
        return projection

    monkeypatch.setattr(PoolProjector, "rebuild", observe)
    with closing(DurableGameplayEventStore(database_path, event_schema_registry=registry)) as store:
        snapshot = store.export_snapshot()
        assert len(snapshot["projection_checkpoints"]) == len(checkpoints)
        _authorities_for_store(store)
        assert [checkpoint for checkpoint, _ in observed] == list(checkpoints.values())
        projections = [projection for _, projection in observed]
        assert [projection.source_revision for projection in projections] == [2, 1, 1]
        assert [projection.value for projection in projections] == [80, 100, 100]
        durability = projections[0].fact_type
        assert checkpoints[durability].source_revision_vector == {durability: 1}
        assert store.export_snapshot() == snapshot

    with closing(sqlite3.connect(database_path)) as connection, connection:
        deleted = connection.executemany(
            "DELETE FROM checkpoints WHERE id = ?",
            [(checkpoint.checkpoint_id,) for checkpoint in checkpoints.values()],
        )
        assert deleted.rowcount == len(checkpoints)

    observed.clear()
    with closing(DurableGameplayEventStore(database_path, event_schema_registry=registry)) as store:
        assert store.list_projection_checkpoints() == []
        _, inputs, authority = _authorities_for_store(store)
        assert observed == [(None, projection) for projection in projections]
        retry = authority.apply_signed_impact(
            input_authority=inputs,
            authority_ref=AUTHORITY,
            receipt_id=receipt.receipt_id,
        )
        assert retry == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert store.export_snapshot() == snapshot | {"projection_checkpoints": []}

def _authorities_for_store(store, *, magnitude="20"):
    inputs = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
    )
    definitions = {
        FacilityGateLayeredAuthority.fact_type_for(GATE, layer): _pool(layer, "100")
        for layer in LAYERS
    }
    authority = FacilityGateLayeredAuthority(
        store=store,
        definitions={GATE: definitions},
        impact_magnitudes={GATE: {"impact_kind:battering-ram@1": Decimal(magnitude)}},
    )
    assert all(result.committed for result in authority.initialize(
        gate_ref=GATE,
        command_prefix="facility:init:gate-03",
        causation_id="siege:setup",
        correlation_id="siege:east",
    ))
    return store, inputs, authority
