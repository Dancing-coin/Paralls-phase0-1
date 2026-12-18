"""Organization authority for durable, tick-indexed role and faction qualification."""

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import AppendBatchResult, GameplayEvent, GameplayOutboxEntry, ProjectionCheckpoint
from app.gameplay.organization_government_social_platform_runtime import OGS_ORGANIZATION_PRINCIPAL_REF
from app.gameplay.organization_qualification_event_schema import (
    QUALIFICATION_CUTOVER_EVENT,
    QUALIFICATION_EVENT,
    QUALIFICATION_LEGACY_EVENT,
)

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


QUALIFICATION_PROJECTOR_ID = "organization-qualification"
QUALIFICATION_PROJECTOR_VERSION = "2"
QUALIFICATION_PROJECTION_SCHEMA_VERSION = 1
_QUALIFICATION_EVENT_TYPES = frozenset({
    QUALIFICATION_LEGACY_EVENT,
    QUALIFICATION_CUTOVER_EVENT,
    QUALIFICATION_EVENT,
})


class _QualificationCheckpointStoreView:
    def __init__(self, store: GameplayEventStore, events: list[GameplayEvent]):
        self._store = store
        self._events = events
        self._events_by_stream: dict[str, list[GameplayEvent]] = {}
        for event in events:
            self._events_by_stream.setdefault(event.stream_id, []).append(event)

    def read_stream(self, stream_id: str, *, from_revision: int = 1,
                    to_revision: int | None = None, limit: int | None = None,
                    event_type: str | None = None) -> list[GameplayEvent]:
        events = self._events_by_stream.get(stream_id, [])
        start = max(0, from_revision - 1)
        end = to_revision if to_revision is not None else len(events)
        selected = events[start:end]
        if event_type is not None:
            selected = [event for event in selected if event.event_type == event_type]
        if limit is not None:
            selected = selected[:limit]
        return [event.model_copy(deep=True) for event in selected]

    def get_stream_head(self, stream_id: str) -> int:
        return len(self._events_by_stream.get(stream_id, []))

    def get_transaction(self, transaction_id: str):
        return self._store.get_transaction(transaction_id)

    def get_event(self, event_id: str) -> GameplayEvent:
        return self._store.get_event(event_id)

    def get_idempotency_record(self, principal_ref: str, idempotency_key: str):
        return self._store.get_idempotency_record(principal_ref, idempotency_key)

    def get_by_idempotency(self, principal_ref: str, idempotency_key: str):
        return self._store.get_by_idempotency(principal_ref, idempotency_key)


def _qualification_checkpoint_hash(
    state: dict[str, object], source_revision_vector: dict[str, int],
    last_global_sequence: int, applied_event_ids: list[str],
) -> str:
    encoded = json.dumps({
        "state": state,
        "source_revision_vector": source_revision_vector,
        "last_global_sequence": last_global_sequence,
        "applied_event_ids": applied_event_ids,
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(encoded).hexdigest()


def _qualification_event_for_org(event: GameplayEvent, organization_ref: str) -> bool:
    return (event.event_type in _QUALIFICATION_EVENT_TYPES
            and event.payload.get("organization_ref") == organization_ref)


def _qualification_revision_vector(events: list[GameplayEvent]) -> dict[str, int]:
    vector: dict[str, int] = {}
    for event in events:
        if event.stream_revision != vector.get(event.stream_id, 0) + 1:
            raise ValueError("organization_qualification_checkpoint_revision_gap")
        vector[event.stream_id] = event.stream_revision
    return vector


def _qualification_keys(events: list[GameplayEvent], organization_ref: str) -> list[QualificationKey] | None:
    keys: dict[tuple[str, str], QualificationKey] = {}
    for event in events:
        if not _qualification_event_for_org(event, organization_ref):
            continue
        try:
            key = QualificationKey(
                organization_ref=organization_ref,
                subject_ref=event.payload["subject_ref"],
                selector=event.payload["selector"],
            )
        except (KeyError, TypeError, ValidationError):
            return None
        keys[(key.subject_ref, key.selector)] = key
    return list(keys.values())


def _qualification_histories_valid(
    store: GameplayEventStore, organization_ref: str, events: list[GameplayEvent],
) -> bool:
    view = _QualificationCheckpointStoreView(store, events)
    if _collection_history(view, organization_ref) is None:
        return False
    keys = _qualification_keys(events, organization_ref)
    return keys is not None and all(_history(view, key) is not None for key in keys)


def _qualification_checkpoint_state(
    organization_ref: str, events: list[GameplayEvent],
) -> dict[str, object]:
    by_key: dict[str, dict[str, object]] = {}
    for event in events:
        key = json.dumps(
            [event.payload["subject_ref"], event.payload["selector"]],
            ensure_ascii=False, separators=(",", ":"),
        )
        entry = by_key.setdefault(key, {"records": [], "cutover_marker": None})
        value = event.model_dump(mode="json")
        if event.event_type == QUALIFICATION_CUTOVER_EVENT:
            if entry["cutover_marker"] is not None:
                raise ValueError("organization_qualification_checkpoint_duplicate_cutover")
            entry["cutover_marker"] = value
        else:
            records = entry["records"]
            assert isinstance(records, list)
            records.append(value)
    return {"organization_ref": organization_ref, "by_key": by_key}


def _qualification_checkpoint_state_events(
    state: dict[str, object], organization_ref: str,
) -> list[GameplayEvent] | None:
    if set(state) != {"organization_ref", "by_key"} or state.get("organization_ref") != organization_ref:
        return None
    by_key = state.get("by_key")
    if not isinstance(by_key, dict):
        return None
    events: list[GameplayEvent] = []
    for key_text, entry in by_key.items():
        try:
            key_values = json.loads(key_text)
            if (not isinstance(key_values, list) or len(key_values) != 2
                    or not all(isinstance(value, str) for value in key_values)
                    or not isinstance(entry, dict)
                    or set(entry) != {"records", "cutover_marker"}
                    or not isinstance(entry["records"], list)):
                return None
            key = QualificationKey(
                organization_ref=organization_ref,
                subject_ref=key_values[0], selector=key_values[1],
            )
            values = list(entry["records"])
            if entry["cutover_marker"] is not None:
                values.append(entry["cutover_marker"])
            for value in values:
                event = GameplayEvent.model_validate(value)
                if (event.payload.get("subject_ref") != key.subject_ref
                        or event.payload.get("selector") != key.selector
                        or not _qualification_event_for_org(event, organization_ref)):
                    return None
                events.append(event)
        except (TypeError, ValueError, ValidationError):
            return None
    events.sort(key=lambda event: event.global_sequence)
    return events


def create_qualification_checkpoint(
    store: GameplayEventStore, organization_ref: str,
) -> ProjectionCheckpoint:
    try:
        QualificationKey(
            organization_ref=organization_ref,
            subject_ref="character:checkpoint",
            selector="role:checkpoint",
        )
    except ValidationError as error:
        raise ValueError("organization_qualification_checkpoint_scope_invalid") from error

    events = [event for event in store.read_events()
              if _qualification_event_for_org(event, organization_ref)]
    if not _qualification_histories_valid(store, organization_ref, events):
        raise ValueError("organization_qualification_checkpoint_history_invalid")
    revision_vector = _qualification_revision_vector(events)
    collection_stream = qualification_collection_stream(organization_ref)
    revision_vector.setdefault(collection_stream, 0)
    source_streams = set(revision_vector)
    if any(store.get_stream_head(stream_id) != revision_vector.get(stream_id, 0)
           for stream_id in source_streams):
        raise ValueError("organization_qualification_checkpoint_source_stale")

    last_global_sequence = events[-1].global_sequence if events else 0
    state = _qualification_checkpoint_state(organization_ref, events)
    event_ids = [event.event_id for event in events]
    projection_hash = _qualification_checkpoint_hash(
        state, revision_vector, last_global_sequence, event_ids,
    )
    scope_id = qualification_collection_scope_id(organization_ref)
    checkpoint_id = (
        f"checkpoint:{QUALIFICATION_PROJECTOR_ID}:{scope_id}:"
        f"{last_global_sequence}:{projection_hash[:16]}"
    )
    return ProjectionCheckpoint(
        checkpoint_id=checkpoint_id,
        projector_id=QUALIFICATION_PROJECTOR_ID,
        projector_version=QUALIFICATION_PROJECTOR_VERSION,
        projection_schema_version=QUALIFICATION_PROJECTION_SCHEMA_VERSION,
        source_revision_vector=revision_vector,
        last_global_sequence=last_global_sequence,
        state=state,
        applied_event_ids=event_ids,
        projection_hash=projection_hash,
    )


def _qualification_checkpoint_events(
    store: GameplayEventStore, checkpoint: ProjectionCheckpoint, organization_ref: str,
) -> list[GameplayEvent] | None:
    scope_id = qualification_collection_scope_id(organization_ref)
    if (checkpoint.projector_id != QUALIFICATION_PROJECTOR_ID
            or checkpoint.projector_version != QUALIFICATION_PROJECTOR_VERSION
            or checkpoint.projection_schema_version != QUALIFICATION_PROJECTION_SCHEMA_VERSION
            or checkpoint.active_patch_set_revision is not None
            or checkpoint.registry_revision is not None
            or checkpoint.world_config_revision is not None
            or not checkpoint.checkpoint_id.startswith(
                f"checkpoint:{QUALIFICATION_PROJECTOR_ID}:{scope_id}:"
            )
            or checkpoint.state.get("organization_ref") != organization_ref):
        return None
    try:
        expected_hash = _qualification_checkpoint_hash(
            checkpoint.state,
            checkpoint.source_revision_vector,
            checkpoint.last_global_sequence,
            checkpoint.applied_event_ids,
        )
    except (TypeError, ValueError, ValidationError):
        return None
    events = _qualification_checkpoint_state_events(checkpoint.state, organization_ref)
    if events is None:
        return None
    if (checkpoint.projection_hash != expected_hash
            or len(set(checkpoint.applied_event_ids)) != len(checkpoint.applied_event_ids)
            or [event.event_id for event in events] != checkpoint.applied_event_ids
            or any(not _qualification_event_for_org(event, organization_ref) for event in events)
            or any(left.global_sequence >= right.global_sequence
                   for left, right in zip(events, events[1:]))
            or (events[-1].global_sequence if events else 0) != checkpoint.last_global_sequence):
        return None
    try:
        revision_vector = _qualification_revision_vector(events)
        revision_vector.setdefault(qualification_collection_stream(organization_ref), 0)
        if revision_vector != checkpoint.source_revision_vector:
            return None
        if any(store.get_event(event.event_id) != event for event in events):
            return None
    except (KeyError, ValueError):
        return None

    tail = [event for event in store.read_events(global_sequence_after=checkpoint.last_global_sequence)
            if _qualification_event_for_org(event, organization_ref)]
    if any(event.global_sequence <= checkpoint.last_global_sequence for event in tail):
        return None
    combined = events + tail
    try:
        revision_vector = _qualification_revision_vector(combined)
    except ValueError:
        return None
    revision_vector.setdefault(qualification_collection_stream(organization_ref), 0)
    expected_streams = set(checkpoint.source_revision_vector)
    if any(store.get_stream_head(stream_id) != revision_vector.get(stream_id, 0)
           for stream_id in expected_streams | set(revision_vector)):
        return None
    if not _qualification_histories_valid(store, organization_ref, combined):
        return None
    return combined


def _qualification_checkpoint_for_read(
    store: GameplayEventStore, organization_ref: str,
) -> tuple[bool, list[GameplayEvent] | None]:
    scope_id = qualification_collection_scope_id(organization_ref)
    checkpoint_prefix = f"checkpoint:{QUALIFICATION_PROJECTOR_ID}:{scope_id}:"
    candidates = [checkpoint for checkpoint in store.list_projection_checkpoints(
        projector_id=QUALIFICATION_PROJECTOR_ID,
    ) if (checkpoint.checkpoint_id.startswith(checkpoint_prefix)
          or checkpoint.state.get("organization_ref") == organization_ref)]
    if not candidates:
        return False, None
    candidates.sort(key=lambda checkpoint: (
        checkpoint.last_global_sequence, checkpoint.checkpoint_id,
    ), reverse=True)
    return True, _qualification_checkpoint_events(store, candidates[0], organization_ref)


def qualification_stream(organization_ref: str, subject_ref: str, selector: str) -> str:
    return (f"gameplay:organization:{organization_ref}:qualification:"
            f"{len(subject_ref)}:{subject_ref}:{len(selector)}:{selector}")


def qualification_collection_scope_id(organization_ref: str) -> str:
    digest_input = b"paralls:organization-qualification:scope:v1\0" + organization_ref.encode("utf-8")
    return "org-" + sha256(digest_input).hexdigest()


def qualification_collection_stream(organization_ref: str) -> str:
    return f"fact:organization:{qualification_collection_scope_id(organization_ref)}:membership_qualification"


def _record_from_legacy(event: GameplayEvent, key: QualificationKey) -> QualificationRecord | None:
    try:
        record = QualificationRecord.model_validate(event.payload)
    except ValidationError:
        return None
    if (
        event.event_type != QUALIFICATION_LEGACY_EVENT or event.schema_version != 1
        or event.visibility_policy != "project" or event.event_time != record.recorded_at_tick
        or record.recorded_at_tick > record.effective_from_tick
        or event.stream_id != qualification_stream(record.organization_ref, record.subject_ref, record.selector)
        or record.source_stream_id != event.stream_id
        or record.source_revision != event.stream_revision
        or any(getattr(record, field) != getattr(key, field) for field in QualificationKey.model_fields)
    ):
        return None
    return record


def _receipt_valid(store: GameplayEventStore, event: GameplayEvent, expected_types: tuple[str, ...]) -> bool:
    transaction = store.get_transaction(event.transaction_id)
    if transaction is None or event not in transaction.events:
        return False
    try:
        return replay_duplicate(
            store, principal=OGS_ORGANIZATION_PRINCIPAL_REF,
            idempotency_key=transaction.idempotency_record.idempotency_key,
            payload_digest=transaction.idempotency_record.payload_digest,
            error_factory=ValueError, missing_result_code="organization_qualification_receipt_missing",
            expected_event_types=expected_types, expected_command_id=event.command_id,
            expected_transaction_id=event.transaction_id,
        ) is not None
    except ValueError:
        return False


def _legacy_history(store: GameplayEventStore, key: QualificationKey, *, to_revision: int | None = None):
    stream_id = qualification_stream(key.organization_ref, key.subject_ref, key.selector)
    events = store.read_stream(stream_id, to_revision=to_revision)
    history: list[tuple[GameplayEvent, QualificationRecord]] = []
    for event in events:
        record = _record_from_legacy(event, key)
        previous_event, previous = history[-1] if history else (None, None)
        if (
            record is None or event.stream_revision != len(history) + 1
            or record.supersedes_event_id != (previous_event.event_id if previous_event else None)
            or not _receipt_valid(store, event, (QUALIFICATION_LEGACY_EVENT,))
            or (previous is not None and (
                record.effective_from_tick <= previous.effective_from_tick
                or record.recorded_at_tick < previous.recorded_at_tick
                or event.global_sequence <= previous_event.global_sequence
            ))
        ):
            return None
        history.append((event, record))
    head = store.get_stream_head(stream_id)
    if to_revision is None and head != len(history):
        return None
    if to_revision is not None and (to_revision > head or len(history) != to_revision):
        return None
    return history


def _collection_history(store: GameplayEventStore, organization_ref: str):
    stream_id = qualification_collection_stream(organization_ref)
    events = store.read_stream(stream_id)
    if store.get_stream_head(stream_id) != len(events):
        return None
    markers: dict[tuple[str, str], tuple[GameplayEvent, dict]] = {}
    qualifications: dict[tuple[str, str], list[tuple[GameplayEvent, QualificationRecord]]] = {}
    transactions: dict[str, tuple[str, ...]] = {}
    previous_global_sequence = 0
    for event in events:
        if event.visibility_policy != "project" or event.stream_id != stream_id:
            return None
        if event.global_sequence <= previous_global_sequence:
            return None
        previous_global_sequence = event.global_sequence
        tx = store.get_transaction(event.transaction_id)
        if tx is None:
            return None
        transaction_types = tuple(item.event_type for item in tx.events)
        if transactions.get(event.transaction_id, transaction_types) != transaction_types:
            return None
        transactions[event.transaction_id] = transaction_types
        if event.event_type == QUALIFICATION_CUTOVER_EVENT and event.schema_version == 1:
            payload = event.payload
            if (payload.get("organization_ref") != organization_ref
                    or set(payload) != {
                        "organization_ref", "subject_ref", "selector", "legacy_stream_id",
                        "legacy_revision", "legacy_last_event_id", "cutover_tick", "source_revision",
                    }):
                return None
            key_tuple = (payload.get("subject_ref"), payload.get("selector"))
            try:
                key = QualificationKey(organization_ref=organization_ref, subject_ref=key_tuple[0], selector=key_tuple[1])
                marker = {
                    "legacy_stream_id": qualification_stream(organization_ref, key.subject_ref, key.selector),
                    "legacy_revision": payload["legacy_revision"],
                    "legacy_last_event_id": payload["legacy_last_event_id"],
                    "cutover_tick": payload["cutover_tick"],
                    "source_revision": payload["source_revision"],
                }
            except (KeyError, TypeError, ValidationError):
                return None
            if (
                key_tuple in markers or type(marker["legacy_revision"]) is not int or marker["legacy_revision"] < 0
                or type(marker["cutover_tick"]) is not int or marker["cutover_tick"] < 0
                or type(marker["source_revision"]) is not int or marker["source_revision"] != event.stream_revision
                or marker["legacy_stream_id"] != payload.get("legacy_stream_id")
                or marker["cutover_tick"] != event.event_time
                or (marker["legacy_revision"] == 0) != (marker["legacy_last_event_id"] is None)
                or not _receipt_valid(store, event, transaction_types)
            ):
                return None
            legacy = _legacy_history(store, key, to_revision=marker["legacy_revision"])
            if (legacy is None
                    or (legacy[-1][0].event_id if legacy else None) != marker["legacy_last_event_id"]
                    or (legacy and legacy[-1][1].recorded_at_tick > marker["cutover_tick"])):
                return None
            if store.get_stream_head(marker["legacy_stream_id"]) != marker["legacy_revision"]:
                return None
            markers[key_tuple] = (event, marker)
        elif event.event_type == QUALIFICATION_EVENT and event.schema_version == 2:
            try:
                record = QualificationRecord.model_validate(event.payload)
                key = QualificationKey(organization_ref=organization_ref, subject_ref=record.subject_ref, selector=record.selector)
            except ValidationError:
                return None
            key_tuple = (key.subject_ref, key.selector)
            previous_events = qualifications.setdefault(key_tuple, [])
            previous_event, previous = previous_events[-1] if previous_events else (None, None)
            if (
                key_tuple not in markers or record.organization_ref != organization_ref
                or record.source_stream_id != stream_id or record.source_revision != event.stream_revision
                or record.recorded_at_tick != event.event_time or record.recorded_at_tick > record.effective_from_tick
                or record.supersedes_event_id != (previous_event.event_id if previous_event else
                    markers[key_tuple][1]["legacy_last_event_id"])
                or not _receipt_valid(store, event, transaction_types)
                or (previous is not None and record.effective_from_tick <= previous.effective_from_tick)
            ):
                return None
            previous_legacy = _legacy_history(store, key, to_revision=markers[key_tuple][1]["legacy_revision"])
            if previous_legacy is None:
                return None
            if previous is None and previous_legacy and record.effective_from_tick <= previous_legacy[-1][1].effective_from_tick:
                return None
            previous_events.append((event, record))
        else:
            return None
    if any(event.stream_revision != index for index, event in enumerate(events, start=1)):
        return None
    return markers, qualifications, len(events), stream_id


def _history(store: GameplayEventStore, key: QualificationKey):
    legacy = _legacy_history(store, key)
    if legacy is None:
        return None
    collection = _collection_history(store, key.organization_ref)
    if collection is None:
        return None
    markers, qualifications, collection_revision, stream_id = collection
    key_tuple = (key.subject_ref, key.selector)
    marker = markers.get(key_tuple)
    if marker is None:
        if qualifications.get(key_tuple):
            return None
        return [(event, record, event.stream_revision) for event, record in legacy]
    frozen_revision = marker[1]["legacy_revision"]
    if len(legacy) != frozen_revision:
        return None
    merged = [(event, record, event.stream_revision) for event, record in legacy]
    merged.extend((event, record, event.stream_revision) for event, record in qualifications.get(key_tuple, []))
    return merged


def qualification_at(
    store: GameplayEventStore, *, organization_ref: str, subject_ref: str,
    selector: str, as_of_tick: int, authoritative_tick: int,
) -> QualificationView:
    try:
        key = QualificationKey(organization_ref=organization_ref, subject_ref=subject_ref, selector=selector)
    except ValidationError:
        return QualificationView("unknown", "", 0)
    legacy_stream = qualification_stream(organization_ref, subject_ref, selector)
    try:
        has_checkpoint, checkpoint_events = _qualification_checkpoint_for_read(store, organization_ref)
        stream_id = qualification_collection_stream(organization_ref)
    except (ValueError, TypeError, UnicodeError):
        return QualificationView("unknown", legacy_stream, 0)
    if has_checkpoint and checkpoint_events is None:
        return QualificationView("unknown", stream_id, 0)
    history_store = (_QualificationCheckpointStoreView(store, checkpoint_events)
                     if has_checkpoint and checkpoint_events is not None else store)
    collection = _collection_history(history_store, organization_ref)
    unknown = QualificationView("unknown", stream_id if collection is not None else legacy_stream, 0)
    if (type(as_of_tick) is not int or as_of_tick < 0 or type(authoritative_tick) is not int
            or authoritative_tick < 0 or as_of_tick > authoritative_tick or collection is None):
        return unknown
    history = _history(history_store, key)
    if history is None:
        return unknown
    applicable = [(event, record, revision) for event, record, revision in history
                  if record.recorded_at_tick <= as_of_tick and record.effective_from_tick <= as_of_tick]
    if not applicable:
        return QualificationView("unknown", stream_id, 0, validated_stream_revision=collection[2])
    event, record, revision = applicable[-1]
    status = {"granted": "allowed", "revoked": "denied", "unknown": "unknown"}[record.qualification_state]
    if record.effective_to_tick is not None and as_of_tick >= record.effective_to_tick:
        status = "denied" if record.qualification_state != "unknown" else "unknown"
    return QualificationView(status, stream_id if event.event_type == QUALIFICATION_EVENT else legacy_stream,
                             revision, event.event_id, collection[2])


class OrganizationQualificationAuthority:
    def __init__(self, store: GameplayEventStore, *, current_tick: Callable[[], int]):
        self.store = store
        self.current_tick = current_tick

    def record(self, command: QualificationCommand) -> AppendBatchResult:
        digest = "sha256:" + sha256(json.dumps(
            command.model_dump(mode="json"), sort_keys=True, separators=(",", ":"),
        ).encode()).hexdigest()
        stream_id = qualification_collection_stream(command.organization_ref)
        try:
            duplicate = replay_duplicate(
                self.store, principal=OGS_ORGANIZATION_PRINCIPAL_REF,
                idempotency_key=command.idempotency_key, payload_digest=digest,
                error_factory=ValueError, missing_result_code="organization_qualification_receipt_missing",
                expected_event_types=None, expected_command_id=command.command_id,
                expected_transaction_id=f"transaction:{command.command_id}",
            )
            if duplicate is not None:
                return duplicate
            key = QualificationKey(**{field: getattr(command, field) for field in QualificationKey.model_fields})
            history = _history(self.store, key)
            if history is None:
                raise ValueError("organization_qualification_history_unavailable")
            collection = _collection_history(self.store, key.organization_ref)
            if collection is None:
                raise ValueError("organization_qualification_history_unavailable")
            markers, qualifications, collection_revision, stream_id = collection
            if collection_revision != command.expected_revision:
                raise ValueError("organization_qualification_revision_conflict")
            tick = self.current_tick()
            if type(tick) is not int or tick < 0:
                raise ValueError("organization_qualification_clock_invalid")
            if command.effective_from_tick < tick:
                raise ValueError("organization_qualification_backdated")
            previous_event = history[-1][0] if history else None
            previous_record = history[-1][1] if history else None
            if (
                command.supersedes_event_id != (previous_event.event_id if previous_event else None)
                or (previous_record is not None and command.effective_from_tick <= previous_record.effective_from_tick)
            ):
                raise ValueError("organization_qualification_successor_invalid")
            key_tuple = (key.subject_ref, key.selector)
            event_specs = []
            current_revision = collection_revision
            if key_tuple not in markers:
                old_stream = qualification_stream(key.organization_ref, key.subject_ref, key.selector)
                old_events = self.store.read_stream(old_stream)
                marker = {
                    "organization_ref": key.organization_ref,
                    "subject_ref": key.subject_ref,
                    "selector": key.selector,
                    "legacy_stream_id": old_stream,
                    "legacy_revision": len(old_events),
                    "legacy_last_event_id": old_events[-1].event_id if old_events else None,
                    "cutover_tick": tick,
                    "source_revision": current_revision + 1,
                }
                event_specs.append((QUALIFICATION_CUTOVER_EVENT, marker))
                current_revision += 1
            record = QualificationRecord(
                **command.model_dump(exclude={"command_id", "idempotency_key", "expected_revision"}),
                recorded_at_tick=tick, source_stream_id=stream_id, source_revision=current_revision + 1,
            )
            event_specs.append((QUALIFICATION_EVENT, record.model_dump(mode="json")))
            batch = build_atomic_event_batch(
                command_id=command.command_id, principal_ref=OGS_ORGANIZATION_PRINCIPAL_REF,
                stream_id=stream_id, expected_revision=collection_revision,
                event_specs=event_specs, idempotency_key=command.idempotency_key,
                causation_id=command.command_id, correlation_id=command.command_id,
                read_stream_revisions={old_stream: len(old_events)} if key_tuple not in markers else None,
            )
            for event in batch.events:
                event.event_time = tick
            batch.events[-1].schema_version = 2
            batch.outbox_entries = [GameplayOutboxEntry(
                outbox_id=f"outbox:{event.event_id}", transaction_id=batch.transaction_id,
                event_id=event.event_id, global_sequence=0, topic=event.event_type,
                audience="project", payload_projection={"organization_ref": key.organization_ref},
            ) for event in batch.events]
            batch.idempotency_record.payload_digest = digest
            batch.result_digest = digest
            return self.store.append_batch(batch)
        except ValueError as error:
            return rejected_result(command_id=command.command_id, error_code=str(error),
                stage="organization_qualification", transaction_prefix="transaction")
