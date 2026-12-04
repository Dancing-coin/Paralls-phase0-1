"""Pure reconstruction of Process lifecycle facts persisted by domain Owners."""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
from typing import Iterable, Literal, Mapping

from pydantic import TypeAdapter

from app.gameplay.models import GameplayEvent, ProjectionCheckpoint
from app.world_runtime.temporal_contracts import ScheduledWork, SimulationTime
from app.world_runtime.scheduling import select_temporal_work


_OPERATIONS = (
    "started",
    "step_done",
    "interrupted",
    "resumed",
    "completed",
    "failed",
    "cancelled",
)


@dataclass(frozen=True)
class ProcessStep:
    step_index: int
    result_ref: str | None
    receipt_ref: str
    scheduled_world_tick: int | None = None


@dataclass(frozen=True)
class ProcessProjection:
    process_id: str
    process_def_ref: str
    input_revisions: tuple[tuple[str, int], ...]
    status: Literal["active", "interrupted", "completed", "failed", "cancelled"] = "active"
    next_step: int = 0
    next_tick: int | None = None
    completed_steps: tuple[ProcessStep, ...] = ()
    open_obligations: tuple[str, ...] = ()
    terminal_payload: tuple[tuple[str, object], ...] = ()
    stream_id: str = ""


def temporal_process_work(
    process: ProcessProjection,
    *,
    ticks: Iterable[ScheduledWork],
    now: SimulationTime,
    expected_revision_vector: tuple[tuple[str, int], ...],
    owner_contract_ref: str,
    budget: int,
) -> tuple[ScheduledWork, ...]:
    """Select the committed next tick, or due policy candidates for legacy processes."""
    if not process.process_id or not owner_contract_ref:
        raise ValueError("process_temporal_identity_invalid")
    if process.status != "active":
        return ()
    if not isinstance(now, SimulationTime):
        raise ValueError("process_temporal_time_invalid")
    if type(budget) is not int or budget < 0:
        raise ValueError("process_temporal_budget_invalid")
    if (not isinstance(expected_revision_vector, tuple)
            or expected_revision_vector != tuple(sorted(dict(expected_revision_vector).items()))
            or any(not ref or type(revision) is not int or revision < 0
                   for ref, revision in expected_revision_vector)):
        raise ValueError("process_temporal_revision_vector_invalid")

    tick_list = tuple(ticks)
    identities: list[int] = []
    for work in tick_list:
        prefix = f"process-tick:{process.process_id}:"
        suffix = work.work_ref.removeprefix(prefix)
        if (not work.work_ref.startswith(prefix) or not suffix.isascii() or not suffix.isdecimal()
                or not work.trigger_ref or not work.domain_ref or not work.ordering_key):
            raise ValueError("process_temporal_work_invalid")
        if work.due_time.timeline_id != now.timeline_id:
            raise ValueError("process_tick_timeline_mismatch")
        tick_identity = int(suffix)
        if tick_identity != work.due_time.step_index:
            raise ValueError("process_temporal_work_invalid")
        identities.append(tick_identity)
    if len(set(identities)) != len(identities):
        raise ValueError("process_tick_identity_duplicate")
    if identities != sorted(identities) or any(tick < 0 for tick in identities):
        raise ValueError("process_tick_order_invalid")
    next_tick = process.next_tick
    if next_tick is None and process.completed_steps and process.completed_steps[-1].scheduled_world_tick is not None:
        return ()

    pending = []
    for tick_identity, work in zip(identities, tick_list, strict=True):
        if next_tick is not None and tick_identity != next_tick:
            continue
        if work.due_time.canonical_time_value > now.canonical_time_value:
            continue
        pending.append(replace(
            work,
            ordering_key=(process.process_id, f"{tick_identity:020d}"),
            expected_revision_vector=expected_revision_vector,
            owner_contract_ref=owner_contract_ref,
        ))
    selected, _deferred = select_temporal_work(tuple(pending), now=now, budget=budget)
    return selected


class ProcessProjector:
    """Rebuild Process state without storage or domain-fact side effects."""

    def rebuild(
        self,
        events: Iterable[GameplayEvent],
        event_types: Mapping[str, str],
        *,
        checkpoint: ProjectionCheckpoint | None = None,
    ) -> dict[str, ProcessProjection]:
        if set(event_types) != set(_OPERATIONS):
            raise ValueError("process_event_mapping_incomplete")
        if any(not isinstance(value, str) or not value for value in event_types.values()):
            raise ValueError("process_event_mapping_invalid")
        if len(set(event_types.values())) != len(event_types):
            raise ValueError("process_event_mapping_ambiguous")

        operation_by_type = {event_type: operation for operation, event_type in event_types.items()}
        processes = {} if checkpoint is None else self._restore_checkpoint(checkpoint, event_types)
        if checkpoint is not None:
            events = list(events)
            self._position(events, checkpoint=checkpoint)
        for event in events:
            operation = operation_by_type.get(event.event_type)
            if operation is None:
                continue
            if event.schema_version != 1:
                raise ValueError("process_schema_version_unsupported")
            payload = event.payload
            process_id = payload.get("process_id")
            if not isinstance(process_id, str) or not process_id:
                raise ValueError("process_id_invalid")
            process = processes.get(process_id)

            if operation == "started":
                if process is not None:
                    raise ValueError("process_already_started")
                process_def_ref = payload.get("process_def_ref")
                input_revisions = payload.get("input_revisions")
                next_tick = payload.get("next_tick")
                if (not isinstance(process_def_ref, str) or not process_def_ref
                        or not isinstance(input_revisions, dict) or len(input_revisions) > 32
                        or any(not isinstance(ref, str) or not ref for ref in input_revisions)
                        or any(type(revision) is not int or revision < 0 for revision in input_revisions.values())
                        or ("next_tick" in payload and next_tick is not None
                            and (type(next_tick) is not int or next_tick < 0))):
                    raise ValueError("process_started_payload_invalid")
                processes[process_id] = ProcessProjection(
                    process_id=process_id,
                    process_def_ref=process_def_ref,
                    input_revisions=tuple(sorted(input_revisions.items())),
                    next_tick=next_tick,
                    stream_id=event.stream_id,
                )
                continue

            if process is None:
                raise ValueError("process_not_started")
            if event.stream_id != process.stream_id:
                raise ValueError("process_stream_mismatch")
            if process.status in {"completed", "failed", "cancelled"}:
                raise ValueError("process_terminal")

            if operation == "step_done":
                if process.status != "active":
                    raise ValueError("process_state_invalid")
                step_index = payload.get("step_index")
                receipt_ref = payload.get("receipt_ref")
                result_ref = payload.get("result_ref")
                if type(step_index) is not int or step_index != process.next_step:
                    raise ValueError("process_step_index_invalid")
                if not isinstance(receipt_ref, str) or not receipt_ref:
                    raise ValueError("process_receipt_missing")
                if result_ref is not None and (not isinstance(result_ref, str) or not result_ref):
                    raise ValueError("process_result_ref_invalid")
                has_tick_state = "scheduled_world_tick" in payload or "next_tick" in payload
                scheduled_world_tick = payload.get("scheduled_world_tick")
                next_tick = payload.get("next_tick")
                if process.next_tick is not None or has_tick_state:
                    if (process.next_tick is None
                            or type(scheduled_world_tick) is not int
                            or scheduled_world_tick != process.next_tick
                            or "next_tick" not in payload
                            or (next_tick is not None
                                and (type(next_tick) is not int or next_tick <= scheduled_world_tick))):
                        raise ValueError("process_tick_schedule_mismatch")
                else:
                    next_tick = None
                    scheduled_world_tick = None
                processes[process_id] = replace(
                    process,
                    next_tick=next_tick,
                    next_step=process.next_step + 1,
                    completed_steps=(*process.completed_steps, ProcessStep(
                        step_index, result_ref, receipt_ref, scheduled_world_tick,
                    )),
                )
            elif operation == "interrupted":
                if process.status != "active":
                    raise ValueError("process_state_invalid")
                step_index = payload.get("step_index")
                reason = payload.get("reason")
                obligations = payload.get("open_obligations")
                if (type(step_index) is not int or step_index != process.next_step
                        or not isinstance(reason, str) or not reason
                        or not isinstance(obligations, list) or len(obligations) > 16
                        or any(not isinstance(ref, str) or not ref for ref in obligations)):
                    raise ValueError("process_interrupted_payload_invalid")
                processes[process_id] = replace(
                    process, status="interrupted", open_obligations=tuple(obligations)
                )
            elif operation == "resumed":
                from_step = payload.get("from_step")
                if process.status != "interrupted" or type(from_step) is not int or from_step != process.next_step:
                    raise ValueError("process_resume_position_invalid")
                processes[process_id] = replace(process, status="active")
            elif operation in {"completed", "failed", "cancelled"}:
                if operation == "completed" and process.status != "active":
                    raise ValueError("process_state_invalid")
                terminal = self._terminal_payload(operation, payload, process)
                processes[process_id] = replace(
                    process,
                    status=operation,
                    terminal_payload=tuple(sorted(terminal.items())),
                )

        return processes

    def create_checkpoint(
        self,
        events: Iterable[GameplayEvent],
        event_types: Mapping[str, str],
    ) -> ProjectionCheckpoint:
        events = list(events)
        processes = self.rebuild(events, event_types)
        position, revisions, event_ids = self._position(events)
        state = {
            "event_types": dict(event_types),
            "processes": TypeAdapter(dict[str, ProcessProjection]).dump_python(processes, mode="json"),
        }
        digest = self._checkpoint_digest(state, revisions, position, event_ids)
        return ProjectionCheckpoint(
            checkpoint_id=f"checkpoint:process.lifecycle:{position}:{digest[:16]}",
            projector_id="gameplay.process.lifecycle",
            projector_version="1",
            projection_schema_version=1,
            source_revision_vector=revisions,
            last_global_sequence=position,
            state=state,
            applied_event_ids=event_ids,
            projection_hash=digest,
        )

    @staticmethod
    def _position(events: Iterable[GameplayEvent], *, checkpoint: ProjectionCheckpoint | None = None):
        position = checkpoint.last_global_sequence if checkpoint else 0
        revisions = dict(checkpoint.source_revision_vector) if checkpoint else {}
        event_ids = list(checkpoint.applied_event_ids) if checkpoint else []
        seen = set(event_ids)
        for event in events:
            if (event.global_sequence <= position or event.event_id in seen
                    or event.stream_revision <= revisions.get(event.stream_id, 0)):
                raise ValueError("process_checkpoint_tail_invalid")
            position = event.global_sequence
            revisions[event.stream_id] = event.stream_revision
            event_ids.append(event.event_id)
            seen.add(event.event_id)
        return position, revisions, event_ids

    @staticmethod
    def _checkpoint_digest(state, revisions, position, event_ids) -> str:
        payload = {
            "state": state,
            "source_revision_vector": revisions,
            "last_global_sequence": position,
            "applied_event_ids": event_ids,
        }
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    def _restore_checkpoint(
        self, checkpoint: ProjectionCheckpoint, event_types: Mapping[str, str],
    ) -> dict[str, ProcessProjection]:
        if (checkpoint.projector_id != "gameplay.process.lifecycle"
                or checkpoint.projector_version != "1" or checkpoint.projection_schema_version != 1
                or any(value is not None for value in (
                    checkpoint.active_patch_set_revision, checkpoint.registry_revision, checkpoint.world_config_revision,
                ))
                or checkpoint.last_global_sequence < 0
                or checkpoint.projection_hash != self._checkpoint_digest(
                    checkpoint.state, checkpoint.source_revision_vector,
                    checkpoint.last_global_sequence, checkpoint.applied_event_ids,
                )):
            raise ValueError("process_checkpoint_invalid")
        if checkpoint.state.get("event_types") != dict(event_types):
            raise ValueError("process_checkpoint_mapping_mismatch")
        try:
            if set(checkpoint.state) != {"event_types", "processes"}:
                raise ValueError("process_checkpoint_invalid")
            adapter = TypeAdapter(dict[str, ProcessProjection])
            processes = adapter.validate_json(json.dumps(checkpoint.state["processes"]), strict=True)
            canonical_processes = adapter.dump_python(processes, mode="json")
            for process_id, source_process in checkpoint.state["processes"].items():
                if "next_tick" not in source_process:
                    canonical_processes[process_id].pop("next_tick", None)
                for step_index, source_step in enumerate(source_process["completed_steps"]):
                    if "scheduled_world_tick" not in source_step:
                        canonical_processes[process_id]["completed_steps"][step_index].pop(
                            "scheduled_world_tick", None,
                        )
            if (canonical_processes != checkpoint.state["processes"]
                    or len(set(checkpoint.applied_event_ids)) != len(checkpoint.applied_event_ids)
                    or any(not event_id for event_id in checkpoint.applied_event_ids)
                    or checkpoint.last_global_sequence < len(checkpoint.applied_event_ids)
                    or any(not stream or type(revision) is not int or revision < 1
                           for stream, revision in checkpoint.source_revision_vector.items())):
                raise ValueError("process_checkpoint_invalid")
            for process_id, process in processes.items():
                has_scheduled_steps = any(
                    step.scheduled_world_tick is not None for step in process.completed_steps
                )
                has_legacy_steps = any(
                    step.scheduled_world_tick is None for step in process.completed_steps
                )
                if (not process_id or process_id != process.process_id or not process.process_def_ref
                        or not process.stream_id or process.stream_id not in checkpoint.source_revision_vector
                        or process.next_step != len(process.completed_steps)
                        or [step.step_index for step in process.completed_steps] != list(range(process.next_step))
                        or (has_scheduled_steps and has_legacy_steps)
                        or (process.next_tick is not None and process.completed_steps and not has_scheduled_steps)
                        or (process.next_tick is not None
                            and (type(process.next_tick) is not int or process.next_tick < 0))
                        or any(not step.receipt_ref or step.result_ref == "" for step in process.completed_steps)
                        or any(step.scheduled_world_tick is not None
                               and (type(step.scheduled_world_tick) is not int
                                    or step.scheduled_world_tick < 0)
                               for step in process.completed_steps)
                        or any(left.scheduled_world_tick is not None
                               and right.scheduled_world_tick is not None
                               and right.scheduled_world_tick <= left.scheduled_world_tick
                               for left, right in zip(process.completed_steps, process.completed_steps[1:]))
                        or (process.next_tick is not None and process.completed_steps
                            and process.completed_steps[-1].scheduled_world_tick is not None
                            and process.next_tick <= process.completed_steps[-1].scheduled_world_tick)
                        or any(not ref for ref in process.open_obligations)
                        or len(process.open_obligations) > 16
                        or len(process.input_revisions) > 32
                        or list(process.input_revisions) != sorted(dict(process.input_revisions).items())
                        or any(not ref or revision < 0 for ref, revision in process.input_revisions)):
                    raise ValueError("process_checkpoint_invalid")
                if process.status in {"completed", "failed", "cancelled"}:
                    terminal = self._terminal_payload(process.status, dict(process.terminal_payload), process)
                    if (len(terminal) != len(process.terminal_payload)
                            or set(terminal) != dict(process.terminal_payload).keys()):
                        raise ValueError("process_checkpoint_invalid")
                    processes[process_id] = replace(process, terminal_payload=tuple(sorted(terminal.items())))
                elif process.terminal_payload:
                    raise ValueError("process_checkpoint_invalid")
        except (ValueError, TypeError, KeyError) as error:
            raise ValueError("process_checkpoint_invalid") from error
        return processes

    @staticmethod
    def _terminal_payload(operation: str, payload: dict, process: ProcessProjection) -> dict:
        if operation == "completed":
            outputs = payload.get("outputs")
            if not isinstance(outputs, list) or len(outputs) > 32 or any(not isinstance(ref, str) or not ref for ref in outputs):
                raise ValueError("process_completed_payload_invalid")
            return {"outputs": tuple(outputs)}
        if operation == "failed":
            step_index = payload.get("step_index")
            reason = payload.get("reason")
            compensations = payload.get("compensations")
            if (type(step_index) is not int or step_index != process.next_step
                    or not isinstance(reason, str) or not reason
                    or not isinstance(compensations, list) or len(compensations) > 16
                    or any(not isinstance(ref, str) or not ref for ref in compensations)):
                raise ValueError("process_failed_payload_invalid")
            return {"step_index": step_index, "reason": reason, "compensations": tuple(compensations)}
        committed_steps = payload.get("committed_steps")
        reason = payload.get("reason")
        expected_steps = list(range(process.next_step))
        if (not isinstance(committed_steps, list)
                or any(type(step) is not int for step in committed_steps)
                or committed_steps != expected_steps
                or not isinstance(reason, str) or not reason):
            raise ValueError("process_cancelled_payload_invalid")
        return {"committed_steps": tuple(committed_steps), "reason": reason}
