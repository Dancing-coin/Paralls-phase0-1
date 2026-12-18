"""Pure transition decisions for registered Machine state graphs."""

from __future__ import annotations

from hashlib import sha256
import json
from dataclasses import dataclass
from typing import Iterable, Literal, Mapping

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import (
    AppendBatchResult,
    AtomicEventBatch,
    GameplayFailure,
    GameplayEvent,
    IdempotencyRecord,
    ProjectionCheckpoint,
    ReplayResult,
)
from app.gameplay.owner_runtime_base import rejected_result, replay_duplicate


ConditionResult = Literal["true", "false", "unknown"]
UnknownReason = Literal["condition_unknown", "input_missing", "input_stale"]


class MachineRuntimeError(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class MachineDecision:
    outcome: Literal["transitioned", "unchanged", "pending", "locked"]
    next_state: str
    event_type: str | None = None
    event_schema_version: int | None = None
    event_payload: Mapping[str, object] | None = None


@dataclass(frozen=True)
class MachineCommitOutcome:
    decision: MachineDecision | None
    append_result: AppendBatchResult | None


def evaluate_machine_transition(
    *,
    fact_type_ref: str,
    machine: Mapping[str, object],
    current_state: str,
    target_state: str,
    condition_ref: str,
    condition_revision: int,
    condition_result: ConditionResult,
    unknown_reason: UnknownReason = "condition_unknown",
    evidence_refs: tuple[str, ...] = (),
) -> MachineDecision:
    states = machine["states"]
    terminal_states = machine["terminal_states"]
    reentrant_terminal_states = machine.get("reentrant_terminal_states", ())
    transitions = machine["transitions"]

    if current_state not in states or target_state not in states:
        raise MachineRuntimeError("machine_state_unknown")
    if (
        not fact_type_ref
        or not condition_ref
        or type(condition_revision) is not int
        or condition_revision < 1
        or condition_result not in ("true", "false", "unknown")
        or unknown_reason not in ("condition_unknown", "input_missing", "input_stale")
        or len(evidence_refs) > 16
        or any(not reference for reference in evidence_refs)
    ):
        raise MachineRuntimeError("machine_input_invalid")

    if current_state in terminal_states and current_state not in reentrant_terminal_states:
        return MachineDecision(
            outcome="locked",
            next_state=current_state,
            event_type="gameplay.machine.locked",
            event_schema_version=1,
            event_payload={
                "fact_type": fact_type_ref,
                "state": current_state,
                "reason_code": "terminal",
            },
        )

    if (current_state, target_state) not in transitions:
        raise MachineRuntimeError("machine_transition_undeclared")

    if condition_result == "false":
        return MachineDecision("unchanged", current_state)
    if condition_result == "unknown":
        return MachineDecision(
            outcome="pending",
            next_state=current_state,
            event_type="gameplay.machine.pending",
            event_schema_version=1,
            event_payload={
                "fact_type": fact_type_ref,
                "target_state": target_state,
                "reason_code": unknown_reason,
            },
        )

    return MachineDecision(
        outcome="transitioned",
        next_state=target_state,
        event_type="gameplay.machine.transitioned",
        event_schema_version=2,
        event_payload={
            "fact_type": fact_type_ref,
            "from_state": current_state,
            "to_state": target_state,
            "condition_ref": condition_ref,
            "condition_revision": condition_revision,
            "evidence_refs": list(evidence_refs),
        },
    )


def commit_machine_transition(
    store: GameplayEventStore,
    *,
    fact_type_ref: str,
    stream_id: str,
    machine: Mapping[str, object],
    current_state: str,
    target_state: str,
    condition_ref: str,
    condition_revision: int,
    condition_result: ConditionResult,
    authoritative_tick: int,
    expected_stream_revision: int,
    source_revision_vector: Mapping[str, int],
    principal_ref: str,
    visibility_policy: str,
    command_id: str,
    causation_id: str,
    correlation_id: str,
    evidence_refs: tuple[str, ...] = (),
    unknown_reason: UnknownReason = "condition_unknown",
) -> MachineCommitOutcome:
    if (
        not fact_type_ref or not stream_id or not principal_ref or not visibility_policy
        or not command_id or not causation_id or not correlation_id
        or type(authoritative_tick) is not int or authoritative_tick < 0
        or type(expected_stream_revision) is not int or expected_stream_revision < 0
        or any(
            not isinstance(source_stream, str) or not source_stream
            or type(revision) is not int or revision < 0
            for source_stream, revision in source_revision_vector.items()
        )
    ):
        raise MachineRuntimeError("machine_commit_input_invalid")

    decision = evaluate_machine_transition(
        fact_type_ref=fact_type_ref,
        machine=machine,
        current_state=current_state,
        target_state=target_state,
        condition_ref=condition_ref,
        condition_revision=condition_revision,
        condition_result=condition_result,
        unknown_reason=unknown_reason,
        evidence_refs=evidence_refs,
    )
    if decision.outcome == "unchanged":
        return MachineCommitOutcome(decision=decision, append_result=None)

    payload_identity = {
        "fact_type_ref": fact_type_ref,
        "stream_id": stream_id,
        "principal_ref": principal_ref,
        "visibility_policy": visibility_policy,
        "authoritative_tick": authoritative_tick,
        "expected_stream_revision": expected_stream_revision,
        "source_revision_vector": dict(sorted(source_revision_vector.items())),
        "decision": {
            "event_type": decision.event_type,
            "schema_version": decision.event_schema_version,
            "payload": decision.event_payload,
        },
    }
    canonical_identity = json.dumps(
        payload_identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    )
    payload_digest = "sha256:" + sha256(canonical_identity.encode("utf-8")).hexdigest()
    input_digest = sha256(json.dumps(
        {
            "fact_type_ref": fact_type_ref,
            "authoritative_tick": authoritative_tick,
            "condition_ref": condition_ref,
            "condition_revision": condition_revision,
            "source_revision_vector": dict(sorted(source_revision_vector.items())),
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")).hexdigest()
    idempotency_key = f"machine:{input_digest}"
    duplicate = replay_duplicate(
        store,
        principal=principal_ref,
        idempotency_key=idempotency_key,
        payload_digest=payload_digest,
        error_factory=MachineRuntimeError,
        missing_result_code="machine_replay_result_missing",
        expected_event_types=(decision.event_type,),
    )
    if duplicate is not None:
        return MachineCommitOutcome(decision=decision, append_result=duplicate)

    for source_stream, expected_revision in source_revision_vector.items():
        actual_revision = store.get_stream_head(source_stream)
        if actual_revision != expected_revision:
            append_result = rejected_result(
                command_id=command_id,
                error_code="machine_source_revision_stale",
                stage="machine_commit",
                transaction_prefix="transaction",
            )
            return MachineCommitOutcome(
                decision=None,
                append_result=append_result.model_copy(update={
                    "failure": GameplayFailure(
                        error_code="machine_source_revision_stale",
                        message="machine_source_revision_stale",
                        failed_stage="machine_commit",
                        expected_revision=expected_revision,
                        actual_revision=actual_revision,
                        stream_id=source_stream,
                        retriable=True,
                    ),
                }),
            )

    event = GameplayEvent(
        event_id=f"event:{command_id}:1",
        event_type=decision.event_type,
        schema_version=decision.event_schema_version,
        stream_id=stream_id,
        stream_revision=0,
        global_sequence=0,
        transaction_id=f"transaction:{command_id}",
        command_id=command_id,
        causation_id=causation_id,
        correlation_id=correlation_id,
        visibility_policy=visibility_policy,
        event_time=authoritative_tick,
        payload=dict(decision.event_payload or {}),
    )
    batch = AtomicEventBatch(
        transaction_id=f"transaction:{command_id}",
        command_id=command_id,
        expected_stream_revisions={stream_id: expected_stream_revision},
        read_stream_revisions=dict(source_revision_vector),
        pinned_revisions=dict(source_revision_vector),
        events=[event],
        idempotency_record=IdempotencyRecord(
            principal_ref=principal_ref,
            idempotency_key=idempotency_key,
            payload_digest=payload_digest,
        ),
        result_digest=payload_digest,
    )
    return MachineCommitOutcome(
        decision=decision,
        append_result=store.append_batch(batch),
    )


def replay_machine_events(
    events: Iterable[GameplayEvent],
    *,
    machines: Mapping[str, Mapping[str, object]],
    initial_states: Mapping[str, str],
) -> dict[str, str]:
    """Fold generic Machine events from caller-supplied authoritative initial states."""
    if set(machines) != set(initial_states):
        raise MachineRuntimeError("machine_replay_definitions_invalid")

    states = {fact_type: initial_states[fact_type] for fact_type in sorted(machines)}
    for fact_type, machine in machines.items():
        if states[fact_type] not in machine["states"]:
            raise MachineRuntimeError("machine_replay_initial_state_invalid")

    event_types = {
        "gameplay.machine.transitioned",
        "gameplay.machine.pending",
        "gameplay.machine.locked",
    }
    for event in sorted(events, key=lambda item: (item.global_sequence, item.event_id)):
        if event.event_type not in event_types:
            continue

        payload = event.payload
        fact_type = payload.get("fact_type")
        if not isinstance(fact_type, str) or fact_type not in machines:
            raise MachineRuntimeError("machine_replay_fact_type_invalid")
        machine = machines[fact_type]
        current_state = states[fact_type]
        transitions = machine["transitions"]
        terminal_states = machine["terminal_states"]
        reentrant_terminal_states = machine.get("reentrant_terminal_states", ())

        if event.event_type == "gameplay.machine.transitioned":
            if event.schema_version != 2:
                raise MachineRuntimeError("machine_replay_schema_version_unsupported")
            from_state = payload.get("from_state")
            to_state = payload.get("to_state")
            condition_ref = payload.get("condition_ref")
            condition_revision = payload.get("condition_revision")
            evidence_refs = payload.get("evidence_refs")
            if (
                set(payload) != {
                    "fact_type", "from_state", "to_state", "condition_ref",
                    "condition_revision", "evidence_refs",
                }
                or to_state not in machine["states"]
                or (from_state, to_state) not in transitions
                or from_state in terminal_states and from_state not in reentrant_terminal_states
                or not isinstance(condition_ref, str)
                or not condition_ref
                or type(condition_revision) is not int
                or condition_revision < 1
                or not isinstance(evidence_refs, list)
                or len(evidence_refs) > 16
                or any(not isinstance(reference, str) or not reference for reference in evidence_refs)
            ):
                raise MachineRuntimeError("machine_replay_transition_invalid")
            if from_state != current_state:
                raise MachineRuntimeError("machine_replay_state_mismatch")
            states[fact_type] = to_state
        elif event.event_type == "gameplay.machine.pending":
            target_state = payload.get("target_state")
            reason_code = payload.get("reason_code")
            if (
                event.schema_version != 1
                or set(payload) != {"fact_type", "target_state", "reason_code"}
                or target_state not in machine["states"]
                or (current_state, target_state) not in transitions
                or not isinstance(reason_code, str)
                or reason_code not in {"condition_unknown", "input_missing", "input_stale"}
            ):
                raise MachineRuntimeError("machine_replay_pending_invalid")
        else:
            state = payload.get("state")
            reason_code = payload.get("reason_code")
            if (
                event.schema_version != 1
                or set(payload) != {"fact_type", "state", "reason_code"}
                or state != current_state
                or not isinstance(reason_code, str)
                or reason_code not in {"terminal", "no_transition", "policy_blocked"}
            ):
                raise MachineRuntimeError("machine_replay_locked_invalid")

    return states


class MachineStateProjector:
    """Build a checkpointed generic Machine projection from caller-owned bindings."""

    PROJECTOR_ID = "gameplay.machine.state"
    PROJECTOR_VERSION = "1"
    PROJECTION_SCHEMA_VERSION = 1
    _MACHINE_EVENT_TYPES = frozenset({
        "gameplay.machine.transitioned",
        "gameplay.machine.pending",
        "gameplay.machine.locked",
    })

    def __init__(
        self,
        *,
        machines: Mapping[str, Mapping[str, object]],
        initial_states: Mapping[str, str],
        stream_ids: Mapping[str, str],
    ) -> None:
        if set(machines) != set(initial_states) or set(machines) != set(stream_ids):
            raise MachineRuntimeError("machine_projection_definition_invalid")
        if (not machines or any(not fact_type for fact_type in machines)
                or any(not isinstance(stream_id, str) or not stream_id for stream_id in stream_ids.values())
                or len(set(stream_ids.values())) != len(stream_ids)):
            raise MachineRuntimeError("machine_projection_definition_invalid")
        for fact_type, machine in machines.items():
            if not isinstance(machine, Mapping):
                raise MachineRuntimeError("machine_projection_definition_invalid")
            states = machine.get("states")
            if (not isinstance(states, (tuple, list))
                    or not isinstance(initial_states[fact_type], str)
                    or initial_states[fact_type] not in states):
                raise MachineRuntimeError("machine_projection_definition_invalid")

        self.machines = {
            fact_type: self._plain_json_value(machine)
            for fact_type, machine in machines.items()
        }
        self.initial_states = dict(initial_states)
        self.stream_ids = dict(stream_ids)
        self._fact_types_by_stream = {stream_id: fact_type for fact_type, stream_id in stream_ids.items()}
        try:
            self._contract_digest = self._hash({
                "machines": self.machines,
                "initial_states": self.initial_states,
                "stream_ids": self.stream_ids,
            })
        except (TypeError, ValueError) as error:
            raise MachineRuntimeError("machine_projection_definition_invalid") from error

    def full_replay(self, events: Iterable[GameplayEvent]) -> ReplayResult:
        return self._replay(
            events,
            initial_states=self.initial_states,
            initial_vector={},
            applied_event_ids=[],
            last_global_sequence=0,
        )

    def create_checkpoint(self, events: Iterable[GameplayEvent]) -> ProjectionCheckpoint:
        result = self.full_replay(events)
        if not result.succeeded:
            code = result.failure.error_code if result.failure is not None else "machine_replay_failed"
            raise MachineRuntimeError(code)
        checkpoint_payload = {
            "state": result.state,
            "source_revision_vector": result.source_revision_vector,
            "last_global_sequence": result.last_global_sequence,
            "applied_event_ids": result.applied_event_ids,
        }
        digest = self._hash(checkpoint_payload)
        return ProjectionCheckpoint(
            checkpoint_id=f"checkpoint:{self.PROJECTOR_ID}:{result.last_global_sequence}:{digest[:16]}",
            projector_id=self.PROJECTOR_ID,
            projector_version=self.PROJECTOR_VERSION,
            projection_schema_version=self.PROJECTION_SCHEMA_VERSION,
            source_revision_vector=result.source_revision_vector,
            last_global_sequence=result.last_global_sequence,
            state=result.state,
            applied_event_ids=result.applied_event_ids,
            projection_hash=digest,
        )

    def select_compatible_checkpoint(
        self,
        checkpoints: Iterable[ProjectionCheckpoint],
        history: Iterable[GameplayEvent],
    ) -> ProjectionCheckpoint | None:
        events = list(history)
        candidates = sorted(
            checkpoints,
            key=lambda checkpoint: (checkpoint.last_global_sequence, checkpoint.checkpoint_id),
            reverse=True,
        )
        for checkpoint in candidates:
            if not self._checkpoint_valid(checkpoint):
                continue
            prefix = [
                event for event in events
                if event.stream_id in self._fact_types_by_stream
                and event.global_sequence <= checkpoint.last_global_sequence
            ]
            replayed = self.full_replay(prefix)
            if (replayed.succeeded
                    and replayed.state == checkpoint.state
                    and replayed.source_revision_vector == checkpoint.source_revision_vector
                    and replayed.last_global_sequence == checkpoint.last_global_sequence
                    and replayed.applied_event_ids == checkpoint.applied_event_ids
                    and replayed.projection_hash == checkpoint.projection_hash):
                return checkpoint.model_copy(deep=True)
        return None

    def checkpoint_plus_tail_replay(
        self,
        checkpoint: ProjectionCheckpoint,
        tail_events: Iterable[GameplayEvent],
    ) -> ReplayResult:
        if not self._checkpoint_valid(checkpoint):
            return self._failed(
                "machine_checkpoint_incompatible",
                "checkpoint does not match the Machine projection contract",
                "checkpoint_validation",
            )
        return self._replay(
            tail_events,
            initial_states=checkpoint.state["states"],
            initial_vector=checkpoint.source_revision_vector,
            applied_event_ids=checkpoint.applied_event_ids,
            last_global_sequence=checkpoint.last_global_sequence,
        )

    def _replay(
        self,
        events: Iterable[GameplayEvent],
        *,
        initial_states: Mapping[str, str],
        initial_vector: Mapping[str, int],
        applied_event_ids: Iterable[str],
        last_global_sequence: int,
    ) -> ReplayResult:
        scoped = sorted(
            (event for event in events if event.stream_id in self._fact_types_by_stream),
            key=lambda event: event.global_sequence,
        )
        revisions = dict(initial_vector)
        applied_ids = list(applied_event_ids)
        seen_ids = set(applied_ids)
        position = last_global_sequence
        machine_events: list[GameplayEvent] = []

        for event in scoped:
            if event.global_sequence <= position or event.event_id in seen_ids:
                return self._failed(
                    "machine_checkpoint_tail_invalid",
                    "tail sequence or event identity is not strictly increasing",
                    "checkpoint_tail",
                )
            expected_revision = revisions.get(event.stream_id, 0) + 1
            if event.stream_revision != expected_revision:
                return self._failed(
                    "machine_checkpoint_tail_invalid",
                    "source stream revision is not contiguous",
                    "checkpoint_tail",
                )
            if (event.event_type.startswith("gameplay.machine.")
                    and event.event_type not in self._MACHINE_EVENT_TYPES):
                return self._failed(
                    "machine_replay_event_unsupported",
                    "Machine event type is not supported by this projector",
                    "machine_replay",
                )
            if event.event_type in self._MACHINE_EVENT_TYPES:
                expected_fact_type = self._fact_types_by_stream[event.stream_id]
                if event.payload.get("fact_type") != expected_fact_type:
                    return self._failed(
                        "machine_replay_fact_type_invalid",
                        "Machine event FactType does not match its caller-bound stream",
                        "machine_replay",
                    )
                machine_events.append(event)
            revisions[event.stream_id] = event.stream_revision
            applied_ids.append(event.event_id)
            seen_ids.add(event.event_id)
            position = event.global_sequence

        try:
            states = replay_machine_events(
                machine_events,
                machines=self.machines,
                initial_states=initial_states,
            )
        except MachineRuntimeError as error:
            return self._failed(error.code, "Machine event history is invalid", "machine_replay")

        state = {"contract_digest": self._contract_digest, "states": states}
        projection_hash = self._hash({
            "state": state,
            "source_revision_vector": revisions,
            "last_global_sequence": position,
            "applied_event_ids": applied_ids,
        })
        return ReplayResult(
            succeeded=True,
            projector_id=self.PROJECTOR_ID,
            projector_version=self.PROJECTOR_VERSION,
            projection_hash=projection_hash,
            state=state,
            source_revision_vector=revisions,
            last_global_sequence=position,
            applied_event_ids=applied_ids,
            applied_event_count=len(applied_ids),
        )

    def _checkpoint_valid(self, checkpoint: ProjectionCheckpoint) -> bool:
        if (checkpoint.projector_id != self.PROJECTOR_ID
                or checkpoint.projector_version != self.PROJECTOR_VERSION
                or checkpoint.projection_schema_version != self.PROJECTION_SCHEMA_VERSION
                or any(value is not None for value in (
                    checkpoint.active_patch_set_revision,
                    checkpoint.registry_revision,
                    checkpoint.world_config_revision,
                ))
                or checkpoint.last_global_sequence < 0
                or set(checkpoint.state) != {"contract_digest", "states"}
                or checkpoint.state.get("contract_digest") != self._contract_digest):
            return False
        states = checkpoint.state.get("states")
        if (not isinstance(states, dict)
                or set(states) != set(self.machines)
                or any(state not in self.machines[fact_type]["states"] for fact_type, state in states.items())
                or any(stream not in self._fact_types_by_stream
                       or type(revision) is not int or revision < 1
                       for stream, revision in checkpoint.source_revision_vector.items())
                or len(set(checkpoint.applied_event_ids)) != len(checkpoint.applied_event_ids)
                or any(not event_id for event_id in checkpoint.applied_event_ids)
                or sum(checkpoint.source_revision_vector.values()) != len(checkpoint.applied_event_ids)
                or checkpoint.last_global_sequence < len(checkpoint.applied_event_ids)):
            return False
        try:
            return checkpoint.projection_hash == self._hash({
                "state": checkpoint.state,
                "source_revision_vector": checkpoint.source_revision_vector,
                "last_global_sequence": checkpoint.last_global_sequence,
                "applied_event_ids": checkpoint.applied_event_ids,
            })
        except (TypeError, ValueError):
            return False

    @classmethod
    def _plain_json_value(cls, value: object) -> object:
        if isinstance(value, Mapping):
            return {key: cls._plain_json_value(item) for key, item in value.items()}
        if isinstance(value, tuple):
            return tuple(cls._plain_json_value(item) for item in value)
        if isinstance(value, list):
            return [cls._plain_json_value(item) for item in value]
        return value

    @staticmethod
    def _hash(payload: Mapping[str, object]) -> str:
        encoded = json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
        return "sha256:" + sha256(encoded.encode("utf-8")).hexdigest()

    def _failed(self, error_code: str, message: str, failed_stage: str) -> ReplayResult:
        return ReplayResult(
            succeeded=False,
            projector_id=self.PROJECTOR_ID,
            projector_version=self.PROJECTOR_VERSION,
            failure=GameplayFailure(
                error_code=error_code,
                message=message,
                failed_stage=failed_stage,
            ),
        )
