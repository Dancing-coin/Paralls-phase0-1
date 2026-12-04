"""Event-sourced conserved quantities, reservations, and lot transformations."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from types import MappingProxyType
from typing import Callable, Literal

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import AppendBatchResult, GameplayEvent, OwnerAuthorizedFragment
from app.gameplay.owner_runtime_base import OwnerCommitBuilder, replay_duplicate


_EVENT_TYPES = {
    "gameplay.holdings.lot_created",
    "gameplay.holdings.reserved",
    "gameplay.holdings.reservation_released",
    "gameplay.holdings.reservation_settled",
    "gameplay.holdings.reservation_transferred",
    "gameplay.holdings.transferred",
    "gameplay.holdings.consumed",
    "gameplay.holdings.split",
    "gameplay.holdings.merged",
    "gameplay.holdings.lost",
}


class HoldingsError(ValueError):
    pass


@dataclass(frozen=True)
class HoldingsDefinition:
    fact_type: str
    item_ref: str
    unit_ref: str
    container_capacities: Mapping[str, Decimal] = field(default_factory=dict)
    aggregation_mode: Literal["sum", "ordered", "distribution"] = "sum"
    refold_model_ref: str | None = None

    def __post_init__(self) -> None:
        if (not isinstance(self.fact_type, str) or not self.fact_type
                or not isinstance(self.item_ref, str) or not self.item_ref
                or not isinstance(self.unit_ref, str) or not self.unit_ref
                or not isinstance(self.container_capacities, Mapping)):
            raise HoldingsError("holdings_definition_invalid")
        capacities = {}
        for container_ref, capacity in self.container_capacities.items():
            amount = _amount(capacity, "holdings_capacity_invalid", allow_zero=True)
            if not container_ref:
                raise HoldingsError("holdings_container_ref_invalid")
            capacities[container_ref] = amount
        object.__setattr__(self, "container_capacities", MappingProxyType(capacities))
        if self.aggregation_mode not in {"sum", "ordered", "distribution"}:
            raise HoldingsError("holdings_aggregation_invalid")
        if (self.aggregation_mode == "distribution") != bool(self.refold_model_ref):
            raise HoldingsError("holdings_refold_model_invalid")


@dataclass(frozen=True)
class HoldingsLot:
    lot_ref: str
    item_ref: str
    unit_ref: str
    quantity: Decimal
    container_ref: str
    reserved_quantity: Decimal

    @property
    def available_quantity(self) -> Decimal:
        return self.quantity - self.reserved_quantity


@dataclass(frozen=True)
class HoldingsReservation:
    reservation_ref: str
    lot_ref: str
    amount: Decimal


@dataclass(frozen=True)
class HoldingsProjection:
    fact_type: str
    lots: Mapping[str, HoldingsLot]
    reservations: Mapping[str, HoldingsReservation]
    source_revision: int

    @property
    def total_quantity(self) -> Decimal:
        return sum((lot.quantity for lot in self.lots.values()), Decimal(0))

    @property
    def total_reserved(self) -> Decimal:
        return sum((reservation.amount for reservation in self.reservations.values()), Decimal(0))

    @property
    def total_available(self) -> Decimal:
        return sum((lot.available_quantity for lot in self.lots.values()), Decimal(0))


HoldingsRefoldResolver = Callable[
    [str, tuple[tuple[str, Decimal], ...], str, Mapping[str, int]], Decimal
]


def aggregate_holdings(
    projection: HoldingsProjection,
    *,
    definition: HoldingsDefinition,
    refold: HoldingsRefoldResolver | None = None,
    trigger: str | None = None,
    input_revision_vector: Mapping[str, int] | None = None,
) -> Decimal | tuple[tuple[str, Decimal], ...]:
    if projection.fact_type != definition.fact_type:
        raise HoldingsError("holdings_aggregate_fact_type_mismatch")
    values = tuple((lot_ref, lot.quantity) for lot_ref, lot in projection.lots.items())
    if definition.aggregation_mode == "sum":
        return sum((amount for _, amount in values), Decimal(0))
    if definition.aggregation_mode == "ordered":
        return values
    if refold is None:
        raise HoldingsError("holdings_refold_resolver_required")
    if trigger not in {"split", "merge", "scope_change"}:
        raise HoldingsError("holdings_refold_trigger_invalid")
    revisions = input_revision_vector or {}
    if (projection.fact_type not in revisions
            or any(type(revision) is not int or revision < 0 for revision in revisions.values())):
        raise HoldingsError("holdings_refold_revision_vector_invalid")
    result = refold(
        definition.refold_model_ref,
        values,
        trigger,
        MappingProxyType(dict(sorted(revisions.items()))),
    )
    if not isinstance(result, Decimal) or not result.is_finite() or result < 0:
        raise HoldingsError("holdings_refold_result_invalid")
    return result


class HoldingsProjector:
    def rebuild(
        self,
        events: Sequence[GameplayEvent],
        *,
        definition: HoldingsDefinition,
    ) -> HoldingsProjection:
        lots: dict[str, dict[str, object]] = {}
        reservations: dict[str, dict[str, object]] = {}
        for index, event in enumerate(events, start=1):
            if (event.event_type not in _EVENT_TYPES or event.schema_version != 1
                    or event.stream_id != definition.fact_type or event.stream_revision != index
                    or event.visibility_policy != "authority_only"):
                raise HoldingsError("holdings_history_invalid")
            self._apply(event.event_type, event.payload, lots, reservations, definition)
            self._validate_capacities(lots, definition)

        frozen_lots = {
            lot_ref: HoldingsLot(
                lot_ref=lot_ref,
                item_ref=str(row["item_ref"]),
                unit_ref=definition.unit_ref,
                quantity=row["quantity"],
                container_ref=str(row["container_ref"]),
                reserved_quantity=sum(
                    (reservation["amount"] for reservation in reservations.values()
                     if reservation["lot_ref"] == lot_ref),
                    Decimal(0),
                ),
            )
            for lot_ref, row in lots.items()
        }
        frozen_reservations = {
            ref: HoldingsReservation(
                reservation_ref=ref,
                lot_ref=str(row["lot_ref"]),
                amount=row["amount"],
            )
            for ref, row in reservations.items()
        }
        return HoldingsProjection(
            fact_type=definition.fact_type,
            lots=MappingProxyType(frozen_lots),
            reservations=MappingProxyType(frozen_reservations),
            source_revision=len(events),
        )

    @staticmethod
    def _apply(event_type, payload, lots, reservations, definition) -> None:
        if event_type == "gameplay.holdings.lot_created":
            lot_ref = payload.get("lot_ref")
            quantity = _amount(payload.get("quantity"), "holdings_quantity_invalid")
            item_ref = payload.get("item_ref")
            container_ref = payload.get("container_ref")
            if (not isinstance(lot_ref, str) or not lot_ref or lot_ref in lots
                    or item_ref != definition.item_ref or not isinstance(container_ref, str)
                    or not container_ref):
                raise HoldingsError("holdings_lot_invalid")
            lots[lot_ref] = {
                "item_ref": item_ref,
                "quantity": quantity,
                "container_ref": container_ref,
            }
            return

        if event_type == "gameplay.holdings.reserved":
            lot = _lot(lots, payload.get("lot_ref"))
            reservation_ref = payload.get("reservation_ref")
            amount = _amount(payload.get("amount"), "holdings_amount_invalid")
            reserved = _reserved_for(reservations, payload.get("lot_ref"))
            if (not isinstance(reservation_ref, str) or not reservation_ref
                    or reservation_ref in reservations or amount > lot["quantity"] - reserved):
                raise HoldingsError("holdings_insufficient_available")
            reservations[reservation_ref] = {"lot_ref": payload["lot_ref"], "amount": amount}
            return

        if event_type == "gameplay.holdings.reservation_released":
            _remove_reservation(reservations, payload)
            return

        if event_type == "gameplay.holdings.reservation_settled":
            reservation = _reservation(reservations, payload)
            amount = _amount(payload.get("amount"), "holdings_amount_invalid", allow_zero=True)
            if amount > reservation["amount"] or not _valid_text(payload.get("reason_code")):
                raise HoldingsError("holdings_reservation_amount_invalid")
            lot = _lot(lots, reservation["lot_ref"])
            lot["quantity"] -= amount
            del reservations[payload["reservation_ref"]]
            return

        if event_type == "gameplay.holdings.reservation_transferred":
            reservation = _reservation(reservations, payload)
            destination_ref = payload.get("destination_lot_ref")
            destination = _lot(lots, destination_ref)
            source = _lot(lots, reservation["lot_ref"])
            if (destination_ref == reservation["lot_ref"]
                    or destination["item_ref"] != source["item_ref"]
                    or reservation["amount"] > destination["quantity"]
                    - _reserved_for(reservations, destination_ref)
                    or payload.get("amount") != _decimal_text(reservation["amount"])):
                raise HoldingsError("holdings_reservation_transfer_invalid")
            reservation["lot_ref"] = destination_ref
            return

        if event_type == "gameplay.holdings.transferred":
            source_ref, destination_ref = payload.get("src"), payload.get("dst")
            source, destination = _lot(lots, source_ref), _lot(lots, destination_ref)
            amount = _amount(payload.get("amount"), "holdings_amount_invalid")
            if (source_ref == destination_ref or source["item_ref"] != destination["item_ref"]
                    or amount > source["quantity"] - _reserved_for(reservations, source_ref)):
                raise HoldingsError("holdings_transfer_invalid")
            if not _valid_text(payload.get("step_ref")):
                raise HoldingsError("holdings_transfer_invalid")
            source["quantity"] -= amount
            destination["quantity"] += amount
            return

        if event_type in {"gameplay.holdings.consumed", "gameplay.holdings.lost"}:
            lot_ref = payload.get("lot_ref")
            lot = _lot(lots, lot_ref)
            amount = _amount(payload.get("amount"), "holdings_amount_invalid")
            if (amount > lot["quantity"] - _reserved_for(reservations, lot_ref)
                    or not _valid_text(payload.get("reason_code"))):
                raise HoldingsError("holdings_insufficient_available")
            lot["quantity"] -= amount
            return

        if event_type == "gameplay.holdings.split":
            source_ref = payload.get("source_lot_ref")
            source = _lot(lots, source_ref)
            result_refs, amounts = payload.get("result_lot_refs"), payload.get("amounts")
            if (not isinstance(result_refs, list) or len(result_refs) != 1
                    or not isinstance(amounts, list) or len(amounts) != 1
                    or _reserved_for(reservations, source_ref) != 0
                    or any(not isinstance(ref, str) or not ref or ref in lots for ref in result_refs)):
                raise HoldingsError("holdings_split_invalid")
            normalized = [_amount(value, "holdings_amount_invalid") for value in amounts]
            if normalized[0] >= source["quantity"]:
                raise HoldingsError("holdings_split_quantity_mismatch")
            source["quantity"] -= normalized[0]
            lots[result_refs[0]] = {**source, "quantity": normalized[0]}
            return

        if event_type == "gameplay.holdings.merged":
            source_refs, result_ref = payload.get("source_lot_refs"), payload.get("result_lot_ref")
            if (not isinstance(source_refs, list) or not 2 <= len(source_refs) <= 32
                    or len(set(source_refs)) != len(source_refs)
                    or not isinstance(result_ref, str) or not result_ref or result_ref in lots
                    or any(ref not in lots for ref in source_refs)
                    or any(_reserved_for(reservations, ref) != 0 for ref in source_refs)):
                raise HoldingsError("holdings_merge_invalid")
            rows = [lots[ref] for ref in source_refs]
            if any((row["item_ref"], row["container_ref"]) !=
                   (rows[0]["item_ref"], rows[0]["container_ref"]) for row in rows[1:]):
                raise HoldingsError("holdings_merge_incompatible")
            lots[result_ref] = {
                **rows[0],
                "quantity": sum((row["quantity"] for row in rows), Decimal(0)),
            }
            for ref in source_refs:
                del lots[ref]
            return

        raise HoldingsError("holdings_event_type_invalid")

    @staticmethod
    def _validate_capacities(lots, definition) -> None:
        totals: dict[str, Decimal] = {}
        for row in lots.values():
            container_ref = row["container_ref"]
            totals[container_ref] = totals.get(container_ref, Decimal(0)) + row["quantity"]
        if any(total > definition.container_capacities[container_ref]
               for container_ref, total in totals.items()
               if container_ref in definition.container_capacities):
            raise HoldingsError("holdings_capacity_exceeded")


class HoldingsAuthorityService:
    def __init__(
        self,
        *,
        store: GameplayEventStore,
        definition: HoldingsDefinition,
        principal_ref: str,
        source_rule_ref: str = "holdings-runtime:owner-command@1",
    ) -> None:
        if not principal_ref or not source_rule_ref:
            raise HoldingsError("holdings_authority_invalid")
        self._store = store
        self._definition = definition
        self._principal_ref = principal_ref
        self._source_rule_ref = source_rule_ref
        self._projector = HoldingsProjector()

    def create_lot(self, *, lot_ref, quantity, container_ref, **command):
        amount = _amount(quantity, "holdings_quantity_invalid")
        _require_text(lot_ref, "holdings_lot_ref_invalid")
        _require_text(container_ref, "holdings_container_ref_invalid")
        request = {
            "lot_ref": lot_ref,
            "item_ref": self._definition.item_ref,
            "quantity": _decimal_text(amount),
            "container_ref": container_ref,
        }
        duplicate = self._replay_duplicate("gameplay.holdings.lot_created", request, command)
        if duplicate is not None:
            return duplicate
        projection = self._read()
        if lot_ref in projection.lots:
            raise HoldingsError("holdings_lot_exists")
        self._check_capacity(container_ref, amount, projection)
        return self._commit(
            "gameplay.holdings.lot_created",
            request,
            request,
            command,
        )

    def reserve(self, *, lot_ref, reservation_ref, amount, **command):
        quantity = _amount(amount, "holdings_amount_invalid")
        _require_text(lot_ref, "holdings_lot_ref_invalid")
        _require_text(reservation_ref, "holdings_reservation_ref_invalid")
        if command.get("idempotency_key") != reservation_ref:
            raise HoldingsError("holdings_reservation_idempotency_key_mismatch")
        request = {"lot_ref": lot_ref, "reservation_ref": reservation_ref,
                   "amount": _decimal_text(quantity)}
        duplicate = self._replay_duplicate("gameplay.holdings.reserved", request, command)
        if duplicate is not None:
            return duplicate
        projection = self._read()
        lot = _required_lot(projection, lot_ref)
        if reservation_ref in projection.reservations or quantity > lot.available_quantity:
            raise HoldingsError("holdings_insufficient_available")
        return self._commit(
            "gameplay.holdings.reserved",
            request,
            request,
            command,
        )

    def release(self, *, reservation_ref, **command):
        _require_text(reservation_ref, "holdings_reservation_ref_invalid")
        request = {"reservation_ref": reservation_ref}
        duplicate = self._replay_duplicate(
            "gameplay.holdings.reservation_released", request, command
        )
        if duplicate is not None:
            return duplicate
        projection = self._read()
        reservation = projection.reservations.get(reservation_ref)
        if reservation is None:
            raise HoldingsError("holdings_reservation_unknown")
        return self._commit(
            "gameplay.holdings.reservation_released",
            {"lot_ref": reservation.lot_ref, "reservation_ref": reservation_ref,
             "amount": _decimal_text(reservation.amount)},
            request,
            command,
        )

    def settle_reservation(self, *, reservation_ref, amount, reason_code, **command):
        _require_text(reservation_ref, "holdings_reservation_ref_invalid")
        _require_text(reason_code, "holdings_reason_code_invalid")
        quantity = _amount(amount, "holdings_amount_invalid", allow_zero=True)
        request = {"reservation_ref": reservation_ref, "amount": _decimal_text(quantity),
                   "reason_code": reason_code}
        duplicate = self._replay_duplicate(
            "gameplay.holdings.reservation_settled", request, command
        )
        if duplicate is not None:
            return duplicate
        projection = self._read()
        reservation = projection.reservations.get(reservation_ref)
        if reservation is None or quantity > reservation.amount or not reason_code:
            raise HoldingsError("holdings_reservation_amount_invalid")
        return self._commit(
            "gameplay.holdings.reservation_settled",
            {"lot_ref": reservation.lot_ref, "reservation_ref": reservation_ref,
             "amount": _decimal_text(quantity), "reason_code": reason_code},
            request,
            command,
        )

    def transfer(self, *, source_lot_ref, destination_lot_ref, amount, step_ref=None, **command):
        quantity = _amount(amount, "holdings_amount_invalid")
        _require_text(source_lot_ref, "holdings_lot_ref_invalid")
        _require_text(destination_lot_ref, "holdings_lot_ref_invalid")
        _require_text(step_ref, "holdings_step_ref_invalid")
        request = {"source_lot_ref": source_lot_ref,
                   "destination_lot_ref": destination_lot_ref,
                   "amount": _decimal_text(quantity), "step_ref": step_ref}
        duplicate = self._replay_duplicate("gameplay.holdings.transferred", request, command)
        if duplicate is not None:
            return duplicate
        projection = self._read()
        source, destination = _required_lot(projection, source_lot_ref), _required_lot(
            projection, destination_lot_ref
        )
        if (source_lot_ref == destination_lot_ref or source.item_ref != destination.item_ref
                or source.unit_ref != destination.unit_ref):
            raise HoldingsError("holdings_transfer_invalid")
        if quantity > source.available_quantity:
            raise HoldingsError("holdings_insufficient_available")
        if source.container_ref != destination.container_ref:
            self._check_capacity(destination.container_ref, quantity, projection)
        payload = {"src": source_lot_ref, "dst": destination_lot_ref,
                   "amount": _decimal_text(quantity)}
        payload["step_ref"] = step_ref
        return self._commit("gameplay.holdings.transferred", payload, request, command)

    def consume(self, *, lot_ref, amount, reason_code, **command):
        quantity = _amount(amount, "holdings_amount_invalid")
        _require_text(lot_ref, "holdings_lot_ref_invalid")
        _require_text(reason_code, "holdings_reason_code_invalid")
        request = {"lot_ref": lot_ref, "amount": _decimal_text(quantity),
                   "reason_code": reason_code}
        duplicate = self._replay_duplicate("gameplay.holdings.consumed", request, command)
        if duplicate is not None:
            return duplicate
        lot = _required_lot(self._read(), lot_ref)
        if quantity > lot.available_quantity or not reason_code:
            raise HoldingsError("holdings_insufficient_available")
        return self._commit(
            "gameplay.holdings.consumed",
            request,
            request,
            command,
        )

    def lose(self, *, lot_ref, amount, reason_code, **command):
        quantity = _amount(amount, "holdings_amount_invalid")
        _require_text(lot_ref, "holdings_lot_ref_invalid")
        _require_text(reason_code, "holdings_reason_code_invalid")
        request = {"lot_ref": lot_ref, "amount": _decimal_text(quantity),
                   "reason_code": reason_code}
        duplicate = self._replay_duplicate("gameplay.holdings.lost", request, command)
        if duplicate is not None:
            return duplicate
        lot = _required_lot(self._read(), lot_ref)
        if quantity > lot.available_quantity or not reason_code:
            raise HoldingsError("holdings_insufficient_available")
        return self._commit(
            "gameplay.holdings.lost",
            request,
            request,
            command,
        )

    def transfer_reservation(self, *, reservation_ref, destination_lot_ref, **command):
        _require_text(reservation_ref, "holdings_reservation_ref_invalid")
        _require_text(destination_lot_ref, "holdings_lot_ref_invalid")
        request = {"reservation_ref": reservation_ref,
                   "destination_lot_ref": destination_lot_ref}
        duplicate = self._replay_duplicate(
            "gameplay.holdings.reservation_transferred", request, command
        )
        if duplicate is not None:
            return duplicate
        projection = self._read()
        reservation = projection.reservations.get(reservation_ref)
        destination = _required_lot(projection, destination_lot_ref)
        if reservation is None:
            raise HoldingsError("holdings_reservation_unknown")
        source = _required_lot(projection, reservation.lot_ref)
        if (reservation.lot_ref == destination_lot_ref
                or source.item_ref != destination.item_ref
                or reservation.amount > destination.available_quantity):
            raise HoldingsError("holdings_reservation_transfer_invalid")
        return self._commit(
            "gameplay.holdings.reservation_transferred",
            {"lot_ref": reservation.lot_ref, "destination_lot_ref": destination_lot_ref,
             "reservation_ref": reservation_ref, "amount": _decimal_text(reservation.amount)},
            request,
            command,
        )

    def split(self, *, source_lot_ref, result_lot_ref, amount, **command):
        _require_text(source_lot_ref, "holdings_lot_ref_invalid")
        _require_text(result_lot_ref, "holdings_lot_ref_invalid")
        quantity = _amount(amount, "holdings_amount_invalid")
        request = {"source_lot_ref": source_lot_ref, "result_lot_refs": [result_lot_ref],
                   "amounts": [_decimal_text(quantity)]}
        duplicate = self._replay_duplicate("gameplay.holdings.split", request, command)
        if duplicate is not None:
            return duplicate
        projection = self._read()
        source = _required_lot(projection, source_lot_ref)
        if (result_lot_ref in projection.lots or source.reserved_quantity != 0
                or quantity >= source.quantity):
            raise HoldingsError("holdings_split_invalid")
        return self._commit(
            "gameplay.holdings.split",
            request,
            request,
            command,
        )

    def merge(self, *, source_lot_refs, result_lot_ref, **command):
        _require_text(result_lot_ref, "holdings_lot_ref_invalid")
        refs = tuple(source_lot_refs)
        if any(not _valid_text(ref) for ref in refs):
            raise HoldingsError("holdings_merge_invalid")
        request = {"source_lot_refs": list(refs), "result_lot_ref": result_lot_ref}
        duplicate = self._replay_duplicate("gameplay.holdings.merged", request, command)
        if duplicate is not None:
            return duplicate
        projection = self._read()
        lots = tuple(_required_lot(projection, ref) for ref in refs)
        if (not 2 <= len(refs) <= 32 or len(set(refs)) != len(refs)
                or result_lot_ref in projection.lots
                or any(lot.reserved_quantity != 0 for lot in lots)
                or any((lot.item_ref, lot.unit_ref, lot.container_ref) !=
                       (lots[0].item_ref, lots[0].unit_ref, lots[0].container_ref)
                       for lot in lots[1:])):
            raise HoldingsError("holdings_merge_incompatible")
        return self._commit(
            "gameplay.holdings.merged",
            request,
            request,
            command,
        )

    def _read(self) -> HoldingsProjection:
        return self._projector.rebuild(
            self._store.read_stream(self._definition.fact_type), definition=self._definition
        )

    def _check_capacity(self, container_ref, amount, projection):
        capacity = self._definition.container_capacities.get(container_ref)
        if capacity is not None:
            current = sum((lot.quantity for lot in projection.lots.values()
                           if lot.container_ref == container_ref), Decimal(0))
            if current + amount > capacity:
                raise HoldingsError("holdings_capacity_exceeded")

    def _replay_duplicate(self, event_type, request_payload, command):
        command_id = command.get("command_id")
        idempotency_key = command.get("idempotency_key")
        expected_revision = command.get("expected_revision")
        if (not all(_valid_text(value) for value in
                    (command_id, idempotency_key, command.get("causation_id"),
                     command.get("correlation_id")))
                or type(expected_revision) is not int or expected_revision < 0):
            raise HoldingsError("holdings_command_identity_invalid")
        digest_payload = {
            "command_id": command_id,
            "fact_type": self._definition.fact_type,
            "event_type": event_type,
            "request": request_payload,
            "expected_revision": expected_revision,
        }
        digest = "sha256:" + sha256(_canonical_json(digest_payload)).hexdigest()
        return replay_duplicate(
            self._store,
            principal=self._principal_ref,
            idempotency_key=idempotency_key,
            payload_digest=digest,
            error_factory=HoldingsError,
            missing_result_code="holdings_idempotency_missing_result",
            validate_receipt=True,
        )

    def _commit(self, event_type, payload, request_payload, command):
        command_id = command["command_id"]
        idempotency_key = command["idempotency_key"]
        expected_revision = command["expected_revision"]
        causation_id = command["causation_id"]
        correlation_id = command["correlation_id"]
        digest_payload = {
            "command_id": command_id,
            "fact_type": self._definition.fact_type,
            "event_type": event_type,
            "request": request_payload,
            "expected_revision": expected_revision,
        }
        digest = "sha256:" + sha256(_canonical_json(digest_payload)).hexdigest()
        duplicate = replay_duplicate(
            self._store,
            principal=self._principal_ref,
            idempotency_key=idempotency_key,
            payload_digest=digest,
            error_factory=HoldingsError,
            missing_result_code="holdings_idempotency_missing_result",
            validate_receipt=True,
        )
        if duplicate is not None:
            return duplicate

        event = {
            "event_id": f"evt:{command_id}:holdings",
            "event_type": event_type,
            "schema_version": 1,
            "stream_id": self._definition.fact_type,
            "stream_revision": 0,
            "global_sequence": 0,
            "transaction_id": f"transaction:{command_id}",
            "command_id": command_id,
            "causation_id": causation_id,
            "correlation_id": correlation_id,
            "visibility_policy": "authority_only",
            "payload": payload,
        }
        batch = OwnerCommitBuilder.build(
            principal_ref=self._principal_ref,
            command_id=command_id,
            transaction_id=f"transaction:{command_id}",
            idempotency_key=idempotency_key,
            payload_digest=digest,
            events=[event],
            expected_stream_revisions={self._definition.fact_type: expected_revision},
            pinned_revisions={self._definition.fact_type: expected_revision},
            result_digest=digest,
        )
        fragment = OwnerAuthorizedFragment(
            fragment_id=f"fragment:holdings:{command_id}",
            owner_principal_ref=self._principal_ref,
            source_rule_ref=self._source_rule_ref,
            expected_revisions={self._definition.fact_type: expected_revision},
            read_set_revisions={self._definition.fact_type: expected_revision},
            event_specs={self._definition.fact_type: ((event_type, payload),)},
            event_visibility_policies={self._definition.fact_type: ("authority_only",)},
            pinned_revisions={self._definition.fact_type: expected_revision},
        )
        batch["owner_fragments"] = [fragment.model_dump(mode="python")]
        result = self._store.append_batch(batch)
        if not result.committed:
            raise HoldingsError(
                result.failure.error_code if result.failure is not None else "holdings_append_rejected"
            )
        return result


def _lot(lots, lot_ref):
    lot = lots.get(lot_ref) if isinstance(lot_ref, str) else None
    if lot is None:
        raise HoldingsError("holdings_lot_unknown")
    return lot


def _required_lot(projection, lot_ref):
    _require_text(lot_ref, "holdings_lot_ref_invalid")
    lot = projection.lots.get(lot_ref)
    if lot is None:
        raise HoldingsError("holdings_lot_unknown")
    return lot


def _reservation(reservations, payload):
    reservation_ref = payload.get("reservation_ref")
    reservation = reservations.get(reservation_ref) if isinstance(reservation_ref, str) else None
    if reservation is None or payload.get("lot_ref") != reservation["lot_ref"]:
        raise HoldingsError("holdings_reservation_unknown")
    return reservation


def _remove_reservation(reservations, payload):
    reservation = _reservation(reservations, payload)
    amount = _amount(payload.get("amount"), "holdings_amount_invalid")
    if amount != reservation["amount"]:
        raise HoldingsError("holdings_reservation_amount_invalid")
    del reservations[payload["reservation_ref"]]


def _reserved_for(reservations, lot_ref):
    return sum((reservation["amount"] for reservation in reservations.values()
                if reservation["lot_ref"] == lot_ref), Decimal(0))


def _amount(value, error_code, *, allow_zero=False):
    if isinstance(value, bool) or isinstance(value, float):
        raise HoldingsError(error_code)
    try:
        amount = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise HoldingsError(error_code) from exc
    if not amount.is_finite() or amount < 0 or (amount == 0 and not allow_zero):
        raise HoldingsError(error_code)
    return amount


def _decimal_text(value: Decimal) -> str:
    normalized = value.normalize()
    return format(normalized, "f") if normalized else "0"


def _valid_text(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def _require_text(value: object, error_code: str) -> str:
    if not _valid_text(value):
        raise HoldingsError(error_code)
    return value


def _canonical_json(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
