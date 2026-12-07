import hashlib
import hmac
from decimal import Decimal

import pytest

from app.gameplay.event_schema_registry import (
    create_stormnight_event_schema_registry,
    gameplay_schema_event_types,
)
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.facility_gate_layered_runtime import FacilityGateLayeredAuthority
from app.gameplay.facility_integrity_runtime import FacilityIntegrityAuthority
from app.gameplay.pool_runtime import PoolDefinition, PoolError, PoolProjector, PoolThreshold
from app.gameplay.place_passability_runtime import PlacePassabilityAuthority
from app.gameplay.siege_physical_input_runtime import (
    GATE_IMPACT_INPUT_EVENT,
    GATE_IMPACT_INPUT_EVENT_V2,
    PRESENCE_ASSESSMENT_INPUT_EVENT,
    PRESENCE_ASSESSMENT_INPUT_EVENT_V2,
    SIEGE_PHYSICAL_INPUT_PRINCIPAL,
    GateImpactReceipt,
    GateImpactReceiptV2,
    PresenceAssessmentReceipt,
    PresenceAssessmentReceiptV2,
    SiegePhysicalInputAuthority,
)
from app.world_runtime.replay_participants import _siege_physical_input_participant


AUTHORITY = "ue:stormnight-physics"
SECRET = "fixture-key"


def _store():
    return GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())


def _signed(receipt):
    signature = hmac.new(
        SECRET.encode(), receipt.canonical_bytes(), hashlib.sha256
    ).hexdigest()
    return receipt.model_copy(update={"signature": signature})


def test_gate_impact_evidence_is_signed_persisted_and_exact_retry_replays():
    store = _store()
    authority = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
        evidence_event_principals={GATE_IMPACT_INPUT_EVENT: SIEGE_PHYSICAL_INPUT_PRINCIPAL},
    )
    receipt = _signed(GateImpactReceipt(
        authority_ref=AUTHORITY,
        receipt_id="impact:ram-17",
        gate_ref="gate-03",
        impact_kind_ref="impact_kind:battering-ram@1",
        physics_tick=481,
        target_incarnation_ref="gate-03:incarnation-2",
        contact_source_digest="sha256:" + "a" * 64,
        expected_integrity_revision=1,
        signature="0" * 64,
    ))

    first = authority.record_gate_impact(receipt)
    retry = authority.record_gate_impact(receipt)

    assert first.committed
    assert retry.idempotency_status == "duplicate_replayed"
    assert len(store.read_stream("gameplay:combat:gate-impact:impact:ram-17")) == 1
    event = store.get_event(first.committed_event_ids[0])
    assert event.event_type == GATE_IMPACT_INPUT_EVENT
    assert store.transaction_owns_event(
        transaction_id=event.transaction_id,
        event_id=event.event_id,
        principal_ref=SIEGE_PHYSICAL_INPUT_PRINCIPAL,
    )


def test_gate_impact_rejects_invalid_event_time_without_writing():
    store = _store()
    authority = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
    )

    result = authority.record_gate_impact(
        _gate_impact("impact:invalid-event-time"), event_time=True,
    )

    assert not result.committed
    assert result.failure.error_code == "siege_input_event_time_invalid"
    assert store.read_events() == []


def test_physical_input_retry_rejects_incomplete_receipt_without_writing():
    store = _store()
    authority = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
    )
    receipt = _gate_impact("impact:corrupt-replay")
    first = authority.record_gate_impact(receipt)
    assert first.committed
    event = store.get_event(first.committed_event_ids[0])
    transaction = store.get_transaction(event.transaction_id)
    key = (
        transaction.idempotency_record.principal_ref,
        transaction.idempotency_record.idempotency_key,
    )
    store._idempotency_results[key] = first.model_copy(
        update={"committed_event_ids": []}, deep=True
    )
    before = store.export_snapshot()

    replay = authority.record_gate_impact(receipt)

    assert not replay.committed
    assert replay.failure.error_code == "siege_input_replay_event_count_mismatch"
    assert store.export_snapshot() == before


def test_layered_gate_impact_evidence_has_its_own_registered_version_and_replays():
    store = _store()
    authority = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
    )
    receipt = _signed(GateImpactReceiptV2(
        authority_ref=AUTHORITY,
        receipt_id="impact:layered-ram-17",
        gate_ref="gate-03",
        impact_kind_ref="impact_kind:battering-ram@1",
        physics_tick=516,
        target_incarnation_ref="gate-03:incarnation-2",
        contact_source_digest="sha256:" + "f" * 64,
        expected_layer_revisions={
            "fact:facility:gate-03:durability": 1,
            "fact:facility:gate-03:latch-durability": 1,
            "fact:facility:gate-03:integrity": 1,
        },
        signature="0" * 64,
    ))

    first = authority.record_gate_impact_v2(receipt)
    retry = authority.record_gate_impact_v2(receipt)

    assert first.committed
    assert retry.idempotency_status == "duplicate_replayed"
    event = store.get_event(first.committed_event_ids[0])
    assert event.event_type == GATE_IMPACT_INPUT_EVENT_V2
    assert event.schema_version == 1
    assert GATE_IMPACT_INPUT_EVENT_V2 in gameplay_schema_event_types()
    registration = create_stormnight_event_schema_registry().get(
        GATE_IMPACT_INPUT_EVENT_V2, 1
    )
    assert registration.event_type == GATE_IMPACT_INPUT_EVENT_V2
    participant = _siege_physical_input_participant(store)
    assert [item["event_type"] for item in participant["event_refs"]] == [
        GATE_IMPACT_INPUT_EVENT_V2,
    ]


def test_layered_gate_impact_receipt_requires_exact_layer_revision_vector():
    with pytest.raises(ValueError):
        GateImpactReceiptV2(
            authority_ref=AUTHORITY,
            receipt_id="impact:layered-missing-latch",
            gate_ref="gate-03",
            impact_kind_ref="impact_kind:battering-ram@1",
            physics_tick=517,
            target_incarnation_ref="gate-03:incarnation-2",
            contact_source_digest="sha256:" + "0" * 64,
            expected_layer_revisions={
                "fact:facility:gate-03:durability": 1,
                "fact:facility:gate-03:integrity": 1,
            },
            signature="0" * 64,
        )


def test_v2_presence_input_is_registered_and_reconstructed_with_physical_inputs():
    store = _store()
    authority = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
    )
    impact = _signed(GateImpactReceiptV2(
        authority_ref=AUTHORITY,
        receipt_id="impact:presence-source",
        gate_ref="gate-03",
        impact_kind_ref="impact_kind:battering-ram@1",
        physics_tick=518,
        target_incarnation_ref="gate-03:incarnation-2",
        contact_source_digest="sha256:" + "1" * 64,
        expected_layer_revisions={
            "fact:facility:gate-03:durability": 1,
            "fact:facility:gate-03:latch-durability": 1,
            "fact:facility:gate-03:integrity": 1,
        },
        signature="0" * 64,
    ))
    impact_result = authority.record_gate_impact_v2(impact)
    impact_event = store.get_event(impact_result.committed_event_ids[0])
    facility = FacilityGateLayeredAuthority(
        store=store,
        definitions={"gate-03": {
            "fact:facility:gate-03:durability": PoolDefinition(
                fact_type="fact:facility:gate-03:durability",
                lower=Decimal("0"), upper=Decimal("100"), initial=Decimal("100")),
            "fact:facility:gate-03:latch-durability": PoolDefinition(
                fact_type="fact:facility:gate-03:latch-durability",
                lower=Decimal("0"), upper=Decimal("100"), initial=Decimal("100")),
            "fact:facility:gate-03:integrity": PoolDefinition(
                fact_type="fact:facility:gate-03:integrity",
                lower=Decimal("0"), upper=Decimal("100"), initial=Decimal("100"),
                thresholds=(PoolThreshold("breach", Decimal("40"), Decimal("45")),)),
        }},
        impact_magnitudes={"gate-03": {"impact_kind:battering-ram@1": Decimal("20")}},
    )
    facility.initialize(
        gate_ref="gate-03", command_prefix="facility:presence-source",
        causation_id=impact_event.event_id, correlation_id="siege:gate-03",
    )
    applied = facility.apply_signed_impact(
        input_authority=authority,
        authority_ref=AUTHORITY,
        receipt_id=impact.receipt_id,
    )
    assert applied.committed
    receipt = _signed(PresenceAssessmentReceiptV2(
        authority_ref=AUTHORITY,
        receipt_id="assessment:presence-source",
        gate_ref="gate-03",
        impact_event_id=impact_event.event_id,
        target_incarnation_ref=impact.target_incarnation_ref,
        assessment_ref="assessment:ue-gate-clearance@1",
        state="passable",
        expected_layer_revisions={
            stream: store.get_stream_head(stream)
            for stream in impact.expected_layer_revisions
        },
        expected_place_revision=0,
        physics_tick=519,
        signature="0" * 64,
    ))

    result = authority.record_presence_assessment(receipt)

    assert result.committed
    event = store.get_event(result.committed_event_ids[0])
    assert event.event_type == PRESENCE_ASSESSMENT_INPUT_EVENT_V2
    assert PRESENCE_ASSESSMENT_INPUT_EVENT_V2 in gameplay_schema_event_types()
    registration = create_stormnight_event_schema_registry().get(
        PRESENCE_ASSESSMENT_INPUT_EVENT_V2, 1
    )
    assert registration.event_type == PRESENCE_ASSESSMENT_INPUT_EVENT_V2
    participant = _siege_physical_input_participant(store)
    assert [item["event_type"] for item in participant["event_refs"]] == [
        GATE_IMPACT_INPUT_EVENT_V2,
        PRESENCE_ASSESSMENT_INPUT_EVENT_V2,
    ]


def test_v2_presence_rejects_incomplete_impact_receipt_without_writing():
    store = _store()
    authority = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
    )
    impact = _signed(GateImpactReceiptV2(
        authority_ref=AUTHORITY,
        receipt_id="impact:corrupt-v2-source",
        gate_ref="gate-03",
        impact_kind_ref="impact_kind:battering-ram@1",
        physics_tick=520,
        target_incarnation_ref="gate-03:incarnation-2",
        contact_source_digest="sha256:" + "2" * 64,
        expected_layer_revisions={
            "fact:facility:gate-03:durability": 1,
            "fact:facility:gate-03:latch-durability": 1,
            "fact:facility:gate-03:integrity": 1,
        },
        signature="0" * 64,
    ))
    impact_result = authority.record_gate_impact_v2(impact)
    impact_event = store.get_event(impact_result.committed_event_ids[0])
    facility = FacilityGateLayeredAuthority(
        store=store,
        definitions={"gate-03": {
            "fact:facility:gate-03:durability": PoolDefinition(
                fact_type="fact:facility:gate-03:durability",
                lower=Decimal("0"), upper=Decimal("100"), initial=Decimal("100")),
            "fact:facility:gate-03:latch-durability": PoolDefinition(
                fact_type="fact:facility:gate-03:latch-durability",
                lower=Decimal("0"), upper=Decimal("100"), initial=Decimal("100")),
            "fact:facility:gate-03:integrity": PoolDefinition(
                fact_type="fact:facility:gate-03:integrity",
                lower=Decimal("0"), upper=Decimal("100"), initial=Decimal("100"),
                thresholds=(PoolThreshold("breach", Decimal("40"), Decimal("45")),)),
        }},
        impact_magnitudes={"gate-03": {"impact_kind:battering-ram@1": Decimal("20")}},
    )
    facility.initialize(
        gate_ref="gate-03", command_prefix="facility:corrupt-v2-source",
        causation_id=impact_event.event_id, correlation_id="siege:gate-03",
    )
    applied = facility.apply_signed_impact(
        input_authority=authority,
        authority_ref=AUTHORITY,
        receipt_id=impact.receipt_id,
    )
    assert applied.committed

    transaction = store.get_transaction(impact_result.transaction_id)
    assert transaction is not None
    receipt_key = (
        transaction.idempotency_record.principal_ref,
        transaction.idempotency_record.idempotency_key,
    )
    store._idempotency_results[receipt_key] = impact_result.model_copy(
        update={"committed_event_ids": []}, deep=True
    )
    receipt = _signed(PresenceAssessmentReceiptV2(
        authority_ref=AUTHORITY,
        receipt_id="assessment:corrupt-v2-source",
        gate_ref="gate-03",
        impact_event_id=impact_event.event_id,
        target_incarnation_ref=impact.target_incarnation_ref,
        assessment_ref="assessment:ue-gate-clearance@1",
        state="passable",
        expected_layer_revisions={
            stream: store.get_stream_head(stream)
            for stream in impact.expected_layer_revisions
        },
        expected_place_revision=0,
        physics_tick=521,
        signature="0" * 64,
    ))
    before = store.export_snapshot()

    result = authority.record_presence_assessment(receipt)

    assert not result.committed
    assert result.failure.error_code == "siege_presence_evidence_invalid"
    assert store.export_snapshot() == before


def test_forged_gate_impact_evidence_is_rejected_without_a_write():
    store = _store()
    authority = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
        evidence_event_principals={GATE_IMPACT_INPUT_EVENT: SIEGE_PHYSICAL_INPUT_PRINCIPAL},
    )
    receipt = GateImpactReceipt(
        authority_ref=AUTHORITY,
        receipt_id="impact:forged",
        gate_ref="gate-03",
        impact_kind_ref="impact_kind:battering-ram@1",
        physics_tick=482,
        target_incarnation_ref="gate-03:incarnation-2",
        contact_source_digest="sha256:" + "b" * 64,
        expected_integrity_revision=1,
        signature="f" * 64,
    )

    result = authority.record_gate_impact(receipt)

    assert not result.committed
    assert result.failure.error_code == "siege_input_signature_invalid"
    assert store.read_stream("gameplay:combat:gate-impact:impact:forged") == []


def test_presence_assessment_is_a_separate_registered_trusted_input_event():
    store = _store()
    authority = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
        evidence_event_principals={GATE_IMPACT_INPUT_EVENT: SIEGE_PHYSICAL_INPUT_PRINCIPAL},
    )
    impact = _signed(GateImpactReceipt(
        authority_ref=AUTHORITY,
        receipt_id="impact:ram-18",
        gate_ref="gate-03",
        impact_kind_ref="impact_kind:battering-ram@1",
        physics_tick=489,
        target_incarnation_ref="gate-03:incarnation-2",
        contact_source_digest="sha256:" + "c" * 64,
        expected_integrity_revision=1,
        signature="0" * 64,
    ))
    impact_result = authority.record_gate_impact(impact)
    impact_event = store.get_event(impact_result.committed_event_ids[0])
    facility = FacilityIntegrityAuthority(
        store=store,
        definitions={"gate-03": PoolDefinition(
            fact_type="fact:facility:gate-03:integrity",
            lower=Decimal("0"),
            upper=Decimal("100"),
            initial=Decimal("100"),
            thresholds=(PoolThreshold("breach", Decimal("40"), Decimal("45")),),
        )},
    )
    facility.initialize(
        gate_ref="gate-03",
        command_id="facility:init",
        idempotency_key="facility:init",
        causation_id="siege:setup",
        correlation_id="siege:east",
    )
    damaged = facility.apply_delta(
        gate_ref="gate-03",
        delta=Decimal("-61"),
        reason_code="damage",
        command_id="facility:impact",
        idempotency_key="facility:impact",
        expected_revision=1,
        causation_id=impact_event.event_id,
        correlation_id="siege:east",
    )
    breach_event = next(
        store.get_event(event_id)
        for event_id in damaged.committed_event_ids
        if store.get_event(event_id).event_type == "gameplay.pool.threshold_crossed"
    )
    receipt = _signed(PresenceAssessmentReceipt(
        authority_ref=AUTHORITY,
        receipt_id="assessment:gate-03:breach-8",
        gate_ref="gate-03",
        breach_event_id=breach_event.event_id,
        assessment_ref="assessment:ue-gate-clearance@1",
        state="passable",
        source_event_ids=(breach_event.event_id, impact_event.event_id),
        source_stream_revisions={
            breach_event.stream_id: store.get_stream_head(breach_event.stream_id),
            impact_event.stream_id: store.get_stream_head(impact_event.stream_id),
        },
        physics_tick=490,
        signature="0" * 64,
    ))

    result = authority.record_presence_assessment(receipt)

    assert result.committed, result.failure
    event = store.get_event(result.committed_event_ids[0])
    assert event.event_type == PRESENCE_ASSESSMENT_INPUT_EVENT
    assert event.payload["receipt"]["state"] == "passable"
    assert PRESENCE_ASSESSMENT_INPUT_EVENT in gameplay_schema_event_types()
    assert GATE_IMPACT_INPUT_EVENT in gameplay_schema_event_types()
    registration = create_stormnight_event_schema_registry().get(
        PRESENCE_ASSESSMENT_INPUT_EVENT, 1
    )
    assert registration.event_type == PRESENCE_ASSESSMENT_INPUT_EVENT
    participant = _siege_physical_input_participant(store)
    assert participant["scope"] == "project:siege-physical-inputs"
    assert [item["event_type"] for item in participant["event_refs"]] == [
        GATE_IMPACT_INPUT_EVENT,
        PRESENCE_ASSESSMENT_INPUT_EVENT,
    ]
    place = PlacePassabilityAuthority(
        store=store,
        evidence_event_principals={GATE_IMPACT_INPUT_EVENT: SIEGE_PHYSICAL_INPUT_PRINCIPAL},
    )
    committed = place.commit_signed_assessment(
        input_authority=authority,
        authority_ref=AUTHORITY,
        receipt_id=receipt.receipt_id,
    )
    assert committed.committed
    assert place.state("gate-03") == "passable"
    place_fact = store.get_event(committed.committed_event_ids[0])
    assert event.event_id in place_fact.payload["source_event_ids"]


def test_presence_receipt_rejects_a_breach_without_independent_source_evidence():
    store = _store()
    authority = SiegePhysicalInputAuthority(
        store=store, authority_secrets={AUTHORITY: SECRET}
    )
    receipt = _signed(PresenceAssessmentReceipt(
        authority_ref=AUTHORITY,
        receipt_id="assessment:missing-evidence",
        gate_ref="gate-03",
        breach_event_id="event:integrity-breach-8",
        assessment_ref="assessment:ue-gate-clearance@1",
        state="blocked",
        source_event_ids=("event:integrity-breach-8", "event:assessment-evidence-missing"),
        source_stream_revisions={"fact:facility:gate-03:integrity": 4},
        physics_tick=491,
        signature="0" * 64,
    ))

    result = authority.record_presence_assessment(receipt)

    assert not result.committed
    assert result.failure.error_code == "siege_presence_evidence_invalid"
    assert store.read_stream(
        "gameplay:combat:gate-presence:assessment:missing-evidence"
    ) == []


def test_presence_receipt_rejects_incomplete_breach_transaction_receipt_without_writing():
    store = _store()
    authority = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets={AUTHORITY: SECRET},
        evidence_event_principals={GATE_IMPACT_INPUT_EVENT: SIEGE_PHYSICAL_INPUT_PRINCIPAL},
    )
    impact = _signed(GateImpactReceipt(
        authority_ref=AUTHORITY,
        receipt_id="impact:corrupt-breach-receipt",
        gate_ref="gate-03",
        impact_kind_ref="impact_kind:battering-ram@1",
        physics_tick=489,
        target_incarnation_ref="gate-03:incarnation-2",
        contact_source_digest="sha256:" + "c" * 64,
        expected_integrity_revision=1,
        signature="0" * 64,
    ))
    impact_result = authority.record_gate_impact(impact)
    impact_event = store.get_event(impact_result.committed_event_ids[0])
    facility = _facility(store)
    facility.initialize(
        gate_ref="gate-03",
        command_id="facility:init",
        idempotency_key="facility:init",
        causation_id="siege:setup",
        correlation_id="siege:east",
    )
    damaged = facility.apply_delta(
        gate_ref="gate-03",
        delta=Decimal("-61"),
        reason_code="damage",
        command_id="facility:impact",
        idempotency_key="facility:impact",
        expected_revision=1,
        causation_id=impact_event.event_id,
        correlation_id="siege:east",
    )
    breach_event = next(
        store.get_event(event_id)
        for event_id in damaged.committed_event_ids
        if store.get_event(event_id).event_type == "gameplay.pool.threshold_crossed"
    )
    assert len(damaged.committed_event_ids) == 2
    transaction = store.get_transaction(damaged.transaction_id)
    assert transaction is not None
    receipt_key = (
        transaction.idempotency_record.principal_ref,
        transaction.idempotency_record.idempotency_key,
    )
    store._idempotency_results[receipt_key] = damaged.model_copy(
        update={"committed_event_ids": [breach_event.event_id]}, deep=True
    )
    receipt = _signed(PresenceAssessmentReceipt(
        authority_ref=AUTHORITY,
        receipt_id="assessment:corrupt-breach-receipt",
        gate_ref="gate-03",
        breach_event_id=breach_event.event_id,
        assessment_ref="assessment:ue-gate-clearance@1",
        state="passable",
        source_event_ids=(breach_event.event_id, impact_event.event_id),
        source_stream_revisions={
            breach_event.stream_id: store.get_stream_head(breach_event.stream_id),
            impact_event.stream_id: store.get_stream_head(impact_event.stream_id),
        },
        physics_tick=490,
        signature="0" * 64,
    ))
    before = store.export_snapshot()

    result = authority.record_presence_assessment(receipt)

    assert not result.committed
    assert result.failure.error_code == "siege_presence_evidence_invalid"
    assert store.export_snapshot() == before


def _facility(store, *, impact_profiles=None):
    return FacilityIntegrityAuthority(
        store=store,
        definitions={"gate-03": PoolDefinition(
            fact_type="fact:facility:gate-03:integrity",
            lower=Decimal("0"),
            upper=Decimal("100"),
            initial=Decimal("100"),
            thresholds=(PoolThreshold("breach", Decimal("40"), Decimal("45")),),
        )},
        impact_profiles=impact_profiles,
    )


def _gate_impact(receipt_id, *, expected_revision=1):
    return _signed(GateImpactReceipt(
        authority_ref=AUTHORITY,
        receipt_id=receipt_id,
        gate_ref="gate-03",
        impact_kind_ref="impact_kind:battering-ram@1",
        physics_tick=500,
        target_incarnation_ref="gate-03:incarnation-2",
        contact_source_digest="sha256:" + "d" * 64,
        expected_integrity_revision=expected_revision,
        signature="0" * 64,
    ))


def test_facility_consumes_signed_input_using_server_impact_profile_and_exact_retry():
    store = _store()
    facility = _facility(store, impact_profiles={
        "gate-03": {"impact_kind:battering-ram@1": Decimal("-20")},
    })
    assert facility.initialize(
        gate_ref="gate-03",
        command_id="facility:init",
        idempotency_key="facility:init",
        causation_id="siege:setup",
        correlation_id="siege:east",
    ).committed
    inputs = SiegePhysicalInputAuthority(
        store=store, authority_secrets={AUTHORITY: SECRET}
    )
    impact = _gate_impact("impact:profiled")
    assert inputs.record_gate_impact(impact).committed

    first = facility.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=impact.receipt_id,
    )
    retry = facility.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=impact.receipt_id,
    )

    assert first.committed
    assert retry.committed and retry.idempotency_status == "duplicate_replayed"
    events = store.read_stream("fact:facility:gate-03:integrity")
    assert [event.event_type for event in events] == [
        "gameplay.pool.initialized",
        "gameplay.pool.adjusted",
    ]
    assert events[-1].payload["delta"] == "-20"
    assert events[-1].causation_id == inputs.gate_impact_event(
        authority_ref=AUTHORITY, receipt_id=impact.receipt_id
    ).event_id


def test_facility_retry_rejects_corrupt_pool_receipt_without_writing():
    store = _store()
    facility = _facility(store, impact_profiles={
        "gate-03": {"impact_kind:battering-ram@1": Decimal("-20")},
    })
    assert facility.initialize(
        gate_ref="gate-03",
        command_id="facility:init",
        idempotency_key="facility:init",
        causation_id="siege:setup",
        correlation_id="siege:east",
    ).committed
    inputs = SiegePhysicalInputAuthority(
        store=store, authority_secrets={AUTHORITY: SECRET}
    )
    impact = _gate_impact("impact:corrupt-facility-replay")
    assert inputs.record_gate_impact(impact).committed
    first = facility.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=impact.receipt_id,
    )
    assert first.committed
    key = ("actor_gameplay.construction_production_domain", first.command_id)
    store._idempotency_results[key] = first.model_copy(
        update={"resulting_stream_revisions": {}}, deep=True
    )
    before = store.export_snapshot()

    with pytest.raises(PoolError, match="pool_replay_transaction_mismatch"):
        facility.apply_signed_impact(
            input_authority=inputs,
            authority_ref=AUTHORITY,
            receipt_id=impact.receipt_id,
        )

    assert store.export_snapshot() == before


def test_facility_rejects_unknown_impact_profile_without_owner_write():
    store = _store()
    facility = _facility(store)
    facility.initialize(
        gate_ref="gate-03",
        command_id="facility:init",
        idempotency_key="facility:init",
        causation_id="siege:setup",
        correlation_id="siege:east",
    )
    inputs = SiegePhysicalInputAuthority(
        store=store, authority_secrets={AUTHORITY: SECRET}
    )
    impact = _gate_impact("impact:unknown-profile")
    assert inputs.record_gate_impact(impact).committed
    before = store.read_stream("fact:facility:gate-03:integrity")

    result = facility.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=impact.receipt_id,
    )

    assert not result.committed
    assert result.failure.error_code == "facility_impact_profile_unknown"
    assert store.read_stream("fact:facility:gate-03:integrity") == before


def test_facility_rejects_stale_impact_revision_without_owner_write():
    store = _store()
    facility = _facility(store, impact_profiles={
        "gate-03": {"impact_kind:battering-ram@1": Decimal("-20")},
    })
    facility.initialize(
        gate_ref="gate-03",
        command_id="facility:init",
        idempotency_key="facility:init",
        causation_id="siege:setup",
        correlation_id="siege:east",
    )
    inputs = SiegePhysicalInputAuthority(
        store=store, authority_secrets={AUTHORITY: SECRET}
    )
    impact = _gate_impact("impact:stale", expected_revision=0)
    assert inputs.record_gate_impact(impact).committed
    before = store.read_stream("fact:facility:gate-03:integrity")

    result = facility.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=impact.receipt_id,
    )

    assert not result.committed
    assert result.failure.error_code == "facility_impact_revision_conflict"
    assert store.read_stream("fact:facility:gate-03:integrity") == before


def test_facility_impact_consumes_saved_pool_checkpoint(monkeypatch):
    store = _store()
    facility = _facility(store, impact_profiles={
        "gate-03": {"impact_kind:battering-ram@1": Decimal("-20")},
    })
    assert facility.initialize(
        gate_ref="gate-03",
        command_id="facility:init:checkpoint",
        idempotency_key="facility:init:checkpoint",
        causation_id="siege:setup",
        correlation_id="siege:east",
    ).committed
    fact_type = FacilityIntegrityAuthority.fact_type_for("gate-03")
    definition = _facility(store)._definition("gate-03")
    checkpoint = PoolProjector().create_checkpoint(
        store.read_stream(fact_type), definitions={fact_type: definition},
    )
    store.save_projection_checkpoint(checkpoint)

    inputs = SiegePhysicalInputAuthority(
        store=store, authority_secrets={AUTHORITY: SECRET}
    )
    impact = _gate_impact("impact:facility-checkpoint")
    assert inputs.record_gate_impact(impact).committed

    consumed = []
    rebuild = PoolProjector.rebuild

    def observe(self, events, *, definitions=None, checkpoint=None):
        consumed.append(checkpoint)
        return rebuild(self, events, definitions=definitions, checkpoint=checkpoint)

    monkeypatch.setattr(PoolProjector, "rebuild", observe)
    result = facility.apply_signed_impact(
        input_authority=inputs,
        authority_ref=AUTHORITY,
        receipt_id=impact.receipt_id,
    )

    assert result.committed
    assert consumed and all(item == checkpoint for item in consumed)
