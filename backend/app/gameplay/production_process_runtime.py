"""Production transaction adapters for the shared Process lifecycle reducer."""

from __future__ import annotations

import hashlib
import json

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import (
    AppendBatchResult,
    AtomicEventBatch,
    GameplayFailure,
    GameplayOutboxEntry,
    ProjectionCheckpoint,
)
from app.gameplay.owner_runtime_base import replay_duplicate
from app.gameplay.process_runtime import ProcessProjection, ProcessProjector
from app.gameplay.production_process_event_schema import PRODUCTION_PROCESS_EVENT_TYPES
from app.gameplay.settlement_plan import build_atomic_event_batch


PRODUCTION_PRINCIPAL = "actor_gameplay.construction_production_domain"
RUN_STARTED = "gameplay.construction_production.run_started"
RUN_FINISHED = "gameplay.construction_production.run_finished"
RUN_FAILED = "gameplay.construction_production.run_failed@1"
LEGACY_SEMANTIC_PRINCIPAL = "authority:semantic"


def production_process_id(facility_ref: str, run_ref: str) -> str:
    encoded = json.dumps([facility_ref, run_ref], separators=(",", ":"), ensure_ascii=False)
    return "process:production:" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def production_process_event_vector(event_type: str) -> tuple[str, ...]:
    types = PRODUCTION_PROCESS_EVENT_TYPES
    return {
        RUN_STARTED: (RUN_STARTED, types["started"], types["step_done"]),
        RUN_FINISHED: (RUN_FINISHED, types["step_done"], types["completed"]),
        RUN_FAILED: (RUN_FAILED, types["failed"]),
    }[event_type]


def production_process_receipt_vector(
    batch: AtomicEventBatch,
) -> tuple[str, ...]:
    result, = batch.events[:1]
    if result.event_type == RUN_FINISHED and len(batch.events) == 1:
        return (RUN_FINISHED,)
    return production_process_event_vector(result.event_type)


def _lifecycle_specs(batch: AtomicEventBatch) -> list[tuple[str, dict]]:
    result = batch.events[0]
    payload = result.payload
    process_id = production_process_id(payload["facility_ref"], payload["run_ref"])
    inputs = {**batch.read_stream_revisions, **batch.expected_stream_revisions}
    references = {
        "process_id": process_id,
        "receipt_ref": batch.transaction_id,
        "result_ref": result.event_id,
        "input_revisions": inputs,
    }
    types = PRODUCTION_PROCESS_EVENT_TYPES
    if result.event_type == RUN_STARTED:
        snapshot = payload.get("recipe_snapshot")
        if not isinstance(snapshot, dict):
            raise ValueError("production_process_definition_source_missing")
        provenance_keys = ("package_revision", "content_digest", "declaration_digest", "descriptor_ref", "descriptor_revision")
        if any(not isinstance(snapshot.get(key), str) or not snapshot[key] for key in provenance_keys):
            raise ValueError("production_process_definition_source_missing")
        if (snapshot["descriptor_ref"] != "descriptor:construction-recipe-production@2"
                or snapshot["descriptor_revision"] != snapshot["descriptor_ref"]):
            raise ValueError("production_process_descriptor_invalid")
        encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        definition = "process_def:recipe_production@2:" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        return [
            (types["started"], {"process_id": process_id, "process_def_ref": definition, "input_revisions": inputs}),
            (types["step_done"], {**references, "step_index": 0}),
        ]
    if result.event_type == RUN_FINISHED:
        return [
            (types["step_done"], {**references, "step_index": 1}),
            (types["completed"], {"process_id": process_id, "outputs": [result.event_id]}),
        ]
    if result.event_type == RUN_FAILED:
        return [(types["failed"], {
            **references, "step_index": 1, "reason": payload["failure_reason"], "compensations": [],
        })]
    raise ValueError("production_process_result_type_invalid")


def with_production_process(batch: AtomicEventBatch) -> AtomicEventBatch:
    """Extend a validated single-run Owner batch before its atomic append."""
    result, = batch.events
    record = batch.idempotency_record
    extended = build_atomic_event_batch(
        command_id=batch.command_id,
        principal_ref=record.principal_ref,
        stream_id=result.stream_id,
        expected_revision=batch.expected_stream_revisions[result.stream_id],
        event_specs=[(result.event_type, result.payload), *_lifecycle_specs(batch)],
        idempotency_key=record.idempotency_key,
        causation_id=result.causation_id,
        correlation_id=result.correlation_id,
        read_stream_revisions=batch.read_stream_revisions,
        pinned_revisions=batch.pinned_revisions,
    )
    result_event_id = extended.events[0].event_id
    reconciled_events = [extended.events[0]]
    for event in extended.events[1:]:
        payload = dict(event.payload)
        if payload.get("result_ref") == result.event_id:
            payload["result_ref"] = result_event_id
        if payload.get("outputs") == [result.event_id]:
            payload["outputs"] = [result_event_id]
        reconciled_events.append(event.model_copy(update={"payload": payload}, deep=True))
    extended = extended.model_copy(update={"events": reconciled_events}, deep=True)
    event_ids = {
        original.event_id: replacement.event_id
        for original, replacement in zip(batch.events, extended.events)
    }
    outbox_entries = [
        entry.model_copy(update={
            "transaction_id": extended.transaction_id,
            "event_id": event_ids[entry.event_id],
            "outbox_id": f"outbox:{event_ids[entry.event_id]}",
            "global_sequence": 0,
        }, deep=True)
        for entry in batch.outbox_entries
    ]
    outbox_entries.extend(
        GameplayOutboxEntry(
            outbox_id=f"outbox:{event.event_id}:authority-graph",
            transaction_id=extended.transaction_id,
            event_id=event.event_id,
            global_sequence=0,
            topic=event.event_type,
            audience="project",
            payload_projection={
                "owner_ref": PRODUCTION_PRINCIPAL,
                "source": {"layer": "gameplay", "system": "construction_production"},
                "routing": {"audience_mode": "authority", "routing_mode": "event_type"},
                "durability": "replayable",
            },
        )
        for event in extended.events
    )
    return extended.model_copy(update={
        "idempotency_record": extended.idempotency_record.model_copy(update={
            "payload_digest": record.payload_digest,
        }),
        "outbox_entries": outbox_entries,
        "projection_refresh_hints": batch.projection_refresh_hints,
    }, deep=True)


def has_production_process(store: GameplayEventStore, facility_ref: str, run_ref: str) -> bool:
    process_id = production_process_id(facility_ref, run_ref)
    return any(
        (event.event_type == PRODUCTION_PROCESS_EVENT_TYPES["started"]
         and event.payload.get("process_id") == process_id)
        or (event.event_type == RUN_STARTED and event.payload["run_ref"] == run_ref
            and event.payload.get("recipe_snapshot", {}).get("descriptor_ref")
            == "descriptor:construction-recipe-production@2")
        for event in store.read_stream(f"gameplay:construction_production:{facility_ref}")
    )


def validate_production_process_transaction(store: GameplayEventStore, batch: AtomicEventBatch) -> None:
    """Resolve committed receipt/results before accepting lifecycle facts."""
    process_types = PRODUCTION_PROCESS_EVENT_TYPES
    if batch.events and batch.events[0].event_type == process_types["step_done"]:
        _validate_legacy_reconciliation_transaction(store, batch)
        return

    result = batch.events[0]
    record = batch.idempotency_record
    if (
        not isinstance(result.payload.get("facility_ref"), str)
        or not result.payload["facility_ref"]
        or not isinstance(result.payload.get("run_ref"), str)
        or not result.payload["run_ref"]
        or (
            result.event_type == RUN_FAILED
            and (
                not isinstance(result.payload.get("failure_reason"), str)
                or not result.payload["failure_reason"]
            )
        )
    ):
        raise ValueError("owner_replay_transaction_mismatch")
    if result.event_type == RUN_FINISHED and len(batch.events) == 1:
        source_transaction = store.get_transaction(batch.transaction_id)
        if source_transaction is None or source_transaction.idempotency_record.principal_ref not in {
            PRODUCTION_PRINCIPAL, LEGACY_SEMANTIC_PRINCIPAL,
        }:
            raise ValueError("owner_replay_transaction_mismatch")
        reconciliation = _legacy_reconciliation_for_result(store, result.event_id)
        if reconciliation is None:
            raise ValueError("owner_replay_transaction_mismatch")
        _validate_legacy_reconciliation_transaction(store, reconciliation)
        return
    expected_types = production_process_event_vector(result.event_type)
    replayed = replay_duplicate(
        store, principal=PRODUCTION_PRINCIPAL,
        idempotency_key=record.idempotency_key, payload_digest=record.payload_digest,
        error_factory=ValueError, missing_result_code="production_process_receipt_missing",
        expected_event_types=expected_types,
        expected_command_id=batch.command_id, expected_transaction_id=batch.transaction_id,
    )
    if replayed is None:
        raise ValueError("production_process_receipt_missing")
    stream_id = f"gameplay:construction_production:{result.payload['facility_ref']}"
    if (record.principal_ref != PRODUCTION_PRINCIPAL
            or batch.expected_stream_revisions != {stream_id: result.stream_revision - 1}
            or any(event.stream_id != stream_id or event.schema_version != 1
                   or event.visibility_policy != "project" or event.causation_id != result.causation_id
                   or event.correlation_id != result.correlation_id
                   or event.event_id != f"event:{batch.command_id}:{index}"
                   for index, event in enumerate(batch.events[1:], start=2))):
        raise ValueError("production_process_source_conflict")
    expected_specs = _lifecycle_specs(batch)
    if any(event.payload != payload for event, (_, payload) in zip(batch.events[1:], expected_specs)):
        raise ValueError("production_process_reference_conflict")


def reconcile_legacy_production_finish(
    store: GameplayEventStore, *, source_event_id: str,
) -> AppendBatchResult:
    """Append missing Process terminal facts for one immutable legacy @2 finish."""
    try:
        source = store.get_event(source_event_id)
    except KeyError:
        return _reconciliation_rejection(source_event_id, "production_process_legacy_result_unknown")

    command_id = f"command:production-process-reconcile:{source_event_id}"
    idempotency_key = f"production-process-reconcile:{source_event_id}"
    record = store.get_idempotency_record(PRODUCTION_PRINCIPAL, idempotency_key)
    if record is not None:
        try:
            replayed = replay_duplicate(
                store, principal=PRODUCTION_PRINCIPAL, idempotency_key=idempotency_key,
                payload_digest=record.payload_digest, error_factory=ValueError,
                missing_result_code="production_process_reconciliation_missing",
                expected_event_types=(
                    PRODUCTION_PROCESS_EVENT_TYPES["step_done"],
                    PRODUCTION_PROCESS_EVENT_TYPES["completed"],
                ),
                expected_command_id=command_id,
                expected_transaction_id=f"transaction:{command_id}",
            )
        except ValueError as error:
            return _reconciliation_rejection(command_id, str(error))
        if replayed is None:
            return _reconciliation_rejection(command_id, "production_process_reconciliation_missing")
        batch = store.get_transaction(replayed.transaction_id)
        try:
            if batch is None:
                raise ValueError("production_process_reconciliation_missing")
            _validate_legacy_reconciliation_transaction(store, batch)
        except ValueError as error:
            return _reconciliation_rejection(command_id, str(error))
        return replayed

    source_batch = store.get_transaction(source.transaction_id)
    if (
        source_batch is None
        or len(source_batch.events) != 1
        or source_batch.events[0] != source
        or source_batch.idempotency_record.principal_ref not in {
            PRODUCTION_PRINCIPAL, LEGACY_SEMANTIC_PRINCIPAL,
        }
        or source.event_type != RUN_FINISHED
        or source.schema_version != 1
        or source.visibility_policy != "project"
        or not isinstance(source.payload.get("facility_ref"), str)
        or not source.payload["facility_ref"]
        or source.stream_id != f"gameplay:construction_production:{source.payload['facility_ref']}"
        or not isinstance(source.payload.get("run_ref"), str)
        or not source.payload["run_ref"]
    ):
        return _reconciliation_rejection(source_event_id, "production_process_legacy_result_invalid")

    facility_ref = source.payload["facility_ref"]
    run_ref = source.payload["run_ref"]
    process_id = production_process_id(facility_ref, run_ref)
    starts = [event for event in store.read_stream(source.stream_id) if (
        event.event_type == RUN_STARTED
        and event.payload.get("facility_ref") == facility_ref
        and event.payload.get("run_ref") == run_ref
        and event.payload.get("recipe_snapshot", {}).get("descriptor_ref")
        == "descriptor:construction-recipe-production@2"
    )]
    if len(starts) != 1:
        return _reconciliation_rejection(source_event_id, "production_process_legacy_process_unknown")
    start_batch = store.get_transaction(starts[0].transaction_id)
    try:
        if start_batch is None:
            raise ValueError("production_process_transaction_missing")
        validate_production_process_transaction(store, start_batch)
    except ValueError as error:
        return _reconciliation_rejection(source_event_id, str(error))
    if _legacy_reconciliation_for_result(store, source.event_id) is not None:
        return _reconciliation_rejection(source_event_id, "production_process_legacy_result_already_reconciled")

    projected = ProcessProjector().rebuild(store.read_events(), PRODUCTION_PROCESS_EVENT_TYPES)
    process = projected.get(process_id)
    if process is None or process.status != "active" or process.next_step != 1:
        return _reconciliation_rejection(source_event_id, "production_process_legacy_process_state_invalid")

    stream_id = source.stream_id
    current_revision = store.get_stream_head(stream_id)
    batch = build_atomic_event_batch(
        command_id=command_id,
        principal_ref=PRODUCTION_PRINCIPAL,
        stream_id=stream_id,
        expected_revision=current_revision,
        event_specs=(
            (PRODUCTION_PROCESS_EVENT_TYPES["step_done"], {
                "process_id": process_id,
                "receipt_ref": f"transaction:{command_id}",
                "result_ref": source.event_id,
                "input_revisions": {stream_id: source.stream_revision},
                "step_index": 1,
            }),
            (PRODUCTION_PROCESS_EVENT_TYPES["completed"], {
                "process_id": process_id,
                "outputs": [source.event_id],
            }),
        ),
        idempotency_key=idempotency_key,
        causation_id=source.event_id,
        correlation_id=source.correlation_id,
        read_stream_revisions={stream_id: current_revision},
    )
    return store.append_batch(batch)


def _legacy_reconciliation_for_result(
    store: GameplayEventStore, source_event_id: str,
) -> AtomicEventBatch | None:
    matches = [
        event for event in store.read_events()
        if event.event_type == PRODUCTION_PROCESS_EVENT_TYPES["step_done"]
        and event.payload.get("result_ref") == source_event_id
    ]
    if len(matches) != 1:
        return None
    return store.get_transaction(matches[0].transaction_id)


def _validate_legacy_reconciliation_transaction(
    store: GameplayEventStore, batch: AtomicEventBatch,
) -> None:
    if len(batch.events) != 2:
        raise ValueError("production_process_reconciliation_event_count_mismatch")
    step_done, completed = batch.events
    if step_done.event_type != PRODUCTION_PROCESS_EVENT_TYPES["step_done"]:
        raise ValueError("production_process_reconciliation_event_type_mismatch")
    source_event_id = step_done.payload.get("result_ref")
    if not isinstance(source_event_id, str) or not source_event_id:
        raise ValueError("production_process_reconciliation_source_missing")
    try:
        source = store.get_event(source_event_id)
    except KeyError as error:
        raise ValueError("production_process_reconciliation_source_missing") from error
    source_batch = store.get_transaction(source.transaction_id)
    if (
        source_batch is None
        or len(source_batch.events) != 1
        or source_batch.events[0] != source
        or source_batch.idempotency_record.principal_ref not in {
            PRODUCTION_PRINCIPAL, LEGACY_SEMANTIC_PRINCIPAL,
        }
        or source.event_type != RUN_FINISHED
        or source.visibility_policy != "project"
        or source.schema_version != 1
        or not isinstance(source.payload.get("facility_ref"), str)
        or not source.payload["facility_ref"]
        or not isinstance(source.payload.get("run_ref"), str)
        or not source.payload["run_ref"]
        or source.stream_id != step_done.stream_id
        or source.payload.get("facility_ref") != step_done.stream_id.removeprefix(
            "gameplay:construction_production:"
        )
    ):
        raise ValueError("production_process_reconciliation_source_conflict")
    facility_ref = source.payload["facility_ref"]
    run_ref = source.payload["run_ref"]
    process_id = production_process_id(facility_ref, run_ref)
    step_payload = {
        "process_id": process_id,
        "receipt_ref": batch.transaction_id,
        "result_ref": source.event_id,
        "input_revisions": {source.stream_id: source.stream_revision},
        "step_index": 1,
    }
    completed_payload = {"process_id": process_id, "outputs": [source.event_id]}
    command_id = f"command:production-process-reconcile:{source.event_id}"
    idempotency_key = f"production-process-reconcile:{source.event_id}"
    if (
        batch.idempotency_record.principal_ref != PRODUCTION_PRINCIPAL
        or batch.idempotency_record.idempotency_key != idempotency_key
        or batch.command_id != command_id
        or batch.transaction_id != f"transaction:{command_id}"
        or [event.event_type for event in batch.events]
        != [PRODUCTION_PROCESS_EVENT_TYPES["step_done"], PRODUCTION_PROCESS_EVENT_TYPES["completed"]]
        or any(event.stream_id != source.stream_id or event.schema_version != 1
               or event.visibility_policy != "project"
               or event.causation_id != source.event_id
               or event.correlation_id != source.correlation_id
               for event in batch.events)
        or step_done.payload != step_payload
        or completed.payload != completed_payload
        or batch.expected_stream_revisions != {source.stream_id: step_done.stream_revision - 1}
        or any(event.event_id != f"event:{command_id}:{index}"
               for index, event in enumerate(batch.events, start=1))
    ):
        raise ValueError("production_process_reconciliation_receipt_invalid")
    replayed = replay_duplicate(
        store, principal=PRODUCTION_PRINCIPAL, idempotency_key=idempotency_key,
        payload_digest=batch.idempotency_record.payload_digest, error_factory=ValueError,
        missing_result_code="production_process_reconciliation_missing",
        expected_event_types=(
            PRODUCTION_PROCESS_EVENT_TYPES["step_done"],
            PRODUCTION_PROCESS_EVENT_TYPES["completed"],
        ),
        expected_command_id=command_id,
        expected_transaction_id=f"transaction:{command_id}",
    )
    if replayed is None:
        raise ValueError("production_process_reconciliation_missing")


def _reconciliation_rejection(command_id: str, code: str) -> AppendBatchResult:
    return AppendBatchResult(
        committed=False,
        transaction_id=f"transaction:{command_id}",
        command_id=command_id,
        idempotency_status="rejected",
        failure=GameplayFailure(error_code=code, message=code, failed_stage="production_process_reconciliation"),
    )


def rebuild_production_processes(
    store: GameplayEventStore, *, checkpoint: ProjectionCheckpoint | None = None,
) -> dict[str, ProcessProjection]:
    events = store.read_events()
    lifecycle_types = set(PRODUCTION_PROCESS_EVENT_TYPES.values())
    migrated = {
        event.payload.get("process_id") for event in events
        if event.event_type == PRODUCTION_PROCESS_EVENT_TYPES["started"]
    }
    migrated.update(
        production_process_id(event.payload["facility_ref"], event.payload["run_ref"])
        for event in events if event.event_type == RUN_STARTED
        and event.payload.get("recipe_snapshot", {}).get("descriptor_ref")
        == "descriptor:construction-recipe-production@2"
    )
    transaction_ids = set()
    for event in events:
        if event.event_type in lifecycle_types:
            transaction_ids.add(event.transaction_id)
        elif event.event_type in {RUN_STARTED, RUN_FINISHED, RUN_FAILED}:
            if production_process_id(event.payload["facility_ref"], event.payload["run_ref"]) in migrated:
                transaction_ids.add(event.transaction_id)
    for transaction_id in transaction_ids:
        batch = store.get_transaction(transaction_id)
        if batch is None or not batch.events or batch.events[0].event_type not in {
            RUN_STARTED, RUN_FINISHED, RUN_FAILED,
            PRODUCTION_PROCESS_EVENT_TYPES["step_done"],
        }:
            raise ValueError("production_process_transaction_missing")
        validate_production_process_transaction(store, batch)
    projector = ProcessProjector()
    if checkpoint is None:
        return projector.rebuild(events, PRODUCTION_PROCESS_EVENT_TYPES)
    prefix = [event for event in events if event.global_sequence <= checkpoint.last_global_sequence]
    if projector.create_checkpoint(prefix, PRODUCTION_PROCESS_EVENT_TYPES) != checkpoint:
        raise ValueError("production_process_checkpoint_source_conflict")
    tail = [event for event in events if event.global_sequence > checkpoint.last_global_sequence]
    return projector.rebuild(tail, PRODUCTION_PROCESS_EVENT_TYPES, checkpoint=checkpoint)
