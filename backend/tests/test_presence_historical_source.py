from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
import hmac

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import DurableGameplayEventStore
from app.gameplay.facility_gate_layered_runtime import FacilityGateLayeredAuthority
from app.gameplay.place_passability_runtime import PlacePassabilityAuthority
from app.gameplay.pool_runtime import PoolDefinition, PoolThreshold
from app.gameplay.replay import GameplayProjectionReplay
from app.gameplay.siege_physical_input_runtime import (
    GateImpactReceiptV2, PresenceAssessmentReceiptV2, SiegePhysicalInputAuthority,
)
from app.models.fact_type import FACT_TYPE_REGISTRY


def test_signed_presence_source_preserves_world_time_and_revisions_on_reopen(tmp_path):
    gate = "gate-03"
    source = "authority:fixture-physics"
    fixture_key = "presence-test-key"
    impact_kind = "impact_kind:battering-ram@1"
    incarnation = "gate-03:incarnation-2"
    layers = {
        layer: FacilityGateLayeredAuthority.fact_type_for(gate, layer)
        for layer in ("durability", "latch-durability", "integrity")
    }
    definitions = {
        ref: PoolDefinition(
            fact_type=ref, lower=Decimal(0), upper=Decimal(100), initial=Decimal(100),
            thresholds=(PoolThreshold("breach", Decimal(40), Decimal(45)),)
            if layer == "integrity" else (),
        )
        for layer, ref in layers.items()
    }

    def signed(receipt):
        signature = hmac.new(fixture_key.encode(), receipt.canonical_bytes(), sha256).hexdigest()
        return receipt.model_copy(update={"signature": signature})

    registry = create_stormnight_event_schema_registry()
    database = tmp_path / "presence-source.db"
    replay = GameplayProjectionReplay(
        projector_id="test.presence-source", projector_version="1", event_schema_registry=registry,
    )
    store = DurableGameplayEventStore(database, event_schema_registry=registry)
    try:
        inputs = SiegePhysicalInputAuthority(store=store, authority_secrets={source: fixture_key})
        facility = FacilityGateLayeredAuthority(
            store=store, definitions={gate: definitions},
            impact_magnitudes={gate: {impact_kind: Decimal(270)}},
        )
        created = facility.initialize(
            gate_ref=gate, command_prefix="fixture:init", causation_id="fixture:init",
            correlation_id="fixture:gate",
        )
        assert len(created) == 3 and all(result.committed for result in created)
        impact = signed(GateImpactReceiptV2(
            authority_ref=source, receipt_id="fixture:impact", gate_ref=gate,
            impact_kind_ref=impact_kind, physics_tick=501, target_incarnation_ref=incarnation,
            contact_source_digest="sha256:" + "a" * 64,
            expected_layer_revisions={ref: 1 for ref in layers.values()}, signature="0" * 64,
        ))
        impact_result = inputs.record_gate_impact_v2(impact, event_time=700)
        assert impact_result.committed
        impact_event = store.get_event(impact_result.committed_event_ids[0])
        result = facility.apply_signed_impact(
            input_authority=inputs, authority_ref=source, receipt_id=impact.receipt_id,
        )
        assert result.committed
        breach, = store.read_events(event_type="gameplay.pool.threshold_crossed")
        assert breach.event_id in result.committed_event_ids
        assert breach.event_time == impact_event.event_time == 700
        assert PlacePassabilityAuthority(store=store).state(gate) == "unknown"
        checkpoint = replay.create_checkpoint(store.read_events())
        store.save_projection_checkpoint(checkpoint)
        assessment = signed(PresenceAssessmentReceiptV2(
            authority_ref=source, receipt_id="fixture:assessment", gate_ref=gate,
            impact_event_id=impact_event.event_id, target_incarnation_ref=incarnation,
            physics_tick=502, assessment_ref="assessment:fixture@1", state="passable",
            expected_layer_revisions={ref: store.get_stream_head(ref) for ref in layers.values()},
            expected_place_revision=0, signature="0" * 64,
        ))
        assessment_result = inputs.record_presence_assessment(assessment, event_time=701)
        assert assessment_result.committed
        assessment_id, = assessment_result.committed_event_ids
    finally:
        store.close()

    store = DurableGameplayEventStore(database, event_schema_registry=registry)
    try:
        inputs = SiegePhysicalInputAuthority(store=store, authority_secrets={source: fixture_key})
        presence = PlacePassabilityAuthority(store=store)
        resolution = {"state": assessment.state, "source_event_ids": (impact_event.event_id, assessment_id)}
        result = presence.commit_signed_assessment(
            input_authority=inputs, authority_ref=source, receipt_id=assessment.receipt_id,
            resolver_plan=resolution,
        )
        assert result.committed
        place = store.get_event(result.committed_event_ids[0])
        assert place.event_time == store.get_event(assessment_id).event_time == 701
        assert place.payload["source_event_ids"] == list(resolution["source_event_ids"])
        assert place.payload["read_stream_revisions"] == store.get_transaction(result.transaction_id).read_stream_revisions
        assert place.payload["read_stream_revisions"][breach.stream_id] == breach.stream_revision
        assert presence.state(gate) == "passable"

        events = store.read_events()
        tail = [event for event in events if event.global_sequence > checkpoint.last_global_sequence]
        assert [event.event_id for event in tail] == [assessment_id, place.event_id]
        assert replay.full_replay(events) == replay.checkpoint_plus_tail_replay(
            store.get_projection_checkpoint(checkpoint.checkpoint_id), tail,
        )
        for event_type in {event.event_type for event in events}:
            assert event_type in FACT_TYPE_REGISTRY.event_types()
            ref = FACT_TYPE_REGISTRY.from_event_type(event_type)
            assert FACT_TYPE_REGISTRY.domain_for(ref) != "unknown"
        before = store.export_snapshot()
        retry = presence.commit_signed_assessment(
            input_authority=inputs, authority_ref=source, receipt_id=assessment.receipt_id,
            resolver_plan=resolution,
        )
        assert retry.idempotency_status == "duplicate_replayed"
        assert store.export_snapshot() == before
    finally:
        store.close()
