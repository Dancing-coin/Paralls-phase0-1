from __future__ import annotations

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import GameplayEvent
from app.gameplay.settlement_plan import build_atomic_event_batch
from app.gameplay.shared_contracts import GameplayCommandEnvelope


class InformationAuthority:
    """Commits actor-scoped disclosures without creating or changing world facts."""

    PRINCIPAL_REF = "information.owner"

    def __init__(self, *, store: GameplayEventStore) -> None:
        self._store = store

    @staticmethod
    def stream_id_for(actor_ref: str) -> str:
        if not actor_ref.startswith("character:") or not actor_ref.removeprefix("character:"):
            raise ValueError("information_actor_ref_invalid")
        return f"information:{actor_ref.removeprefix('character:')}"

    def reveal_fact(self, command: GameplayCommandEnvelope) -> GameplayEvent:
        if command.command_type != "information.reveal_fact" or command.principal_ref != "system:siming":
            raise ValueError("information_command_invalid")
        if command.actor_ref is None:
            raise ValueError("information_actor_ref_invalid")
        fact_ref = command.payload.get("stimulus", {}).get("fact_ref")
        if not isinstance(fact_ref, str) or not fact_ref.strip():
            raise ValueError("information_fact_ref_missing")
        stream_id = self.stream_id_for(command.actor_ref)
        expected = command.expected_revisions.get(stream_id)
        if expected is None or command.expected_revisions != {stream_id: expected}:
            raise ValueError("information_revision_pin_missing")

        existing = self._store.get_by_idempotency(self.PRINCIPAL_REF, command.idempotency_key)
        if existing is not None:
            events = [self._store.get_event(event_id) for event_id in existing.committed_event_ids]
            if (not existing.committed or len(events) != 1
                    or events[0].event_type != "information.fact_revealed"
                    or events[0].payload.get("fact_ref") != fact_ref
                    or events[0].payload.get("actor_ref") != command.actor_ref
                    or events[0].payload.get("command_expected_revisions") != command.expected_revisions
                    or events[0].causation_id != command.causation_id):
                raise ValueError("information_idempotency_conflict")
            return events[0]

        result = self._store.append_batch(build_atomic_event_batch(
            command_id=command.command_id,
            principal_ref=self.PRINCIPAL_REF,
            stream_id=stream_id,
            expected_revision=expected,
            event_specs=[("information.fact_revealed", {
                "actor_ref": command.actor_ref,
                "fact_ref": fact_ref,
                "source_ref": command.source_ref,
                "evidence_refs": command.payload.get("stimulus", {}).get("evidence_refs", []),
                "source_command_id": command.command_id,
                "command_expected_revisions": dict(command.expected_revisions),
            })],
            idempotency_key=command.idempotency_key,
            causation_id=command.causation_id,
            correlation_id=command.correlation_id,
        ))
        if not result.committed:
            raise ValueError(result.failure.error_code if result.failure else "information_reveal_rejected")
        return self._store.get_event(result.committed_event_ids[0])

    def list_revealed_facts(self, actor_ref: str) -> tuple[GameplayEvent, ...]:
        return tuple(self._store.read_stream(
            self.stream_id_for(actor_ref), event_type="information.fact_revealed",
        ))
