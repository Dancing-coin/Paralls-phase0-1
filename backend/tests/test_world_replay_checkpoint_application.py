"""Scoped replay through the serialized application ingress, without owner writes."""
import asyncio
from contextlib import closing
from copy import deepcopy
import json
import sqlite3

import pytest
from test_status_application_lifecycle import application, _apply
from test_world_batch_settlement_application import inputs, submit
from test_temporal_profile_migration import request as migration_request
from test_inf4ao_public_milling_social_ack import _notice


async def capture(main, refs=("batch:1",), ref="replay:test"):
    return await asyncio.wrap_future(main.submit_replay_checkpoint(
        checkpoint_ref=ref, batch_refs=refs,
        advancement_owner_ref=main._population_runtime_driver.clock.timeline.advancement_owner_ref))


async def tail_call(main, tail=None, checkpoint_ref="replay:test", **kw):
    return await asyncio.wrap_future(main.submit_replay_tail(
        checkpoint_ref=checkpoint_ref, tail=tail,
        advancement_owner_ref=main._population_runtime_driver.clock.timeline.advancement_owner_ref, **kw))


async def _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref, *, also_delete=()):
    # Startup may recover pending projection work at the same event position.
    # Capture the stable post-startup head before changing the checkpoint table.
    baseline = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert baseline.status == "verified", baseline.diagnostics
    verified = await tail_call(main, baseline.payload, checkpoint_ref=checkpoint_ref)
    assert verified.status == "verified", verified.diagnostics

    store = main.gameplay_event_store
    before = await asyncio.wrap_future(main.runtime_execution.submit(store.export_snapshot))
    checkpoint_refs = (checkpoint_ref, *also_delete)
    await main._stop_population_runtime_on_shutdown()
    with closing(sqlite3.connect(store._snapshot_path)) as connection, connection:
        for ref in checkpoint_refs:
            assert connection.execute("DELETE FROM checkpoints WHERE id = ?", (ref,)).rowcount == 1
    await start()
    reopened = main.gameplay_event_store
    assert reopened is not store
    assert all(reopened.get_projection_checkpoint(ref) is None for ref in checkpoint_refs)
    after = await asyncio.wrap_future(main.runtime_execution.submit(reopened.export_snapshot))
    assert after == before | {"projection_checkpoints": [
        row for row in before["projection_checkpoints"] if row["checkpoint_id"] not in checkpoint_refs
    ]}

    rebuilt_ref = f"{checkpoint_ref}:rebuilt"
    rebuilt = await capture(main, ref=rebuilt_ref)
    assert rebuilt.status == "consistent", rebuilt.diagnostics
    head = await tail_call(main, checkpoint_ref=rebuilt_ref)
    assert head.status == "verified", head.diagnostics
    assert head.payload["events"] == []
    assert head.payload["to_sequence"] == baseline.payload["to_sequence"]
    assert head.payload["participants"] == verified.result["participants"]
    assert head.payload["result_digest"] == verified.result["full_digest"]
    return head.payload["participants"]


async def _check_social_rebuild_after_deletion(main, start, checkpoint_ref, participants):
    social = participants["social"]
    delivery = participants["social_delivery"]
    scopes = delivery["recipients"] if "recipients" in delivery else {delivery["recipient_ref"]: delivery}

    def owner_views():
        return (
            main.social_fact_authority_service.view_for(recipient_ref=social["recipient_ref"], now=social["now"]),
            {ref: main.social_delivery_caller.authority.view_for(recipient_ref=ref, world_now=scope["now"])
             for ref, scope in scopes.items()},
        )

    views = await asyncio.wrap_future(main.runtime_execution.submit(owner_views))
    social_view, delivery_views = views
    assert social_view.projection_hash == social["projection_hash"]
    assert {ref: view.projection_hash for ref, view in delivery_views.items()} == {
        ref: scope["projection_hash"] for ref, scope in scopes.items()
    }
    rebuilt = await _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref)
    assert rebuilt["social"] == social and rebuilt["social_delivery"] == delivery
    assert await asyncio.wrap_future(main.runtime_execution.submit(owner_views)) == views


@pytest.mark.asyncio
async def test_application_durable_cut_tail_full_replay_and_old_migration_pins(application, record_property):
    main, start, advance = application
    await start()
    await _apply(main, "replay-timed", duration=259200)
    await advance(86400)
    plan, window = inputs(main)
    first = await submit(main, plan=plan, window=window, budget=1)
    cut = await capture(main)
    assert cut.status == "consistent", cut.diagnostics
    old_store = main.gameplay_event_store
    await advance(172800)
    await asyncio.wrap_future(main.submit_temporal_profile_migration(**migration_request(main)))
    completed = await submit(main, budget=1)
    assert completed.receipts[0] == first.receipts[0]
    tail = await tail_call(main)
    assert tail.status == "verified", tail.diagnostics
    await main._stop_population_runtime_on_shutdown()
    await start()
    assert old_store is not main.gameplay_event_store
    before = await asyncio.wrap_future(main.runtime_execution.submit(lambda: main.gameplay_event_store.export_snapshot()))
    result = await tail_call(main, tail.payload)
    assert result.status == "verified", result.diagnostics
    assert result.result["full_digest"] == result.result["result_digest"]
    assert result.result["participants"]["batches"]
    assert "population-seconds:v1" in str(cut.checkpoint.state)
    assert "population-thirds:v2" in str(tail.payload)
    duplicate = deepcopy(tail.payload)
    duplicate["events"] += duplicate["events"]
    again = await tail_call(main, duplicate)
    assert again.status == "verified" and again.result == result.result
    after = await asyncio.wrap_future(main.runtime_execution.submit(lambda: main.gameplay_event_store.export_snapshot()))
    assert after == before
    record_property("scoped_replay", json.dumps(dict(cut=cut.checkpoint.model_dump(mode="json"), tail=tail.payload, result=result.result)))


@pytest.mark.asyncio
async def test_status_expiry_and_pending_work_survive_application_checkpoint_deletion(application):
    main, start, advance = application
    await start()
    actor = "actor:configured"
    due = "tag:status-replay-due"
    future = "tag:status-replay-future"
    checkpoint_ref = "replay:status-before-expiry"

    applied = await _apply(main, "status-replay-due", duration=172800)
    scheduled = await _apply(main, "status-replay-future", "other", duration=259200)
    assert applied.append_result.committed and scheduled.append_result.committed
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)

    cut = await capture(main, ref=checkpoint_ref)
    assert cut.status == "consistent", cut.diagnostics
    prefix = cut.checkpoint.state["participants"]["status"]
    assert {work["ordering_key"][1] for work in prefix["pending_work"]} == {due, future}
    work = await asyncio.wrap_future(main.runtime_execution.submit(lambda: next(
        candidate for candidate in main.status_temporal_consumer.pending_work()
        if candidate.ordering_key == (actor, due)
    )))

    await advance(172800)
    (expired,) = main.status_temporal_consumer.last_results
    assert expired.accepted and expired.append_result.committed
    tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert tail.status == "verified", tail.diagnostics
    (event,) = [row for row in tail.payload["events"] if row["event_type"] == "gameplay.status_tag.expired"]
    assert event["payload"]["instance_id"] == due
    assert [event["event_id"]] == expired.append_result.committed_event_ids
    status = tail.payload["participants"]["status"]
    participant = status["actors"][actor]
    assert set(participant["projection"]["active_instances"]) == {future}
    assert {tag: definition["definition_version"] for tag, definition in participant["definitions"].items()} == {
        "timed": "1", "other": "1",
    }
    assert [work_row["ordering_key"] for work_row in status["pending_work"]] == [[actor, future]]

    await main._stop_population_runtime_on_shutdown()
    await start()
    rebuilt = await _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref)
    assert rebuilt["status"] == status

    def retry_expiration():
        store = main.gameplay_event_store
        before = store.export_snapshot()
        context = main.status_temporal_consumer.context(main._population_runtime_driver, actor)
        retry = main.status_tag_service.submit_expiration_request(work, temporal=context)
        assert store.export_snapshot() == before
        return retry

    retry = await asyncio.wrap_future(main.runtime_execution.submit(retry_expiration))
    assert retry.accepted and retry.append_result == expired.append_result
    assert retry.projection == expired.projection


@pytest.mark.asyncio
async def test_life_state_application_rebuilds_after_checkpoint_deletion(application):
    from app.gameplay.life_state_runtime import CaseDeathLifeStateCaller
    from test_life_state_case_death_caller import _seed

    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)
    store = main.gameplay_event_store
    _, confirmation_id = await asyncio.wrap_future(main.runtime_execution.submit(lambda: _seed(store)))
    checkpoint_ref = "replay:life-state-before-death"
    cut = await capture(main, ref=checkpoint_ref)
    assert cut.status == "consistent", cut.diagnostics
    assert cut.checkpoint.state["participants"]["life_state"]["actors"] == {}

    command = dict(
        confirmation_event_id=confirmation_id, expected_source_revision=2,
        command_id="life:application-replay", idempotency_key="life:application-replay",
        causation_id=confirmation_id, correlation_id="life:application-replay",
    )

    async def submit_death():
        return await asyncio.wrap_future(main.runtime_execution.submit(lambda:
            CaseDeathLifeStateCaller(store=main.gameplay_event_store).record_confirmed_case_death(**command)
        ))

    original = (await submit_death()).result
    assert original.committed
    tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert tail.status == "verified", tail.diagnostics
    life_state = tail.payload["participants"]["life_state"]
    assert life_state["actors"]["character:death:1"]["state"] == "dead"
    assert [event["event_id"] for event in life_state["event_refs"]] == list(original.committed_event_ids)
    assert life_state["event_refs"][0]["event_type"] == "gameplay.machine.transitioned"
    replayed = await tail_call(main, tail.payload, checkpoint_ref=checkpoint_ref)
    assert replayed.status == "verified", replayed.diagnostics
    assert replayed.result["full_digest"] == replayed.result["result_digest"]
    await main._stop_population_runtime_on_shutdown()
    await start()
    store = main.gameplay_event_store
    recovered_tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert recovered_tail.status == "verified", recovered_tail.diagnostics
    assert recovered_tail.payload["participants"]["life_state"] == life_state
    recovered = await tail_call(main, recovered_tail.payload, checkpoint_ref=checkpoint_ref)
    assert recovered.status == "verified", recovered.diagnostics
    before = await asyncio.wrap_future(main.runtime_execution.submit(store.export_snapshot))

    database_path = store._snapshot_path
    await main._stop_population_runtime_on_shutdown()
    with closing(sqlite3.connect(database_path)) as connection, connection:
        deleted = connection.execute("DELETE FROM checkpoints WHERE id = ?", (checkpoint_ref,))
        assert deleted.rowcount == 1
    await start()
    reopened = main.gameplay_event_store
    assert reopened is not store
    assert reopened.get_projection_checkpoint(checkpoint_ref) is None
    after = await asyncio.wrap_future(main.runtime_execution.submit(reopened.export_snapshot))
    assert after == before | {
        "projection_checkpoints": [
            checkpoint for checkpoint in before["projection_checkpoints"]
            if checkpoint["checkpoint_id"] != checkpoint_ref
        ],
    }

    retry = (await submit_death()).result
    assert retry == original.model_copy(update={"idempotency_status": "duplicate_replayed"})
    assert await asyncio.wrap_future(main.runtime_execution.submit(reopened.export_snapshot)) == after
    rebuilt = await capture(main, ref="replay:life-state-rebuilt")
    assert rebuilt.status == "consistent", rebuilt.diagnostics
    assert rebuilt.checkpoint.state["participants"]["life_state"] == life_state
    rebuilt_tail = await tail_call(main, checkpoint_ref="replay:life-state-rebuilt")
    assert rebuilt_tail.status == "verified", rebuilt_tail.diagnostics
    assert rebuilt_tail.payload["events"] == []
    assert rebuilt_tail.payload["result_digest"] == recovered.result["full_digest"]


@pytest.mark.asyncio
async def test_siege_physical_input_participant_survives_durable_cut_tail(application, record_property):
    import hashlib
    import hmac
    from decimal import Decimal

    from app.gameplay.event_store import DurableGameplayEventStore
    from app.gameplay.facility_gate_layered_runtime import FacilityGateLayeredAuthority
    from app.gameplay.pool_runtime import PoolDefinition, PoolThreshold
    from app.gameplay.siege_physical_input_runtime import (
        GATE_IMPACT_INPUT_EVENT_V2,
        PRESENCE_ASSESSMENT_INPUT_EVENT_V2,
        GateImpactReceiptV2,
        PresenceAssessmentReceiptV2,
        SiegePhysicalInputAuthority,
    )
    from app.world_runtime.replay_checkpoint import _tail_hash

    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)

    layers = {
        f"fact:facility:gate-03:{layer}": PoolDefinition(
            fact_type=f"fact:facility:gate-03:{layer}",
            lower=Decimal("0"), upper=Decimal("100"), initial=Decimal("100"),
            thresholds=(PoolThreshold("breach", Decimal("40"), Decimal("45")),)
            if layer == "integrity" else (),
        )
        for layer in ("durability", "latch-durability", "integrity")
    }
    facility = FacilityGateLayeredAuthority(
        store=main.gameplay_event_store,
        definitions={"gate-03": layers},
        impact_magnitudes={"gate-03": {"impact_kind:battering-ram@1": Decimal("20")}},
    )
    await asyncio.wrap_future(main.runtime_execution.submit(lambda: facility.initialize(
        gate_ref="gate-03", command_prefix="facility:checkpoint-physics",
        causation_id="siege:checkpoint", correlation_id="siege:checkpoint",
    )))

    authority_ref = "ue:checkpoint-physics"
    secret = "fixture-key"
    def input_authority():
        return SiegePhysicalInputAuthority(
            store=main.gameplay_event_store,
            authority_secrets={authority_ref: secret},
        )

    async def execute(operation):
        return await asyncio.wrap_future(main.runtime_execution.submit(operation))

    store = main.gameplay_event_store
    assert isinstance(store, DurableGameplayEventStore)
    authority = input_authority()
    unsigned = GateImpactReceiptV2(
        authority_ref=authority_ref,
        receipt_id="impact:checkpoint-replay",
        gate_ref="gate-03",
        impact_kind_ref="impact_kind:battering-ram@1",
        physics_tick=1,
        target_incarnation_ref="gate-03:incarnation-1",
        contact_source_digest="sha256:" + "a" * 64,
        expected_layer_revisions={
            "fact:facility:gate-03:durability": 1,
            "fact:facility:gate-03:latch-durability": 1,
            "fact:facility:gate-03:integrity": 1,
        },
        signature="0" * 64,
    )
    receipt = unsigned.model_copy(update={
        "signature": hmac.new(secret.encode(), unsigned.canonical_bytes(), hashlib.sha256).hexdigest(),
    })
    evidence = await execute(lambda: authority.record_gate_impact_v2(receipt))
    assert evidence.committed
    impact_event = main.gameplay_event_store.get_event(evidence.committed_event_ids[0])
    damage = await execute(lambda: facility.apply_signed_impact(
        input_authority=authority,
        authority_ref=authority_ref,
        receipt_id=receipt.receipt_id,
    ))
    assert damage.committed

    checkpoint_ref = "replay:siege-physical-input"
    cut = await capture(main, ref=checkpoint_ref)
    assert cut.status == "consistent", cut.diagnostics
    participant = cut.checkpoint.state["participants"]["siege_physical_inputs"]
    assert [row["event_id"] for row in participant["event_refs"]] == [impact_event.event_id]
    unsigned_assessment = PresenceAssessmentReceiptV2(
        authority_ref=authority_ref,
        receipt_id="assessment:checkpoint-presence",
        gate_ref="gate-03",
        impact_event_id=impact_event.event_id,
        target_incarnation_ref=receipt.target_incarnation_ref,
        assessment_ref="assessment:ue-gate-clearance@1",
        state="passable",
        expected_layer_revisions={
            stream: main.gameplay_event_store.get_stream_head(stream)
            for stream in receipt.expected_layer_revisions
        },
        expected_place_revision=0,
        physics_tick=2,
        signature="0" * 64,
    )
    assessment = unsigned_assessment.model_copy(update={
        "signature": hmac.new(
            secret.encode(), unsigned_assessment.canonical_bytes(), hashlib.sha256
        ).hexdigest(),
    })
    assessment_result = await execute(lambda: authority.record_presence_assessment(assessment))
    assert assessment_result.committed
    (assessment_id,) = assessment_result.committed_event_ids
    assessment_event = store.get_event(assessment_id)

    tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert tail.status == "verified", tail.diagnostics
    physical_inputs = tail.payload["participants"]["siege_physical_inputs"]
    assert [(row["event_id"], row["event_type"]) for row in physical_inputs["event_refs"]] == [
        (impact_event.event_id, GATE_IMPACT_INPUT_EVENT_V2),
        (assessment_id, PRESENCE_ASSESSMENT_INPUT_EVENT_V2),
    ]
    assert [row["event_id"] for row in tail.payload["events"]] == [assessment_id]

    changed = deepcopy(tail.payload)
    changed["participants"].pop("siege_physical_inputs")
    changed["digest"] = _tail_hash(changed)
    rejected = await tail_call(
        main,
        tail=changed,
        checkpoint_ref=checkpoint_ref,
    )
    assert rejected.status in {"incomplete", "divergent"}
    assert rejected.result is None

    await main._stop_population_runtime_on_shutdown()
    await start()
    assert main.gameplay_event_store is not store
    restored = await tail_call(main, tail.payload, checkpoint_ref=checkpoint_ref)
    assert restored.status == "verified", restored.diagnostics
    assert restored.result["full_digest"] == tail.payload["result_digest"]
    assert restored.result["participants"]["siege_physical_inputs"] == physical_inputs

    rebuilt = await _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref)
    assert rebuilt["siege_physical_inputs"] == physical_inputs
    reopened = main.gameplay_event_store
    assert reopened.get_last_global_sequence() == tail.payload["to_sequence"]

    def verify_originals():
        reader = input_authority()
        assert reader.gate_impact_event_v2(
            authority_ref=authority_ref, receipt_id=receipt.receipt_id,
        ) == impact_event
        assert reader.presence_assessment_event(
            authority_ref=authority_ref, receipt_id=assessment.receipt_id,
        ) == assessment_event
        assert reader.record_gate_impact_v2(receipt) == evidence.model_copy(
            update={"idempotency_status": "duplicate_replayed"},
        )
        assert reader.record_presence_assessment(assessment) == assessment_result.model_copy(
            update={"idempotency_status": "duplicate_replayed"},
        )

    before = await execute(reopened.export_snapshot)
    await execute(verify_originals)
    assert await execute(reopened.export_snapshot) == before
    record_property("siege_physical_inputs_r3", json.dumps({
        "from_sequence": cut.checkpoint.last_global_sequence,
        "to_sequence": tail.payload["to_sequence"],
        "event_ids": [impact_event.event_id, assessment_id],
        "checkpoint_deletion_original_retries": 2,
    }))


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["gap", "changed_duplicate", "digest", "decoder", "receipt", "frozen_input"])
async def test_application_tail_faults_fail_closed(application, fault):
    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)
    assert (await capture(main)).status == "consistent"
    await submit(main, budget=1)
    tail = await tail_call(main)
    assert tail.status == "verified"
    value = deepcopy(tail.payload)
    if fault == "gap":
        value["events"] = value["events"][1:]
    elif fault == "changed_duplicate":
        changed = deepcopy(value["events"][0])
        changed["payload"]["injected"] = True
        value["events"].append(changed)
    elif fault == "digest":
        value["result_digest"] = "wrong"
    elif fault == "decoder":
        value["version"] = 999
    elif fault == "receipt":
        value["participants"]["batches"] = {}
    else:
        value["participants"].pop("batches")
    from app.world_runtime.replay_checkpoint import _tail_hash
    if fault in {"gap", "receipt", "frozen_input"}:
        value["digest"] = _tail_hash(value)
    failed = await tail_call(main, value)
    assert failed.status in {"incomplete", "divergent"}
    assert failed.result is None
    expected = {"gap": "event_tail_gap", "changed_duplicate": "event_tail_conflict",
        "digest": "replay_tail_digest_conflict", "decoder": "replay_decoder_unsupported",
        "receipt": "replay_participant_missing", "frozen_input": "replay_participant_missing"}
    assert failed.diagnostics == (expected[fault],)


@pytest.mark.asyncio
async def test_application_missing_participant_and_wrong_principal_have_no_checkpoint(application):
    main, start, advance = application
    await start()
    await advance(86400)
    missing = await capture(main)
    assert missing.status == "incomplete" and missing.checkpoint is None
    with pytest.raises(ValueError, match="replay_advancement_owner_mismatch"):
        await asyncio.wrap_future(main.submit_replay_checkpoint(checkpoint_ref="forbidden", batch_refs=("batch:1",), advancement_owner_ref="character:reader"))
    assert not any(getattr(route, "path", "").startswith("/replay") for route in main.app.routes)


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", ["batch_input", "owner", "migration"])
async def test_application_cut_rejects_changes_during_capture(application, monkeypatch, mutation):
    from app.world_runtime import replay_participants
    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=0)
    original = replay_participants.capture_participants
    calls = []
    def changing(*args):
        observed = original(*args)
        if not calls:
            calls.append(True)
            if mutation == "batch_input":
                saved = main.gameplay_event_store.get_projection_checkpoint("batch-input:batch:1")
                main.gameplay_event_store.save_projection_checkpoint(saved.model_copy(update={"projection_hash": "changed"}))
            elif mutation == "owner":
                coordinator = main._settlement_batch_coordinator
                coordinator.execute(coordinator.load("batch:1"), budget=1)
            else:
                main._population_runtime_driver.migration_pending = True
        return observed
    monkeypatch.setattr(replay_participants, "capture_participants", changing)
    result = await capture(main)
    assert result.status == "incomplete" and result.checkpoint is None
    assert main.gameplay_event_store.get_projection_checkpoint("replay:test") is None
    if mutation == "batch_input":
        # The concurrent input update advances no authority event sequence.
        assert not main.gameplay_event_store.read_stream("gameplay:organization:window:window:1")


@pytest.mark.asyncio
@pytest.mark.parametrize("missing", ["receipt", "frozen_input", "decoder"])
async def test_application_required_persisted_dependencies_are_not_dropped(application, monkeypatch, missing):
    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)
    store = main.gameplay_event_store
    if missing == "receipt":
        original = store.get_by_idempotency
        monkeypatch.setattr(store, "get_by_idempotency", lambda owner, key:
            None if owner == plan.operations[0].owner_ref else original(owner, key))
    elif missing == "frozen_input":
        original = store.get_projection_checkpoint
        monkeypatch.setattr(store, "get_projection_checkpoint", lambda ref:
            None if ref == "batch-input:batch:1" else original(ref))
    else:
        original = store.get_projection_checkpoint
        def unsupported(ref):
            saved = original(ref)
            return saved.model_copy(update={"projector_version": "999"}) if ref == "batch-input:batch:1" else saved
        monkeypatch.setattr(store, "get_projection_checkpoint", unsupported)
    cut = await capture(main)
    assert cut.status == "incomplete" and cut.checkpoint is None
    assert any(word in " ".join(cut.diagnostics) for word in ("receipt", "frozen_input", "decoder"))


@pytest.mark.asyncio
async def test_application_conflicted_b_stays_pending_after_checkpoint_replay_and_restart(application):
    from app.gameplay.econ1_economy_runtime import WageAccrual
    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    econ = main._settlement_batch_coordinator.adapters[(plan.operations[1].owner_ref, plan.operations[1].owner_contract_ref)]
    def prior():
        return econ.owner.accrue_wage(WageAccrual(accrual_ref="prior", organization_ref="org:bakery",
            payee_actor_ref="character:char_b", work_evidence_refs=("evidence:verified",),
            wage_policy_revision="policy:1", amount=1), completed_evidence_refs={"evidence:verified"},
            command_id="prior", idempotency_key="prior", causation_id="cause", correlation_id="corr")
    assert (await asyncio.wrap_future(main.runtime_execution.submit(prior))).committed
    first = await submit(main, plan=plan, window=window, budget=2)
    assert first.stage == "pending_recovery" and first.recovery_cursor == 1
    cut = await capture(main)
    assert cut.status == "consistent", cut.diagnostics
    tail = await tail_call(main)
    await main._stop_population_runtime_on_shutdown()
    await start()
    result = await tail_call(main, tail.payload)
    assert result.status == "verified", result.diagnostics
    batch = result.result["participants"]["batches"]["batch:1"]
    assert batch["recovery_cursor"] == 1 and batch["stage"] == "pending_recovery"
    assert await submit(main, budget=2) == first


@pytest.mark.asyncio
async def test_inventory_participant_survives_durable_reopen_and_checkpoint_tail(application, tmp_path):
    from app.gameplay.event_store import DurableGameplayEventStore
    from app.world_runtime.replay_participants import capture_participants
    from test_siming_population_inventory_vertical import _read_set
    from app.services.siming_population_capability import PopulationSimulationCapability
    from app.population_continuity.inventory_owner_adapter import InventoryOutputCustodyOwnerExecutor

    main, start, advance = application
    await start()
    store = main.gameplay_event_store
    assert isinstance(store, DurableGameplayEventStore)
    inventory = main.inventory_authority_service
    assert inventory._store is store
    path = store._snapshot_path
    await advance(86400)
    # Explicitly advance the admitted population driver so this test uses a
    # real cadence authority event rather than fixture-only temporal pins.
    await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main._population_runtime_driver.tick(main._population_runtime_driver.current_tick + 60)
    ))
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)
    before_inventory = await asyncio.wrap_future(main.submit_replay_checkpoint(
        checkpoint_ref="replay:before-inventory", batch_refs=("batch:1",),
        advancement_owner_ref=main._population_runtime_driver.clock.timeline.advancement_owner_ref))
    assert before_inventory.status == "consistent", before_inventory.diagnostics
    from app.gameplay.construction_production_runtime import ConstructionProductionAuthority, Facility, Plot, Recipe
    from app.gameplay.closed_generic_gameplay_families import ProductionOutputCertificationIntent
    construction = ConstructionProductionAuthority(store=store, package_registry=main.production_package_registry)
    facility = Facility(facility_ref="facility:rw50", plot_ref="plot:rw50", facility_kind="bakery", condition=1.0)
    acquired = construction.settle_facility_acquisition(
        plot=Plot(plot_ref=facility.plot_ref, jurisdiction_ref="jurisdiction:local", owner_ref="organization:bakery"),
        facility=facility, command_id="rw50:acquire", idempotency_key="rw50:acquire",
        causation_id="rw50", correlation_id="rw50")
    assert acquired.committed, acquired.failure
    recipe = Recipe(recipe_ref="recipe:flour-to-bread@1", inputs={}, output_item="item:bread@1",
        duration_ticks=1, failure_policy_mode="terminal", failure_policy_revision="policy:failure:terminal@1")
    started = construction.settle_start_run(facility=facility, recipe=recipe, run_ref="run:rw50", tick=10,
        command_id="rw50:start", idempotency_key="rw50:start", causation_id="rw50", correlation_id="rw50")
    assert started.committed, started.failure
    finished = construction.settle_finish_run(construction.projector().runs["run:rw50"], tick=11, recipe=recipe,
        command_id="rw50:finish", idempotency_key="rw50:finish", causation_id="rw50", correlation_id="rw50")
    assert finished.committed, finished.failure
    source_event = store.read_stream(f"gameplay:construction_production:{facility.facility_ref}")[-1]
    cert_result = construction.settle_production_output_certification(intent=ProductionOutputCertificationIntent(
        run_finished_event_id=source_event.event_id, expected_run_finished_revision=3,
        expected_stream_revision=3, expected_facility_revision=0, command_id="rw50:certify",
        causation_id=source_event.event_id, correlation_id="rw50", submitted_at="population:rw50"))
    assert cert_result.committed, cert_result.failure
    certification = store.get_event(cert_result.committed_event_ids[0])
    from app.gameplay.inventory_runtime import ContainerSpec
    container = inventory.create_container(command_id="rw50:container", actor_ref="organization:bakery",
        spec=ContainerSpec("container:organization:bakery:production-output", 100, 100, 4),
        idempotency_key="rw50:container", causation_id="rw50", correlation_id="rw50")
    assert container.committed, container.failure
    read_set = _read_set(certification)
    # Reuse the cadence authority record admitted by the running population
    # driver; direct fixture pins are intentionally insufficient for Inventory.
    cadence_event = next(
        event for event in reversed(store.read_events())
        if event.event_type == "population.cadence.admitted"
    )
    cadence_record = cadence_event.payload
    from app.population_continuity.siming_contracts import PopulationCadenceInput, PopulationReadSet
    admitted_cadence = PopulationCadenceInput.model_validate(cadence_record["cadence"])
    read_set = PopulationReadSet.from_inputs(
        admitted_cadence, read_set.projections, temporal_pins=cadence_record["time_pins"]
    )
    result = PopulationSimulationCapability(owner_executors={
        "population:inventory-output-custody:v1": InventoryOutputCustodyOwnerExecutor(authority=inventory)
    }).run_default_decision_cycle(read_set.cadence, read_set)
    assert result.status == "accepted", result.owner_receipts

    from app.world_runtime.replay_participants import validate_saved_participants
    validate_saved_participants(
        store, before_inventory.checkpoint.state["participants"], ("batch:1",),
        boundary_sequence=before_inventory.checkpoint.last_global_sequence,
        inventory_authority=inventory,
        social_authority=main.social_fact_authority_service,
    )
    assert "inventory" not in before_inventory.checkpoint.state["participants"]
    assert "inventory_domain" in before_inventory.checkpoint.state["participants"]
    from app.world_runtime.replay_participants import _inventory_participant
    contaminated = deepcopy(before_inventory.checkpoint.state["participants"])
    contaminated["inventory"] = _inventory_participant(store, inventory)
    with pytest.raises(ValueError, match="replay_inventory_participant_scope_mismatch"):
        validate_saved_participants(
            store, contaminated, ("batch:1",),
            boundary_sequence=before_inventory.checkpoint.last_global_sequence,
            inventory_authority=inventory,
        )

    cut = await capture(main)
    assert cut.status == "consistent", cut.diagnostics
    saved_inventory = cut.checkpoint.state["participants"].get("inventory")
    assert saved_inventory is not None
    assert saved_inventory["rows"] and saved_inventory["event_refs"]
    assert saved_inventory["source_revision_vector"]
    assert saved_inventory["view_digest"]

    from app.world_runtime.replay_participants import validate_saved_participants
    from app.gameplay.event_store import GameplayEventStoreSnapshotError
    with pytest.raises(ValueError, match="replay_inventory_domain_authority_missing"):
        validate_saved_participants(
            store, cut.checkpoint.state["participants"], ("batch:1",),
            boundary_sequence=cut.checkpoint.last_global_sequence,
        )
    for field, mutate in (
        ("rows", lambda value: value["rows"].append({"forged": True})),
        ("event_refs", lambda value: value["event_refs"].pop()),
        ("source_revision_vector", lambda value: value["source_revision_vector"].clear()),
        ("view_digest", lambda value: value.__setitem__("view_digest", "forged")),
    ):
        changed = deepcopy(cut.checkpoint.state["participants"])
        mutate(changed["inventory"])
        with pytest.raises(ValueError, match="replay_saved_inventory"):
            validate_saved_participants(
                store, changed, ("batch:1",),
                boundary_sequence=cut.checkpoint.last_global_sequence,
                inventory_authority=inventory,
            )

    tail = await tail_call(main)
    assert tail.status == "verified", tail.diagnostics
    await main._stop_population_runtime_on_shutdown()
    assert store._closed
    with pytest.raises(GameplayEventStoreSnapshotError, match="gameplay_snapshot_closed"):
        store.read_events()
    from app.gameplay.inventory_runtime import InventoryAuthorityService
    reopened = DurableGameplayEventStore(path)
    restored_inventory = InventoryAuthorityService(
        store=reopened, registry=inventory._registry, package_registry=inventory._package_registry)
    assert restored_inventory is not inventory and restored_inventory._store is reopened
    from app.gameplay.p5.social_knowledge import SocialFactAuthority
    social = main.social_fact_authority_service
    restored_social = SocialFactAuthority(
        registry=social._registry, store=reopened,
        package_registry=getattr(social, "_package_registry", None))
    from app.world_runtime.replay_checkpoint import replay_scoped_tail
    restored = replay_scoped_tail(store=reopened, checkpoint_ref="replay:test", tail=tail.payload,
        inventory_authority=restored_inventory, social_authority=restored_social)
    assert restored.status == "verified", restored.diagnostics
    assert restored.result["full_digest"] == restored.result["result_digest"]
    assert restored.result["participants"]["inventory"] == saved_inventory
    changed_tail = deepcopy(tail.payload)
    changed_tail["participants"].pop("inventory")
    from app.world_runtime.replay_checkpoint import _tail_hash
    changed_tail["digest"] = _tail_hash(changed_tail)
    omitted = replay_scoped_tail(store=reopened, checkpoint_ref="replay:test", tail=changed_tail,
        inventory_authority=restored_inventory)
    assert omitted.status == "divergent"
    assert omitted.diagnostics == ("replay_participant_scope_conflict",)

    # A participant tail cannot smuggle a custody event beyond the captured
    # durable source boundary.  The copied event is deliberately moved one
    # sequence past the real tail; replay must compare it with the source and
    # fail closed instead of accepting a future Inventory row.
    future_tail = deepcopy(tail.payload)
    source_inventory_event = next(
        event for event in reopened.read_events()
        if event.event_type == "gameplay.inventory.production_output_received@1"
    )
    future_event = source_inventory_event.model_dump(mode="json")
    future_event["event_id"] = f"{future_event['event_id']}:future"
    future_event["global_sequence"] = future_tail["to_sequence"] + 1
    future_tail["events"].append(future_event)
    future_tail["to_sequence"] += 1
    future_tail["digest"] = _tail_hash(future_tail)
    future = replay_scoped_tail(store=reopened, checkpoint_ref="replay:test", tail=future_tail,
        inventory_authority=restored_inventory)
    assert future.status in {"incomplete", "divergent"}
    assert future.result is None
    assert future.diagnostics == ("replay_source_conflict",)
    reopened.close()


@pytest.mark.asyncio
async def test_application_checkpoint_digest_conflict_is_rejected(application):
    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)
    cut = await capture(main)
    tail = await tail_call(main)
    await asyncio.wrap_future(main.runtime_execution.submit(lambda:
        main.gameplay_event_store.save_projection_checkpoint(
            cut.checkpoint.model_copy(update={"projection_hash": "corrupted"}))))
    result = await tail_call(main, tail.payload)
    assert result.status == "divergent"
    assert result.diagnostics == ("replay_checkpoint_digest_conflict",)


@pytest.mark.asyncio
@pytest.mark.parametrize("missing", ["receipt", "frozen_input"])
async def test_application_tail_restore_requires_durable_dependencies(application, monkeypatch, missing):
    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)
    assert (await capture(main)).status == "consistent"
    tail = await tail_call(main)
    store = main.gameplay_event_store
    if missing == "receipt":
        original = store.get_by_idempotency
        monkeypatch.setattr(store, "get_by_idempotency", lambda owner, key:
            None if owner == plan.operations[0].owner_ref else original(owner, key))
    else:
        original = store.get_projection_checkpoint
        monkeypatch.setattr(store, "get_projection_checkpoint", lambda ref:
            None if ref == "batch-input:batch:1" else original(ref))
    result = await tail_call(main, tail.payload)
    assert result.status in {"incomplete", "divergent"}
    assert result.result is None
    assert missing in " ".join(result.diagnostics)


@pytest.mark.asyncio
async def test_first_social_fact_after_empty_cut_replays_after_durable_reopen(application):
    from app.population_continuity.social_owner_adapter import SocialPopulationSignalOwnerExecutor
    from app.services.siming_population_capability import PopulationSimulationCapability
    from test_siming_population_social_signal_vertical import _read_set

    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    assert (await submit(main, plan=plan, window=window, budget=1)).receipts
    cut = await capture(main, ref="replay:first-social")
    assert cut.status == "consistent", cut.diagnostics

    def settle_social():
        capability = PopulationSimulationCapability(owner_executors={
            "population:social-population-signal:v1": SocialPopulationSignalOwnerExecutor(
                authority=main.social_fact_authority_service)
        })
        return capability.run_default_decision_cycle(_read_set().cadence, _read_set())

    result = await asyncio.wrap_future(main.runtime_execution.submit(settle_social))
    assert result.status == "accepted"
    tail = await tail_call(main, checkpoint_ref="replay:first-social")
    assert tail.status == "verified", tail.diagnostics

    await main._stop_population_runtime_on_shutdown()
    await start()
    before = await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main.gameplay_event_store.export_snapshot()))
    replayed = await tail_call(main, tail.payload, checkpoint_ref="replay:first-social")
    assert replayed.status == "verified", replayed.diagnostics
    assert cut.checkpoint.state["participants"]["social"]["event_refs"] == []
    assert tail.payload["participants"]["social"]["event_refs"]
    assert replayed.result["full_digest"] == replayed.result["result_digest"]
    assert await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main.gameplay_event_store.export_snapshot())) == before


@pytest.mark.asyncio
@pytest.mark.parametrize("first_before_cut", [True, False])
async def test_second_social_delivery_recipient_joins_same_durable_cut(application, first_before_cut):
    from app.gameplay.p5.social_delivery import SocialDeliveryWindow

    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    assert (await submit(main, plan=plan, window=window, budget=1)).receipts
    source_store, notice = _notice(effective_from=86400, effective_to=172800)
    source_id = notice.event_id

    def deliver(recipient, index):
        authority = main.social_delivery_caller.authority
        if index == 1:
            for transaction in source_store.read_transactions():
                assert main.gameplay_event_store.append_batch(transaction).committed
        result = authority.record_delivery(
            delivery_ref=f"delivery:multi:{index}", source_stream_id=notice.stream_id,
            source_revision=notice.stream_revision, source_event_id=source_id, recipient_ref=recipient,
            window=SocialDeliveryWindow(86400, 172800, None), world_now=86400,
            operational_now=10, command_id=f"delivery:multi:{index}",
            idempotency_key=f"delivery:multi:{index}", causation_id=source_id,
            correlation_id=f"delivery:multi:{index}",
        )
        assert result.committed, result.error_code

    if first_before_cut:
        await asyncio.wrap_future(main.runtime_execution.submit(
            lambda: deliver("org:mill:1", 1)))
    cut = await capture(main, ref="replay:multi-social-delivery")
    assert cut.status == "consistent", cut.diagnostics
    if not first_before_cut:
        await asyncio.wrap_future(main.runtime_execution.submit(
            lambda: deliver("org:mill:1", 1)))
    await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: deliver("org:mill:2", 2)))
    tail = await tail_call(main, checkpoint_ref="replay:multi-social-delivery")
    assert tail.status == "verified", tail.diagnostics

    await main._stop_population_runtime_on_shutdown()
    await start()
    before = await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main.gameplay_event_store.export_snapshot()))
    replayed = await tail_call(main, tail.payload, checkpoint_ref="replay:multi-social-delivery")
    assert replayed.status == "verified", replayed.diagnostics
    if first_before_cut:
        assert cut.checkpoint.state["participants"]["social_delivery"]["recipient_ref"] == "org:mill:1"
    else:
        assert cut.checkpoint.state["participants"]["social_delivery"]["scope"] == "project:social-delivery-unbound"
    assert tail.payload["participants"]["social_delivery"]["recipient_refs"] == [
        "org:mill:1", "org:mill:2",
    ]
    delivery_state = tail.payload["participants"]["social_delivery"]
    assert len(delivery_state["event_refs"]) == 2
    for recipient in delivery_state["recipient_refs"]:
        scoped = delivery_state["recipients"][recipient]
        assert len(scoped["event_refs"]) == 1
        assert scoped["projection"]["recipient_ref"] == recipient
        assert len(scoped["projection"]["deliveries"]) == 1
    assert replayed.result["full_digest"] == replayed.result["result_digest"]
    assert await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main.gameplay_event_store.export_snapshot())) == before

    from app.world_runtime.replay_checkpoint import _tail_hash
    for fault in ("recipient_refs", "recipient_projection", "event_refs", "view_digest"):
        damaged = deepcopy(tail.payload)
        delivery_state = damaged["participants"]["social_delivery"]
        if fault == "recipient_refs":
            delivery_state["recipient_refs"].pop()
        elif fault == "recipient_projection":
            delivery_state["recipients"]["org:mill:2"]["projection_hash"] = "sha256:forged"
        elif fault == "event_refs":
            delivery_state["event_refs"].pop()
        else:
            delivery_state["view_digest"] = "sha256:forged"
        damaged["digest"] = _tail_hash(damaged)
        rejected = await tail_call(main, damaged, checkpoint_ref="replay:multi-social-delivery")
        assert rejected.status in {"incomplete", "divergent"} and rejected.result is None, fault
        assert await asyncio.wrap_future(main.runtime_execution.submit(
            lambda: main.gameplay_event_store.export_snapshot())) == before
    await _check_social_rebuild_after_deletion(main, start, "replay:multi-social-delivery", replayed.result["participants"])


@pytest.mark.asyncio
@pytest.mark.parametrize("notice_before_cut", [True, False])
async def test_first_social_delivery_after_empty_cut_replays_after_restart(application, notice_before_cut):
    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    assert (await submit(main, plan=plan, window=window, budget=1)).receipts
    source_store, notice = _notice(effective_from=86400, effective_to=172800)

    def import_source_transactions():
        for transaction in source_store.read_transactions():
            assert main.gameplay_event_store.append_batch(transaction).committed

    if notice_before_cut:
        await asyncio.wrap_future(main.runtime_execution.submit(import_source_transactions))
    cut = await capture(main, ref="replay:first-social-delivery")
    assert cut.status == "consistent", cut.diagnostics
    if not notice_before_cut:
        await asyncio.wrap_future(main.runtime_execution.submit(import_source_transactions))

    delivery = await asyncio.wrap_future(main.submit_social_delivery(
        notice_event_id=notice.event_id,
        command_id="social-replay:first-delivery",
        idempotency_key="social-replay:first-delivery",
        causation_id=notice.event_id,
        correlation_id="social-replay:first-delivery",
    ))
    assert delivery is not None and delivery.result.committed
    tail = await tail_call(main, checkpoint_ref="replay:first-social-delivery")
    assert tail.status == "verified", tail.diagnostics

    await main._stop_population_runtime_on_shutdown()
    await start()
    before = await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main.gameplay_event_store.export_snapshot()))
    replayed = await tail_call(main, tail.payload, checkpoint_ref="replay:first-social-delivery")
    assert replayed.status == "verified", replayed.diagnostics
    assert cut.checkpoint.state["participants"]["social_delivery"]["scope"] == (
        "project:social-delivery" if notice_before_cut else "project:social-delivery-unbound"
    )
    assert cut.checkpoint.state["participants"]["social_delivery"]["event_refs"] == []
    assert tail.payload["participants"]["social_delivery"]["event_refs"]
    assert replayed.result["full_digest"] == replayed.result["result_digest"]
    assert await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main.gameplay_event_store.export_snapshot())) == before


@pytest.mark.asyncio
async def test_social_population_participant_survives_durable_reopen_and_checkpoint_tail(application):
    from app.gameplay.p5.social_knowledge import SocialFactAuthority
    from app.services.siming_population_capability import PopulationSimulationCapability
    from app.population_continuity.social_owner_adapter import SocialPopulationSignalOwnerExecutor
    from test_p5_social_knowledge import _record_command, _registry, _relationship_payload, _request
    from test_siming_population_social_signal_vertical import _read_set

    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)

    def settle_social():
        capability = PopulationSimulationCapability(owner_executors={
            "population:social-population-signal:v1": SocialPopulationSignalOwnerExecutor(
                authority=main.social_fact_authority_service
            )
        })
        return capability.run_default_decision_cycle(_read_set().cadence, _read_set())

    social_result = await asyncio.wrap_future(main.runtime_execution.submit(settle_social))
    assert social_result.status == "accepted"

    # Feed the application ingress from a committed Government source.  The
    # source transactions are copied through the supported append API so the
    # replay participant is backed by the same durable event store.
    source_store, notice = _notice(effective_from=86400, effective_to=172800)

    def import_source_transactions():
        for transaction in source_store.read_transactions():
            result = main.gameplay_event_store.append_batch(transaction)
            assert result.committed, result.failure

    await asyncio.wrap_future(main.runtime_execution.submit(import_source_transactions))
    delivery = await asyncio.wrap_future(main.submit_social_delivery(
        notice_event_id=notice.event_id,
        command_id="social-replay:bound-delivery",
        idempotency_key="social-replay:bound-delivery",
        causation_id=notice.event_id,
        correlation_id="social-replay:bound-delivery",
    ))
    assert delivery is not None and delivery.result.committed
    cut = await capture(main, ref="replay:social-population")
    assert cut.status == "consistent", cut.diagnostics

    def add_public_relationship():
        registry = _registry()
        owner = SocialFactAuthority(registry=registry, store=main.gameplay_event_store)
        relationship = _relationship_payload(decay_rate_per_day=0.0)
        reads = {relationship["relationship_ref"]: 0}
        fields = dict(relationship_fact=relationship, expected_revisions=reads, read_revisions=reads)
        result = owner.resolve(
            command=_record_command(**fields), request=_request(registry, **fields),
            now="2026-08-11T00:00:00Z",
        )
        assert result.receipt is not None and result.receipt.committed, result
        return relationship["relationship_ref"]

    relationship_ref = await asyncio.wrap_future(main.runtime_execution.submit(add_public_relationship))
    tail = await tail_call(main, checkpoint_ref="replay:social-population")
    assert tail.status == "verified", tail.diagnostics
    assert "social" in tail.payload["participants"]
    assert "social_delivery" in tail.payload["participants"]

    # Participant membership and projection claims are part of the replay
    # contract.  Removing or changing them must fail closed before restore.
    missing_delivery = deepcopy(tail.payload)
    del missing_delivery["participants"]["social_delivery"]
    rejected = await tail_call(
        main, tail=missing_delivery, checkpoint_ref="replay:social-population"
    )
    assert rejected.status in {"divergent", "incomplete"}

    tampered_delivery = deepcopy(tail.payload)
    tampered_delivery["participants"]["social_delivery"]["recipient_ref"] = "org:tampered"
    rejected = await tail_call(
        main, tail=tampered_delivery, checkpoint_ref="replay:social-population"
    )
    assert rejected.status in {"divergent", "incomplete"}

    tampered_refs = deepcopy(tail.payload)
    tampered_refs["participants"]["social_delivery"]["event_refs"] = []
    rejected = await tail_call(
        main, tail=tampered_refs, checkpoint_ref="replay:social-population"
    )
    assert rejected.status in {"divergent", "incomplete"}

    old_store = main.gameplay_event_store
    await main._stop_population_runtime_on_shutdown()
    await start()
    assert old_store is not main.gameplay_event_store
    replayed = await tail_call(main, tail=tail.payload, checkpoint_ref="replay:social-population")
    assert replayed.status == "verified", replayed.diagnostics
    assert replayed.result["full_digest"] == replayed.result["result_digest"]
    participants = replayed.result["participants"]
    relationship_rows = participants["social"]["projection"]["relationship_facts"]
    assert [row["relationship_ref"] for row in relationship_rows] == [relationship_ref]
    await _check_social_rebuild_after_deletion(main, start, "replay:social-population", participants)


@pytest.mark.asyncio
async def test_combat_common_participant_survives_application_restart_and_checkpoint_tail(
    application, monkeypatch,
):
    from fastapi.testclient import TestClient
    from app.gameplay.combat_durable_adapter import CombatSourceContext
    from app.population_continuity.models import ActivationGrant, ActivationProposal
    from test_combat_faction_admin_application import HEADERS, PATH, verifier
    from test_combat_replay_participant import _attempt, _signed_contact

    main, start, advance = application
    await start()
    world = await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main._population_runtime_driver.world_runtime.mode.world_ref
    ))
    authority_ref, secret = "physics:test-runtime", "test-physics-authority-secret"
    grants = tuple(ActivationGrant(
        profile_ref=f"character:{actor}",
        world_ref=world,
        package_revision="package:bakery-authored-agents:v1",
        policy_revision="policy:population:v1",
        scope_grant=("actor:self",),
    ) for actor in ("char_a", "char_b"))
    monkeypatch.setattr(main.settings, "population_activation_grants", grants)
    monkeypatch.setattr(main.settings, "physics_contact_authority_secrets", {authority_ref: secret})
    monkeypatch.setattr(main, "world_admin_credential_verifier", verifier(worlds=(world,)))
    await main._stop_population_runtime_on_shutdown()
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)
    cut = await capture(main, refs=("batch:1",), ref="replay:combat-common-cut")
    assert cut.status == "consistent", cut.diagnostics
    assert cut.checkpoint.state["participants"]["combat"]["event_refs"] == []

    for grant in grants:
        stream_heads, timeline, current_tick = await asyncio.wrap_future(
            main.runtime_execution.submit(lambda: (
                main.gameplay_event_store.get_stream_heads(),
                main._population_runtime_driver.clock.timeline.timeline_id,
                main._population_runtime_driver.current_tick,
            ))
        )
        proposal = ActivationProposal(
            proposal_id=f"activate:combat:{grant.profile_ref}",
            **grant.model_dump(),
            cadence_class="active",
            activation_reason="explicit scoped integration grant",
            source_ref="population:siming",
            expected_revisions={f"population:{world}": stream_heads.get(f"population:{world}", 0)},
            idempotency_key=f"activate:combat:{grant.profile_ref}",
            correlation_id="correlation:combat-common-cut",
        )
        result = await asyncio.wrap_future(main.submit_population_activation_presence(
            proposal=proposal,
            presence_idempotency_key=f"presence:combat:{grant.profile_ref}",
            presence_expected_revision=stream_heads.get(f"presence:{world}", 0),
        ))
        assert result.activation.committed and result.presence.committed and result.life_state.committed

    timeline = await asyncio.wrap_future(main.runtime_execution.submit(
        lambda: main._population_runtime_driver.clock.timeline.timeline_id
    ))
    faction_payload = dict(
        world_ref=world,
        timeline_ref=timeline,
        actor_ref="character:char_a",
        target_ref="character:char_b",
        hostile=True,
        command_id="faction:combat-common-cut",
        idempotency_key="faction:combat-common-cut",
        causation_id="cause:combat-common-cut",
        correlation_id="correlation:combat-common-cut",
    )
    response = TestClient(main.component_app, client=("127.0.0.1", 48117))
    try:
        faction_result = response.post(PATH, json=faction_payload, headers=HEADERS)
        assert faction_result.status_code == 200, faction_result.text
    finally:
        response.close()

    def owner_vertical():
        attempt = _attempt("application-common-cut")
        resolved = main.combat_threat_authority.resolve_current_sources(
            actor_ref=attempt.actor_ref,
            target_ref=attempt.target_refs[0],
            world_ref=world,
            timeline_ref=timeline,
        )
        assert resolved is not None
        source = CombatSourceContext(
            world_ref=world,
            timeline_ref=timeline,
            encounter_ref="encounter:application-common-cut",
            actor_incarnation_ref=resolved["actor_incarnation_ref"],
            target_incarnation_ref=resolved["target_incarnation_ref"],
            presence_source_event_ids=tuple(resolved["source_event_ids"][:2]),
            life_state_source_event_ids=tuple(resolved["source_event_ids"][2:4]),
            faction_source_event_id=resolved["source_event_ids"][4],
        )
        for actor, position in (("char_a", (0.0, 0.2, -9.8)), ("char_b", (1.0, 0.2, -9.8))):
            assert main.unified_character_action_settlement_service.record_street_pose(
                actor, position, physics_tick=attempt.physics_tick
            )
        owner_receipt = main.unified_character_action_settlement_service.settle_street_combat(attempt)
        assert owner_receipt.outcome == "committed"
        contact, _ = _signed_contact(attempt, source.target_incarnation_ref)
        assert contact.authority_ref == authority_ref
        contact_result = main.physics_contact_receipt_authority.record(
            contact, attempt=attempt, target_incarnation_ref=source.target_incarnation_ref
        )
        assert contact_result.committed, contact_result.failure
        admitted = main.combat_threat_authority.begin_encounter(
            attempt=attempt,
            authority_result=owner_receipt,
            presence_event_ids=source.presence_source_event_ids,
            life_event_ids=source.life_state_source_event_ids,
            faction_event_id=source.faction_source_event_id,
            world_ref=world,
            timeline_ref=timeline,
            encounter_ref=source.encounter_ref,
            actor_incarnation_ref=source.actor_incarnation_ref,
            target_incarnation_ref=source.target_incarnation_ref,
            command_id="encounter:combat-common-cut",
            idempotency_key="encounter:combat-common-cut",
            authorized_caller="backend:street-combat",
        )
        assert admitted.committed, admitted.failure
        durable = main.durable_embodied_combat_adapter.record_committed_settlement(
            attempt,
            authority_result=owner_receipt,
            source=source,
            command_id="combat:application-common-cut",
            idempotency_key="combat:application-common-cut",
            contact_receipt=contact,
        )
        assert durable.append_result is not None and durable.append_result.committed, durable.error_code
        threat = main.durable_embodied_combat_adapter.consume_committed_hit(
            attempt,
            source=source,
            command_id="threat:application-common-cut",
            idempotency_key="threat:application-common-cut",
        )
        assert threat.committed, threat.failure
        return attempt, source, threat

    attempt, source, threat = await asyncio.wrap_future(main.runtime_execution.submit(owner_vertical))
    tail = await tail_call(main, checkpoint_ref="replay:combat-common-cut")
    assert tail.status == "verified", tail.diagnostics
    combat_types = {row["event_type"] for row in tail.payload["participants"]["combat"]["event_refs"]}
    assert {
        "gameplay.combat.physics_contact_receipt_recorded",
        "gameplay.combat.encounter_begun",
        "gameplay.combat.embodied_settlement_recorded",
        "gameplay.combat.threat_relation_recorded",
    } <= combat_types

    first_store = main.gameplay_event_store
    await main._stop_population_runtime_on_shutdown()
    await start()
    assert first_store is not main.gameplay_event_store
    replayed = await tail_call(main, tail.payload, checkpoint_ref="replay:combat-common-cut")
    assert replayed.status == "verified", replayed.diagnostics
    assert replayed.result["full_digest"] == replayed.result["result_digest"]
    assert replayed.result["participants"]["combat"]["event_refs"]
    assert replayed.result["participants"]["combat"]["streams"]

    from app.world_runtime.replay_checkpoint import _tail_hash
    omitted = deepcopy(tail.payload)
    omitted["participants"].pop("combat")
    omitted["participants"]["versions"].pop("combat")
    omitted["digest"] = _tail_hash(omitted)
    rejected = await tail_call(main, omitted, checkpoint_ref="replay:combat-common-cut")
    assert rejected.status in {"incomplete", "divergent"}
    assert rejected.result is None

    def owner_views():
        authority = main.combat_threat_authority
        scope = dict(world_ref=world, timeline_ref=timeline, encounter_ref=source.encounter_ref)
        return (
            authority.encounter_projection(**scope, checkpoint_at=cut.checkpoint.last_global_sequence),
            authority.encounter_projection(**scope),
        )

    views = await asyncio.wrap_future(main.runtime_execution.submit(owner_views))
    assert views[0]["state"] == "unavailable" and views[0]["rows"] == []
    assert views[1]["state"] == "active"
    assert views[1]["rows"] == [{"actor_ref": "character:char_a", "target_ref": "character:char_b", "threat": 20}]
    participants = await _rebuild_after_checkpoint_deletion(main, start, "replay:combat-common-cut")
    assert participants["combat"] == replayed.result["participants"]["combat"]
    assert participants["combat"]["source_refs"]
    assert await asyncio.wrap_future(main.runtime_execution.submit(owner_views)) == views

    store = main.gameplay_event_store
    before_retry = await asyncio.wrap_future(main.runtime_execution.submit(store.export_snapshot))
    retry = await asyncio.wrap_future(main.runtime_execution.submit(lambda:
        main.durable_embodied_combat_adapter.consume_committed_hit(
            attempt, source=source, command_id="threat:application-common-cut",
            idempotency_key="threat:application-common-cut",
        )
    ))
    assert retry == threat.model_copy(update={"idempotency_status": "duplicate_replayed"})
    assert await asyncio.wrap_future(main.runtime_execution.submit(store.export_snapshot)) == before_retry


@pytest.mark.asyncio
async def test_population_activation_presence_application_checkpoint_tail_and_new_durable_authority(
    application, monkeypatch,
):
    from app.population_continuity.models import ActivationGrant, ActivationProposal

    main, start, advance = application
    grants = (ActivationGrant(
        profile_ref="character:char_a", world_ref="world:bakery",
        package_revision="package:bakery-authored-agents:v1",
        policy_revision="policy:population:v1", scope_grant=("actor:self",),
    ),)
    # Grants and producer must be configured before composition: the Presence
    # source reader snapshots both at construction, so assigning them to the
    # live activation authority afterwards never reaches Presence admission.
    # Contract fixture: this producer is deliberately not an existing issuer.
    monkeypatch.setattr(main.settings, "population_activation_grants", grants)
    monkeypatch.setattr(main.settings, "population_activation_producer_ref", "population:contract-fixture")
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)
    empty_cut = await capture(main, refs=("batch:1",), ref="replay:before-presence-app")
    assert empty_cut.status == "consistent", empty_cut.diagnostics
    assert empty_cut.checkpoint.state["participants"]["presence"]["rows"] == []
    assert empty_cut.checkpoint.state["participants"]["life_state"]["actors"] == {}
    proposal = ActivationProposal(
        proposal_id="proposal:app-presence", profile_ref="character:char_a",
        world_ref="world:bakery", package_revision="package:bakery-authored-agents:v1",
        policy_revision="policy:population:v1", activation_reason="population-cadence",
        scope_grant=("actor:self",), cadence_class="simulation",
        expected_revisions={"population:world:bakery": 0},
        idempotency_key="activation:app-presence", correlation_id="corr:app-presence",
        source_ref="population:contract-fixture",
    )
    result = await asyncio.wrap_future(main.submit_population_activation_presence(
        proposal=proposal, presence_idempotency_key="presence:app-presence",
        presence_expected_revision=0))
    assert result.activation.committed and result.presence.committed
    first_tail = await tail_call(main, checkpoint_ref="replay:before-presence-app")
    assert first_tail.status == "verified", first_tail.diagnostics
    assert set(first_tail.payload["participants"]) == set(empty_cut.checkpoint.state["participants"]), (
        set(first_tail.payload["participants"]) - set(empty_cut.checkpoint.state["participants"]),
        set(empty_cut.checkpoint.state["participants"]) - set(first_tail.payload["participants"]),
    )
    assert first_tail.payload["participants"]["presence"]["rows"][0]["status"] == "present"
    assert first_tail.payload["participants"]["life_state"]["actors"]["character:char_a"]["state"] == "alive"
    first_store = main.gameplay_event_store
    from app.gameplay.event_store import DurableGameplayEventStore
    assert isinstance(first_store, DurableGameplayEventStore)
    first_path = first_store._snapshot_path
    cut = await capture(main, refs=("batch:1",), ref="replay:presence-app")
    assert cut.status == "consistent", cut.diagnostics
    from app.population_continuity.presence_runtime import CharacterDespawnRequest
    despawn = await asyncio.wrap_future(main.runtime_execution.submit(lambda:
        main.population_presence_authority.despawn(CharacterDespawnRequest(
            world_ref="world:bakery", character_ref="character:char_a", incarnation=1,
            idempotency_key="despawn:app-presence", expected_revision=1, reason="contract-test"))))
    assert despawn.committed
    tail = await tail_call(main, checkpoint_ref="replay:presence-app")
    assert tail.status == "verified", tail.diagnostics
    participant = tail.payload["participants"]["presence"]
    assert cut.checkpoint.state["participants"]["presence"]["rows"] == [{
        "world_ref": "world:bakery", "character_ref": "character:char_a",
        "incarnation": 1, "status": "present",
    }]
    assert participant["rows"] == []

    from app.world_runtime.replay_checkpoint import _tail_hash
    for fault in ("rows", "view_digest", "event_refs", "missing", "decoder"):
        changed = deepcopy(tail.payload)
        if fault == "missing":
            del changed["participants"]["presence"]
        elif fault == "decoder":
            changed["participants"]["versions"].pop("presence")
        else:
            changed["participants"]["presence"][fault] = {
                "rows": [{"character_ref": "forged"}], "view_digest": "sha256:forged", "event_refs": [],
            }[fault]
        # Recompute the envelope hash: rejection must come from participant validation.
        changed["digest"] = _tail_hash(changed)
        rejected = await tail_call(main, tail=changed, checkpoint_ref="replay:presence-app")
        assert rejected.status in {"incomplete", "divergent"} and rejected.result is None, fault
    from app.world_runtime.replay_participants import validate_saved_participants
    with pytest.raises(ValueError, match="replay_presence_participant_missing"):
        validate_saved_participants(first_store, tail.payload["participants"], ("batch:1",),
            inventory_authority=main.inventory_authority_service,
            social_authority=main.social_fact_authority_service)
    with pytest.raises(ValueError, match="replay_saved_presence_event_scope_mismatch"):
        validate_saved_participants(first_store, tail.payload["participants"], ("batch:1",),
            boundary_sequence=cut.checkpoint.last_global_sequence,
            inventory_authority=main.inventory_authority_service,
            social_authority=main.social_fact_authority_service,
            presence_authority=main.population_presence_authority)
    # Capture rejects an omitted Presence authority when Presence facts exist.
    from app.world_runtime.replay_participants import capture_participants
    with pytest.raises(ValueError, match="replay_presence_participant_missing"):
        await asyncio.wrap_future(main.runtime_execution.submit(lambda: capture_participants(
            main.gameplay_event_store, main._settlement_batch_coordinator,
            main._population_runtime_driver, main.status_temporal_consumer, ("batch:1",),
            inventory_authority=main.inventory_authority_service)))
    await main._stop_population_runtime_on_shutdown()
    await start()
    assert first_store is not main.gameplay_event_store
    assert isinstance(main.gameplay_event_store, DurableGameplayEventStore)
    assert main.gameplay_event_store._snapshot_path == first_path
    assert main.population_presence_authority.store is main.gameplay_event_store
    first_replayed = await tail_call(main, tail=first_tail.payload,
                                     checkpoint_ref="replay:before-presence-app")
    assert first_replayed.status == "verified", first_replayed.diagnostics
    assert first_replayed.result["full_digest"] == first_replayed.result["result_digest"]
    replayed = await tail_call(main, tail=tail.payload, checkpoint_ref="replay:presence-app")
    assert replayed.status == "verified", replayed.diagnostics
    assert replayed.result["full_digest"] == replayed.result["result_digest"]

    def owner_views():
        authority = main.population_presence_authority
        return (
            main.population_activation_authority.projection(proposal.world_ref),
            authority.projection(proposal.world_ref, checkpoint_at=cut.checkpoint.last_global_sequence),
            authority.projection(proposal.world_ref),
        )

    views = await asyncio.wrap_future(main.runtime_execution.submit(owner_views))
    assert views[0][proposal.profile_ref]["status"] == "active"
    assert views[1] == {proposal.profile_ref: {"incarnation": 1, "status": "present"}}
    assert views[2] == {}
    participants = await _rebuild_after_checkpoint_deletion(
        main, start, "replay:presence-app", also_delete=("replay:before-presence-app",),
    )
    assert participants["presence"] == replayed.result["participants"]["presence"]
    assert await asyncio.wrap_future(main.runtime_execution.submit(owner_views)) == views

    store = main.gameplay_event_store
    before_retry = await asyncio.wrap_future(main.runtime_execution.submit(store.export_snapshot))
    retry = await asyncio.wrap_future(main.submit_population_activation_presence(
        proposal=proposal, presence_idempotency_key="presence:app-presence",
        presence_expected_revision=0,
    ))
    assert retry.activation == result.activation.model_copy(update={"idempotency_status": "duplicate_replayed"})
    duplicate_presence = {"idempotency_status": "duplicate_replayed", "zero_write": True}
    assert retry.presence == result.presence.model_copy(update=duplicate_presence)
    assert retry.life_state.committed and retry.life_state.committed_event_ids == result.life_state.committed_event_ids
    retry_despawn = await asyncio.wrap_future(main.runtime_execution.submit(lambda:
        main.population_presence_authority.despawn(CharacterDespawnRequest(
            world_ref=proposal.world_ref, character_ref=proposal.profile_ref, incarnation=1,
            idempotency_key="despawn:app-presence", expected_revision=1, reason="contract-test",
        ))
    ))
    assert retry_despawn == despawn.model_copy(update=duplicate_presence)
    assert await asyncio.wrap_future(main.runtime_execution.submit(store.export_snapshot)) == before_retry


@pytest.mark.asyncio
async def test_civilization_capability_application_checkpoint_deletion(application):
    from app.gameplay.civilization_capability_runtime import CivilizationCapabilityAuthority
    from app.population_continuity.capability_input import FrozenCapabilityEligibilityInput
    from test_infra_civilization_capability_read import _envelope, _record

    main, start, advance = application
    await start()
    await advance(86400)
    plan, window = inputs(main)
    await submit(main, plan=plan, window=window, budget=1)

    async def execute(operation):
        return await asyncio.wrap_future(main.runtime_execution.submit(operation))

    initial = _record(visibility="authority_only")
    corrected = _record(policy_revision="policy:2", visibility="authority_only")
    reactivated = _record(policy_revision="policy:3", visibility="authority_only")
    subject = {"capability_ref": initial.capability_ref, "jurisdiction_ref": initial.jurisdiction_ref}
    stream = CivilizationCapabilityAuthority.capability_stream_id(jurisdiction_ref=initial.jurisdiction_ref)
    operations = (
        ("activate", {"record": initial}),
        ("correct", {"record": corrected}),
        ("revoke", subject),
        ("activate", {"record": reactivated}),
    )
    requests = [
        (
            method,
            _envelope(
                command_id=f"command:capability:r3:{revision}",
                idempotency_key=f"capability:r3:{revision}",
                expected_revision=revision,
            ),
            arguments,
        )
        for revision, (method, arguments) in enumerate(operations)
    ]

    def apply(request):
        method, envelope, arguments = request
        owner = CivilizationCapabilityAuthority(store=main.gameplay_event_store)
        return getattr(owner, method)(envelope=envelope, **arguments)

    receipts = [await execute(lambda: apply(requests[0]))]
    assert receipts[0].committed
    checkpoint_ref = "replay:capability-after-activation"
    cut = await capture(main, ref=checkpoint_ref)
    assert cut.status == "consistent", cut.diagnostics
    assert receipts[0].committed_event_ids[0] in cut.checkpoint.applied_event_ids

    for request in requests[1:]:
        receipt = await execute(lambda: apply(request))
        assert receipt.committed, receipt
        receipts.append(receipt)

    def reads():
        store = main.gameplay_event_store
        owner = CivilizationCapabilityAuthority(store=store)
        visible = owner.view_for(**subject, reader_scope="authority", now_tick=10)
        denied = owner.view_for(**subject, reader_scope="public", now_tick=10)
        stale = owner.view_for(**subject, reader_scope="authority", now_tick=10, expected_capability_revision=2)
        return visible, denied, stale, owner.replay().projection_hash

    visible, denied, stale, _ = state = await execute(reads)
    assert visible.accepted and visible.view is not None
    assert visible.view.policy_revision == "policy:3"
    assert visible.view.capability_revision == 1
    ids = [receipt.committed_event_ids[0] for receipt in receipts]
    assert visible.view.source_event_refs == (ids[-1],)
    assert await execute(lambda: main.gameplay_event_store.get_stream_head(stream)) == 4
    assert denied.error_code == "civilization_capability_scope_denied"
    assert stale.error_code == "civilization_capability_revision_conflict"
    frozen = FrozenCapabilityEligibilityInput.freeze(
        view=visible.view, evaluated_tick=10, source_revision_vector={stream: 4},
    )
    assert (await execute(lambda: frozen.validate_against(store=main.gameplay_event_store))).accepted
    tail = await tail_call(main, checkpoint_ref=checkpoint_ref)
    assert tail.status == "verified", tail.diagnostics
    assert [row["event_id"] for row in tail.payload["events"] if row["event_id"] in ids] == ids[1:]

    await main._stop_population_runtime_on_shutdown()
    await start()
    assert await execute(reads) == state
    await _rebuild_after_checkpoint_deletion(main, start, checkpoint_ref)
    assert await execute(reads) == state
    assert (await execute(lambda: frozen.validate_against(store=main.gameplay_event_store))).accepted
    before = await execute(main.gameplay_event_store.export_snapshot)
    for request, receipt in zip(requests, receipts, strict=True):
        assert await execute(lambda: apply(request)) == receipt.model_copy(
            update={"idempotency_status": "duplicate_replayed"},
        )
    assert await execute(main.gameplay_event_store.export_snapshot) == before


@pytest.mark.asyncio
async def test_soul_life_state_application_checkpoint_deletion(application, monkeypatch, record_property):
    from app.gameplay.soul_effect_runtime import SoulEffectAuthority
    from app.gameplay.soul_fact_runtime import SoulFactAuthority
    from app.gameplay.soul_life_sources import SoulLifeSourceReader
    from app.gameplay.soul_presence_sources import SoulPresenceSourceReader
    from app.gameplay.soul_runtime import SoulAnchorAuthority
    from app.gameplay.soul_sources import SoulResourceSourcePin
    from app.population_continuity.models import ActivationGrant, ActivationProposal
    from app.population_continuity.presence_runtime import CharacterDespawnRequest
    from test_soul_anchor_owner import (
        ACTOR, PROFILE, WORLD, _registration as anchor_registration, _request as anchor_request, _sources,
    )
    from test_soul_effect_owner import _registration as effect_registration, _request as effect_request
    from test_soul_fact_owner import _command, _registration as fact_registration
    from test_soul_vulnerability import _gate

    main, start, advance = application

    async def execute(operation):
        return await asyncio.wrap_future(main.runtime_execution.submit(operation))

    grant = ActivationGrant(
        profile_ref=PROFILE, world_ref=WORLD,
        package_revision="package:bakery-authored-agents:v1",
        policy_revision="policy:population:v1", scope_grant=("actor:self",),
    )
    monkeypatch.setattr(main.settings, "population_activation_grants", (grant,))
    await start()
    await advance(86400)
    plan, window = inputs(main)
    assert (await submit(main, plan=plan, window=window, budget=1)).receipts
    proposal = ActivationProposal(
        proposal_id="proposal:soul-r3", **grant.model_dump(), activation_reason="population-cadence",
        cadence_class="simulation", expected_revisions={f"population:{WORLD}": 0},
        idempotency_key="activation:soul-r3", correlation_id="corr:soul-r3",
        source_ref=main.settings.population_activation_producer_ref,
    )
    population = await asyncio.wrap_future(main.submit_population_activation_presence(
        proposal=proposal, presence_idempotency_key="presence:soul-r3", presence_expected_revision=0,
    ))
    assert population.activation.committed and population.presence.committed and population.life_state.committed
    assert population.resources is not None and population.resources.committed
    life_id, = population.life_state.committed_event_ids
    timeline = main._population_runtime_driver.clock.timeline.timeline_id
    anchor_policy = anchor_registration(
        timeline_ref=timeline,
        resource_pins=(SoulResourceSourcePin(
            actor_ref=ACTOR, world_ref=WORLD, timeline_ref=timeline,
            resource_id="core.stamina", definition_version="character-template:char_a@1",
        ),),
    )

    # The fixture composes Soul on the application store with explicit test policies.
    def owners(*, registered):
        store = main.gameplay_event_store
        _, _, resources = _sources(store, spawn=False)
        anchors = SoulAnchorAuthority(
            store=store, resource_sources=resources,
            presence_sources=SoulPresenceSourceReader(
                presence=main.population_presence_authority,
                life_sources=SoulLifeSourceReader(store=store),
            ),
            registrations=(anchor_policy,) if registered else (),
        )
        facts = SoulFactAuthority(
            anchors=anchors,
            registrations=tuple(fact_registration(kind) for kind in ("link", "grant")) if registered else (),
        )
        effects = SoulEffectAuthority(
            facts=facts, vulnerability=_gate(anchors, None if registered else ()),
            registrations=(effect_registration(),) if registered else (),
        )
        return anchors, facts, effects

    anchors, facts, effects = await execute(lambda: owners(registered=True))
    anchor = anchor_request()
    anchored = await execute(lambda: anchors.issue(anchor))
    assert anchored.committed, anchored
    fact_receipts = []
    for revision, kind in enumerate(("link", "grant")):
        command = _command(rule_ref=f"rule:{kind}", expected_revision=revision, idempotency_key=f"fact:{kind}")
        issued = await execute(lambda: facts.settle(command))
        assert issued.committed, issued
        fact_receipts.append((command, issued))
    link = fact_receipts[0][0]
    bind = effect_request()
    bound = await execute(lambda: effects.settle(bind))
    assert bound.committed, bound
    link_state = await execute(lambda: facts.projection(link))
    assert link_state["active"]
    checkpoint = "replay:soul-bound"
    cut = await capture(main, ref=checkpoint)
    assert cut.status == "consistent", cut.diagnostics
    cut_soul = cut.checkpoint.state["participants"]["soul"]
    initial_ids = [row["event_id"] for row in cut_soul["event_refs"]]
    assert initial_ids == [*anchored.committed_event_ids, *fact_receipts[0][1].committed_event_ids,
                           *fact_receipts[1][1].committed_event_ids, *bound.committed_event_ids]
    assert life_id in {row["event_id"] for row in cut_soul["source_refs"]}

    unbind = effect_request(
        operation="unbind", original_effect_ref=bound.committed_event_ids[0],
        expected_revision=1, idempotency_key="effect:reverse",
    )
    unbound = await execute(lambda: effects.settle(unbind))
    assert unbound.committed, unbound
    revoke = _command(
        operation="revoke", original_fact_ref=link_state["original_fact_ref"],
        expected_revision=2, idempotency_key="soul-fact:revoke",
    )
    revoked = await execute(lambda: facts.settle(revoke))
    assert revoked.committed, revoked
    despawn = await execute(lambda: main.population_presence_authority.despawn(CharacterDespawnRequest(
        world_ref=WORLD, character_ref=PROFILE, incarnation=1, expected_revision=1,
        idempotency_key="presence:soul-r3:despawn", reason="replay-test",
    )))
    assert despawn.committed
    tail = await tail_call(main, checkpoint_ref=checkpoint)
    assert tail.status == "verified", tail.diagnostics
    expected_events = [*unbound.committed_event_ids, *revoked.committed_event_ids]
    assert [row["event_id"] for row in tail.payload["events"] if row["event_type"].startswith("soul.")] == expected_events

    await main._stop_population_runtime_on_shutdown()
    await start()
    replayed = await tail_call(main, tail.payload, checkpoint_ref=checkpoint)
    assert replayed.status == "verified", replayed.diagnostics
    soul = replayed.result["participants"]["soul"]
    assert [row["event_id"] for row in soul["event_refs"]] == initial_ids + expected_events
    assert "soul:bounded" not in repr(soul) and "binding:ritual" not in repr(soul)

    def owner_views(anchor_owner, fact_owner, effect_owner):
        return (
            anchor_owner.projection(world_ref=WORLD, actor_ref=ACTOR),
            fact_owner.projection(link),
            effect_owner.projection(world_ref=WORLD, target_ref=ACTOR),
        )

    cold = await execute(lambda: owners(registered=False))
    baseline = await execute(lambda: owner_views(*cold))
    assert baseline[0]["incarnation"] == 1
    assert baseline[1]["active"] is False
    assert baseline[2]["active"] is False
    participants = await _rebuild_after_checkpoint_deletion(main, start, checkpoint)
    assert participants["soul"] == soul

    restored = await execute(lambda: owners(registered=False))
    assert await execute(lambda: owner_views(*restored)) == baseline
    restored_anchors, restored_facts, restored_effects = restored
    store = main.gameplay_event_store
    stable = await execute(store.export_snapshot)
    for settle, request, original in (
        (restored_anchors.issue, anchor, anchored),
        *((restored_facts.settle, command, receipt) for command, receipt in fact_receipts),
        (restored_facts.settle, revoke, revoked),
        (restored_effects.settle, bind, bound),
        (restored_effects.settle, unbind, unbound),
    ):
        retry = await execute(lambda: settle(request))
        assert retry == original.model_copy(update={"zero_write": True})
    assert await execute(store.export_snapshot) == stable
    record_property("soul_rebuild", json.dumps({
        "participant_digest": soul["view_digest"],
        "event_ids": initial_ids + expected_events,
        "life_source_event_id": life_id,
        "pinned_sources": len(soul["source_refs"]),
        "exact_zero_write_retries": 6,
    }))

    from app.gameplay.event_store import decode_durable_json, encode_durable_json

    rebuilt_ref = f"{checkpoint}:rebuilt"
    rejected_receipts = []
    for kind, receipt in (
        ("anchor", anchored), ("fact", fact_receipts[0][1]), ("effect", bound),
    ):
        store = main.gameplay_event_store
        event_id, = receipt.committed_event_ids
        original_event = await execute(lambda: store.get_event(event_id))
        await main._stop_population_runtime_on_shutdown()
        with closing(sqlite3.connect(store._snapshot_path)) as connection, connection:
            assert connection.execute("DELETE FROM checkpoints WHERE id = ?", (rebuilt_ref,)).rowcount == 1
            raw, = connection.execute(
                "SELECT result FROM transactions WHERE transaction_id = ?",
                (original_event.transaction_id,),
            ).fetchone()
            changed = json.loads(decode_durable_json(raw))
            assert changed["command_id"] == original_event.command_id
            changed["command_id"] = f"command:soul-replay:tampered:{kind}"
            assert connection.execute(
                "UPDATE transactions SET result = ? WHERE transaction_id = ?",
                (encode_durable_json(json.dumps(changed)), original_event.transaction_id),
            ).rowcount == 1
        await start()
        reopened = main.gameplay_event_store
        assert reopened is not store
        assert reopened.get_projection_checkpoint(rebuilt_ref) is None
        assert await execute(lambda: reopened.get_event(event_id)) == original_event
        before = await execute(reopened.export_snapshot)
        rejected = await capture(main, ref=rebuilt_ref)
        assert rejected.status == "incomplete", (kind, rejected.diagnostics)
        assert rejected.checkpoint is None
        assert rejected.diagnostics == ("replay_soul_original_receipt_invalid",)
        assert reopened.get_projection_checkpoint(rebuilt_ref) is None
        assert await execute(reopened.export_snapshot) == before
        rejected_receipts.append(kind)

        await main._stop_population_runtime_on_shutdown()
        with closing(sqlite3.connect(reopened._snapshot_path)) as connection, connection:
            assert connection.execute(
                "UPDATE transactions SET result = ? WHERE transaction_id = ?",
                (raw, original_event.transaction_id),
            ).rowcount == 1
        await start()
        assert main.gameplay_event_store is not reopened
        intact = await capture(main, ref=rebuilt_ref)
        assert intact.status == "consistent", intact.diagnostics
        assert intact.checkpoint.state["participants"]["soul"] == soul
        intact_tail = await tail_call(main, checkpoint_ref=rebuilt_ref)
        assert intact_tail.status == "verified", intact_tail.diagnostics
        assert intact_tail.payload["events"] == []
        restored = await execute(lambda: owners(registered=False))
        assert await execute(lambda: owner_views(*restored)) == baseline
    record_property("soul_command_id_rejections", json.dumps(rejected_receipts))
