from __future__ import annotations

import pytest

from app.gameplay.settlement_plan import build_atomic_event_batch
from test_infra_hazard_propagation import _bundle as _canonical_bundle
from test_infra_hazard_propagation import _envelope as _canonical_envelope
from test_infra_regional_ecology import _crop as _regional_crop, _hazard as _regional_hazard
from test_production_process_adapter import _authority, _intent


def _start_process():
    store, production, facility = _authority()
    started = production.settle_recipe_production_start(intent=_intent(facility=facility))
    assert started.committed, started.failure
    run = production.projector().runs["run:bakery:1"]
    return store, production, facility, run


def _frost_finish(kind: str):
    from app.gameplay.ecology_runtime import EcologyHazardAuthority
    from app.gameplay.semantic_effects import ResistanceProfile

    store, production, facility, run = _start_process()
    ecology = EcologyHazardAuthority(store=store)
    if kind == "legacy":
        hazard = _regional_hazard(due_tick=run.finish_tick)
        crop = _regional_crop().model_copy(update={"plot_ref": facility.plot_ref})
        seeded = ecology.settle_frost(
            hazard=hazard,
            crop=crop,
            resistance=ResistanceProfile(
                effect_ref="effect:frost", source_ref=crop.crop_ref,
                modifier_basis_points=0, revision=1,
            ),
        )
        assert seeded.committed, seeded.failure
        proposal = ecology.propose_frost_due_finish(hazard_ref=hazard.hazard_ref)
        assert proposal.accepted, proposal.error_code
        settle = lambda: production.settle_frost_due_finish(proposal.proposal)
    else:
        region, environment, resource, crop, hazard = _canonical_bundle()
        crop = crop.model_copy(update={"plot_ref": facility.plot_ref})
        hazard = hazard.model_copy(update={"due_tick": run.finish_tick})
        seeded = ecology.record_region_bundle(
            envelope=_canonical_envelope(), region=region, environment=environment,
            resource=resource, crop=crop, hazard=hazard,
        )
        assert seeded.committed, seeded.failure
        proposal, error = ecology.admit_canonical_frost_to_construction(hazard_ref=hazard.hazard_ref)
        assert proposal is not None, error
        settle = lambda: production.settle_canonical_frost_due_finish(
            proposal.command, admission=proposal.admission,
        )
    return store, settle


@pytest.mark.parametrize("kind", ["legacy", "canonical"])
def test_frost_finish_routes_active_production_process_through_owner_batch(kind: str):
    from app.gameplay.production_process_event_schema import PRODUCTION_PROCESS_EVENT_TYPES as types
    from app.gameplay.production_process_runtime import rebuild_production_processes

    store, settle = _frost_finish(kind)
    result = settle()

    assert result.committed, result.error_code
    events = [store.get_event(event_id) for event_id in result.committed_event_ids]
    assert [event.event_type for event in events] == [
        "gameplay.construction_production.run_finished",
        types["step_done"],
        types["completed"],
    ]
    assert all(store.transaction_owns_event(
        transaction_id=events[0].transaction_id,
        event_id=event.event_id,
        principal_ref="actor_gameplay.construction_production_domain",
    ) for event in events)
    assert rebuild_production_processes(store)[events[1].payload["process_id"]].status == "completed"
    before = store.export_snapshot()
    duplicate = settle()
    assert duplicate.idempotency_status == "duplicate_replayed"
    assert duplicate.committed_event_ids == result.committed_event_ids
    assert store.export_snapshot() == before


@pytest.mark.parametrize("closed", [False, True])
def test_semantic_finish_routes_active_process_through_production_owner(closed: bool):
    from app.gameplay.production_process_event_schema import PRODUCTION_PROCESS_EVENT_TYPES as types
    from app.gameplay.production_process_runtime import rebuild_production_processes
    from app.gameplay.semantic_authority import SemanticSettlementAuthority

    store, production, facility, run = _start_process()
    recipe = production.projector().recipes_by_run[run.run_ref].recipe
    stream_id = f"gameplay:construction_production:{facility.facility_ref}"
    expected_revision = store.get_stream_head(stream_id)

    if closed:
        from test_infra_general_semantic_rule import _command, _registry

        registry = _registry()
        command = _command(registry).model_copy(update={
            "run": run, "recipe": recipe, "tick": run.finish_tick,
            "expected_revision": expected_revision,
        }, deep=True)
        authority = SemanticSettlementAuthority(store=store, registry=registry)
        settle = lambda: authority.settle_closed_production_finish(command)
    else:
        from test_infra_semantic_cross_domain import _command

        registry, command = _command(expected_revision=expected_revision)
        command = command.model_copy(update={
            "run": run, "recipe": recipe, "tick": run.finish_tick,
        }, deep=True)
        authority = SemanticSettlementAuthority(store=store, registry=registry)
        settle = lambda: authority.settle_production_finish(command)

    result = settle()
    assert result.committed, result.failure
    events = [store.get_event(event_id) for event_id in result.committed_event_ids]
    assert [event.event_type for event in events] == [
        "gameplay.construction_production.run_finished",
        types["step_done"],
        types["completed"],
    ]
    assert events[0].payload["effect_ref"] == "effect:production_due_finish"
    assert events[0].payload["trace_digest"]
    assert all(store.transaction_owns_event(
        transaction_id=result.transaction_id,
        event_id=event.event_id,
        principal_ref="actor_gameplay.construction_production_domain",
    ) for event in events)
    outbox = store.list_outbox()
    authority_graph_outbox = [
        entry for entry in outbox if entry.outbox_id.endswith(":authority-graph")
    ]
    business_outbox = [entry for entry in outbox if not entry.outbox_id.endswith(":authority-graph")]
    assert len(authority_graph_outbox) == 6
    assert {entry.event_id for entry in authority_graph_outbox} == {
        event.event_id for event in store.read_events()
        if event.event_type in {
            "gameplay.construction_production.run_started",
            "gameplay.construction_production.process_started@1",
            "gameplay.construction_production.process_step_done@1",
            "gameplay.construction_production.run_finished",
            "gameplay.construction_production.process_completed@1",
        }
    }
    assert len(business_outbox) == 1
    assert business_outbox[0].event_id == events[0].event_id
    assert rebuild_production_processes(store)[events[1].payload["process_id"]].status == "completed"
    before = store.export_snapshot()
    duplicate = settle()
    assert duplicate.idempotency_status == "duplicate_replayed"
    assert duplicate.committed_event_ids == result.committed_event_ids
    assert store.export_snapshot() == before


def test_legacy_single_event_finish_reconciliation_is_explicit_additive_and_replayable():
    from app.gameplay.process_runtime import ProcessProjector
    from app.gameplay.production_process_event_schema import PRODUCTION_PROCESS_EVENT_TYPES as types
    from app.gameplay.production_process_runtime import rebuild_production_processes

    store, production, facility, run = _start_process()
    stream_id = f"gameplay:construction_production:{facility.facility_ref}"
    command_id = "command:legacy-process-finish"
    result = store.append_batch(build_atomic_event_batch(
        command_id=command_id,
        principal_ref="actor_gameplay.construction_production_domain",
        stream_id=stream_id,
        expected_revision=store.get_stream_head(stream_id),
        event_specs=(("gameplay.construction_production.run_finished", {
            "facility_ref": facility.facility_ref,
            "run_ref": run.run_ref,
            "completed_tick": run.finish_tick,
        }),),
        idempotency_key=command_id,
        causation_id="legacy:finish-source",
        correlation_id="legacy:finish-correlation",
    ))
    assert result.committed
    source = store.get_event(result.committed_event_ids[0])
    before_events = store.read_events()
    with pytest.raises(ValueError, match="owner_replay_transaction_mismatch"):
        rebuild_production_processes(store)

    from app.gameplay import production_process_runtime
    reconcile = getattr(production_process_runtime, "reconcile_legacy_production_finish", None)
    assert callable(reconcile)

    migrated = reconcile(store, source_event_id=source.event_id)
    assert migrated.committed, migrated.failure
    repair_events = [store.get_event(event_id) for event_id in migrated.committed_event_ids]
    assert [event.event_type for event in repair_events] == [types["step_done"], types["completed"]]
    assert all(store.transaction_owns_event(
        transaction_id=migrated.transaction_id,
        event_id=event.event_id,
        principal_ref="actor_gameplay.construction_production_domain",
    ) for event in repair_events)
    assert store.get_event(source.event_id) == source
    assert store.read_events()[:len(before_events)] == before_events

    process_id = repair_events[0].payload["process_id"]
    full = rebuild_production_processes(store)
    checkpoint = ProcessProjector().create_checkpoint(
        [event for event in store.read_events() if event.global_sequence < source.global_sequence], types,
    )
    tail = rebuild_production_processes(store, checkpoint=checkpoint)
    assert tail == full
    assert full[process_id].status == "completed"
    assert dict(full[process_id].terminal_payload)["outputs"] == (source.event_id,)

    before_retry = store.export_snapshot()
    retry = reconcile(store, source_event_id=source.event_id)
    assert retry.idempotency_status == "duplicate_replayed"
    assert retry.committed_event_ids == migrated.committed_event_ids
    assert store.export_snapshot() == before_retry


@pytest.mark.parametrize("source_kind", ["unknown", "run_started"])
def test_legacy_reconciliation_rejects_invalid_source_without_writes(source_kind: str):
    from app.gameplay.production_process_runtime import reconcile_legacy_production_finish

    store, _production, _facility, run = _start_process()
    if source_kind == "unknown":
        source_event_id = "event:missing-production-finish"
    else:
        source_event_id = next(
            event.event_id for event in store.read_events()
            if event.event_type == "gameplay.construction_production.run_started"
            and event.payload.get("run_ref") == run.run_ref
        )

    before = store.export_snapshot()
    rejected = reconcile_legacy_production_finish(store, source_event_id=source_event_id)

    assert not rejected.committed
    assert rejected.failure is not None
    assert rejected.failure.error_code in {
        "production_process_legacy_result_unknown",
        "production_process_legacy_result_invalid",
    }
    assert store.export_snapshot() == before
