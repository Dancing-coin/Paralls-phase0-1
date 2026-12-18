"""Morale refolds from committed garrison and LifeState history."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Callable, Mapping

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.life_state_runtime import canonical_life_state_payload
from app.gameplay.models import AppendBatchResult, GameplayEvent, GameplayFailure
from app.gameplay.owner_runtime_base import replay_duplicate
from app.gameplay.organization_government_social_platform_runtime import (
    OrganizationGarrisonRosterSnapshot,
    organization_garrison_roster_at,
)
from app.gameplay.pool_runtime import PoolAuthorityService, PoolDefinition, PoolError, PoolProjector
from app.gameplay.pool_event_schema import POOL_EVENT_TYPES


_MORALE_PRINCIPAL = "actor_gameplay.morale_domain"
_LIFE_EVENT = "gameplay.character.life_state_changed"
_LIFE_PRINCIPALS = {
    "alive": "authority:character:life-state:presence-admission",
    "dead": "authority:character:life-state",
}


def calculate_morale_percentage(
    living_count: int, member_count: int, decimal_places: int | None = None,
) -> Decimal:
    if (
        type(living_count) is not int
        or type(member_count) is not int
        or member_count <= 0
        or not 0 <= living_count <= member_count
        or (
            decimal_places is not None
            and (type(decimal_places) is not int or decimal_places < 0)
        )
    ):
        raise ValueError("morale_refold_input_invalid")
    percentage = Decimal(living_count * 100) / Decimal(member_count)
    if decimal_places is None:
        return percentage
    return percentage.quantize(Decimal(1).scaleb(-decimal_places), rounding=ROUND_HALF_UP)


class MoraleRefoldAuthority:
    """Commit one siege morale Pool refold for each canonical casualty event."""

    def __init__(
        self,
        *,
        store: GameplayEventStore,
        definitions: Mapping[tuple[str, str], PoolDefinition],
        refold_resolver: Callable[[int, int], Decimal] = calculate_morale_percentage,
    ) -> None:
        if not definitions:
            raise ValueError("morale_refold_definition_invalid")
        for (organization_ref, role_ref), definition in definitions.items():
            if (
                not organization_ref.startswith("organization:")
                or not role_ref.startswith("role:")
                or definition.lower != Decimal("0")
                or definition.upper != Decimal("100")
                or definition.aggregation_mode != "distribution"
                or (
                    refold_resolver is calculate_morale_percentage
                    and definition.refold_model_ref != "morale_refold@1"
                )
            ):
                raise ValueError("morale_refold_definition_invalid")
        self.store = store
        self._definitions = dict(definitions)
        self._refold_resolver = refold_resolver
        self._pool = PoolAuthorityService(
            store=store,
            definitions=tuple(self._definitions.values()),
            owner_ref=_MORALE_PRINCIPAL,
            principal_ref=_MORALE_PRINCIPAL,
        )

    def initialize(
        self,
        *,
        organization_ref: str,
        role_ref: str,
        command_id: str,
        idempotency_key: str,
        event_time: int | None = None,
    ) -> AppendBatchResult:
        definition = self._definition(organization_ref, role_ref)
        return self._pool.initialize(
            definition=definition,
            command_id=command_id,
            idempotency_key=idempotency_key,
            causation_id=f"morale-init:{organization_ref}:{role_ref}",
            correlation_id=f"siege:{organization_ref}",
            event_time=event_time,
        )

    def refold_after_casualty(self, *, death_event_id: str) -> AppendBatchResult:
        try:
            death = self.store.get_event(death_event_id)
        except KeyError:
            return self._reject(death_event_id, "morale_death_source_unknown")
        actor_ref = self._verified_casualty_actor(death)
        if actor_ref is None:
            return self._reject(death_event_id, "morale_death_source_invalid")

        command_id = f"morale-refold:{death.event_id}"
        prior = self._replay_casualty_receipt(command_id=command_id, death_event_id=death.event_id)
        if prior is not None:
            return prior

        selected: tuple[tuple[str, str], PoolDefinition] | None = None
        roster: OrganizationGarrisonRosterSnapshot | None = None
        for key, definition in self._definitions.items():
            snapshot = organization_garrison_roster_at(
                self.store,
                organization_ref=key[0],
                role_ref=key[1],
                global_sequence=death.global_sequence,
            )
            if snapshot is not None and actor_ref in snapshot.member_refs:
                if selected is not None:
                    return self._reject(command_id, "morale_garrison_ambiguous")
                selected, roster = (key, definition), snapshot
        if selected is None or roster is None:
            return self._reject(command_id, "morale_input_unknown")

        states: dict[str, str] = {}
        input_pins = {roster.source_stream_id: roster.source_stream_revision}
        current_reads = {
            roster.source_stream_id: self.store.get_stream_head(roster.source_stream_id),
        }
        for member_ref in roster.member_refs:
            stream_id = f"gameplay:character:life:{member_ref}"
            history = [
                event for event in self.store.read_stream(stream_id)
                if event.global_sequence <= death.global_sequence
            ]
            state = self._life_state_at(member_ref, history)
            if state is None:
                return self._reject(command_id, "morale_input_unknown")
            states[member_ref] = state[0]
            input_pins[stream_id] = state[1]
            current_reads[stream_id] = self.store.get_stream_head(stream_id)

        if states.get(actor_ref) != "dead":
            return self._reject(command_id, "morale_death_not_in_roster_history")

        definition = selected[1]
        try:
            target = self._refold_resolver(
                sum(state == "alive" for state in states.values()), len(states),
            )
        except (ValueError, InvalidOperation, KeyError, TypeError):
            return self._reject(command_id, "morale_refold_output_invalid")
        if not target.is_finite() or not definition.lower <= target <= definition.upper:
            return self._reject(command_id, "morale_refold_output_invalid")

        if not self.store.read_stream(definition.fact_type):
            initialized = self.initialize(
                organization_ref=selected[0][0],
                role_ref=selected[0][1],
                command_id=f"morale-init:{selected[0][0]}:{selected[0][1]}",
                idempotency_key=f"morale-init:{selected[0][0]}:{selected[0][1]}",
                event_time=death.event_time,
            )
            if not initialized.committed:
                return initialized
        projection = self.projection(definition.fact_type)
        try:
            result = self._pool.adjust(
                fact_type=definition.fact_type,
                delta=target - projection.value,
                reason_code="manual_authority",
                command_id=command_id,
                idempotency_key=command_id,
                expected_revision=projection.source_revision,
                causation_id=death.event_id,
                correlation_id=f"siege:{selected[0][0]}",
                model_ref=definition.refold_model_ref,
                input_revision_vector=input_pins,
                read_stream_revisions=current_reads,
                event_time=death.event_time,
            )
        except PoolError as exc:
            if str(exc) not in ("idempotency_key_reused", "revision_conflict"):
                raise
            prior = self._replay_casualty_receipt(command_id=command_id, death_event_id=death.event_id)
            if prior is None:
                raise
            return prior
        if result.idempotency_status == "duplicate_replayed":
            prior = self._replay_casualty_receipt(command_id=command_id, death_event_id=death.event_id)
            if prior is None:
                return self._reject(command_id, "morale_idempotency_missing_result")
            return prior
        return result

    def _replay_casualty_receipt(self, *, command_id: str, death_event_id: str) -> AppendBatchResult | None:
        record = self.store.get_idempotency_record(_MORALE_PRINCIPAL, command_id)
        if record is None:
            return None
        try:
            prior = replay_duplicate(
                self.store,
                principal=_MORALE_PRINCIPAL,
                idempotency_key=command_id,
                payload_digest=record.payload_digest,
                error_factory=PoolError,
                missing_result_code="morale_idempotency_missing_result",
                transaction_mismatch_code="morale_replay_transaction_mismatch",
                event_count_mismatch_code="morale_replay_event_count_mismatch",
                event_missing_code="morale_replay_event_missing",
                expected_event_types=("gameplay.pool.adjusted",),
                expected_command_id=command_id,
                expected_transaction_id=f"tx:{command_id}",
            )
            if prior is not None and self.store.get_event(prior.committed_event_ids[0]).causation_id != death_event_id:
                return self._reject(command_id, "idempotency_key_reused")
        except PoolError as exc:
            return self._reject(command_id, str(exc))
        return prior

    def projection(self, fact_type: str):
        definition = next((row for row in self._definitions.values() if row.fact_type == fact_type), None)
        if definition is None:
            raise PoolError("pool_fact_type_unknown")
        return PoolProjector().rebuild_from_store(
            self.store, fact_type, definitions={fact_type: definition},
        )

    def fact_type_for_scope(self, organization_ref: str, role_ref: str) -> str | None:
        definition = self._definitions.get((organization_ref, role_ref))
        return definition.fact_type if definition is not None else None

    def projection_at(
        self,
        fact_type: str,
        *,
        organization_ref: str,
        role_ref: str,
        as_of_tick: int,
        source_revision: int | None = None,
    ) -> tuple[object, int, dict[str, int]] | None:
        if type(as_of_tick) is not int or as_of_tick < 0:
            raise PoolError("morale_read_tick_invalid")
        if source_revision is not None and (
            type(source_revision) is not int or source_revision < 1
        ):
            raise PoolError("morale_read_revision_invalid")
        definition = self._definitions.get((organization_ref, role_ref))
        if definition is None or definition.fact_type != fact_type:
            return None

        events = self.store.read_stream(fact_type)
        if (not events
                or any(event.event_time is None for event in events)
                or any(event.event_time > next_event.event_time
                       for event, next_event in zip(events, events[1:]))):
            return None
        eligible = [event for event in events if event.event_time <= as_of_tick]
        if source_revision is not None:
            eligible = [event for event in eligible if event.stream_revision <= source_revision]
            if not eligible or eligible[-1].stream_revision != source_revision:
                return None
        if not eligible:
            return None

        for event in eligible:
            transaction = self.store.get_transaction(event.transaction_id)
            if (transaction is None
                    or transaction.idempotency_record.principal_ref != _MORALE_PRINCIPAL
                    or event.visibility_policy != "authority_only"
                    or event.event_type not in POOL_EVENT_TYPES):
                return None
            if any(
                committed.stream_id != fact_type
                or committed.event_type not in POOL_EVENT_TYPES
                or committed.event_time != event.event_time
                for committed in transaction.events
            ):
                return None
            input_revisions = {
                stream_id.removeprefix("input:"): revision
                for stream_id, revision in transaction.pinned_revisions.items()
                if stream_id.startswith("input:")
            }
            if (event.event_type == "gameplay.pool.adjusted"
                    and (event.payload.get("model_ref") != definition.refold_model_ref or not input_revisions)):
                return None
            if any(
                transaction.read_stream_revisions.get(stream_id, -1) < revision
                for stream_id, revision in input_revisions.items()
            ):
                return None
            try:
                receipt = replay_duplicate(
                    self.store,
                    principal=_MORALE_PRINCIPAL,
                    idempotency_key=transaction.idempotency_record.idempotency_key,
                    payload_digest=transaction.idempotency_record.payload_digest,
                    error_factory=PoolError,
                    missing_result_code="morale_read_receipt_missing",
                    transaction_mismatch_code="morale_read_receipt_mismatch",
                    event_count_mismatch_code="morale_read_receipt_event_count_mismatch",
                    event_missing_code="morale_read_receipt_event_missing",
                    expected_command_id=event.command_id,
                    expected_transaction_id=event.transaction_id,
                )
            except PoolError:
                return None
            if receipt is None or event.event_id not in receipt.committed_event_ids:
                return None

        try:
            projection = PoolProjector().rebuild_from_store(
                self.store, fact_type, events=eligible,
                definitions={fact_type: definition},
            )
        except PoolError:
            return None
        latest_transaction = self.store.get_transaction(eligible[-1].transaction_id)
        if latest_transaction is None:
            return None
        source_revision_vector = {
            stream_id.removeprefix("input:"): revision
            for stream_id, revision in latest_transaction.pinned_revisions.items()
            if stream_id.startswith("input:")
        }
        source_revision_vector[fact_type] = projection.source_revision
        return projection, eligible[-1].event_time, source_revision_vector

    def _definition(self, organization_ref: str, role_ref: str) -> PoolDefinition:
        try:
            return self._definitions[(organization_ref, role_ref)]
        except KeyError as exc:
            raise PoolError("morale_garrison_unknown") from exc

    def _verified_casualty_actor(self, event: GameplayEvent) -> str | None:
        try:
            payload = canonical_life_state_payload(self.store, event)
        except ValueError:
            return None
        actor_ref = payload.get("actor_ref")
        if (
            event.event_type not in {_LIFE_EVENT, "gameplay.machine.transitioned"}
            or event.schema_version not in (1, 2)
            or event.visibility_policy != "project"
            or payload.get("to_state") != "dead"
            or not isinstance(actor_ref, str)
            or not actor_ref.startswith("character:")
            or event.stream_id != f"gameplay:character:life:{actor_ref}"
            or not self.store.transaction_owns_event(
                transaction_id=event.transaction_id,
                event_id=event.event_id,
                principal_ref=_LIFE_PRINCIPALS["dead"],
            )
        ):
            return None
        return actor_ref

    def _life_state_at(
        self, member_ref: str, events: list[GameplayEvent]
    ) -> tuple[str, int] | None:
        if not events:
            return None
        state = "unknown"
        previous_sequence = 0
        previous_revision = 0
        for event in events:
            try:
                payload = canonical_life_state_payload(self.store, event)
            except ValueError:
                return None
            target = payload.get("to_state")
            principal = _LIFE_PRINCIPALS.get(target)
            if (
                event.event_type not in {_LIFE_EVENT, "gameplay.machine.transitioned"}
                or event.schema_version not in (1, 2)
                or event.visibility_policy != "project"
                or event.stream_id != f"gameplay:character:life:{member_ref}"
                or payload.get("actor_ref") != member_ref
                or target not in {"alive", "dead"}
                or payload.get("from_state") != state
                or event.global_sequence <= previous_sequence
                or event.stream_revision != previous_revision + 1
                or not self.store.transaction_owns_event(
                    transaction_id=event.transaction_id,
                    event_id=event.event_id,
                    principal_ref=principal,
                )
            ):
                return None
            state = target
            previous_sequence = event.global_sequence
            previous_revision = event.stream_revision
        return state, previous_revision

    @staticmethod
    def _reject(command_id: str, code: str) -> AppendBatchResult:
        return AppendBatchResult(
            committed=False,
            transaction_id=f"transaction:{command_id}",
            command_id=command_id,
            idempotency_status="rejected",
            failure=GameplayFailure(
                error_code=code,
                message=code,
                failed_stage="morale_refold",
            ),
        )
