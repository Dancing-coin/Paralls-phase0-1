"""Minimal event-sourced full-title authority, separate from custody and economy."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from threading import RLock
from types import MappingProxyType
from typing import Mapping, Sequence

from pydantic import ConfigDict, Field

from app.gameplay.contract_runtime import ContractProjector
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.governed_contract_catalog import GovernedAuthorityContractCatalog, GovernedAuthorityContractError
from app.gameplay.models import AppendBatchResult, GameplayEvent, OwnerAuthorizedFragment, StrictGameplayModel
from app.gameplay.owner_runtime_base import OwnerCommitBuilder, rejected_result, replay_duplicate
from app.gameplay.settlement_plan import SettlementPlan as EventStoreSettlementPlan
from app.gameplay.shared_contracts import GameplayCommandEnvelope


class OwnershipRuntimeError(ValueError):
    pass


class MunicipalDroughtAssessmentCertificateIntentV1(StrictGameplayModel):
    """Caller request for the fixed completed-assessment certificate row."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    advisory_event_id: str = Field(min_length=1)
    expected_contract_revision: int = Field(ge=1)
    expected_ownership_revision: int = Field(ge=0)
    command_id: str = Field(min_length=1)
    idempotency_key: str = Field(min_length=1)
    causation_id: str = Field(min_length=1)
    correlation_id: str = Field(min_length=1)
    submitted_at: str = Field(min_length=1)


@dataclass(frozen=True)
class OwnershipRight:
    right_id: str
    asset_ref: str
    holder_ref: str
    source_event_id: str
    bond_type: str


@dataclass(frozen=True)
class OwnershipProjection:
    rights: Mapping[str, OwnershipRight]
    active_right_by_asset: Mapping[str, str]
    active_right_by_asset_and_type: Mapping[str, Mapping[str, tuple[str, ...]]]
    source_revision_vector: Mapping[str, int]
    projection_revision: str
    cursor_global_sequence: int = 0


class OwnershipProjector:
    _EVENT_TYPES = {"gameplay.ownership.right_granted", "gameplay.ownership.right_transferred"}
    _BOND_TYPES = frozenset({"ownership", "custody", "authority", "affiliation", "obligation"})

    def rebuild(
        self, events: Sequence[GameplayEvent], *, checkpoint_at: int | None = None
    ) -> OwnershipProjection:
        if checkpoint_at is None:
            return self._reduce(events)
        if checkpoint_at < 0:
            raise OwnershipRuntimeError("ownership_checkpoint_invalid")
        prefix = self._reduce(
            [event for event in events if event.global_sequence <= checkpoint_at]
        )
        return self._reduce(
            [event for event in events if event.global_sequence > checkpoint_at],
            rights=dict(prefix.rights),
            by_asset=dict(prefix.active_right_by_asset),
            by_asset_and_type={
                asset_ref: {bond_type: list(right_ids) for bond_type, right_ids in bond_types.items()}
                for asset_ref, bond_types in prefix.active_right_by_asset_and_type.items()
            },
            revisions=dict(prefix.source_revision_vector),
            cursor_global_sequence=prefix.cursor_global_sequence,
        )

    def advance(
        self,
        previous: OwnershipProjection,
        events: Sequence[GameplayEvent],
        *,
        cut: int,
    ) -> OwnershipProjection:
        ordered = sorted(events, key=lambda event: (event.global_sequence, event.event_id))
        cursor = previous.cursor_global_sequence
        if (
            cut < cursor
            or len(ordered) != cut - cursor
            or any(event.global_sequence != cursor + index for index, event in enumerate(ordered, 1))
        ):
            raise OwnershipRuntimeError("ownership_projection_interval_invalid")
        if not ordered:
            return previous
        return self._reduce(
            ordered,
            rights=dict(previous.rights),
            by_asset=dict(previous.active_right_by_asset),
            by_asset_and_type={
                asset_ref: {bond_type: list(right_ids) for bond_type, right_ids in bond_types.items()}
                for asset_ref, bond_types in previous.active_right_by_asset_and_type.items()
            },
            revisions=dict(previous.source_revision_vector),
            cursor_global_sequence=cursor,
        )

    def _reduce(
        self,
        events: Sequence[GameplayEvent],
        *,
        rights: dict[str, OwnershipRight] | None = None,
        by_asset: dict[str, str] | None = None,
        by_asset_and_type: dict[str, dict[str, list[str]]] | None = None,
        revisions: dict[str, int] | None = None,
        cursor_global_sequence: int = 0,
    ) -> OwnershipProjection:
        rights = dict(rights or {})
        by_asset = dict(by_asset or {})
        by_asset_and_type = {
            asset_ref: {bond_type: list(right_ids) for bond_type, right_ids in bond_types.items()}
            for asset_ref, bond_types in (by_asset_and_type or {}).items()
        }
        revisions = dict(revisions or {})
        for event in sorted(events, key=lambda value: (value.global_sequence, value.event_id)):
            if event.event_type not in self._EVENT_TYPES:
                continue
            payload = event.payload
            right_id = _text(payload, "right_id")
            asset_ref = _text(payload, "asset_ref")
            if event.event_type == "gameplay.ownership.right_granted":
                bond_type = payload.get("bond_type", "ownership")
                if not isinstance(bond_type, str) or bond_type not in self._BOND_TYPES:
                    raise OwnershipRuntimeError("ownership_right_type_invalid")
                asset_bond_types = by_asset_and_type.setdefault(asset_ref, {})
                holder_ref = _text(payload, "holder_ref")
                active_right_ids = asset_bond_types.setdefault(bond_type, [])
                if (
                    right_id in rights
                    or (bond_type == "ownership" and active_right_ids)
                    or any(rights[active_id].holder_ref == holder_ref for active_id in active_right_ids)
                ):
                    raise OwnershipRuntimeError("ownership_title_conflict")
                rights[right_id] = OwnershipRight(
                    right_id, asset_ref, holder_ref, event.event_id, bond_type
                )
                active_right_ids.append(right_id)
                if bond_type == "ownership":
                    by_asset[asset_ref] = right_id
            else:
                prior = rights.get(right_id)
                if prior is None or prior.asset_ref != asset_ref:
                    raise OwnershipRuntimeError("ownership_right_missing")
                if prior.holder_ref != _text(payload, "from_holder_ref"):
                    raise OwnershipRuntimeError("ownership_right_holder_mismatch")
                bond_type = payload.get("bond_type", prior.bond_type)
                if not isinstance(bond_type, str) or bond_type not in self._BOND_TYPES:
                    raise OwnershipRuntimeError("ownership_right_type_invalid")
                if bond_type != prior.bond_type:
                    raise OwnershipRuntimeError("ownership_right_type_mismatch")
                to_holder_ref = _text(payload, "to_holder_ref")
                if any(
                    active_id != right_id and rights[active_id].holder_ref == to_holder_ref
                    for active_id in by_asset_and_type.get(asset_ref, {}).get(prior.bond_type, [])
                ):
                    raise OwnershipRuntimeError("ownership_right_conflict")
                rights[right_id] = OwnershipRight(
                    right_id, asset_ref, to_holder_ref, event.event_id, prior.bond_type
                )
            revisions[event.stream_id] = max(revisions.get(event.stream_id, 0), event.stream_revision)
        frozen_rights = MappingProxyType(dict(sorted(rights.items())))
        frozen_assets = MappingProxyType(dict(sorted(by_asset.items())))
        frozen_asset_bond_types = MappingProxyType({
            asset_ref: MappingProxyType({
                bond_type: tuple(right_ids)
                for bond_type, right_ids in sorted(bond_types.items())
            })
            for asset_ref, bond_types in sorted(by_asset_and_type.items())
        })
        frozen_revisions = MappingProxyType(dict(sorted(revisions.items())))
        return OwnershipProjection(
            frozen_rights,
            frozen_assets,
            frozen_asset_bond_types,
            frozen_revisions,
            f"ownership:{_digest([frozen_rights, frozen_assets, frozen_asset_bond_types, frozen_revisions])[:16]}",
            max((event.global_sequence for event in events), default=cursor_global_sequence),
        )


class OwnershipAuthorityService:
    _PRINCIPAL = "actor_gameplay.ownership_domain"
    _MUNICIPAL_TERMS = "service:municipal-drought-assessment@1"
    _MUNICIPAL_EVIDENCE = "evidence:municipal-drought-assessment@1"
    _MUNICIPAL_HOLDER = "organization:district-works"
    _MUNICIPAL_CERTIFICATE_ASSET_PREFIX = "asset:municipal-drought-assessment-certificate:"
    _MUNICIPAL_CERTIFICATE_RIGHT_PREFIX = "right:municipal-drought-assessment-certificate:"

    def __init__(self, *, store: GameplayEventStore) -> None:
        self._store = store
        self._projector = OwnershipProjector()
        self._projection = self._projector.rebuild([])
        self._projection_lock = RLock()

    def projection(self) -> OwnershipProjection:
        with self._projection_lock:
            cut = self._store.get_last_global_sequence()
            cursor = self._projection.cursor_global_sequence
            if cut == cursor:
                return self._projection
            events = self._store.read_events(global_sequence_after=cursor, limit=max(0, cut - cursor))
            candidate = self._projector.advance(self._projection, events, cut=cut)
            self._projection = candidate
            return candidate

    def grant_initial_title(self, *, command_id: str, asset_ref: str, holder_ref: str, right_id: str, idempotency_key: str, causation_id: str, correlation_id: str) -> AppendBatchResult:
        if (
            asset_ref.startswith(self._MUNICIPAL_CERTIFICATE_ASSET_PREFIX)
            or right_id.startswith(self._MUNICIPAL_CERTIFICATE_RIGHT_PREFIX)
        ):
            raise OwnershipRuntimeError("municipal_certificate_row_required")
        command = {"kind": "grant", "command_id": command_id, "asset_ref": asset_ref, "holder_ref": holder_ref, "right_id": right_id}
        digest = _digest(command)
        duplicate = self._duplicate(idempotency_key, digest)
        if duplicate is not None:
            return duplicate
        projection = self.projection()
        if not asset_ref or not holder_ref or not right_id or right_id in projection.rights or asset_ref in projection.active_right_by_asset:
            raise OwnershipRuntimeError("ownership_title_conflict")
        return self._append(command_id, idempotency_key, digest, "gameplay.ownership.right_granted", {"right_id": right_id, "asset_ref": asset_ref, "holder_ref": holder_ref}, causation_id, correlation_id, projection)

    def transfer_title(self, *, command_id: str, asset_ref: str, right_id: str, from_holder_ref: str, to_holder_ref: str, idempotency_key: str, causation_id: str, correlation_id: str) -> AppendBatchResult:
        if (
            asset_ref.startswith(self._MUNICIPAL_CERTIFICATE_ASSET_PREFIX)
            or right_id.startswith(self._MUNICIPAL_CERTIFICATE_RIGHT_PREFIX)
        ):
            raise OwnershipRuntimeError("municipal_certificate_title_transfer_forbidden")
        command = {"kind": "transfer", "command_id": command_id, "asset_ref": asset_ref, "right_id": right_id, "from_holder_ref": from_holder_ref, "to_holder_ref": to_holder_ref}
        digest = _digest(command)
        duplicate = self._duplicate(idempotency_key, digest)
        if duplicate is not None:
            return duplicate
        projection = self.projection()
        right = projection.rights.get(right_id)
        if right is None or right.asset_ref != asset_ref:
            raise OwnershipRuntimeError("ownership_right_missing")
        if right.bond_type != "ownership":
            raise OwnershipRuntimeError("ownership_right_type_mismatch")
        if right.holder_ref != from_holder_ref or not to_holder_ref:
            raise OwnershipRuntimeError("ownership_right_holder_mismatch")
        return self._append(command_id, idempotency_key, digest, "gameplay.ownership.right_transferred", {"right_id": right_id, "asset_ref": asset_ref, "from_holder_ref": from_holder_ref, "to_holder_ref": to_holder_ref}, causation_id, correlation_id, projection)

    def grant_right(
        self,
        *,
        command_id: str,
        asset_ref: str,
        holder_ref: str,
        right_id: str,
        bond_type: str,
        idempotency_key: str,
        causation_id: str,
        correlation_id: str,
    ) -> AppendBatchResult:
        if not isinstance(bond_type, str) or bond_type not in OwnershipProjector._BOND_TYPES:
            raise OwnershipRuntimeError("ownership_right_type_invalid")
        if bond_type == "ownership" and (
            asset_ref.startswith(self._MUNICIPAL_CERTIFICATE_ASSET_PREFIX)
            or right_id.startswith(self._MUNICIPAL_CERTIFICATE_RIGHT_PREFIX)
        ):
            raise OwnershipRuntimeError("municipal_certificate_row_required")
        command = {
            "kind": "grant",
            "command_id": command_id,
            "asset_ref": asset_ref,
            "holder_ref": holder_ref,
            "right_id": right_id,
            "bond_type": bond_type,
        }
        digest = _digest(command)
        duplicate = self._duplicate(idempotency_key, digest)
        if duplicate is not None:
            return duplicate
        projection = self.projection()
        active_by_type = projection.active_right_by_asset_and_type.get(asset_ref, {})
        active_right_ids = active_by_type.get(bond_type, ())
        if (
            not asset_ref
            or not holder_ref
            or not right_id
            or right_id in projection.rights
            or (bond_type == "ownership" and active_right_ids)
            or any(projection.rights[active_id].holder_ref == holder_ref for active_id in active_right_ids)
        ):
            raise OwnershipRuntimeError("ownership_right_conflict")
        return self._append(
            command_id,
            idempotency_key,
            digest,
            "gameplay.ownership.right_granted",
            {"right_id": right_id, "asset_ref": asset_ref, "holder_ref": holder_ref, "bond_type": bond_type},
            causation_id,
            correlation_id,
            projection,
        )

    def transfer_right(
        self,
        *,
        command_id: str,
        asset_ref: str,
        right_id: str,
        bond_type: str,
        from_holder_ref: str,
        to_holder_ref: str,
        idempotency_key: str,
        causation_id: str,
        correlation_id: str,
    ) -> AppendBatchResult:
        if not isinstance(bond_type, str) or bond_type not in OwnershipProjector._BOND_TYPES:
            raise OwnershipRuntimeError("ownership_right_type_invalid")
        if bond_type == "ownership" and (
            asset_ref.startswith(self._MUNICIPAL_CERTIFICATE_ASSET_PREFIX)
            or right_id.startswith(self._MUNICIPAL_CERTIFICATE_RIGHT_PREFIX)
        ):
            raise OwnershipRuntimeError("municipal_certificate_title_transfer_forbidden")
        command = {
            "kind": "transfer",
            "command_id": command_id,
            "asset_ref": asset_ref,
            "right_id": right_id,
            "bond_type": bond_type,
            "from_holder_ref": from_holder_ref,
            "to_holder_ref": to_holder_ref,
        }
        digest = _digest(command)
        duplicate = self._duplicate(idempotency_key, digest)
        if duplicate is not None:
            return duplicate
        projection = self.projection()
        right = projection.rights.get(right_id)
        if right is None or right.asset_ref != asset_ref:
            raise OwnershipRuntimeError("ownership_right_missing")
        if right.bond_type != bond_type:
            raise OwnershipRuntimeError("ownership_right_type_mismatch")
        if right.holder_ref != from_holder_ref or not to_holder_ref:
            raise OwnershipRuntimeError("ownership_right_holder_mismatch")
        if any(
            active_id != right_id and projection.rights[active_id].holder_ref == to_holder_ref
            for active_id in projection.active_right_by_asset_and_type.get(asset_ref, {}).get(bond_type, ())
        ):
            raise OwnershipRuntimeError("ownership_right_conflict")
        return self._append(
            command_id,
            idempotency_key,
            digest,
            "gameplay.ownership.right_transferred",
            {
                "right_id": right_id,
                "asset_ref": asset_ref,
                "from_holder_ref": from_holder_ref,
                "to_holder_ref": to_holder_ref,
                "bond_type": bond_type,
            },
            causation_id,
            correlation_id,
            projection,
        )

    def grant_municipal_drought_assessment_certificate(
        self, intent: MunicipalDroughtAssessmentCertificateIntentV1
    ) -> AppendBatchResult:
        existing = self._store.get_by_idempotency(self._PRINCIPAL, intent.idempotency_key)
        if existing is not None:
            if len(existing.committed_event_ids) == 1:
                prior = self._store.get_event(existing.committed_event_ids[0])
                if (
                    prior.event_type == "gameplay.ownership.right_granted"
                    and prior.payload.get("advisory_event_id") == intent.advisory_event_id
                    and prior.causation_id == intent.causation_id
                    and prior.correlation_id == intent.correlation_id
                ):
                    return existing.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
            return self._rejected_append(intent.command_id, "idempotency_key_reused")
        try:
            advisory = self._store.get_event(intent.advisory_event_id)
        except KeyError:
            return self._rejected_append(intent.command_id, "municipal_certificate_advisory_missing")
        jurisdiction_ref = advisory.payload.get("jurisdiction_ref")
        if (
            advisory.event_type != "gameplay.government.drought_advisory_issued"
            or advisory.visibility_policy != "project"
            or not isinstance(jurisdiction_ref, str)
            or not jurisdiction_ref
        ):
            return self._rejected_append(intent.command_id, "municipal_certificate_advisory_invalid")
        contract_id = f"contract:municipal-drought-assessment:{jurisdiction_ref}:{intent.advisory_event_id}"
        contract_stream = "gameplay:contracts"
        if self._store.get_stream_head(contract_stream) != intent.expected_contract_revision:
            return self._rejected_append(intent.command_id, "municipal_certificate_contract_revision_conflict")
        contracts = ContractProjector().rebuild(self._store.read_stream(contract_stream))
        contract = contracts.contracts.get(contract_id)
        if (
            contract is None
            or contract.contract_type != "simple_service"
            or contract.terms_ref != self._MUNICIPAL_TERMS
            or contract.party_refs != ("organization:municipal-assessment-office", self._MUNICIPAL_HOLDER)
            or contract.completion_evidence_kind != self._MUNICIPAL_EVIDENCE
            or contract.completion_evidence_ref is None
            or contract.status != "fulfilled"
        ):
            return self._rejected_append(intent.command_id, "municipal_certificate_contract_invalid")
        ownership_stream = "gameplay:ownership"
        if self._store.get_stream_head(ownership_stream) != intent.expected_ownership_revision:
            return self._rejected_append(intent.command_id, "revision_conflict")
        asset_ref = f"asset:municipal-drought-assessment-certificate:{contract_id}"
        right_id = f"right:municipal-drought-assessment-certificate:{contract_id}"
        projection = self.projection()
        if right_id in projection.rights or asset_ref in projection.active_right_by_asset:
            return self._rejected_append(intent.command_id, "municipal_certificate_already_granted")
        canonical_key = f"ownership:municipal-drought-assessment-certificate:{contract_id}:{intent.expected_contract_revision}:{intent.expected_ownership_revision}:v1"
        if intent.idempotency_key != canonical_key:
            return self._rejected_append(intent.command_id, "municipal_certificate_idempotency_key_invalid")
        try:
            GovernedAuthorityContractCatalog.require_operation(
                contract_ref="inf:contract-completed-municipal-drought-assessment-certificate@1",
                contract_kind="settlement",
                owner_ref=self._PRINCIPAL,
                stream_ids=(ownership_stream,),
                event_types=("gameplay.ownership.right_granted",),
                projection_scope="authority_only",
            )
        except GovernedAuthorityContractError as exc:
            return self._rejected_append(intent.command_id, str(exc))
        command = GameplayCommandEnvelope(
            command_id=intent.command_id,
            command_type="gameplay.ownership.grant_municipal_drought_assessment_certificate",
            command_version=1,
            principal_ref=self._PRINCIPAL,
            actor_ref=None,
            project_ref=None,
            transaction_id=f"transaction:{intent.command_id}",
            idempotency_key=intent.idempotency_key,
            expected_revisions={ownership_stream: intent.expected_ownership_revision},
            read_set_revisions={contract_stream: intent.expected_contract_revision},
            causation_id=intent.causation_id,
            correlation_id=intent.correlation_id,
            source_ref=intent.advisory_event_id,
            submitted_at=intent.submitted_at,
            pinned_revisions={"contract": intent.expected_contract_revision, "ownership": intent.expected_ownership_revision},
            payload={
                "stream_ref": ownership_stream,
                "event_type": "gameplay.ownership.right_granted",
                "visibility_policy": "authority_only",
                "right_id": right_id,
                "asset_ref": asset_ref,
                "holder_ref": self._MUNICIPAL_HOLDER,
                "contract_id": contract_id,
                "advisory_event_id": intent.advisory_event_id,
            },
        )
        return self._store.append_batch(EventStoreSettlementPlan.from_command_envelope(command).to_atomic_event_batch())

    def build_package_declared_negotiated_exchange_fragment(
        self,
        *,
        provider_holder_ref: str,
        receiver_holder_ref: str,
        source_ref: str,
        asset_ref: str,
        outcome_ref: str,
        package_revision: str,
        expected_revision: int,
    ) -> OwnerAuthorizedFragment:
        """Build the fixed INF-2AC ownership transfer fragment.

        Ownership computes the active right from committed title truth; the
        caller may not nominate a right_id directly for this admitted outcome.
        """
        if (
            not provider_holder_ref
            or not receiver_holder_ref
            or not source_ref
            or not asset_ref
            or not outcome_ref
            or not package_revision
        ):
            raise OwnershipRuntimeError("ownership_package_exchange_invalid")
        if asset_ref.startswith(self._MUNICIPAL_CERTIFICATE_ASSET_PREFIX):
            raise OwnershipRuntimeError("municipal_certificate_title_transfer_forbidden")
        projection = self.projection()
        stream_id = "gameplay:ownership"
        if projection.source_revision_vector.get(stream_id, 0) != expected_revision:
            raise OwnershipRuntimeError("revision_conflict")
        right_id = projection.active_right_by_asset.get(asset_ref)
        if right_id is None:
            raise OwnershipRuntimeError("ownership_package_exchange_source_ambiguous")
        right = projection.rights.get(right_id)
        if right is None or right.holder_ref != provider_holder_ref:
            raise OwnershipRuntimeError("ownership_right_holder_mismatch")
        if right.right_id.startswith(self._MUNICIPAL_CERTIFICATE_RIGHT_PREFIX):
            raise OwnershipRuntimeError("municipal_certificate_title_transfer_forbidden")
        return OwnerAuthorizedFragment(
            fragment_id=(
                "fragment:ownership:package-declared-negotiated-exchange:"
                f"{provider_holder_ref}:{receiver_holder_ref}:{outcome_ref}"
            ),
            owner_principal_ref=self._PRINCIPAL,
            source_rule_ref="ownership:package-declared-negotiated-exchange@1",
            expected_revisions={stream_id: expected_revision},
            pinned_revisions={"ownership": expected_revision},
            event_specs={
                stream_id: (
                    (
                        "gameplay.ownership.right_transferred",
                        {
                            "source_ref": source_ref,
                            "right_id": right.right_id,
                            "asset_ref": asset_ref,
                            "from_holder_ref": provider_holder_ref,
                            "to_holder_ref": receiver_holder_ref,
                            "outcome_ref": outcome_ref,
                            "package_revision": package_revision,
                            "source_event_id": right.source_event_id,
                            "source_selection_rule_ref": "exchange:unique-owned-source@1",
                        },
                    ),
                )
            },
            event_visibility_policies={stream_id: ("authority_only",)},
        )

    def _duplicate(self, idempotency_key: str, digest: str) -> AppendBatchResult | None:
        return replay_duplicate(
            self._store, principal=self._PRINCIPAL, idempotency_key=idempotency_key,
            payload_digest=digest, error_factory=OwnershipRuntimeError,
            missing_result_code="ownership_idempotency_missing_result",
        )

    def _append(self, command_id: str, idempotency_key: str, digest: str, event_type: str, payload: dict[str, str], causation_id: str, correlation_id: str, projection: OwnershipProjection) -> AppendBatchResult:
        stream_id = "gameplay:ownership"
        transaction_id = f"tx:{command_id}"
        event = {"event_id": f"evt:{command_id}:ownership", "event_type": event_type, "schema_version": 1, "stream_id": stream_id, "stream_revision": 0, "global_sequence": 0, "transaction_id": transaction_id, "command_id": command_id, "causation_id": causation_id, "correlation_id": correlation_id, "visibility_policy": "authority_only", "payload": payload}
        return self._store.append_batch(OwnerCommitBuilder.build(
            principal_ref=self._PRINCIPAL,
            command_id=command_id,
            transaction_id=transaction_id,
            idempotency_key=idempotency_key,
            payload_digest=digest,
            events=[event],
            expected_stream_revisions={
                stream_id: projection.source_revision_vector.get(stream_id, 0),
            },
            pinned_revisions={
                "ownership": projection.source_revision_vector.get(stream_id, 0),
            },
            result_digest=_digest(event),
        ))

    @staticmethod
    def _rejected_append(command_id: str, error_code: str) -> AppendBatchResult:
        return rejected_result(
            command_id=command_id, error_code=error_code,
            stage="municipal_certificate_admission", transaction_prefix="transaction",
        )


def _text(payload: Mapping[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise OwnershipRuntimeError("ownership_event_payload_invalid")
    return value


def _digest(value: object) -> str:
    def default(item: object) -> object:
        if isinstance(item, Mapping):
            return dict(item)
        if hasattr(item, "__dict__"):
            return item.__dict__
        raise TypeError(type(item).__name__)
    return sha256(json.dumps(value, default=default, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


__all__ = ["MunicipalDroughtAssessmentCertificateIntentV1", "OwnershipAuthorityService", "OwnershipProjection", "OwnershipProjector", "OwnershipRight", "OwnershipRuntimeError"]
