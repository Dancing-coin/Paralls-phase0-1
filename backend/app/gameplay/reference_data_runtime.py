from __future__ import annotations

import hashlib
import hmac
import json
from typing import Literal, Mapping

from pydantic import ConfigDict, Field, model_validator

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.information_resolver_runtime import resolve_dataset_lifecycle
from app.gameplay.models import AppendBatchResult, GameplayOutboxEntry, OwnerAuthorizedFragment, StrictGameplayModel
from app.gameplay.owner_runtime_base import replay_duplicate
from app.gameplay.reference_data_event_schema import REFERENCE_DATA_EVENT_SCHEMAS
from app.gameplay.replay import GameplayProjectionReplay
from app.gameplay.settlement_plan import SettlementPlan, build_multi_stream_atomic_event_batch_from_fragments
from app.gameplay.shared_contracts import GameplayCommandEnvelope


_REFERENCE_EVENT_VERSIONS = {
    schema.event_type: schema.schema_version for schema in REFERENCE_DATA_EVENT_SCHEMAS
}


class _ReferenceDataSchemaError(ValueError):
    pass


def _digest(payload: object) -> str:
    return "sha256:" + hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")).hexdigest()


class ReferenceDatasetRecord(StrictGameplayModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    dataset_ref: str = Field(min_length=1)
    provenance: str = Field(min_length=1)
    license_ref: str = Field(min_length=1)
    schema_revision: str = Field(min_length=1)
    digest: str = Field(min_length=1)
    classification: str = Field(min_length=1)
    allowed_scopes: tuple[str, ...] = Field(min_length=1)
    license_status: Literal["permitted", "restricted"]


class ReferenceDatasetCommandReceipt(StrictGameplayModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    authority_ref: str = Field(min_length=1, max_length=160)
    receipt_id: str = Field(min_length=1, max_length=160)
    command_type: Literal[
        "information.register_dataset", "information.correct_dataset",
        "information.revoke_dataset", "reference_data.register",
        "reference_data.correct", "reference_data.revoke",
    ]
    idempotency_key: str = Field(min_length=1, max_length=200)
    expected_revision: int = Field(ge=0, strict=True)
    causation_id: str = Field(min_length=1, max_length=200)
    correlation_id: str = Field(min_length=1, max_length=200)
    submitted_at: str = Field(min_length=1, max_length=80)
    record: ReferenceDatasetRecord | None = None
    dataset_ref: str | None = Field(default=None, min_length=1, max_length=200)
    signature: str = Field(min_length=64, max_length=64)

    @model_validator(mode="after")
    def validate_command_payload(self) -> "ReferenceDatasetCommandReceipt":
        operation = self.command_type.rsplit(".", 1)[-1]
        if operation in ("register_dataset", "correct_dataset", "register", "correct"):
            if self.record is None or self.dataset_ref is not None:
                raise ValueError("reference_dataset_command_payload_invalid")
        elif self.dataset_ref is None or self.record is not None:
            raise ValueError("reference_dataset_command_payload_invalid")
        return self

    def canonical_bytes(self) -> bytes:
        return json.dumps(
            self.model_dump(mode="json", exclude={"signature"}),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode("utf-8")


class ReferenceDatasetView(StrictGameplayModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    dataset_ref: str = Field(min_length=1)
    provenance: str = Field(min_length=1)
    license_ref: str = Field(min_length=1)
    schema_revision: str = Field(min_length=1)
    digest: str = Field(min_length=1)
    classification: str = Field(min_length=1)
    allowed_scopes: tuple[str, ...] = Field(min_length=1)
    license_status: Literal["permitted", "restricted"]
    dataset_revision: int = Field(ge=1)
    status: Literal["active", "revoked"]
    source_event_refs: tuple[str, ...] = Field(min_length=1)
    source_revision_vector: dict[str, int] = Field(min_length=1)
    projection_digest: str = Field(min_length=1)


class ReferenceDatasetViewResult(StrictGameplayModel):
    accepted: bool
    view: ReferenceDatasetView | None = None
    error_code: str | None = None


class ReferenceDataAuthority:
    """The sole event-sourced owner for reference-data license admission."""

    _PRINCIPAL = "authority:reference_data"
    _STREAM_PREFIX = "gameplay:reference_data:"
    _EVENT_PREFIX = "gameplay.reference_data."

    def __init__(
        self, *, store: GameplayEventStore,
        authority_secrets: Mapping[str, str] | None = None,
    ) -> None:
        self.store = store
        self._authority_secrets = dict(authority_secrets or {})

    def submit_signed_command(
        self, *, receipt: ReferenceDatasetCommandReceipt,
    ) -> AppendBatchResult:
        secret = self._authority_secrets.get(receipt.authority_ref)
        if secret is None or not hmac.compare_digest(
            hmac.new(secret.encode("utf-8"), receipt.canonical_bytes(), hashlib.sha256).hexdigest(),
            receipt.signature,
        ):
            command_id = f"reference-data:{receipt.authority_ref}:{receipt.receipt_id}"
            return AppendBatchResult(
                committed=False,
                transaction_id=f"transaction:{command_id}",
                command_id=command_id,
                idempotency_status="rejected",
                failure={
                    "error_code": "reference_data_signature_invalid",
                    "message": "reference_data_signature_invalid",
                    "failed_stage": "reference_data_admission",
                },
            )

        command_id = f"reference-data:{receipt.authority_ref}:{receipt.receipt_id}"
        dataset_ref = receipt.record.dataset_ref if receipt.record is not None else receipt.dataset_ref
        assert dataset_ref is not None
        stream_id = self.dataset_stream_id(dataset_ref=dataset_ref)
        envelope = GameplayCommandEnvelope(
            command_id=command_id,
            command_type=receipt.command_type,
            command_version=1,
            principal_ref=self._PRINCIPAL,
            idempotency_key=receipt.idempotency_key,
            expected_revisions={stream_id: receipt.expected_revision},
            causation_id=receipt.causation_id,
            correlation_id=receipt.correlation_id,
            source_ref=self._PRINCIPAL,
            submitted_at=receipt.submitted_at,
        )
        operation = receipt.command_type.rsplit(".", 1)[-1]
        if operation in ("register_dataset", "register"):
            assert receipt.record is not None
            return self.register(envelope=envelope, record=receipt.record)
        if operation in ("correct_dataset", "correct"):
            assert receipt.record is not None
            return self.correct(envelope=envelope, record=receipt.record)
        assert receipt.dataset_ref is not None
        return self.revoke(envelope=envelope, dataset_ref=receipt.dataset_ref)

    @classmethod
    def dataset_stream_id(cls, *, dataset_ref: str) -> str:
        return f"{cls._STREAM_PREFIX}{dataset_ref}"

    def register(self, *, envelope: GameplayCommandEnvelope, record: ReferenceDatasetRecord) -> AppendBatchResult:
        return self._write_record(envelope=envelope, record=record, operation="dataset_registered")

    def correct(self, *, envelope: GameplayCommandEnvelope, record: ReferenceDatasetRecord) -> AppendBatchResult:
        return self._write_record(envelope=envelope, record=record, operation="dataset_corrected")

    def revoke(self, *, envelope: GameplayCommandEnvelope, dataset_ref: str) -> AppendBatchResult:
        if not dataset_ref:
            return self._rejected(envelope, "reference_dataset_identity_invalid")
        if not self._is_owner(envelope):
            return self._rejected(envelope, "reference_data_authority_required")
        stream_id = self.dataset_stream_id(dataset_ref=dataset_ref)
        if self.store.get_idempotency_record(envelope.principal_ref, envelope.idempotency_key) is not None:
            return self._append(envelope=envelope, stream_id=stream_id, operation="dataset_revoked",
                                payload={"dataset_ref": dataset_ref})
        try:
            projected = self._project_dataset(dataset_ref)
        except _ReferenceDataSchemaError as exc:
            return self._rejected(envelope, str(exc))
        lifecycle = resolve_dataset_lifecycle({
            "operation": "dataset_revoked",
            "current_status": projected["status"] if projected is not None else None,
            "has_idempotency_record": False,
        }, {})
        if lifecycle["error_code"] is not None:
            return self._rejected(envelope, lifecycle["error_code"])
        return self._append(envelope=envelope, stream_id=stream_id, operation="dataset_revoked",
                            payload={"dataset_ref": dataset_ref})

    def view_for(self, *, dataset_ref: str, reader_scope: Literal["authority", "creator", "public"], expected_dataset_revision: int | None = None) -> ReferenceDatasetViewResult:
        if reader_scope != "authority":
            return ReferenceDatasetViewResult(accepted=False, error_code="reference_dataset_scope_denied")
        try:
            projected = self._project_dataset(dataset_ref)
        except _ReferenceDataSchemaError as exc:
            return ReferenceDatasetViewResult(accepted=False, error_code=str(exc))
        if projected is None:
            return ReferenceDatasetViewResult(accepted=False, error_code="reference_dataset_unknown")
        if expected_dataset_revision is not None and projected["dataset_revision"] != expected_dataset_revision:
            return ReferenceDatasetViewResult(accepted=False, error_code="reference_dataset_revision_conflict")
        if projected["status"] == "revoked":
            return ReferenceDatasetViewResult(accepted=False, error_code="reference_dataset_revoked")
        return ReferenceDatasetViewResult(accepted=True, view=ReferenceDatasetView.model_validate(projected))

    def replay(self, *, checkpoint_at: int | None = None):
        replay = GameplayProjectionReplay(
            projector_id="infra-reference-data-license-admission", projector_version="1",
            supported_event_versions=_REFERENCE_EVENT_VERSIONS,
        )
        events = self._events()
        if checkpoint_at is None:
            return replay.full_replay(events)
        prefix = events[:checkpoint_at]
        try:
            checkpoint = replay.create_checkpoint(prefix)
        except ValueError:
            # Preserve the typed replay error from an invalid checkpoint prefix.
            return replay.full_replay(prefix)
        return replay.checkpoint_plus_tail_replay(checkpoint, events[checkpoint_at:])

    def _write_record(self, *, envelope: GameplayCommandEnvelope, record: ReferenceDatasetRecord, operation: Literal["dataset_registered", "dataset_corrected"]) -> AppendBatchResult:
        if not self._is_owner(envelope):
            return self._rejected(envelope, "reference_data_authority_required")
        stream_id = self.dataset_stream_id(dataset_ref=record.dataset_ref)
        payload = record.model_dump(mode="json")
        if self.store.get_idempotency_record(envelope.principal_ref, envelope.idempotency_key) is not None:
            return self._append(envelope=envelope, stream_id=stream_id, operation=operation, payload=payload)
        try:
            projected = self._project_dataset(record.dataset_ref)
        except _ReferenceDataSchemaError as exc:
            return self._rejected(envelope, str(exc))
        lifecycle = resolve_dataset_lifecycle({
            "operation": operation,
            "current_status": projected["status"] if projected is not None else None,
            "has_idempotency_record": False,
        }, {})
        if lifecycle["error_code"] is not None:
            return self._rejected(envelope, lifecycle["error_code"])
        return self._append(envelope=envelope, stream_id=stream_id, operation=operation, payload=payload)

    def _append(self, *, envelope: GameplayCommandEnvelope, stream_id: str, operation: Literal["dataset_registered", "dataset_corrected", "dataset_revoked"], payload: dict[str, object]) -> AppendBatchResult:
        if self.store.get_by_idempotency(envelope.principal_ref, envelope.idempotency_key) is None and envelope.expected_revisions != {stream_id: self.store.get_stream_head(stream_id)}:
            return self._rejected(envelope, "revision_conflict")
        try:
            SettlementPlan.from_command_envelope(envelope)
            fragment = OwnerAuthorizedFragment(
                fragment_id=f"fragment:reference-data:{operation}:{payload['dataset_ref']}:{envelope.command_id}",
                owner_principal_ref=self._PRINCIPAL,
                source_rule_ref=f"reference-data:{operation}:v1",
                expected_revisions=dict(envelope.expected_revisions),
                pinned_revisions={"schema": 1},
                event_specs={stream_id: ((f"{self._EVENT_PREFIX}{operation}", payload),)},
                event_visibility_policies={stream_id: ("authority_only",)},
            )
            batch = build_multi_stream_atomic_event_batch_from_fragments(command_id=envelope.command_id, idempotency_principal_ref=envelope.principal_ref, idempotency_key=envelope.idempotency_key, causation_id=envelope.causation_id, correlation_id=envelope.correlation_id, fragments=(fragment,))
            event = batch.events[0]
            batch = batch.model_copy(update={"outbox_entries": [GameplayOutboxEntry(outbox_id=f"outbox:{event.event_id}", transaction_id=batch.transaction_id, event_id=event.event_id, global_sequence=0, topic="world.reference_data.scoped_projection", audience="authority_only", payload_projection={"dataset_ref": payload["dataset_ref"], "event_type": event.event_type, "dataset_digest": payload.get("digest", "")})]}, deep=True)
        except ValueError as exc:
            return self._rejected(envelope, str(exc))
        result = self.store.append_batch(batch)
        if result.idempotency_status != "duplicate_replayed":
            return result
        try:
            verified = replay_duplicate(
                self.store, principal=envelope.principal_ref, idempotency_key=envelope.idempotency_key,
                payload_digest=batch.idempotency_record.payload_digest, error_factory=ValueError,
                missing_result_code="reference_data_replay_missing_result",
                transaction_mismatch_code="reference_data_replay_transaction_mismatch",
                event_count_mismatch_code="reference_data_replay_event_count_mismatch",
                event_missing_code="reference_data_replay_event_missing",
                expected_event_types=(event.event_type,), expected_command_id=batch.command_id,
                expected_transaction_id=batch.transaction_id,
            )
        except ValueError as exc:
            return self._rejected(envelope, str(exc))
        if verified is None:
            return self._rejected(envelope, "reference_data_replay_missing_result")
        return verified

    def _project_dataset(self, dataset_ref: str) -> dict[str, object] | None:
        projection: dict[str, object] | None = None
        for event in self.store.read_stream(self.dataset_stream_id(dataset_ref=dataset_ref)):
            if _REFERENCE_EVENT_VERSIONS.get(event.event_type) != event.schema_version:
                raise _ReferenceDataSchemaError("reference_dataset_event_schema_unsupported")
            if event.payload.get("dataset_ref") != dataset_ref:
                raise _ReferenceDataSchemaError("reference_dataset_identity_invalid")
            previous = projection
            if event.event_type == f"{self._EVENT_PREFIX}dataset_registered":
                projection = self._active_projection(
                    event_id=event.event_id,
                    payload=event.payload,
                    revision=1,
                    stream_id=event.stream_id,
                    stream_revision=event.stream_revision,
                )
            elif event.event_type == f"{self._EVENT_PREFIX}dataset_corrected" and previous is not None:
                projection = self._active_projection(
                    event_id=event.event_id,
                    payload=event.payload,
                    revision=int(previous["dataset_revision"]) + 1,
                    stream_id=event.stream_id,
                    stream_revision=event.stream_revision,
                    source_event_refs=tuple((*previous["source_event_refs"], event.event_id)),
                )
            elif event.event_type == f"{self._EVENT_PREFIX}dataset_revoked" and previous is not None:
                projection = {
                    **previous,
                    "status": "revoked",
                    "source_event_refs": tuple((*previous["source_event_refs"], event.event_id)),
                    "source_revision_vector": {event.stream_id: event.stream_revision},
                }
        return projection

    @staticmethod
    def _active_projection(*, event_id: str, payload: dict[str, object], revision: int, stream_id: str, stream_revision: int, source_event_refs: tuple[str, ...] | None = None) -> dict[str, object]:
        base = {"dataset_ref": str(payload["dataset_ref"]), "provenance": str(payload["provenance"]), "license_ref": str(payload["license_ref"]), "schema_revision": str(payload["schema_revision"]), "digest": str(payload["digest"]), "classification": str(payload["classification"]), "allowed_scopes": tuple(payload["allowed_scopes"]), "license_status": str(payload["license_status"]), "dataset_revision": revision, "status": "active", "source_event_refs": source_event_refs or (event_id,), "source_revision_vector": {stream_id: stream_revision}}
        return {**base, "projection_digest": _digest(base)}

    def _events(self):
        return [event for event in self.store.read_events() if event.stream_id.startswith(self._STREAM_PREFIX)]

    @classmethod
    def _is_owner(cls, envelope: GameplayCommandEnvelope) -> bool:
        return envelope.principal_ref == cls._PRINCIPAL and envelope.source_ref == cls._PRINCIPAL

    @staticmethod
    def _rejected(envelope: GameplayCommandEnvelope, error_code: str) -> AppendBatchResult:
        return AppendBatchResult(committed=False, transaction_id=envelope.transaction_id or f"transaction:{envelope.command_id}", command_id=envelope.command_id, idempotency_status="rejected", failure={"error_code": error_code, "message": error_code, "failed_stage": "reference_data_admission"})


__all__ = ["ReferenceDataAuthority", "ReferenceDatasetRecord", "ReferenceDatasetView", "ReferenceDatasetViewResult"]
