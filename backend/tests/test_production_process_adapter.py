import pytest

from app.gameplay.construction_production_runtime import Recipe, WorkerContributionRef
from app.gameplay.recipe_production_family import RecipeProductionFinishIntent
from test_recipe_production_construction import _authority as _legacy_authority, _intent


def _process_manifest(manifest=None):
    from app.gameplay.patch_runtime import GameplayPatchManifest, _canonical_digest
    from test_recipe_production_descriptor_binding import _manifest

    manifest = manifest or _manifest()
    data = manifest.model_dump(mode="json")
    revision = manifest.patch_revision_id + ":process-v2"
    data["patch_revision_id"] = revision
    data["patch_version"] = "2.0.0"
    extension = data["platform_extension"]
    extension["package_identity"]["package_revision"] = revision
    extension["package_identity"]["package_version"] = "2.0.0"
    for definition in extension["package_definitions"]:
        definition["source_package_revision"] = revision
    for declaration in extension["outcome_declarations"]:
        declaration["source_package_revision"] = revision
        declaration["outcome_family_ref"] = "outcome:recipe-production@2"
        declaration["declaration_digest"] = _canonical_digest({
            key: value for key, value in declaration.items() if key != "declaration_digest"
        })
    for request in extension["capability_binding_requests"]:
        request["source_package_revision"] = revision
        request["capability_ref"] = "capability:recipe-production@2"
        request["binding_ref"] += ":process-v2"
    updated = GameplayPatchManifest.model_validate(data)
    return updated.model_copy(update={"content_digest": updated.expected_content_digest()})


def _authority():
    from app.gameplay.construction_production_runtime import ConstructionProductionAuthority
    from app.gameplay.patch_runtime import GameplayPatchRegistry

    store, _, facility = _legacy_authority()
    registry = GameplayPatchRegistry(trusted_authors=frozenset({"author:repo"}))
    manifest = _process_manifest()
    registry.install(manifest)
    registry.activate((manifest.patch_revision_id,))
    return store, ConstructionProductionAuthority(store=store, package_registry=registry), facility


def _finish_intent(store, authority, facility):
    run = authority.projector().runs["run:bakery:1"]
    return RecipeProductionFinishIntent(
        facility_ref=facility.facility_ref,
        run_ref=run.run_ref,
        tick=run.finish_tick,
        expected_stream_revision=store.get_stream_head(f"gameplay:construction_production:{facility.facility_ref}"),
        expected_facility_revision=facility.revision,
        command_id="command:process-finish",
        causation_id="cause:process-finish",
        correlation_id="corr:process-finish",
    )


def test_package_start_commits_process_and_step_with_real_source_revision():
    store, authority, facility = _authority()
    intent = _intent(facility=facility)
    result = authority.settle_recipe_production_start(intent=intent)
    assert result.committed
    events = [store.get_event(ref) for ref in result.committed_event_ids]
    assert [event.event_type for event in events] == [
        "gameplay.construction_production.run_started",
        "gameplay.construction_production.process_started@1",
        "gameplay.construction_production.process_step_done@1",
    ]
    run_event, started, step = events
    assert started.payload["input_revisions"] == {run_event.stream_id: 1}
    assert step.payload["input_revisions"] == {run_event.stream_id: 1}
    assert step.payload["step_index"] == 0
    assert step.payload["receipt_ref"] == result.transaction_id
    assert step.payload["result_ref"] == run_event.event_id
    assert {event.visibility_policy for event in events} == {"project"}
    assert authority.projector().source_revision_vector[run_event.stream_id] == 4
    before = store.export_snapshot()
    duplicate = authority.settle_recipe_production_start(intent=intent)
    assert duplicate.committed_event_ids == result.committed_event_ids
    assert duplicate.idempotency_status == "duplicate_replayed"
    assert store.export_snapshot() == before


def test_committed_process_events_are_dispatched_to_the_authority_graph(tmp_path):
    from app.gameplay.dispatcher import GameplayOutboxDispatcher
    from app import config as config_module, main
    from app.models.siming_heavenly_graph import HeavenlyGraphScope, HeavenlyNodeQuery

    store, authority, facility = _authority()
    result = authority.settle_recipe_production_start(intent=_intent(facility=facility))
    assert result.committed

    previous_settings = main.settings
    main.settings = config_module.Settings(
        heavenly_graph_path=str(tmp_path / "process-graph.sqlite3"),
        siming_heavenly_mode="off",
    )
    main.reset_runtime_state()
    try:
        bus = main.authority_event_bus
        expected_event_ids = set(result.committed_event_ids)
        dispatch = GameplayOutboxDispatcher(store=store, bus=bus).dispatch_pending()
        projected = main.heavenly_graph.query_nodes(
            HeavenlyNodeQuery(
                scope=HeavenlyGraphScope(
                    world_id="world:demo",
                    session_id="session:demo",
                    story_branch_id="branch:main",
                    room_id="room_demo",
                    scene_id="scene_demo",
                ),
                valid_at=100,
                node_types=["causal_event"],
            )
        )

        assert dispatch.failed_count == 0
        assert expected_event_ids <= {node.provenance.source_ref for node in projected}
    finally:
        main.close_runtime_resources()
        main.settings = previous_settings


def test_package_start_retry_rejects_missing_recipe_snapshot_without_writes(monkeypatch):
    store, authority, facility = _authority()
    intent = _intent(facility=facility)
    original = authority.settle_recipe_production_start(intent=intent)
    assert original.committed
    transaction = store.get_transaction(original.transaction_id)
    started_event = transaction.events[0]
    payload = dict(started_event.payload)
    payload.pop("recipe_snapshot")
    corrupted_event = started_event.model_copy(update={"payload": payload}, deep=True)
    corrupted_events = (corrupted_event, *transaction.events[1:])
    corrupted_transaction = transaction.model_copy(update={"events": corrupted_events}, deep=True)
    get_transaction = store.get_transaction
    get_event = store.get_event
    before = store.export_snapshot()

    monkeypatch.setattr(store, "get_transaction", lambda transaction_id: (
        corrupted_transaction if transaction_id == original.transaction_id else get_transaction(transaction_id)
    ))
    monkeypatch.setattr(store, "get_event", lambda event_id: (
        corrupted_event if event_id == corrupted_event.event_id else get_event(event_id)
    ))

    result = authority.settle_recipe_production_start(intent=intent)

    assert not result.committed
    assert result.failure.error_code == "production_process_definition_source_missing"
    assert store.export_snapshot() == before


def test_package_finish_completes_process_with_original_result_and_receipt():
    store, authority, facility = _authority()
    assert authority.settle_recipe_production_start(intent=_intent(facility=facility)).committed
    intent = _finish_intent(store, authority, facility)
    result = authority.settle_recipe_production_finish(intent=intent)
    assert result.committed
    events = [store.get_event(ref) for ref in result.committed_event_ids]
    assert [event.event_type for event in events] == [
        "gameplay.construction_production.run_finished",
        "gameplay.construction_production.process_step_done@1",
        "gameplay.construction_production.process_completed@1",
    ]
    from app.gameplay.production_process_runtime import rebuild_production_processes

    process, = rebuild_production_processes(store).values()
    assert process.status == "completed"
    assert process.next_step == 2
    assert process.completed_steps[1].receipt_ref == result.transaction_id
    assert process.completed_steps[1].result_ref == events[0].event_id
    assert dict(process.terminal_payload)["outputs"] == (events[0].event_id,)
    assert events[1].payload["input_revisions"] == {events[0].stream_id: 4}
    before = store.export_snapshot()
    assert authority.settle_recipe_production_finish(intent=intent).idempotency_status == "duplicate_replayed"
    assert store.export_snapshot() == before


def test_package_failure_retry_rejects_incomplete_terminal_payload_without_writes(monkeypatch):
    from app.gameplay.construction_production_runtime import ConstructionProductionAuthority
    from app.gameplay.recipe_production_family import RecipeProductionFailureIntent
    from test_recipe_production_construction import _acquire_facility, _build_authority
    from test_recipe_production_descriptor_binding import _manifest

    _, _, facility = _authority()
    manifest = _process_manifest(_manifest())
    extension = manifest.platform_extension
    definition = extension.package_definitions[0]
    typed_content = {
        **definition.typed_content,
        "recipe_schema_ref": "schema:construction-recipe@1",
        "batch_size": 1,
        "output_quantity": 1,
        "quality_policy_revision_ref": "policy:quality:bread@1",
        "quality_value": 0.8,
        "wear_policy_ref": "policy:wear:bakery@1",
        "failure_policy_mode": "rework",
        "failure_policy_revision_ref": "policy:failure:rework@1",
    }
    definition = definition.model_copy(update={"typed_content": typed_content}, deep=True)
    extension = extension.model_copy(update={"package_definitions": (definition,)}, deep=True)
    manifest = manifest.model_copy(update={"platform_extension": extension}, deep=True)
    manifest = manifest.model_copy(update={"content_digest": manifest.expected_content_digest()})
    store, package_authority = _build_authority(manifest)
    facility = _acquire_facility(
        package_authority,
        facility=facility,
        owner_ref="organization:bakery",
        command_id="acquire",
        idempotency_key="acquire",
        causation_id="acquire",
        correlation_id="acquire",
    )
    authority = ConstructionProductionAuthority(
        store=store,
        package_registry=package_authority._package_registry,
    )
    assert authority.settle_recipe_production_start(intent=_intent(facility=facility)).committed
    finish_intent = _finish_intent(store, authority, facility)
    failure_intent = RecipeProductionFailureIntent(
        **finish_intent.model_dump(exclude={"tick"}),
        tick=finish_intent.tick,
        failure_reason="material_damaged",
    )
    original = authority.settle_recipe_production_failure(intent=failure_intent)
    assert original.committed
    transaction = store.get_transaction(original.transaction_id)
    failed_event = transaction.events[0]
    payload = dict(failed_event.payload)
    payload.pop("failure_reason")
    corrupted_event = failed_event.model_copy(update={"payload": payload}, deep=True)
    corrupted_events = (corrupted_event, *transaction.events[1:])
    corrupted_transaction = transaction.model_copy(update={"events": corrupted_events}, deep=True)
    get_transaction = store.get_transaction
    get_event = store.get_event
    before = store.export_snapshot()

    monkeypatch.setattr(store, "get_transaction", lambda transaction_id: (
        corrupted_transaction if transaction_id == original.transaction_id else get_transaction(transaction_id)
    ))
    monkeypatch.setattr(store, "get_event", lambda event_id: (
        corrupted_event if event_id == corrupted_event.event_id else get_event(event_id)
    ))

    result = authority.settle_recipe_production_failure(intent=failure_intent)

    assert not result.committed
    assert result.failure.error_code == "owner_replay_transaction_mismatch"
    assert store.export_snapshot() == before


def test_rejected_package_source_revision_appends_no_lifecycle():
    store, authority, facility = _authority()
    before = store.export_snapshot()
    result = authority.settle_recipe_production_start(intent=_intent(facility=facility, expected_stream_revision=0))
    assert not result.committed
    assert result.failure.error_code == "recipe_production_revision_conflict"
    assert store.export_snapshot() == before


def test_legacy_start_and_finish_preserve_singleton_receipts_and_no_process():
    store, authority, facility = _authority()
    recipe = Recipe(recipe_ref="recipe:legacy@1", output_item="item:bread@1", duration_ticks=10)
    result = authority.settle_start_run(
        facility=facility, recipe=recipe, run_ref="run:legacy", tick=10,
        command_id="legacy-start", idempotency_key="legacy-start",
        causation_id="legacy-cause", correlation_id="legacy-corr",
    )
    assert result.committed and len(result.committed_event_ids) == 1
    run = authority.projector().runs["run:legacy"]
    result = authority.settle_finish_run(
        run, tick=20, recipe=recipe, command_id="legacy-finish", idempotency_key="legacy-finish",
        causation_id="legacy-finish-cause", correlation_id="legacy-corr",
    )
    assert result.committed and len(result.committed_event_ids) == 1
    from app.gameplay.production_process_runtime import rebuild_production_processes

    assert rebuild_production_processes(store) == {}


def test_start_retry_rejects_changed_recipe_duration_without_writes():
    store, authority, facility = _authority()
    original_recipe = Recipe(recipe_ref="recipe:legacy@1", output_item="item:bread@1", duration_ticks=10)
    changed_recipe = original_recipe.model_copy(update={"duration_ticks": 11})
    original = authority.settle_start_run(
        facility=facility, recipe=original_recipe, run_ref="run:retry", tick=10,
        command_id="command:retry", idempotency_key="idempotency:retry",
        causation_id="cause:retry", correlation_id="corr:retry",
    )
    assert original.committed
    before = store.export_snapshot()

    retry = authority.settle_start_run(
        facility=facility, recipe=changed_recipe, run_ref="run:retry", tick=10,
        command_id="command:retry", idempotency_key="idempotency:retry",
        causation_id="cause:retry", correlation_id="corr:retry",
    )

    assert not retry.committed
    assert retry.failure.error_code == "idempotency_key_reused"
    assert store.export_snapshot() == before


@pytest.mark.parametrize(
    "changed_field",
    [
        "reservation_refs",
        "reservation_evidence",
        "worker_contribution_refs",
        "due_completion_policy_revision",
        "recipe_provenance",
    ],
)
def test_start_retry_rejects_changed_persisted_inputs_without_writes(changed_field):
    store, authority, facility = _authority()
    recipe = Recipe(recipe_ref="recipe:legacy@1", output_item="item:bread@1", duration_ticks=10)
    original = authority.settle_start_run(
        facility=facility, recipe=recipe, run_ref="run:retry", tick=10,
        command_id="command:retry", idempotency_key="idempotency:retry",
        causation_id="cause:retry", correlation_id="corr:retry",
    )
    assert original.committed
    changed_inputs = {
        "reservation_refs": {"reservation_refs": ("reservation:changed",)},
        "reservation_evidence": {
            "reservation_evidence": {"reservation:changed": {"revision": 1}}
        },
        "worker_contribution_refs": {
            "worker_contribution_refs": (
                WorkerContributionRef(
                    actor_ref="character:worker",
                    assignment_ref="assignment:worker",
                    work_order_ref="work-order:worker",
                    contribution_digest="sha256:worker-contribution",
                ),
            )
        },
        "due_completion_policy_revision": {
            "due_completion_policy_revision": "policy:changed@1"
        },
        "recipe_provenance": {"recipe_provenance": {"package_revision": "package:changed@1"}},
    }[changed_field]
    before = store.export_snapshot()

    retry = authority.settle_start_run(
        facility=facility, recipe=recipe, run_ref="run:retry", tick=10,
        command_id="command:retry", idempotency_key="idempotency:retry",
        causation_id="cause:retry", correlation_id="corr:retry",
        **changed_inputs,
    )

    assert not retry.committed
    assert retry.failure.error_code == "idempotency_key_reused"
    assert store.export_snapshot() == before


@pytest.mark.parametrize(
    ("original_options", "retry_options"),
    [
        ({"output_quantity": 2}, {"output_quantity": 3}),
        ({"output_quality": 0.8}, {"output_quality": 0.6}),
        (
            {"recipe_provenance": {"package_revision": "package:one"}},
            {"recipe_provenance": {"package_revision": "package:two"}},
        ),
    ],
)
def test_legacy_finish_rejects_changed_output_on_duplicate_without_writing(original_options, retry_options):
    store, authority, facility = _legacy_authority()
    recipe = Recipe(recipe_ref="recipe:legacy@1", output_item="item:bread@1", duration_ticks=10)
    started = authority.settle_start_run(
        facility=facility, recipe=recipe, run_ref="run:legacy", tick=10,
        command_id="legacy-start", idempotency_key="legacy-start",
        causation_id="legacy-cause", correlation_id="legacy-corr",
    )
    assert started.committed
    run = authority.projector().runs["run:legacy"]

    original = authority.settle_finish_run(
        run, tick=20, recipe=recipe, command_id="legacy-finish", idempotency_key="legacy-finish",
        causation_id="legacy-finish-cause", correlation_id="legacy-corr", **original_options,
    )
    assert original.committed
    committed_events = tuple(store.read_events())

    retry = authority.settle_finish_run(
        run, tick=20, recipe=recipe, command_id="legacy-finish", idempotency_key="legacy-finish",
        causation_id="legacy-finish-cause", correlation_id="legacy-corr", **retry_options,
    )

    assert not retry.committed
    assert retry.failure is not None
    assert retry.failure.error_code == "idempotency_key_reused"
    assert tuple(store.read_events()) == committed_events

    exact_retry = authority.settle_finish_run(
        run, tick=20, recipe=recipe, command_id="legacy-finish", idempotency_key="legacy-finish",
        causation_id="legacy-finish-cause", correlation_id="legacy-corr", **original_options,
    )

    assert exact_retry.committed
    assert exact_retry.idempotency_status == "duplicate_replayed"
    assert tuple(store.read_events()) == committed_events


def test_projection_rejects_uncommitted_process_event_matching_legacy_run(monkeypatch):
    from app.gameplay.production_process_runtime import production_process_id

    store, authority, facility = _legacy_authority()
    start = authority.settle_recipe_production_start(intent=_intent(facility=facility))
    assert start.committed
    run_event = store.get_event(start.committed_event_ids[0])
    forged_event = run_event.model_copy(update={
        "event_id": "event:uncommitted-production-process",
        "event_type": "gameplay.construction_production.process_started@1",
        "stream_revision": run_event.stream_revision + 1,
        "global_sequence": run_event.global_sequence + 1,
        "transaction_id": "transaction:uncommitted-production-process",
        "command_id": "command:uncommitted-production-process",
        "payload": {
            "process_id": production_process_id(
                run_event.payload["facility_ref"], run_event.payload["run_ref"],
            ),
            "process_def_ref": "process_def:forged",
            "input_revisions": {},
        },
    }, deep=True)
    read_events = store.read_events
    monkeypatch.setattr(store, "read_events", lambda: [*read_events(), forged_event])

    with pytest.raises(ValueError, match="production_process_source_conflict"):
        authority.projector()


@pytest.mark.parametrize("lookup", ["get_idempotency_record", "get_by_idempotency", "get_transaction", "get_event"])
def test_process_rebuild_rejects_missing_committed_reference(monkeypatch, lookup):
    from app.gameplay.production_process_runtime import rebuild_production_processes

    store, authority, facility = _authority()
    assert authority.settle_recipe_production_start(intent=_intent(facility=facility)).committed
    monkeypatch.setattr(store, lookup, lambda *args: None)
    with pytest.raises(ValueError):
        rebuild_production_processes(store)


def test_process_corruption_rejects_terminal_without_writes(monkeypatch):
    from app.gameplay.production_process_runtime import PRODUCTION_PRINCIPAL

    store, authority, facility = _authority()
    started = authority.settle_recipe_production_start(intent=_intent(facility=facility))
    batch = store.get_transaction(started.transaction_id)
    intent = _finish_intent(store, authority, facility)
    lookup = store.get_idempotency_record
    monkeypatch.setattr(store, "get_idempotency_record", lambda principal, key: (
        None if principal == PRODUCTION_PRINCIPAL and key == batch.idempotency_record.idempotency_key
        else lookup(principal, key)
    ))
    before = store.export_snapshot()
    result = authority.settle_recipe_production_finish(intent=intent)
    assert not result.committed
    assert result.failure.error_code == "production_process_receipt_missing"
    assert store.export_snapshot() == before


@pytest.mark.parametrize("field,value", [
    ("receipt_ref", "transaction:forged"),
    ("result_ref", "event:forged"),
    ("input_revisions", {"gameplay:foreign": 9}),
])
def test_process_rebuild_rejects_forged_step_reference(monkeypatch, field, value):
    from app.gameplay.production_process_runtime import rebuild_production_processes

    store, authority, facility = _authority()
    started = authority.settle_recipe_production_start(intent=_intent(facility=facility))
    batch = store.get_transaction(started.transaction_id)
    step = batch.events[-1]
    changed = step.model_copy(update={"payload": {**step.payload, field: value}}, deep=True)
    transaction_lookup, event_lookup = store.get_transaction, store.get_event
    monkeypatch.setattr(store, "get_transaction", lambda ref: (
        batch.model_copy(update={"events": [*batch.events[:-1], changed]}, deep=True)
        if ref == batch.transaction_id else transaction_lookup(ref)
    ))
    monkeypatch.setattr(store, "get_event", lambda ref: changed if ref == step.event_id else event_lookup(ref))
    with pytest.raises(ValueError, match="production_process_reference_conflict"):
        rebuild_production_processes(store)


@pytest.mark.parametrize("terminal", ["finish", "failure"])
def test_durable_production_process_checkpoint_tail_at_every_event_boundary(tmp_path, terminal):
    import sqlite3
    from contextlib import closing

    from app.gameplay.construction_production_runtime import ConstructionProductionAuthority
    from app.gameplay.event_store import DurableGameplayEventStore
    from app.gameplay.process_runtime import ProcessProjector
    from app.gameplay.production_process_event_schema import PRODUCTION_PROCESS_EVENT_TYPES
    from app.gameplay.production_process_runtime import rebuild_production_processes
    from app.gameplay.recipe_production_family import RecipeProductionFailureIntent

    source, original_authority, facility = _authority()
    if terminal == "failure":
        from test_recipe_production_construction import _build_authority, _acquire_facility
        from test_recipe_production_descriptor_binding import _manifest

        manifest = _process_manifest(_manifest())
        extension = manifest.platform_extension
        definition = extension.package_definitions[0]
        typed_content = {
            **definition.typed_content,
            "recipe_schema_ref": "schema:construction-recipe@1",
            "batch_size": 1,
            "output_quantity": 1,
            "quality_policy_revision_ref": "policy:quality:bread@1",
            "quality_value": 0.8,
            "wear_policy_ref": "policy:wear:bakery@1",
            "failure_policy_mode": "rework",
            "failure_policy_revision_ref": "policy:failure:rework@1",
        }
        definition = definition.model_copy(update={"typed_content": typed_content}, deep=True)
        extension = extension.model_copy(update={"package_definitions": (definition,)}, deep=True)
        manifest = manifest.model_copy(update={"platform_extension": extension}, deep=True)
        manifest = manifest.model_copy(update={"content_digest": manifest.expected_content_digest()})
        source, original_authority = _build_authority(manifest)
        facility = _acquire_facility(
            original_authority, facility=facility, owner_ref="organization:bakery",
            command_id="acquire", idempotency_key="acquire",
            causation_id="acquire", correlation_id="acquire",
        )
    path = tmp_path / "production-process.db"
    store = DurableGameplayEventStore(path)
    registry = original_authority._package_registry
    try:
        acquisition = source.read_events()[0]
        assert store.append_batch(source.get_transaction(acquisition.transaction_id)).committed
        authority = ConstructionProductionAuthority(store=store, package_registry=registry)
        assert authority.settle_recipe_production_start(intent=_intent(facility=facility)).committed
        intent = _finish_intent(store, authority, facility)
        if terminal == "finish":
            outcome = authority.settle_recipe_production_finish(intent=intent)
        else:
            intent = RecipeProductionFailureIntent(
                **intent.model_dump(exclude={"tick"}), tick=10, failure_reason="material_damaged",
            )
            outcome = authority.settle_recipe_production_failure(intent=intent)
        assert outcome.committed
        expected = rebuild_production_processes(store)
        process, = expected.values()
        assert process.status == ("completed" if terminal == "finish" else "failed")
        if terminal == "failure":
            assert dict(process.terminal_payload)["compensations"] == ()
        events = store.read_events()
        checkpoints = [ProcessProjector().create_checkpoint(events[:boundary], PRODUCTION_PROCESS_EVENT_TYPES)
                       for boundary in range(len(events) + 1)]
        for checkpoint in checkpoints:
            store.save_projection_checkpoint(checkpoint)
        projection = authority.projector()
    finally:
        store.close()
    reopened = DurableGameplayEventStore(path)
    try:
        assert rebuild_production_processes(reopened) == expected
        assert len(reopened.list_projection_checkpoints()) == len(checkpoints)
        digest = ProcessProjector().create_checkpoint(
            reopened.read_events(), PRODUCTION_PROCESS_EVENT_TYPES,
        ).projection_hash
        for checkpoint in checkpoints:
            saved = reopened.get_projection_checkpoint(checkpoint.checkpoint_id)
            assert saved == checkpoint
            assert rebuild_production_processes(reopened, checkpoint=saved) == expected
        authority = ConstructionProductionAuthority(store=reopened, package_registry=registry)
        assert authority.projector() == projection
        before = reopened.export_snapshot()
        retry = (authority.settle_recipe_production_finish(intent=intent) if terminal == "finish"
                 else authority.settle_recipe_production_failure(intent=intent))
        assert retry.idempotency_status == "duplicate_replayed"
        assert retry.committed_event_ids == outcome.committed_event_ids
        assert reopened.export_snapshot() == before
        forged = checkpoints[-1].model_copy(update={"projection_hash": "sha256:forged"}, deep=True)
        with pytest.raises(ValueError, match="production_process_checkpoint_source_conflict"):
            rebuild_production_processes(reopened, checkpoint=forged)
    finally:
        reopened.close()

    with closing(sqlite3.connect(path)) as connection, connection:
        deleted = connection.executemany(
            "DELETE FROM checkpoints WHERE id = ?",
            [(checkpoint.checkpoint_id,) for checkpoint in checkpoints],
        )
        assert deleted.rowcount == len(checkpoints)

    with closing(DurableGameplayEventStore(path)) as rebuilt:
        assert rebuilt.list_projection_checkpoints() == []
        assert rebuild_production_processes(rebuilt) == expected
        assert ProcessProjector().create_checkpoint(
            rebuilt.read_events(), PRODUCTION_PROCESS_EVENT_TYPES,
        ).projection_hash == digest
        authority = ConstructionProductionAuthority(store=rebuilt, package_registry=registry)
        assert authority.projector() == projection
        replayed = (authority.settle_recipe_production_finish(intent=intent) if terminal == "finish"
                    else authority.settle_recipe_production_failure(intent=intent))
        assert replayed == outcome.model_copy(update={"idempotency_status": "duplicate_replayed"})
        assert rebuilt.export_snapshot() == before | {"projection_checkpoints": []}



def test_complete_schema_bundle_registers_discoverable_production_lifecycle():
    from app.gameplay.event_schema_registry import (
        create_stormnight_event_schema_registry, gameplay_schema_event_types,
        register_construction_production_event_schemas,
    )
    from app.gameplay.production_process_event_schema import PRODUCTION_PROCESS_EVENT_TYPES
    from app.gameplay.event_store import GameplayEventStore
    from app.gameplay.construction_production_runtime import ConstructionProductionAuthority
    from app.models.fact_type import FACT_TYPE_REGISTRY

    source, original, facility = _authority()
    registry = create_stormnight_event_schema_registry()
    register_construction_production_event_schemas(registry)
    register_construction_production_event_schemas(registry)
    for event_type in PRODUCTION_PROCESS_EVENT_TYPES.values():
        assert registry.get(event_type, 1) is not None
        assert event_type in gameplay_schema_event_types()
        assert event_type in FACT_TYPE_REGISTRY.event_types()
        assert FACT_TYPE_REGISTRY.domain_for(FACT_TYPE_REGISTRY.from_event_type(event_type)) == "construction_production"
    store = GameplayEventStore(event_schema_registry=registry)
    acquisition = source.read_events()[0]
    assert store.append_batch(source.get_transaction(acquisition.transaction_id)).committed
    authority = ConstructionProductionAuthority(store=store, package_registry=original._package_registry)
    assert authority.settle_recipe_production_start(intent=_intent(facility=facility)).committed
    assert authority.settle_recipe_production_finish(intent=_finish_intent(store, authority, facility)).committed



def test_migrated_run_rejects_singleton_terminal_receipt(monkeypatch):
    from app.gameplay import construction_production_runtime as production
    from app.gameplay.production_process_runtime import rebuild_production_processes

    store, authority, facility = _authority()
    assert authority.settle_recipe_production_start(intent=_intent(facility=facility)).committed
    intent = _finish_intent(store, authority, facility)
    with monkeypatch.context() as patch:
        patch.setattr(production, "with_production_process", lambda batch: batch)
        result = authority.settle_recipe_production_finish(intent=intent)
    assert result.committed and len(result.committed_event_ids) == 1
    before = store.export_snapshot()
    retry = authority.settle_recipe_production_finish(intent=intent)
    assert not retry.committed
    assert retry.failure.error_code == "owner_replay_transaction_mismatch"
    with pytest.raises(ValueError):
        rebuild_production_processes(store)
    assert store.export_snapshot() == before


def test_legacy_package_singleton_start_retry_and_finish_remain_compatible():
    from app.gameplay.production_process_runtime import rebuild_production_processes

    store, authority, facility = _legacy_authority()
    start = _intent(facility=facility)
    started = authority.settle_recipe_production_start(intent=start)
    assert started.committed and len(started.committed_event_ids) == 1
    assert authority.settle_recipe_production_start(intent=start).idempotency_status == "duplicate_replayed"
    finish = _finish_intent(store, authority, facility)
    completed = authority.settle_recipe_production_finish(intent=finish)
    assert completed.committed and len(completed.committed_event_ids) == 1
    assert authority.settle_recipe_production_finish(intent=finish).idempotency_status == "duplicate_replayed"
    assert rebuild_production_processes(store) == {}


def test_completed_process_identity_cannot_be_started_again():
    from app.gameplay.production_process_runtime import rebuild_production_processes

    store, authority, facility = _authority()
    started = authority.settle_recipe_production_start(intent=_intent(facility=facility))
    assert started.committed
    assert authority.settle_recipe_production_finish(intent=_finish_intent(store, authority, facility)).committed
    committed = authority.projector().recipes_by_run["run:bakery:1"]
    snapshot = store.get_event(started.committed_event_ids[0]).payload["recipe_snapshot"]
    provenance = {key: snapshot[key] for key in (
        "package_revision", "content_digest", "declaration_digest", "descriptor_ref", "descriptor_revision",
    )}
    expected = rebuild_production_processes(store)
    before = store.export_snapshot()
    result = authority.settle_start_run(
        facility=facility, recipe=committed.recipe, run_ref="run:bakery:1", tick=30,
        command_id="second-start", idempotency_key="second-start",
        causation_id="second-start", correlation_id="second-start",
        recipe_provenance=provenance, track_process=True,
    )
    assert not result.committed
    assert result.failure.error_code == "process_already_started"
    assert store.export_snapshot() == before
    assert rebuild_production_processes(store) == expected


def test_process_v2_admission_pins_independent_contract_and_descriptor():
    from app.gameplay.governed_contract_catalog import GovernedAuthorityContractCatalog

    store, authority, facility = _authority()
    binding, = authority._package_registry.active_patch_set.capability_bindings
    assert binding.family_ref == "recipe_production@2"
    assert binding.descriptor_ref == "descriptor:construction-recipe-production@2"
    assert binding.descriptor_revision == binding.descriptor_ref
    descriptor = GovernedAuthorityContractCatalog.require_descriptor(binding.descriptor_ref)
    assert descriptor.target_event_types == (
        "gameplay.construction_production.process_completed@1",
        "gameplay.construction_production.process_failed@1",
        "gameplay.construction_production.process_started@1",
        "gameplay.construction_production.process_step_done@1",
        "gameplay.construction_production.run_failed@1",
        "gameplay.construction_production.run_finished",
        "gameplay.construction_production.run_started",
    )
    old = GovernedAuthorityContractCatalog.require(
        contract_ref="inf:construction-recipe-production@1", contract_kind="settlement",
    )
    assert old.event_types == (
        "gameplay.construction_production.run_started", "gameplay.construction_production.run_finished",
    )
    started = authority.settle_recipe_production_start(intent=_intent(facility=facility))
    assert started.committed
    source = store.get_event(started.committed_event_ids[0])
    assert source.payload["recipe_snapshot"]["descriptor_ref"] == binding.descriptor_ref


def test_process_v2_cannot_admit_v1_outcome_declaration():
    from app.gameplay.patch_runtime import GameplayPatchRegistry, GameplayPatchRuntimeError, _canonical_digest

    manifest = _process_manifest()
    extension = manifest.platform_extension
    declaration = extension.outcome_declarations[0].model_copy(update={"outcome_family_ref": "outcome:recipe-production@1"})
    declaration = declaration.model_copy(update={
        "declaration_digest": _canonical_digest(declaration.model_dump(mode="json", exclude={"declaration_digest"})),
    })
    extension = extension.model_copy(update={"outcome_declarations": (declaration,)})
    manifest = manifest.model_copy(update={"platform_extension": extension})
    manifest = manifest.model_copy(update={"content_digest": manifest.expected_content_digest()})
    registry = GameplayPatchRegistry(trusted_authors=frozenset({"author:repo"}))
    with pytest.raises(GameplayPatchRuntimeError, match="patch_capability_binding_mismatch"):
        registry.install(manifest)
        registry.activate((manifest.patch_revision_id,))


def test_process_v2_singleton_start_is_rejected_by_retry_and_rebuild(monkeypatch):
    from app.gameplay import construction_production_runtime as production
    from app.gameplay.production_process_runtime import rebuild_production_processes

    store, authority, facility = _authority()
    intent = _intent(facility=facility)
    with monkeypatch.context() as patch:
        patch.setattr(production, "with_production_process", lambda batch: batch)
        started = authority.settle_recipe_production_start(intent=intent)
    assert started.committed and len(started.committed_event_ids) == 1
    before = store.export_snapshot()
    retry = authority.settle_recipe_production_start(intent=intent)
    assert not retry.committed
    assert retry.failure.error_code == "owner_replay_transaction_mismatch"
    with pytest.raises(ValueError, match="owner_replay_transaction_mismatch"):
        rebuild_production_processes(store)
    assert store.export_snapshot() == before


def test_direct_process_start_rejects_legacy_descriptor_with_zero_writes():
    store, authority, facility = _legacy_authority()
    started = authority.settle_recipe_production_start(intent=_intent(facility=facility))
    snapshot = store.get_event(started.committed_event_ids[0]).payload["recipe_snapshot"]
    provenance = {key: snapshot[key] for key in (
        "package_revision", "content_digest", "declaration_digest", "descriptor_ref", "descriptor_revision",
    )}
    assert authority.settle_recipe_production_finish(intent=_finish_intent(store, authority, facility)).committed
    before = store.export_snapshot()
    result = authority.settle_start_run(
        facility=facility, recipe=authority.projector().recipes_by_run["run:bakery:1"].recipe,
        run_ref="run:legacy-descriptor-process", tick=30,
        command_id="legacy-descriptor-process", idempotency_key="legacy-descriptor-process",
        causation_id="legacy-descriptor-process", correlation_id="legacy-descriptor-process",
        recipe_provenance=provenance, track_process=True,
    )
    assert not result.committed
    assert result.failure.error_code == "production_process_descriptor_invalid"
    assert store.export_snapshot() == before

def test_v2_activation_rejects_reusing_legacy_run_identity_without_poisoning_history():
    from app.gameplay.construction_production_runtime import ConstructionProductionAuthority
    from app.gameplay.patch_runtime import GameplayPatchRegistry
    from app.gameplay.production_process_runtime import rebuild_production_processes

    store, legacy, facility = _legacy_authority()
    assert legacy.settle_recipe_production_start(intent=_intent(facility=facility)).committed
    assert legacy.settle_recipe_production_finish(intent=_finish_intent(store, legacy, facility)).committed
    registry = GameplayPatchRegistry(trusted_authors=frozenset({"author:repo"}))
    manifest = _process_manifest()
    registry.install(manifest)
    registry.activate((manifest.patch_revision_id,))
    upgraded = ConstructionProductionAuthority(store=store, package_registry=registry)
    before = store.export_snapshot()
    result = upgraded.settle_recipe_production_start(intent=_intent(
        facility=facility, tick=30, command_id="command:upgrade-reuse",
        expected_stream_revision=store.get_stream_head(f"gameplay:construction_production:{facility.facility_ref}"),
    ))
    assert not result.committed
    assert result.failure.error_code == "process_already_started"
    assert store.export_snapshot() == before
    assert rebuild_production_processes(store) == {}
    accepted = upgraded.settle_recipe_production_start(intent=_intent(
        facility=facility, run_ref="run:bakery:v2", tick=30, command_id="command:upgrade-new",
        expected_stream_revision=store.get_stream_head(f"gameplay:construction_production:{facility.facility_ref}"),
    ))
    assert accepted.committed
    assert len(rebuild_production_processes(store)) == 1

def test_legacy_activation_cannot_reuse_a_process_run_identity():
    from app.gameplay.construction_production_runtime import ConstructionProductionAuthority
    from app.gameplay.production_process_runtime import rebuild_production_processes

    store, upgraded, facility = _authority()
    assert upgraded.settle_recipe_production_start(intent=_intent(facility=facility)).committed
    assert upgraded.settle_recipe_production_finish(intent=_finish_intent(store, upgraded, facility)).committed
    _, legacy, _ = _legacy_authority()
    downgraded = ConstructionProductionAuthority(store=store, package_registry=legacy._package_registry)
    expected = rebuild_production_processes(store)
    before = store.export_snapshot()
    result = downgraded.settle_recipe_production_start(intent=_intent(
        facility=facility, tick=30, command_id="command:downgrade-reuse",
        expected_stream_revision=store.get_stream_head(f"gameplay:construction_production:{facility.facility_ref}"),
    ))
    assert not result.committed
    assert result.failure.error_code == "process_already_started"
    assert store.export_snapshot() == before
    assert rebuild_production_processes(store) == expected
