"""Production transaction adapters for the shared Process lifecycle reducer."""

from __future__ import annotations

import hashlib
import json

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import AtomicEventBatch, ProjectionCheckpoint
from app.gameplay.owner_runtime_base import replay_duplicate
from app.gameplay.process_runtime import ProcessProjection, ProcessProjector
from app.gameplay.production_process_event_schema import PRODUCTION_PROCESS_EVENT_TYPES
from app.gameplay.settlement_plan import build_atomic_event_batch


PRODUCTION_PRINCIPAL = "actor_gameplay.construction_production_domain"
RUN_STARTED = "gameplay.construction_production.run_started"
RUN_FINISHED = "gameplay.construction_production.run_finished"
RUN_FAILED = "gameplay.construction_production.run_failed@1"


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
    return build_atomic_event_batch(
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
                   for index, event in enumerate(batch.events, start=1))):
        raise ValueError("production_process_source_conflict")
    expected_specs = _lifecycle_specs(batch)
    if any(event.payload != payload for event, (_, payload) in zip(batch.events[1:], expected_specs)):
        raise ValueError("production_process_reference_conflict")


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
        if batch is None or not batch.events or batch.events[0].event_type not in {RUN_STARTED, RUN_FINISHED, RUN_FAILED}:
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
