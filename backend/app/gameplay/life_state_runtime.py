"""Canonical LifeState admission from committed Population and case-death facts.

Activation plus Presence initializes alive; only a confirmed case-death writes
dead. This owner does not infer death from health or write Presence/Soul facts.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import AppendBatchResult, AtomicEventBatch, GameplayEvent, GameplayOutboxEntry
from app.gameplay.machine_runtime import evaluate_machine_transition
from app.gameplay.owner_runtime_base import replay_duplicate
from app.gameplay.settlement_plan import build_atomic_event_batch


_PRINCIPAL = "authority:character:life-state"
_SOURCE_EVENT = "gameplay.conflict.world_death_commit_confirmed"
_LIFE_EVENT = "gameplay.character.life_state_changed"
_POLICY = "policy:character-life-state-case-death@1"
_POLICY_V2 = "policy:character-life-state-case-death@2"
_SOURCE_PRINCIPAL = "authority:p5:investigation-conflict"
_PRESENCE_PRINCIPAL = "population.presence_authority"
_ALIVE_PRINCIPAL = "authority:character:life-state:presence-admission"
_MACHINE_EVENT = "gameplay.machine.transitioned"
_LIFE_STATE_FACT_TYPE = "fact:character:*:lifestate"
_LIFE_STATE_MACHINE = {
    "states": ("unknown", "alive", "dead"),
    "terminal_states": ("dead",),
    "transitions": (("unknown", "alive"), ("unknown", "dead"), ("alive", "dead")),
}


class LifeStateHistoryError(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def read_life_state_events(store: GameplayEventStore, actor_ref: str) -> tuple[GameplayEvent, ...]:
    """Read immutable legacy LifeState events followed by Machine v2 events."""
    stream_id = f"gameplay:character:life:{actor_ref}"
    events = tuple(sorted(store.read_stream(stream_id), key=lambda event: event.global_sequence))
    machine_cutover_seen = False
    state = "unknown"
    for event in events:
        if event.visibility_policy != "project":
            raise LifeStateHistoryError("life_state_history_invalid")
        if event.event_type == _LIFE_EVENT and event.schema_version in {1, 2}:
            if machine_cutover_seen:
                raise LifeStateHistoryError("life_state_legacy_event_after_cutover")
            if event.payload.get("actor_ref") != actor_ref:
                raise LifeStateHistoryError("life_state_history_invalid")
            target_state = event.payload.get("to_state")
        elif event.event_type == _MACHINE_EVENT and event.schema_version == 2:
            machine_cutover_seen = True
            payload = canonical_life_state_payload(store, event)
            from_state = payload.get("from_state")
            target_state = payload.get("to_state")
            if from_state != state:
                raise LifeStateHistoryError("life_state_history_invalid")
        else:
            raise LifeStateHistoryError("life_state_history_invalid")
        if target_state not in {"unknown", "alive", "dead"}:
            raise LifeStateHistoryError("life_state_history_invalid")
        state = target_state
    return events


def canonical_life_state_payload(
    store: GameplayEventStore, event: GameplayEvent, *, validate_receipt: bool = True,
    validate_sources: bool = True,
) -> dict[str, object]:
    """Return the domain fields of a legacy or validated Machine LifeState event."""
    if event.event_type == _LIFE_EVENT and event.schema_version in {1, 2}:
        actor_ref = event.payload.get("actor_ref")
        if (not isinstance(actor_ref, str)
                or event.stream_id != f"gameplay:character:life:{actor_ref}"):
            raise LifeStateHistoryError("life_state_history_invalid")
        return dict(event.payload)
    if (event.event_type != _MACHINE_EVENT or event.schema_version != 2
            or event.visibility_policy != "project"
            or set(event.payload) != {
                "fact_type", "from_state", "to_state", "condition_ref",
                "condition_revision", "evidence_refs",
            }
            or event.payload.get("fact_type") != _LIFE_STATE_FACT_TYPE):
        raise LifeStateHistoryError("life_state_history_invalid")

    stream_prefix = "gameplay:character:life:"
    actor_ref = event.stream_id.removeprefix(stream_prefix)
    condition_ref = event.payload.get("condition_ref")
    condition_revision = event.payload.get("condition_revision")
    evidence_refs = event.payload.get("evidence_refs")
    from_state = event.payload.get("from_state")
    to_state = event.payload.get("to_state")
    if (not actor_ref.startswith("character:")
            or event.stream_id != f"{stream_prefix}{actor_ref}"
            or not isinstance(condition_ref, str)
            or type(condition_revision) is not int
            or not isinstance(evidence_refs, list)
            or len(evidence_refs) != 2
            or any(not isinstance(reference, str) or not reference for reference in evidence_refs)):
        raise LifeStateHistoryError("life_state_history_invalid")

    transaction = store.get_transaction(event.transaction_id)
    if transaction is None:
        raise LifeStateHistoryError("life_state_receipt_invalid")
    if validate_receipt and (
        transaction.events != [event]
        or event.stream_revision < 1
        or transaction.expected_stream_revisions != {
            event.stream_id: event.stream_revision - 1,
        }
    ):
        raise LifeStateHistoryError("life_state_receipt_invalid")

    authority = CanonicalLifeStateAuthority(store=store)
    if (condition_ref == "policy:character-life-state-presence-admission@1"
            and condition_revision == 1 and from_state == "unknown" and to_state == "alive"):
        principal = _ALIVE_PRINCIPAL
        try:
            activation = store.get_event(evidence_refs[0])
            presence = store.get_event(evidence_refs[1])
        except KeyError as error:
            raise LifeStateHistoryError("life_state_history_invalid") from error
        world_ref = activation.payload.get("world_ref")
        incarnation = presence.payload.get("incarnation")
        read_revisions = {
            activation.stream_id: activation.stream_revision,
            presence.stream_id: presence.stream_revision,
        }
        pinned_revisions = {
            "activation": activation.stream_revision,
            "presence": presence.stream_revision,
        }
        if (activation.event_type != "population.activation.committed"
                or presence.event_type != "population.presence.spawned"
                or presence.payload.get("character_ref") != actor_ref
                or activation.payload.get("profile_ref") != actor_ref
                or not isinstance(world_ref, str)
                or presence.payload.get("world_ref") != world_ref
                or presence.payload.get("source_activation_event_id") != activation.event_id
                or activation.stream_id != f"population:{world_ref}"
                or presence.stream_id != f"presence:{world_ref}"
                or activation.global_sequence >= presence.global_sequence
                or presence.global_sequence >= event.global_sequence
                or type(incarnation) is not int or incarnation < 1
                or validate_sources and not authority._activation_owned(activation)
                or validate_sources and not authority._presence_owned(presence)):
            raise LifeStateHistoryError("life_state_history_invalid")
        payload = {
            "actor_ref": actor_ref,
            "world_ref": world_ref,
            "incarnation": incarnation,
            "from_state": from_state,
            "to_state": to_state,
            "source_activation_event_id": activation.event_id,
            "source_presence_event_id": presence.event_id,
            "source_activation_revision": activation.stream_revision,
            "source_presence_revision": presence.stream_revision,
            "policy_revision": condition_ref,
            "visibility_policy": event.visibility_policy,
        }
    elif (condition_ref == _POLICY_V2 and condition_revision == 2
            and from_state in {"unknown", "alive"} and to_state == "dead"):
        principal = _PRINCIPAL
        try:
            confirmation = store.get_event(evidence_refs[0])
            terminal = store.get_event(evidence_refs[1])
        except KeyError as error:
            raise LifeStateHistoryError("life_state_history_invalid") from error
        read_revisions = {confirmation.stream_id: confirmation.stream_revision}
        pinned_revisions = {"confirmation": confirmation.stream_revision}
        if (confirmation.event_type != _SOURCE_EVENT
                or confirmation.payload.get("confirmed") is not True
                or confirmation.payload.get("target_actor_ref") != actor_ref
                or confirmation.payload.get("source_event_id") != terminal.event_id
                or confirmation.payload.get("source_revision") != terminal.stream_revision
                or terminal.event_type != "gameplay.conflict.terminal_outcome_recorded"
                or terminal.payload.get("terminal_kind") != "case_death"
                or terminal.payload.get("actor_ref") != actor_ref
                or terminal.stream_id != confirmation.stream_id
                or terminal.global_sequence >= confirmation.global_sequence
                or confirmation.global_sequence >= event.global_sequence
                or validate_sources and not authority._source_owned(confirmation)
                or validate_sources and not authority._source_owned(terminal)):
            raise LifeStateHistoryError("life_state_history_invalid")
        payload = {
            "actor_ref": actor_ref,
            "from_state": from_state,
            "to_state": to_state,
            "source_confirmation_event_id": confirmation.event_id,
            "source_confirmation_revision": confirmation.stream_revision,
            "policy_revision": condition_ref,
            "visibility_policy": event.visibility_policy,
        }
    else:
        raise LifeStateHistoryError("life_state_history_invalid")

    if validate_receipt and (
        transaction.idempotency_record.principal_ref != principal
        or transaction.read_stream_revisions != read_revisions
        or transaction.pinned_revisions != pinned_revisions
        or not store.transaction_owns_event(
                transaction_id=event.transaction_id,
                event_id=event.event_id,
                principal_ref=principal,
            )
    ):
        raise LifeStateHistoryError("life_state_receipt_invalid")
    return payload


def _machine_transition_payload(
    *, from_state: str, to_state: str, condition_ref: str, evidence_refs: tuple[str, ...],
) -> dict[str, object]:
    condition_revision = int(condition_ref.rsplit("@", maxsplit=1)[1])
    decision = evaluate_machine_transition(
        fact_type_ref=_LIFE_STATE_FACT_TYPE,
        machine=_LIFE_STATE_MACHINE,
        current_state=from_state,
        target_state=to_state,
        condition_ref=condition_ref,
        condition_revision=condition_revision,
        condition_result="true",
        evidence_refs=evidence_refs,
    )
    if decision.event_type != _MACHINE_EVENT or decision.event_schema_version != 2:
        raise ValueError("life_state_machine_transition_unexpected")
    if decision.event_payload is None:
        raise ValueError("life_state_machine_payload_missing")
    return dict(decision.event_payload)


_FACT = "fact:character:*:lifestate"
_MODEL = "life_state_transition@1"


def life_state_transition(inputs: Mapping[str, Any], params: Mapping[str, Any]) -> str:
    command = inputs["life_state_command@1"]
    transition = (command["from_state"], command["to_state"])
    if transition not in params["transitions"]:
        return "life_state_transition_invalid"
    return command["to_state"]


@dataclass(frozen=True)
class LifeStateCallerResult:
    result: AppendBatchResult
    source_event_id: str | None = None


class CanonicalLifeStateAuthority:
    """Owner for initial alive and explicit confirmed case-death transitions."""

    def __init__(self, *, store: GameplayEventStore) -> None:
        self._store = store

    def initialize_alive_from_presence(
        self, *, activation_event_id: str, presence_event_id: str,
        expected_activation_revision: int, expected_presence_revision: int,
        command_id: str, idempotency_key: str, causation_id: str,
        correlation_id: str,
    ) -> AppendBatchResult:
        """Admit the first entity incarnation as alive from two committed facts.

        Activation alone is insufficient.  The owner re-reads both source
        events and appends a separate canonical LifeState fact with both
        source refs pinned in the shared store.
        """
        if any(type(value) is not int or value < 0 for value in
               (expected_activation_revision, expected_presence_revision)):
            return self._reject(command_id, "life_state_presence_revision_invalid")
        try:
            activation = self._store.get_event(activation_event_id)
            presence = self._store.get_event(presence_event_id)
        except KeyError:
            return self._reject(command_id, "life_state_presence_source_missing")
        if (activation.event_type != "population.activation.committed"
                or activation.visibility_policy != "project"
                or activation.stream_revision != expected_activation_revision
                or presence.event_type != "population.presence.spawned"
                or presence.visibility_policy != "project"
                or presence.stream_revision != expected_presence_revision
                or presence.payload.get("source_activation_event_id") != activation_event_id
                or activation.payload.get("profile_ref") != presence.payload.get("character_ref")
                or activation.payload.get("world_ref") != presence.payload.get("world_ref")
                or activation.stream_id != f"population:{activation.payload.get('world_ref')}"
                or presence.stream_id != f"presence:{activation.payload.get('world_ref')}"
                or activation.global_sequence >= presence.global_sequence
                or not self._activation_owned(activation)
                or not self._presence_owned(presence)):
            return self._reject(command_id, "life_state_presence_source_invalid")
        actor_ref = str(presence.payload["character_ref"])
        world_ref = str(presence.payload["world_ref"])
        incarnation = presence.payload.get("incarnation")
        if type(incarnation) is not int or incarnation < 1:
            return self._reject(command_id, "life_state_presence_incarnation_invalid")
        stream_id = f"gameplay:character:life:{actor_ref}"
        prior = self._store.get_by_idempotency(_ALIVE_PRINCIPAL, idempotency_key)
        legacy_payload = {
            "actor_ref": actor_ref, "world_ref": world_ref, "incarnation": incarnation,
            "from_state": "unknown", "to_state": "alive",
            "source_activation_event_id": activation_event_id,
            "source_presence_event_id": presence_event_id,
            "source_activation_revision": expected_activation_revision,
            "source_presence_revision": expected_presence_revision,
            "policy_revision": "policy:character-life-state-presence-admission@1",
            "visibility_policy": "project",
        }
        machine_payload = _machine_transition_payload(
            from_state="unknown",
            to_state="alive",
            condition_ref=legacy_payload["policy_revision"],
            evidence_refs=(activation_event_id, presence_event_id),
        )
        if prior is not None:
            candidate = self._receipt_event(prior)
            expected_payload = (
                legacy_payload if candidate is not None and candidate.event_type == _LIFE_EVENT
                else machine_payload if candidate is not None and candidate.event_type == _MACHINE_EVENT
                else None
            )
            if expected_payload is None:
                return self._reject(command_id, "life_state_idempotency_key_reused")
            event = self._prior_event(
                prior,
                candidate=candidate,
                command_id=command_id,
                idempotency_key=idempotency_key,
                expected_payload=expected_payload,
                read_stream_revisions={activation.stream_id: expected_activation_revision,
                                       presence.stream_id: expected_presence_revision},
                pinned_revisions={"activation": expected_activation_revision,
                                  "presence": expected_presence_revision},
                principal_ref=_ALIVE_PRINCIPAL,
            )
            if (event is not None and event.event_type in {_LIFE_EVENT, _MACHINE_EVENT}
                    and event.schema_version == 2
                    and event.stream_id == stream_id and event.visibility_policy == "project"
                    and event.command_id == command_id and event.causation_id == causation_id
                    and event.correlation_id == correlation_id and event.payload == expected_payload):
                return prior.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
            return self._reject(command_id, "life_state_idempotency_key_reused")
        if (self._store.get_stream_head(activation.stream_id) != expected_activation_revision
                or self._store.get_stream_head(presence.stream_id) != expected_presence_revision):
            return self._reject(command_id, "life_state_presence_source_stale")
        try:
            existing = read_life_state_events(self._store, actor_ref)
        except LifeStateHistoryError as error:
            return self._reject(command_id, error.code)
        if any(event.payload.get("to_state") == "dead" for event in existing):
            return self._reject(command_id, "life_state_already_dead")
        if any(event.payload.get("to_state") == "alive" for event in existing):
            return self._reject(command_id, "life_state_alive_already_initialized")
        batch = build_atomic_event_batch(
            command_id=command_id, principal_ref=_ALIVE_PRINCIPAL,
            schema_version=2,
            stream_id=stream_id, expected_revision=self._store.get_stream_head(stream_id),
            read_stream_revisions={activation.stream_id: expected_activation_revision,
                                   presence.stream_id: expected_presence_revision},
            event_specs=((_MACHINE_EVENT, machine_payload),), idempotency_key=idempotency_key,
            causation_id=causation_id, correlation_id=correlation_id,
            pinned_revisions={"activation": expected_activation_revision,
                              "presence": expected_presence_revision},
        )
        return self._store.append_batch(_with_graph_projection_outbox(batch))

    def _presence_owned(self, event: GameplayEvent) -> bool:
        batch = self._store.get_transaction(event.transaction_id)
        return (batch is not None
                and batch.idempotency_record.principal_ref == _PRESENCE_PRINCIPAL
                and self._valid_source_receipt(event, batch))

    def _activation_owned(self, event: GameplayEvent) -> bool:
        # Match the existing Population Presence admission boundary. Principal
        # namespaces are internal store provenance, not an identity issuer.
        batch = self._store.get_transaction(event.transaction_id)
        if batch is None or event not in batch.events:
            return False
        principal = batch.idempotency_record.principal_ref
        return ((principal.startswith("population:") or principal.startswith("world_runtime."))
                and self._valid_source_receipt(event, batch))

    def settle_case_death(
        self,
        *,
        confirmation_event_id: str,
        expected_source_revision: int,
        command_id: str,
        idempotency_key: str,
        causation_id: str,
        correlation_id: str,
    ) -> AppendBatchResult:
        if type(expected_source_revision) is not int or expected_source_revision < 0:
            return self._reject(command_id, "life_state_confirmation_revision_invalid")
        try:
            source = self._store.get_event(confirmation_event_id)
        except KeyError:
            return self._reject(command_id, "life_state_confirmation_missing")
        if (
            source.event_type != _SOURCE_EVENT
            or source.visibility_policy != "project"
            or not self._source_owned(source)
            or source.stream_revision != expected_source_revision
            or source.payload.get("confirmed") is not True
            or not isinstance(source.payload.get("target_actor_ref"), str)
            or not source.payload.get("target_actor_ref")
        ):
            return self._reject(command_id, "life_state_confirmation_invalid")
        actor_ref = str(source.payload["target_actor_ref"])
        terminal_id = source.payload.get("source_event_id")
        if not isinstance(terminal_id, str) or not terminal_id:
            return self._reject(command_id, "life_state_terminal_source_missing")
        try:
            terminal = self._store.get_event(terminal_id)
        except KeyError:
            return self._reject(command_id, "life_state_terminal_source_missing")
        if (
            terminal.event_type != "gameplay.conflict.terminal_outcome_recorded"
            or terminal.visibility_policy != "project"
            or not self._source_owned(terminal)
            or terminal.payload.get("terminal_kind") != "case_death"
            or terminal.payload.get("actor_ref") != actor_ref
            or terminal.stream_id != source.stream_id
            or source.payload.get("source_revision") != terminal.stream_revision
            or terminal.global_sequence >= source.global_sequence
        ):
            return self._reject(command_id, "life_state_terminal_source_invalid")
        stream_id = f"gameplay:character:life:{actor_ref}"
        existing = self._store.get_by_idempotency(_PRINCIPAL, idempotency_key)
        if existing is not None:
            candidate = self._receipt_event(existing)
            expected_payload = self._expected_death_payload(
                candidate, actor_ref=actor_ref, confirmation_event_id=confirmation_event_id,
                terminal_event_id=terminal.event_id,
                expected_source_revision=expected_source_revision,
            ) if candidate is not None else None
            prior = self._prior_event(
                existing,
                candidate=candidate,
                command_id=command_id,
                idempotency_key=idempotency_key,
                expected_payload=expected_payload,
                read_stream_revisions={source.stream_id: expected_source_revision},
                pinned_revisions={"confirmation": expected_source_revision},
            ) if expected_payload is not None else None
            if (expected_payload is not None and prior is not None
                    and prior.event_type in {_LIFE_EVENT, _MACHINE_EVENT}
                    and prior.stream_id == stream_id
                    and prior.visibility_policy == "project"
                    and prior.command_id == command_id
                    and prior.causation_id == causation_id
                    and prior.correlation_id == correlation_id
                    and prior.payload == expected_payload):
                return existing.model_copy(update={"idempotency_status": "duplicate_replayed"}, deep=True)
            return self._reject(command_id, "life_state_idempotency_key_reused")
        if self._store.get_stream_head(source.stream_id) != expected_source_revision:
            return self._reject(command_id, "life_state_confirmation_stale")
        life_revision = self._store.get_stream_head(stream_id)
        try:
            life_events = read_life_state_events(self._store, actor_ref)
        except LifeStateHistoryError as error:
            return self._reject(command_id, error.code)
        if any(event.payload.get("to_state") == "dead" for event in life_events):
            return self._reject(command_id, "life_state_already_dead")
        prior_state = self._state_at_cut(life_events)
        legacy_payload = {
            "actor_ref": actor_ref,
            "from_state": prior_state,
            "to_state": "dead",
            "source_confirmation_event_id": confirmation_event_id,
            "source_confirmation_revision": expected_source_revision,
            "policy_revision": _POLICY_V2,
            "visibility_policy": "project",
        }
        machine_payload = _machine_transition_payload(
            from_state=prior_state,
            to_state="dead",
            condition_ref=_POLICY_V2,
            evidence_refs=(confirmation_event_id, terminal.event_id),
        )
        batch = build_atomic_event_batch(
            command_id=command_id,
            principal_ref=_PRINCIPAL,
            schema_version=2,
            stream_id=stream_id,
            expected_revision=life_revision,
            read_stream_revisions={source.stream_id: expected_source_revision},
            event_specs=((_MACHINE_EVENT, machine_payload),),
            idempotency_key=idempotency_key,
            causation_id=causation_id,
            correlation_id=correlation_id,
            pinned_revisions={"confirmation": expected_source_revision},
        )
        return self._store.append_batch(_with_graph_projection_outbox(batch))

    def _state_at_cut(self, events: list[GameplayEvent]) -> str:
        """Return the latest admitted state before a new death append."""
        state = "unknown"
        for event in sorted(events, key=lambda item: item.global_sequence):
            target = event.payload.get("to_state")
            if target in {"unknown", "alive", "dead"}:
                state = target
        return state

    def _expected_death_payload(
        self, prior: GameplayEvent, *, actor_ref: str,
        confirmation_event_id: str, terminal_event_id: str, expected_source_revision: int,
    ) -> dict | None:
        """Validate duplicate semantics against the original event's cut.

        Schema 1 receipts intentionally retain their historical unknown->dead
        payload. Schema 2 computes the preceding state from events before the
        original death event, so later lifecycle events cannot alter replay.
        """
        if prior.event_type == _MACHINE_EVENT and prior.schema_version == 2:
            try:
                preceding = [event for event in read_life_state_events(
                    self._store, actor_ref
                ) if event.global_sequence < prior.global_sequence]
            except LifeStateHistoryError:
                return None
            from_state = self._state_at_cut(preceding)
            return _machine_transition_payload(
                from_state=from_state,
                to_state="dead",
                condition_ref=_POLICY_V2,
                evidence_refs=(confirmation_event_id, terminal_event_id),
            )
        if prior.event_type != _LIFE_EVENT:
            return None
        if prior.schema_version == 1:
            from_state, policy = "unknown", _POLICY
        elif prior.schema_version == 2:
            try:
                preceding = [event for event in read_life_state_events(
                    self._store, actor_ref
                ) if event.global_sequence < prior.global_sequence]
            except LifeStateHistoryError:
                return None
            from_state, policy = self._state_at_cut(preceding), _POLICY_V2
        else:
            return None
        return {
            "actor_ref": actor_ref,
            "from_state": from_state,
            "to_state": "dead",
            "source_confirmation_event_id": confirmation_event_id,
            "source_confirmation_revision": expected_source_revision,
            "policy_revision": policy,
            "visibility_policy": "project",
        }

    def _source_owned(self, event: GameplayEvent) -> bool:
        batch = self._store.get_transaction(event.transaction_id)
        if batch is None or batch.idempotency_record.principal_ref != _SOURCE_PRINCIPAL:
            return False
        return self._valid_source_receipt(event, batch)

    def _valid_source_receipt(self, event: GameplayEvent, batch: AtomicEventBatch) -> bool:
        record = batch.idempotency_record
        try:
            result = replay_duplicate(
                self._store,
                principal=record.principal_ref,
                idempotency_key=record.idempotency_key,
                payload_digest=record.payload_digest,
                error_factory=ValueError,
                missing_result_code="life_state_source_replay_missing_result",
                transaction_mismatch_code="life_state_source_replay_transaction_mismatch",
                event_count_mismatch_code="life_state_source_replay_event_count_mismatch",
                event_missing_code="life_state_source_replay_event_missing",
                expected_transaction_id=event.transaction_id,
            )
        except (KeyError, TypeError, ValueError):
            return False
        return result is not None and event.event_id in result.committed_event_ids

    def _receipt_event(self, receipt: AppendBatchResult) -> GameplayEvent | None:
        ids = receipt.committed_event_ids
        if not receipt.committed or receipt.failure is not None or len(ids) != 1:
            return None
        try:
            return self._store.get_event(ids[0])
        except KeyError:
            return None

    def _prior_event(
        self,
        receipt: AppendBatchResult,
        *,
        candidate: GameplayEvent | None,
        command_id: str,
        idempotency_key: str,
        expected_payload: dict,
        read_stream_revisions: dict[str, int],
        pinned_revisions: dict[str, int],
        principal_ref: str = _PRINCIPAL,
    ) -> GameplayEvent | None:
        if candidate is None or candidate.stream_revision < 1:
            return None
        legacy_schema = candidate.schema_version == 1
        expected_batch = build_atomic_event_batch(
            command_id=command_id,
            principal_ref=principal_ref,
            stream_id=candidate.stream_id,
            expected_revision=candidate.stream_revision - 1,
            read_stream_revisions={} if legacy_schema else read_stream_revisions,
            event_specs=((candidate.event_type, expected_payload),),
            idempotency_key=idempotency_key,
            causation_id=candidate.causation_id,
            correlation_id=candidate.correlation_id,
            pinned_revisions={} if legacy_schema else pinned_revisions,
            schema_version=candidate.schema_version,
        )
        try:
            replay = replay_duplicate(
                self._store,
                principal=principal_ref,
                idempotency_key=idempotency_key,
                payload_digest=expected_batch.idempotency_record.payload_digest,
                error_factory=ValueError,
                missing_result_code="life_state_replay_missing_result",
                transaction_mismatch_code="life_state_replay_transaction_mismatch",
                event_count_mismatch_code="life_state_replay_event_count_mismatch",
                event_missing_code="life_state_replay_event_missing",
                expected_event_types=(candidate.event_type,),
                expected_command_id=command_id,
                expected_transaction_id=receipt.transaction_id,
            )
        except (KeyError, TypeError, ValueError):
            return None
        if replay is None or candidate.event_id not in replay.committed_event_ids:
            return None
        return candidate

    @staticmethod
    def _reject(command_id: str, code: str) -> AppendBatchResult:
        from app.gameplay.models import GameplayFailure

        return AppendBatchResult(
            committed=False,
            transaction_id=f"transaction:{command_id}",
            command_id=command_id,
            idempotency_status="rejected",
            failure=GameplayFailure(error_code=code, message=code, failed_stage="life_state_admission"),
        )


class CaseDeathLifeStateCaller:
    """Caller adapter for the admitted confirmation-to-LifeState contract."""

    def __init__(self, *, store: GameplayEventStore, authority: CanonicalLifeStateAuthority | None = None) -> None:
        self.store = store
        self.authority = authority or CanonicalLifeStateAuthority(store=store)

    def record_confirmed_case_death(
        self,
        *,
        confirmation_event_id: str,
        expected_source_revision: int,
        command_id: str,
        idempotency_key: str,
        causation_id: str,
        correlation_id: str,
    ) -> LifeStateCallerResult:
        if type(expected_source_revision) is not int or expected_source_revision < 0:
            return LifeStateCallerResult(
                CanonicalLifeStateAuthority._reject(command_id, "life_state_confirmation_revision_invalid")
            )
        try:
            source = self.store.get_event(confirmation_event_id)
        except KeyError:
            return LifeStateCallerResult(CanonicalLifeStateAuthority._reject(command_id, "life_state_confirmation_missing"))
        if source.event_type != _SOURCE_EVENT or source.payload.get("confirmed") is not True:
            return LifeStateCallerResult(CanonicalLifeStateAuthority._reject(command_id, "life_state_confirmation_invalid"), source.event_id)
        terminal_id = source.payload.get("source_event_id")
        if not isinstance(terminal_id, str) or not terminal_id:
            return LifeStateCallerResult(CanonicalLifeStateAuthority._reject(command_id, "life_state_terminal_source_missing"), source.event_id)
        try:
            terminal = self.store.get_event(terminal_id)
        except KeyError:
            return LifeStateCallerResult(CanonicalLifeStateAuthority._reject(command_id, "life_state_terminal_source_missing"), source.event_id)
        if terminal.event_type != "gameplay.conflict.terminal_outcome_recorded" or terminal.visibility_policy != "project" or not self.store.transaction_owns_event(transaction_id=terminal.transaction_id, event_id=terminal.event_id, principal_ref=_SOURCE_PRINCIPAL) or terminal.payload.get("terminal_kind") != "case_death" or terminal.payload.get("actor_ref") != source.payload.get("target_actor_ref"):
            return LifeStateCallerResult(CanonicalLifeStateAuthority._reject(command_id, "life_state_terminal_source_invalid"), source.event_id)
        if source.stream_revision != expected_source_revision:
            return LifeStateCallerResult(CanonicalLifeStateAuthority._reject(command_id, "life_state_confirmation_stale"), source.event_id)
        result = self.authority.settle_case_death(
            confirmation_event_id=confirmation_event_id,
            expected_source_revision=expected_source_revision,
            command_id=command_id,
            idempotency_key=idempotency_key,
            causation_id=causation_id,
            correlation_id=correlation_id,
        )
        return LifeStateCallerResult(result, source.event_id)


def _with_graph_projection_outbox(batch: AtomicEventBatch) -> AtomicEventBatch:
    event = batch.events[0]
    entry = GameplayOutboxEntry(
        outbox_id=f"outbox:{event.event_id}:authority-graph",
        transaction_id=batch.transaction_id,
        event_id=event.event_id,
        global_sequence=0,
        topic=event.event_type,
        audience="project",
        payload_projection={
            "source": {"layer": "gameplay", "system": "life_state_authority"},
            "routing": {"audience_mode": "authority", "routing_mode": "event_type"},
            "durability": "replayable",
        },
    )
    return batch.model_copy(update={"outbox_entries": [*batch.outbox_entries, entry]}, deep=True)


__all__ = [
    "CanonicalLifeStateAuthority",
    "CaseDeathLifeStateCaller",
    "LifeStateCallerResult",
    "life_state_transition",
]
