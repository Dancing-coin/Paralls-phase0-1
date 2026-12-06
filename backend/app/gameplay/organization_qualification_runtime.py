"""Organization authority for durable, tick-indexed role and faction qualification."""

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import AppendBatchResult, GameplayEvent
from app.gameplay.organization_government_social_platform_runtime import OGS_ORGANIZATION_PRINCIPAL_REF
from app.gameplay.organization_qualification_event_schema import QUALIFICATION_EVENT
from app.gameplay.owner_runtime_base import rejected_result, replay_duplicate
from app.gameplay.settlement_plan import build_atomic_event_batch


class QualificationKey(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    organization_ref: str = Field(pattern=r"^organization:[^\s:@]+(?::[^\s:@]+)*@[^\s:@]+$")
    subject_ref: str = Field(pattern=r"^(character|organization):[^\s]+$")
    selector: str = Field(pattern=r"^(role|faction):[^\s]+$")


class QualificationTerms(QualificationKey):
    qualification_state: Literal["granted", "revoked", "unknown"]
    effective_from_tick: int = Field(strict=True, ge=0)
    effective_to_tick: int | None = Field(default=None, strict=True, ge=0)
    supersedes_event_id: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def valid_interval(self):
        if self.effective_to_tick is not None and self.effective_to_tick <= self.effective_from_tick:
            raise ValueError("organization_qualification_interval_invalid")
        return self


class QualificationCommand(QualificationTerms):
    command_id: str = Field(min_length=1)
    idempotency_key: str = Field(min_length=1)
    expected_revision: int = Field(strict=True, ge=0)


class QualificationRecord(QualificationTerms):
    recorded_at_tick: int = Field(strict=True, ge=0)
    source_stream_id: str = Field(min_length=1)
    source_revision: int = Field(strict=True, ge=1)


@dataclass(frozen=True)
class QualificationView:
    status: Literal["allowed", "denied", "unknown"]
    source_stream_id: str
    source_stream_revision: int
    source_event_id: str | None = None
    validated_stream_revision: int = 0


def qualification_stream(organization_ref: str, subject_ref: str, selector: str) -> str:
    return (f"gameplay:organization:{organization_ref}:qualification:"
            f"{len(subject_ref)}:{subject_ref}:{len(selector)}:{selector}")


def _history(store: GameplayEventStore, key: QualificationKey):
    stream_id = qualification_stream(key.organization_ref, key.subject_ref, key.selector)
    history: list[tuple[GameplayEvent, QualificationRecord]] = []
    try:
        for event in store.read_stream(stream_id):
            record = QualificationRecord.model_validate(event.payload)
            previous_event, previous = history[-1] if history else (None, None)
            if (
                event.event_type != QUALIFICATION_EVENT or event.schema_version != 1
                or event.visibility_policy != "project"
                or event.event_time != record.recorded_at_tick
                or record.recorded_at_tick > record.effective_from_tick
                or event.stream_id != stream_id or record.source_stream_id != stream_id
                or event.stream_revision != len(history) + 1
                or record.source_revision != event.stream_revision
                or any(getattr(record, field) != getattr(key, field) for field in QualificationKey.model_fields)
                or record.supersedes_event_id != (previous_event.event_id if previous_event else None)
                or (previous is not None and (
                    record.effective_from_tick <= previous.effective_from_tick
                    or record.recorded_at_tick < previous.recorded_at_tick
                    or event.global_sequence <= previous_event.global_sequence
                ))
            ):
                return None
            transaction = store.get_transaction(event.transaction_id)
            if transaction is None or transaction.events != [event]:
                return None
            receipt = replay_duplicate(
                store, principal=OGS_ORGANIZATION_PRINCIPAL_REF,
                idempotency_key=transaction.idempotency_record.idempotency_key,
                payload_digest=transaction.idempotency_record.payload_digest,
                error_factory=ValueError, missing_result_code="organization_qualification_receipt_missing",
                expected_event_types=(QUALIFICATION_EVENT,),
                expected_command_id=event.command_id, expected_transaction_id=event.transaction_id,
            )
            if receipt is None:
                return None
            history.append((event, record))
        if store.get_stream_head(stream_id) != len(history):
            return None
    except (ValidationError, ValueError, KeyError):
        return None
    return history


def qualification_at(
    store: GameplayEventStore, *, organization_ref: str, subject_ref: str,
    selector: str, as_of_tick: int, authoritative_tick: int,
) -> QualificationView:
    stream_id = qualification_stream(organization_ref, subject_ref, selector)
    unknown = QualificationView("unknown", stream_id, 0)
    try:
        key = QualificationKey(organization_ref=organization_ref, subject_ref=subject_ref, selector=selector)
    except ValidationError:
        return unknown
    if (
        type(as_of_tick) is not int or as_of_tick < 0
        or type(authoritative_tick) is not int or authoritative_tick < 0
        or as_of_tick > authoritative_tick
    ):
        return unknown
    history = _history(store, key)
    if not history:
        return unknown
    applicable = [(event, record) for event, record in history
                  if record.recorded_at_tick <= as_of_tick and record.effective_from_tick <= as_of_tick]
    if not applicable:
        return QualificationView("unknown", stream_id, 0, validated_stream_revision=len(history))
    event, record = applicable[-1]
    status = {"granted": "allowed", "revoked": "denied", "unknown": "unknown"}[record.qualification_state]
    if record.effective_to_tick is not None and as_of_tick >= record.effective_to_tick:
        status = "denied" if record.qualification_state != "unknown" else "unknown"
    return QualificationView(status, stream_id, event.stream_revision, event.event_id, len(history))


class OrganizationQualificationAuthority:
    def __init__(self, store: GameplayEventStore, *, current_tick: Callable[[], int]):
        self.store = store
        self.current_tick = current_tick

    def record(self, command: QualificationCommand) -> AppendBatchResult:
        digest = "sha256:" + sha256(json.dumps(
            command.model_dump(mode="json"), sort_keys=True, separators=(",", ":"),
        ).encode()).hexdigest()
        try:
            duplicate = replay_duplicate(
                self.store, principal=OGS_ORGANIZATION_PRINCIPAL_REF,
                idempotency_key=command.idempotency_key, payload_digest=digest,
                error_factory=ValueError, missing_result_code="organization_qualification_receipt_missing",
                expected_event_types=(QUALIFICATION_EVENT,), expected_command_id=command.command_id,
                expected_transaction_id=f"transaction:{command.command_id}",
            )
            if duplicate is not None:
                return duplicate
            key = QualificationKey(**{field: getattr(command, field) for field in QualificationKey.model_fields})
            history = _history(self.store, key)
            if history is None:
                raise ValueError("organization_qualification_history_unavailable")
            if len(history) != command.expected_revision:
                raise ValueError("organization_qualification_revision_conflict")
            tick = self.current_tick()
            if type(tick) is not int or tick < 0:
                raise ValueError("organization_qualification_clock_invalid")
            if command.effective_from_tick < tick:
                raise ValueError("organization_qualification_backdated")
            previous_event, previous = history[-1] if history else (None, None)
            if (
                command.supersedes_event_id != (previous_event.event_id if previous_event else None)
                or (previous is not None and (
                    command.effective_from_tick <= previous.effective_from_tick
                    or tick < previous.recorded_at_tick
                ))
            ):
                raise ValueError("organization_qualification_successor_invalid")
            stream_id = qualification_stream(key.organization_ref, key.subject_ref, key.selector)
            terms = command.model_dump(exclude={"command_id", "idempotency_key", "expected_revision"})
            record = QualificationRecord(**terms, recorded_at_tick=tick,
                source_stream_id=stream_id, source_revision=command.expected_revision + 1)
            batch = build_atomic_event_batch(
                command_id=command.command_id, principal_ref=OGS_ORGANIZATION_PRINCIPAL_REF,
                stream_id=stream_id, expected_revision=command.expected_revision,
                event_specs=[(QUALIFICATION_EVENT, record.model_dump(mode="json"))],
                idempotency_key=command.idempotency_key, causation_id=command.command_id,
                correlation_id=command.command_id,
            )
            batch.events[0].event_time = tick
            batch.idempotency_record.payload_digest = digest
            batch.result_digest = digest
            return self.store.append_batch(batch)
        except ValueError as error:
            return rejected_result(command_id=command.command_id, error_code=str(error),
                stage="organization_qualification", transaction_prefix="transaction")
