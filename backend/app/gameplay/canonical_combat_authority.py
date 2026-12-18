"""Canonical combat source owners designed in this phase.

This module owns an explicit faction relation source and a Threat owner API.
The Threat API is intentionally conservative: it consumes an embodied owner's
committed receipt plus canonical Presence, LifeState, and faction events.  It
does not promote contact, HP, or profile fields into world facts.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from time import time
from uuid import NAMESPACE_URL, uuid5

from app.gameplay.event_store import GameplayEventStore, GameplayEventStoreSnapshotError
from app.gameplay.models import AppendBatchResult
from app.gameplay.owner_runtime_base import replay_duplicate
from app.gameplay.settlement_plan import build_atomic_event_batch
from app.models.embodied_interaction import ActionAttempt, AuthorityResult
from app.services.websocket_session_auth_service import WebSocketSessionAuthService


FACTION_PRINCIPAL = "authority:combat:faction-relation"
FACTION_EVENT = "gameplay.combat.faction_relation_recorded"
THREAT_PRINCIPAL = "authority:combat:threat-relation"
THREAT_EVENT = "gameplay.combat.threat_relation_recorded"
ENCOUNTER_PRINCIPAL = "authority:combat:encounter"
ENCOUNTER_BEGUN = "gameplay.combat.encounter_begun"
ENCOUNTER_ENDED = "gameplay.combat.encounter_ended"
PRESENCE_PRINCIPAL = "population.presence_authority"
LIFE_PRINCIPAL = "authority:character:life-state"
EMBODIED_PRINCIPAL = "authority:embodied:street-owner"
EMBODIED_EVENT = "gameplay.embodied.street_settled@1"
_TARGET_ELIGIBLE_LIFE_STATES = frozenset({"alive", "impaired", "downed", "dying", "unconscious", "reviving", "revived"})


@dataclass(frozen=True)
class FactionRelationRequest:
    world_ref: str
    timeline_ref: str
    actor_ref: str
    target_ref: str
    hostile: bool
    command_id: str
    idempotency_key: str
    causation_id: str
    correlation_id: str
    authorized_caller: str
    authenticated_principal_ref: str | None = None
    credential_ref: str | None = None


class CombatFactionRelationAuthority:
    """Owner for explicit, project-visible combat faction relations."""

    def __init__(self, *, store: GameplayEventStore, authorized_callers: tuple[str, ...]) -> None:
        self.store = store
        self.authorized_callers = frozenset(authorized_callers)

    def record(self, request: FactionRelationRequest) -> AppendBatchResult:
        if request.authorized_caller not in self.authorized_callers:
            return self._reject(request.command_id, "faction_caller_not_authorized")
        if type(request.hostile) is not bool:
            return self._reject(request.command_id, "faction_request_invalid")
        if not all(isinstance(value, str) and value.strip() for value in (
            request.world_ref, request.timeline_ref, request.actor_ref, request.target_ref,
            request.command_id, request.idempotency_key, request.causation_id, request.correlation_id,
        )) or request.actor_ref == request.target_ref:
            return self._reject(request.command_id, "faction_request_invalid")
        identity = (request.authenticated_principal_ref, request.credential_ref)
        if any(value is not None for value in identity) and not all(
            isinstance(value, str) and value.strip() for value in identity
        ):
            return self._reject(request.command_id, "faction_identity_invalid")
        stream_id = f"faction:{request.world_ref}:{request.timeline_ref}"
        prior = self.store.get_by_idempotency(FACTION_PRINCIPAL, request.idempotency_key)
        payload = {
            "world_ref": request.world_ref, "timeline_ref": request.timeline_ref,
            "actor_ref": request.actor_ref, "target_ref": request.target_ref,
            "hostile": request.hostile, "policy_revision": "combat-faction@1",
        }
        if request.authenticated_principal_ref is not None:
            payload.update(authenticated_principal_ref=request.authenticated_principal_ref,
                           credential_ref=request.credential_ref)
        if prior is not None:
            return self._replay_or_reject(prior, payload, stream_id, request)
        return self.store.append_batch(build_atomic_event_batch(
            command_id=request.command_id, principal_ref=FACTION_PRINCIPAL,
            stream_id=stream_id, expected_revision=self.store.get_stream_head(stream_id),
            event_specs=((FACTION_EVENT, payload),), idempotency_key=request.idempotency_key,
            causation_id=request.causation_id, correlation_id=request.correlation_id,
        ))

    def _replay_or_reject(self, prior: AppendBatchResult, payload: dict[str, Any], stream_id: str, request: FactionRelationRequest) -> AppendBatchResult:
        if not prior.committed or len(prior.committed_event_ids) != 1:
            return self._reject(request.command_id, "faction_receipt_invalid")
        try:
            event = self.store.get_event(prior.committed_event_ids[0])
            tx = self.store.get_transaction(prior.transaction_id)
        except (KeyError, GameplayEventStoreSnapshotError):
            return self._reject(request.command_id, "faction_receipt_invalid")
        if tx is None or event.event_type != FACTION_EVENT or event.stream_id != stream_id:
            return self._reject(request.command_id, "faction_idempotency_key_reused")
        expected_batch = build_atomic_event_batch(
            command_id=request.command_id,
            principal_ref=FACTION_PRINCIPAL,
            stream_id=stream_id,
            expected_revision=max(0, event.stream_revision - 1),
            event_specs=((FACTION_EVENT, payload),),
            idempotency_key=request.idempotency_key,
            causation_id=request.causation_id,
            correlation_id=request.correlation_id,
        )
        try:
            replay = replay_duplicate(
                self.store,
                principal=FACTION_PRINCIPAL,
                idempotency_key=request.idempotency_key,
                payload_digest=expected_batch.idempotency_record.payload_digest,
                error_factory=ValueError,
                missing_result_code="faction_receipt_invalid",
                transaction_mismatch_code="faction_idempotency_key_reused",
                event_count_mismatch_code="faction_receipt_invalid",
                event_missing_code="faction_receipt_invalid",
                expected_event_types=(FACTION_EVENT,),
                expected_command_id=request.command_id,
                expected_transaction_id=prior.transaction_id,
            )
        except ValueError:
            return self._reject(request.command_id, "faction_idempotency_key_reused")
        if (replay is None or replay.failure is not None
                or event.schema_version != 1 or event.visibility_policy != "project"
                or event.command_id != request.command_id
                or event.causation_id != request.causation_id or event.correlation_id != request.correlation_id
                or event.payload != payload
                or not self.store.transaction_owns_event(transaction_id=tx.transaction_id, event_id=event.event_id, principal_ref=FACTION_PRINCIPAL)):
            return self._reject(request.command_id, "faction_idempotency_key_reused")
        return replay

    @staticmethod
    def _reject(command_id: str, code: str) -> AppendBatchResult:
        from app.gameplay.models import GameplayFailure
        return AppendBatchResult(committed=False, transaction_id=f"rejected:{command_id}", command_id=command_id,
                                 idempotency_status="rejected", failure=GameplayFailure(error_code=code, message=code, failed_stage="combat_faction"))


@dataclass(frozen=True)
class CombatTargetIdentity:
    """Read-only identity; no physics or execution attempt is manufactured."""

    actor_ref: str
    target_refs: tuple[str, ...]


@dataclass(frozen=True)
class EncounterAdmissionRequest:
    """Backend-resolved session admission for a street encounter.

    The request deliberately carries binding facts rather than a client
    supplied encounter id.  The session issuer remains outside this owner;
    callers must pass the binding it resolved and verified at the boundary.
    """

    world_ref: str
    timeline_ref: str
    actor_ref: str
    target_ref: str
    actor_incarnation_ref: str
    target_incarnation_ref: str
    presence_event_ids: tuple[str, str]
    life_event_ids: tuple[str, str]
    faction_event_id: str
    session_ref: str
    principal_ref: str
    allowed_actor_refs: tuple[str, ...]
    connection_epoch: int
    lease_expires_at: int
    command_id: str
    idempotency_key: str
    causation_id: str
    correlation_id: str
    now: int | None = None


class CanonicalCombatTargetReader:
    """Source eligibility only. Callers must carry returned heads into owner CAS."""

    def __init__(self, *, store: GameplayEventStore) -> None:
        self.store = store

    def read_life_state_events_for_actor(self, actor_ref: str) -> list[Any]:
        from app.gameplay.life_state_runtime import read_life_state_events

        events = list(read_life_state_events(self.store, actor_ref))
        machine_events = [event for event in events if event.event_type == "gameplay.machine.transitioned"]
        cutover_sequence = machine_events[0].global_sequence if machine_events else None
        alias_suffix = actor_ref.removeprefix("character:")
        if alias_suffix != actor_ref:
            alias_stream = f"gameplay:character:life:{alias_suffix}"
            for event in self.store.read_stream(alias_stream):
                if (event.event_type != "gameplay.character.life_state_changed"
                        or event.schema_version not in {1, 2}
                        or event.payload.get("actor_ref") != actor_ref
                        or event.payload.get("to_state") not in {"unknown", "alive", "dead"}
                        or cutover_sequence is not None and event.global_sequence > cutover_sequence):
                    raise ValueError("life_state_history_invalid")
                events.append(event)
        return events

    def resolve_current_sources(self, *, actor_ref: str, target_ref: str,
                                world_ref: str, timeline_ref: str) -> dict[str, Any] | None:
        """Resolve current canonical source refs; never accepts caller refs."""
        if not all(isinstance(value, str) and value.strip() for value in
                   (actor_ref, target_ref, world_ref, timeline_ref)) or actor_ref == target_ref:
            return None
        try:
            presence_rows = self.store.read_stream(f"presence:{world_ref}")
            presence = []
            for actor in (actor_ref, target_ref):
                candidates = [row for row in presence_rows
                              if row.payload.get("character_ref") in {actor, actor.removeprefix("character:")}]
                if not candidates:
                    return None
                presence.append(candidates[-1])
            life = []
            for actor in (actor_ref, target_ref):
                candidates = self.read_life_state_events_for_actor(actor)
                if not candidates:
                    return None
                life.append(max(candidates, key=lambda row: row.global_sequence))
            factions = [row for row in self.store.read_stream(f"faction:{world_ref}:{timeline_ref}")
                        if row.payload.get("actor_ref") == actor_ref
                        and row.payload.get("target_ref") == target_ref]
            if not factions:
                return None
            decision = self.source_eligibility(
                actor_ref=actor_ref, target_ref=target_ref,
                presence_event_ids=tuple(row.event_id for row in presence),
                life_event_ids=tuple(row.event_id for row in life),
                faction_event_id=factions[-1].event_id, world_ref=world_ref,
                timeline_ref=timeline_ref,
                actor_incarnation_ref=f"{actor_ref}@{presence[0].payload['incarnation']}",
                target_incarnation_ref=f"{target_ref}@{presence[1].payload['incarnation']}")
            return decision if decision.get("eligible") else None
        except (KeyError, IndexError, TypeError, ValueError,
                GameplayEventStoreSnapshotError):
            return None

    def resolve_current_participants(self, *, actor_ref: str, target_ref: str,
                                     world_ref: str, timeline_ref: str,
                                     eligible_life_states: frozenset[str] = _TARGET_ELIGIBLE_LIFE_STATES) -> dict[str, Any] | None:
        """Read neutral Presence/Life admission; callers must CAS returned heads."""
        if (any(not isinstance(value, str) or not value.strip() for value in
                (actor_ref, target_ref, world_ref, timeline_ref))
                or actor_ref == target_ref or not isinstance(eligible_life_states, frozenset)):
            return None
        try:
            streams = {f"presence:{world_ref}", f"population:{world_ref}"}
            for actor in (actor_ref, target_ref):
                streams.update(f"gameplay:character:life:{suffix}"
                               for suffix in {actor, actor.removeprefix("character:")})
            revisions = {stream: self.store.get_stream_head(stream) for stream in streams}
            presence_rows = self.store.read_stream(f"presence:{world_ref}")
            presence, life = [], []
            for actor in (actor_ref, target_ref):
                aliases = {actor, actor.removeprefix("character:")}
                rows = [row for row in presence_rows if row.payload.get("character_ref") in aliases]
                if not rows:
                    return None
                presence.append(rows[-1])
                rows = self.read_life_state_events_for_actor(actor)
                if not rows:
                    return None
                life.append(max(rows, key=lambda row: row.global_sequence))
            actor_incarnation = f"{actor_ref}@{presence[0].payload['incarnation']}"
            target_incarnation = f"{target_ref}@{presence[1].payload['incarnation']}"
            sources = [*presence, *life]
            if (not self._valid_participant_sources(sources,
                    CombatTargetIdentity(actor_ref, (target_ref,)), world_ref, timeline_ref,
                    actor_incarnation, target_incarnation, eligible_life_states)
                    or any(self.store.get_stream_head(stream) != revision
                           for stream, revision in revisions.items())):
                return None
            return dict(eligible=True, reason="eligible", world_ref=world_ref,
                        timeline_ref=timeline_ref, actor_incarnation_ref=actor_incarnation,
                        target_incarnation_ref=target_incarnation,
                        source_event_ids=[row.event_id for row in sources],
                        source_revisions=revisions)
        except (KeyError, IndexError, TypeError, ValueError, GameplayEventStoreSnapshotError):
            return None

    def source_eligibility(self, *, actor_ref: str, target_ref: str, presence_event_ids: tuple[str, str],
                           life_event_ids: tuple[str, str], faction_event_id: str,
                           world_ref: str, timeline_ref: str, actor_incarnation_ref: str,
                           target_incarnation_ref: str) -> dict[str, Any]:
        """Read-only target decision, revalidating the canonical source facts."""
        attempt = CombatTargetIdentity(actor_ref=actor_ref, target_refs=(target_ref,))
        try:
            sources = [self.store.get_event(ref) for ref in (*presence_event_ids, *life_event_ids, faction_event_id)]
            revisions = {event.stream_id: self.store.get_stream_head(event.stream_id) for event in sources}
            revisions[f"population:{world_ref}"] = self.store.get_stream_head(f"population:{world_ref}")
            for actor in (attempt.actor_ref, *attempt.target_refs):
                for suffix in {actor, actor.removeprefix("character:")}:
                    stream = f"gameplay:character:life:{suffix}"
                    revisions[stream] = self.store.get_stream_head(stream)
            eligible = (self._valid_sources(sources, attempt, world_ref, timeline_ref,
                                            actor_incarnation_ref, target_incarnation_ref)
                        and sources[-1].event_type == FACTION_EVENT
                        and self.store.transaction_owns_event(transaction_id=sources[-1].transaction_id,
                                                               event_id=sources[-1].event_id, principal_ref=FACTION_PRINCIPAL)
                        and self._current_faction(sources[-1], actor_ref=attempt.actor_ref,
                                                 target_ref=attempt.target_refs[0], world_ref=world_ref,
                                                 timeline_ref=timeline_ref))
            # Re-read every pinned head immediately before returning. A caller
            # that later commits must carry these revisions into its CAS.
            stable = all(self.store.get_stream_head(stream) == revision for stream, revision in revisions.items())
            return {"eligible": bool(eligible and stable), "reason": "eligible" if eligible and stable else "source_unavailable",
                    "world_ref": world_ref, "timeline_ref": timeline_ref,
                    "actor_incarnation_ref": actor_incarnation_ref,
                    "target_incarnation_ref": target_incarnation_ref,
                    "source_event_ids": [event.event_id for event in sources],
                    "source_revisions": revisions}
        except (KeyError, IndexError, TypeError, ValueError, GameplayEventStoreSnapshotError):
            return {"eligible": False, "reason": "source_unavailable", "world_ref": world_ref,
                    "timeline_ref": timeline_ref, "source_event_ids": [], "source_revisions": {}}

    def _valid_sources(self, events: list[Any], attempt: CombatTargetIdentity, world_ref: str, timeline_ref: str, actor_incarnation_ref: str, target_incarnation_ref: str) -> bool:
        if len(events) != 5 or len(attempt.target_refs) != 1 or attempt.actor_ref == attempt.target_refs[0]:
            return False
        # Population Presence and its initial LifeState are world facts. They
        # have no timeline field; combat's faction source supplies that scope.
        faction = events[-1]
        if (faction.schema_version != 1 or faction.visibility_policy != "project"
                or faction.payload.get("world_ref") != world_ref
                or faction.payload.get("timeline_ref") != timeline_ref):
            return False
        return self._valid_participant_sources(events[:4], attempt, world_ref, timeline_ref,
                                               actor_incarnation_ref, target_incarnation_ref)

    def _valid_participant_sources(self, events: list[Any], attempt: CombatTargetIdentity,
                                  world_ref: str, timeline_ref: str, actor_incarnation_ref: str,
                                  target_incarnation_ref: str,
                                  eligible_life_states: frozenset[str] = _TARGET_ELIGIBLE_LIFE_STATES) -> bool:
        if len(events) != 4 or len(attempt.target_refs) != 1 or attempt.actor_ref == attempt.target_refs[0]:
            return False
        for presence, life, actor_ref, incarnation_ref in zip(
            events[:2], events[2:4], (attempt.actor_ref, attempt.target_refs[0]),
            (actor_incarnation_ref, target_incarnation_ref),
        ):
            if (presence.schema_version != 1 or presence.visibility_policy != "project"
                    or presence.event_type != "population.presence.spawned"
                    or presence.stream_id != f"presence:{world_ref}"
                    or presence.payload.get("world_ref") != world_ref):
                return False
            if life.event_type == "gameplay.machine.transitioned" and life.schema_version == 2:
                try:
                    from app.gameplay.life_state_runtime import canonical_life_state_payload

                    life_payload = canonical_life_state_payload(self.store, life)
                except ValueError:
                    return False
                life_principal = "authority:character:life-state:presence-admission"
            elif (life.event_type == "gameplay.character.life_state_changed"
                  and life.schema_version in {1, 2}):
                life_payload = life.payload
                life_principal = (
                    "authority:character:life-state:presence-admission"
                    if life.schema_version == 2 else LIFE_PRINCIPAL
                )
            else:
                return False
            if (life.visibility_policy != "project"
                    or life_payload.get("actor_ref") != actor_ref
                    or life_payload.get("to_state") not in eligible_life_states):
                return False
            incarnation = presence.payload.get("incarnation")
            if type(incarnation) is not int or incarnation < 1 or incarnation_ref != f"{actor_ref}@{incarnation}":
                return False
            if life.event_type == "gameplay.machine.transitioned":
                if (presence.payload.get("character_ref") != actor_ref
                        or life.stream_id != f"gameplay:character:life:{actor_ref}"
                        or life_payload.get("world_ref") != world_ref
                        or life_payload.get("incarnation") != incarnation
                        or life_payload.get("from_state") != "unknown"
                        or life_payload.get("to_state") != "alive"
                        or life_payload.get("policy_revision") != "policy:character-life-state-presence-admission@1"
                        or life_payload.get("source_presence_event_id") != presence.event_id
                        or life_payload.get("source_presence_revision") != presence.stream_revision
                        or life_payload.get("source_activation_event_id") != presence.payload.get("source_activation_event_id")):
                    return False
                activation = self.store.get_event(life_payload["source_activation_event_id"])
                activation_tx = self.store.get_transaction(activation.transaction_id)
                if (activation.event_type != "population.activation.committed"
                        or activation.schema_version != 1 or activation.visibility_policy != "project"
                        or activation.stream_id != f"population:{world_ref}"
                        or activation.payload.get("profile_ref") != actor_ref
                        or activation.payload.get("world_ref") != world_ref
                        or life_payload.get("source_activation_revision") != activation.stream_revision
                        or not activation.global_sequence < presence.global_sequence < life.global_sequence
                        or activation_tx is None
                        or not activation_tx.idempotency_record.principal_ref.startswith(("population:", "world_runtime."))
                        or activation not in activation_tx.events):
                    return False
            elif life.schema_version == 2:
                if (presence.payload.get("character_ref") != actor_ref
                        or "timeline_ref" in presence.payload or "timeline_ref" in life_payload
                        or life.stream_id != f"gameplay:character:life:{actor_ref}"
                        or life_payload.get("world_ref") != world_ref
                        or life_payload.get("incarnation") != incarnation
                        or life_payload.get("from_state") != "unknown"
                        or life_payload.get("to_state") != "alive"
                        or life_payload.get("policy_revision") != "policy:character-life-state-presence-admission@1"
                        or life_payload.get("source_presence_event_id") != presence.event_id
                        or life_payload.get("source_presence_revision") != presence.stream_revision
                        or life_payload.get("source_activation_event_id") != presence.payload.get("source_activation_event_id")):
                    return False
                activation = self.store.get_event(life_payload["source_activation_event_id"])
                activation_tx = self.store.get_transaction(activation.transaction_id)
                if (activation.event_type != "population.activation.committed"
                        or activation.schema_version != 1 or activation.visibility_policy != "project"
                        or activation.stream_id != f"population:{world_ref}"
                        or activation.payload.get("profile_ref") != actor_ref
                        or activation.payload.get("world_ref") != world_ref
                        or life_payload.get("source_activation_revision") != activation.stream_revision
                        or not activation.global_sequence < presence.global_sequence < life.global_sequence
                        or activation_tx is None
                        or not activation_tx.idempotency_record.principal_ref.startswith(("population:", "world_runtime."))
                        or activation not in activation_tx.events):
                    return False
            elif life.schema_version == 1:
                life_principal = LIFE_PRINCIPAL
                if (presence.payload.get("character_ref") != actor_ref.removeprefix("character:")
                        or presence.payload.get("timeline_ref") != timeline_ref
                        or life_payload.get("timeline_ref") != timeline_ref
                        or life.stream_id != f"gameplay:character:life:{actor_ref.removeprefix('character:')}"):
                    return False
            else:
                return False
            if (not self._current_presence(presence, world_ref, presence.payload["character_ref"])
                    or not self._current_life(life, actor_ref)
                    or not self.store.transaction_owns_event(transaction_id=presence.transaction_id, event_id=presence.event_id, principal_ref=PRESENCE_PRINCIPAL)
                    or not self.store.transaction_owns_event(transaction_id=life.transaction_id, event_id=life.event_id, principal_ref=life_principal)
                    or self.store.get_event(presence.event_id) != presence
                    or self.store.get_event(life.event_id) != life):
                return False
        return True

    def _current_presence(self, event: Any, world_ref: str, actor: str) -> bool:
        rows = [item for item in self.store.read_stream(f"presence:{world_ref}") if item.payload.get("character_ref") == actor]
        return bool(rows) and rows[-1].event_id == event.event_id

    def _current_life(self, event: Any, actor_ref: str) -> bool:
        # Both contracts exist in the store. A newer transition in either
        # registered stream must supersede the supplied eligibility fact.
        try:
            rows = self.read_life_state_events_for_actor(actor_ref)
        except (KeyError, TypeError, ValueError):
            return False
        return bool(rows) and max(rows, key=lambda row: row.global_sequence).event_id == event.event_id

    def _current_faction(self, event: Any, *, actor_ref: str, target_ref: str,
                         world_ref: str, timeline_ref: str) -> bool:
        stream_id = f"faction:{world_ref}:{timeline_ref}"
        if event.stream_id != stream_id:
            return False
        rows = [row for row in self.store.read_stream(stream_id)
                if row.payload.get("actor_ref") == actor_ref and row.payload.get("target_ref") == target_ref]
        return bool(rows) and rows[-1].event_id == event.event_id and rows[-1].payload == event.payload and all(
            event.payload.get(key) == expected for key, expected in {
                "actor_ref": actor_ref, "target_ref": target_ref, "world_ref": world_ref,
                "timeline_ref": timeline_ref, "hostile": True,
            }.items()
        )


class CanonicalCombatThreatAuthority(CanonicalCombatTargetReader):
    """Threat owner for confirmed hits; target eligibility is fail-closed."""

    def __init__(self, *, store: GameplayEventStore, authorized_callers: tuple[str, ...] = ()) -> None:
        self.store = store
        self.authorized_callers = frozenset(authorized_callers)

    def begin_admitted_encounter(self, request: EncounterAdmissionRequest,
                                 *, authorized_caller: str,
                                 session_auth: WebSocketSessionAuthService) -> AppendBatchResult:
        """Create an encounter from an already authenticated session admission.

        This is intentionally separate from ``begin_encounter`` which remains
        the legacy hit-backed compatibility API.  The encounter reference is
        minted here after admission and is never accepted from the client.
        """
        if authorized_caller not in self.authorized_callers:
            return self._reject(request.command_id, "encounter_caller_not_authorized")
        values = (request.world_ref, request.timeline_ref, request.actor_ref,
                  request.target_ref, request.actor_incarnation_ref,
                  request.target_incarnation_ref, request.session_ref,
                  request.principal_ref, request.command_id,
                  request.idempotency_key, request.causation_id,
                  request.correlation_id)
        if (any(not isinstance(value, str) or not value.strip() for value in values)
                or request.actor_ref == request.target_ref
                or len(request.presence_event_ids) != 2
                or len(request.life_event_ids) != 2
                or not request.allowed_actor_refs
                or request.actor_ref not in request.allowed_actor_refs
                or type(request.connection_epoch) is not int
                or request.connection_epoch < 1
                or type(request.lease_expires_at) is not int
                or request.lease_expires_at < 1):
            return self._reject(request.command_id, "encounter_admission_invalid")
        now = int(time()) if request.now is None else request.now
        if type(now) is not int or now < 0 or request.lease_expires_at < now:
            return self._reject(request.command_id, "encounter_session_expired")
        binding = session_auth.resolve_binding(request.session_ref)
        if (binding is None or binding.binding_state != "bound_active"
                or binding.principal_ref != request.principal_ref
                or binding.allowed_actor_refs != request.allowed_actor_refs
                or binding.connection_epoch != request.connection_epoch
                or binding.lease_expires_at != request.lease_expires_at
                or binding.lease_expires_at < now):
            return self._reject(request.command_id, "encounter_session_unavailable")
        try:
            sources = [self.store.get_event(ref) for ref in
                       (*request.presence_event_ids, *request.life_event_ids,
                        request.faction_event_id)]
            attempt = CombatTargetIdentity(actor_ref=request.actor_ref,
                                           target_refs=(request.target_ref,))
            revisions = {row.stream_id: self.store.get_stream_head(row.stream_id)
                         for row in sources}
            for actor in (request.actor_ref, request.target_ref):
                for suffix in {actor, actor.removeprefix("character:")}:
                    stream = f"gameplay:character:life:{suffix}"
                    revisions[stream] = self.store.get_stream_head(stream)
            if (not self._valid_sources(sources, attempt, request.world_ref,
                                        request.timeline_ref,
                                        request.actor_incarnation_ref,
                                        request.target_incarnation_ref)
                    or not self._current_faction(sources[-1],
                        actor_ref=request.actor_ref, target_ref=request.target_ref,
                        world_ref=request.world_ref, timeline_ref=request.timeline_ref)
                    or not self.store.transaction_owns_event(
                        transaction_id=sources[-1].transaction_id,
                        event_id=sources[-1].event_id, principal_ref=FACTION_PRINCIPAL)
                    or not all(self.store.get_stream_head(stream) == revision
                               for stream, revision in revisions.items())):
                return self._reject(request.command_id, "encounter_source_unavailable")
            # Stable backend minting makes a lost response recoverable while
            # keeping the reference outside the client supplied request.
            encounter_ref = "encounter:" + uuid5(
                NAMESPACE_URL, request.session_ref + ":" + request.idempotency_key
            ).hex
            payload = {
                "world_ref": request.world_ref, "timeline_ref": request.timeline_ref,
                "encounter_ref": encounter_ref, "actor_ref": request.actor_ref,
                "target_ref": request.target_ref,
                "actor_incarnation_ref": request.actor_incarnation_ref,
                "target_incarnation_ref": request.target_incarnation_ref,
                "source_event_ids": [row.event_id for row in sources],
                "session_ref": request.session_ref,
                "principal_ref": request.principal_ref,
                "connection_epoch": request.connection_epoch,
                "lease_expires_at": request.lease_expires_at,
                "policy_revision": "combat-encounter-admission@1",
                "authorized_caller": authorized_caller,
            }
            prior = self.store.get_by_idempotency(ENCOUNTER_PRINCIPAL,
                                                  request.idempotency_key)
            if prior is not None:
                return self._lifecycle_replay(prior, payload, ENCOUNTER_BEGUN,
                                              request.command_id,
                                              request.idempotency_key)
            stream = f"gameplay:combat:encounter:{encounter_ref}"
            result = self.store.append_batch(build_atomic_event_batch(
                command_id=request.command_id, principal_ref=ENCOUNTER_PRINCIPAL,
                stream_id=stream, expected_revision=0,
                event_specs=((ENCOUNTER_BEGUN, payload),),
                idempotency_key=request.idempotency_key,
                causation_id=request.causation_id,
                correlation_id=request.correlation_id,
                read_stream_revisions=revisions))
            return result
        except (KeyError, ValueError, TypeError, IndexError,
                GameplayEventStoreSnapshotError):
            return self._reject(request.command_id, "encounter_source_unavailable")

    def resolve_active_admitted_encounter(
        self,
        *,
        session_ref: str,
        principal_ref: str,
        connection_epoch: int,
        lease_expires_at: int,
        now: int,
        actor_ref: str,
        target_ref: str,
    ) -> dict[str, Any] | None:
        """Resolve the unique active encounter admitted for this live binding.

        Callers must supply values from the backend-resolved WebSocket binding;
        the returned encounter identity always comes from an owned begin receipt.
        """
        if (
            any(not isinstance(value, str) or not value.strip() for value in
                (session_ref, principal_ref, actor_ref, target_ref))
            or actor_ref == target_ref
            or type(connection_epoch) is not int or connection_epoch < 1
            or type(lease_expires_at) is not int or lease_expires_at < 1
            or type(now) is not int or now < 0 or lease_expires_at < now
        ):
            return None
        matches: list[dict[str, Any]] = []
        try:
            for event in self.store.read_events(event_type=ENCOUNTER_BEGUN):
                payload = event.payload
                if (
                    event.schema_version != 1
                    or event.visibility_policy != "project"
                    or payload.get("session_ref") != session_ref
                    or payload.get("principal_ref") != principal_ref
                    or payload.get("connection_epoch") != connection_epoch
                    or payload.get("lease_expires_at") != lease_expires_at
                    or payload.get("actor_ref") != actor_ref
                    or payload.get("target_ref") != target_ref
                ):
                    continue
                world_ref, timeline_ref = payload.get("world_ref"), payload.get("timeline_ref")
                encounter_ref = payload.get("encounter_ref")
                source_ids = payload.get("source_event_ids")
                if (
                    not isinstance(world_ref, str) or not world_ref.strip()
                    or not isinstance(timeline_ref, str) or not timeline_ref.strip()
                    or not isinstance(encounter_ref, str) or not encounter_ref.strip()
                    or not isinstance(source_ids, list) or len(source_ids) != 5
                    or event.stream_id != f"gameplay:combat:encounter:{encounter_ref}"
                    or not self.store.transaction_owns_event(
                        transaction_id=event.transaction_id,
                        event_id=event.event_id,
                        principal_ref=ENCOUNTER_PRINCIPAL,
                    )
                ):
                    continue
                if self.encounter_projection(
                    world_ref=world_ref, timeline_ref=timeline_ref, encounter_ref=encounter_ref,
                )["state"] != "active":
                    continue
                sources = self.resolve_current_sources(
                    actor_ref=actor_ref, target_ref=target_ref,
                    world_ref=world_ref, timeline_ref=timeline_ref,
                )
                if (
                    sources is None
                    or sources["source_event_ids"] != source_ids
                    or sources["actor_incarnation_ref"] != payload.get("actor_incarnation_ref")
                    or sources["target_incarnation_ref"] != payload.get("target_incarnation_ref")
                ):
                    continue
                matches.append({
                    "world_ref": world_ref,
                    "timeline_ref": timeline_ref,
                    "encounter_ref": encounter_ref,
                    "actor_ref": actor_ref,
                    "target_ref": target_ref,
                    "actor_incarnation_ref": sources["actor_incarnation_ref"],
                    "target_incarnation_ref": sources["target_incarnation_ref"],
                    "source_event_ids": list(source_ids),
                    "source_revisions": dict(sources["source_revisions"]),
                    "begin_event_id": event.event_id,
                    "session_ref": session_ref,
                    "principal_ref": principal_ref,
                    "connection_epoch": connection_epoch,
                    "lease_expires_at": lease_expires_at,
                })
        except (GameplayEventStoreSnapshotError, KeyError, TypeError, ValueError):
            return None
        return matches[0] if len(matches) == 1 else None

    def active_encounters_for_binding(
        self, *, session_ref: str, principal_ref: str,
        allowed_actor_refs: tuple[str, ...], connection_epoch: int,
        lease_expires_at: int, now: int,
    ) -> list[dict[str, Any]]:
        """Return active encounter receipts owned by the current session scope."""
        if (not session_ref.strip() or not principal_ref.strip() or not allowed_actor_refs
                or type(connection_epoch) is not int or connection_epoch < 1
                or type(lease_expires_at) is not int or type(now) is not int
                or lease_expires_at < now):
            return []
        rows: list[dict[str, Any]] = []
        for actor_ref in tuple(dict.fromkeys(allowed_actor_refs)):
            if not isinstance(actor_ref, str) or not actor_ref.strip():
                continue
            for event in self.store.read_events(event_type=ENCOUNTER_BEGUN):
                payload = event.payload
                if (payload.get("session_ref") != session_ref
                        or payload.get("principal_ref") != principal_ref
                        or payload.get("connection_epoch") != connection_epoch
                        or payload.get("lease_expires_at") != lease_expires_at
                        or payload.get("actor_ref") != actor_ref):
                    continue
                encounter_ref = payload.get("encounter_ref")
                world_ref, timeline_ref = payload.get("world_ref"), payload.get("timeline_ref")
                target_ref = payload.get("target_ref")
                source_ids = payload.get("source_event_ids")
                if (not isinstance(encounter_ref, str) or not isinstance(world_ref, str)
                        or not isinstance(timeline_ref, str) or not isinstance(target_ref, str)
                        or not isinstance(source_ids, list) or len(source_ids) != 5
                        or event.stream_id != f"gameplay:combat:encounter:{encounter_ref}"
                        or not self.store.transaction_owns_event(
                            transaction_id=event.transaction_id, event_id=event.event_id,
                            principal_ref=ENCOUNTER_PRINCIPAL)):
                    continue
                try:
                    projection = self.encounter_projection(
                        world_ref=world_ref, timeline_ref=timeline_ref,
                        encounter_ref=encounter_ref,
                    )
                except (GameplayEventStoreSnapshotError, KeyError, ValueError):
                    continue
                if projection["state"] != "active":
                    continue
                rows.append({
                    "world_ref": world_ref, "timeline_ref": timeline_ref,
                    "encounter_ref": encounter_ref, "actor_ref": actor_ref,
                    "target_ref": target_ref, "source_event_ids": list(source_ids),
                    "actor_incarnation_ref": payload.get("actor_incarnation_ref"),
                    "target_incarnation_ref": payload.get("target_incarnation_ref"),
                    "event_refs": list(projection["event_refs"]),
                    "projection": projection,
                })
        rows.sort(key=lambda row: str(row["encounter_ref"]))
        return rows

    def begin_encounter(self, *, attempt: ActionAttempt, authority_result: AuthorityResult,
                        presence_event_ids: tuple[str, str], life_event_ids: tuple[str, str],
                        faction_event_id: str, world_ref: str, timeline_ref: str, encounter_ref: str,
                        actor_incarnation_ref: str, target_incarnation_ref: str,
                        command_id: str, idempotency_key: str, authorized_caller: str) -> AppendBatchResult:
        """Admit a bounded encounter from an already committed real hit.

        The caller allowlist is backend composition, never a client assertion
        of identity. No public ingress or identity issuer is created here.
        """
        if authorized_caller not in self.authorized_callers:
            return self._reject(command_id, "encounter_caller_not_authorized")
        if not all(isinstance(value, str) and value.strip() for value in
                   (world_ref, timeline_ref, encounter_ref, command_id, idempotency_key)):
            return self._reject(command_id, "encounter_request_invalid")
        try:
            sources = [self.store.get_event(ref) for ref in (*presence_event_ids, *life_event_ids, faction_event_id)]
            revisions = {row.stream_id: self.store.get_stream_head(row.stream_id) for row in sources}
            for actor in (attempt.actor_ref, *attempt.target_refs):
                for suffix in {actor, actor.removeprefix("character:")}:
                    stream = f"gameplay:character:life:{suffix}"
                    revisions[stream] = self.store.get_stream_head(stream)
            if (not self._valid_sources(sources, attempt, world_ref, timeline_ref,
                                        actor_incarnation_ref, target_incarnation_ref)
                    or not self.store.transaction_owns_event(transaction_id=sources[-1].transaction_id,
                                                            event_id=sources[-1].event_id, principal_ref=FACTION_PRINCIPAL)
                    or sources[-1].event_type != FACTION_EVENT
                    or not self._current_faction(sources[-1], actor_ref=attempt.actor_ref,
                                                target_ref=attempt.target_refs[0], world_ref=world_ref,
                                                timeline_ref=timeline_ref)
                    or not self._embodied_receipt_matches(attempt, authority_result)):
                return self._reject(command_id, "encounter_source_unavailable")
            payload = dict(world_ref=world_ref, timeline_ref=timeline_ref, encounter_ref=encounter_ref,
                           actor_ref=attempt.actor_ref, target_ref=attempt.target_refs[0],
                           actor_incarnation_ref=actor_incarnation_ref, target_incarnation_ref=target_incarnation_ref,
                           source_event_ids=[row.event_id for row in sources],
                           embodied_event_id=authority_result.committed_event_ids[0],
                           policy_revision="combat-encounter@1", authorized_caller=authorized_caller)
            prior = self.store.get_by_idempotency(ENCOUNTER_PRINCIPAL, idempotency_key)
            if prior is not None:
                return self._lifecycle_replay(prior, payload, ENCOUNTER_BEGUN, command_id, idempotency_key)
            stream = f"gameplay:combat:encounter:{encounter_ref}"
            if self.store.get_stream_head(stream):
                return self._reject(command_id, "encounter_already_exists")
            return self.store.append_batch(build_atomic_event_batch(
                command_id=command_id, principal_ref=ENCOUNTER_PRINCIPAL, stream_id=stream,
                expected_revision=0, event_specs=((ENCOUNTER_BEGUN, payload),),
                idempotency_key=idempotency_key, causation_id=attempt.causation_id,
                correlation_id=attempt.correlation_id, read_stream_revisions=revisions))
        except (KeyError, ValueError, TypeError, IndexError, GameplayEventStoreSnapshotError):
            return self._reject(command_id, "encounter_source_unavailable")

    def end_encounter(self, *, world_ref: str, timeline_ref: str, encounter_ref: str,
                      command_id: str, idempotency_key: str, authorized_caller: str,
                      expected_revision: int, reason: str) -> AppendBatchResult:
        if authorized_caller not in self.authorized_callers:
            return self._reject(command_id, "encounter_caller_not_authorized")
        if not all(isinstance(value, str) and value.strip() for value in
                   (world_ref, timeline_ref, encounter_ref, command_id, idempotency_key, reason)):
            return self._reject(command_id, "encounter_request_invalid")
        if type(expected_revision) is not int or expected_revision < 1:
            return self._reject(command_id, "encounter_revision_invalid")
        payload = dict(world_ref=world_ref, timeline_ref=timeline_ref, encounter_ref=encounter_ref,
                       reason=reason, expected_revision=expected_revision,
                       policy_revision="combat-encounter@1", authorized_caller=authorized_caller)
        prior = self.store.get_by_idempotency(ENCOUNTER_PRINCIPAL, idempotency_key)
        if prior is not None:
            return self._lifecycle_replay(prior, payload, ENCOUNTER_ENDED, command_id, idempotency_key)
        try:
            view = self.encounter_projection(world_ref=world_ref, timeline_ref=timeline_ref, encounter_ref=encounter_ref)
            if view["state"] != "active":
                return self._reject(command_id, "encounter_not_active")
            return self.store.append_batch(build_atomic_event_batch(
                command_id=command_id, principal_ref=ENCOUNTER_PRINCIPAL,
                stream_id=f"gameplay:combat:encounter:{encounter_ref}", expected_revision=expected_revision,
                event_specs=((ENCOUNTER_ENDED, payload),), idempotency_key=idempotency_key,
                causation_id=command_id, correlation_id=command_id))
        except (KeyError, ValueError, GameplayEventStoreSnapshotError):
            return self._reject(command_id, "encounter_source_unavailable")

    def _lifecycle_replay(self, prior: AppendBatchResult, payload: dict[str, Any], event_type: str,
                          command_id: str, idempotency_key: str) -> AppendBatchResult:
        try:
            if not prior.committed or len(prior.committed_event_ids) != 1:
                raise ValueError("invalid receipt")
            event = self.store.get_event(prior.committed_event_ids[0])
            tx = self.store.get_transaction(prior.transaction_id)
            if tx is None or event.command_id != command_id or event.event_type != event_type:
                raise ValueError("changed receipt")
            expected_batch = build_atomic_event_batch(
                command_id=command_id,
                principal_ref=ENCOUNTER_PRINCIPAL,
                stream_id=event.stream_id,
                expected_revision=max(0, event.stream_revision - 1),
                event_specs=((event_type, payload),),
                idempotency_key=idempotency_key,
                causation_id=event.causation_id,
                correlation_id=event.correlation_id,
                read_stream_revisions=tx.read_stream_revisions,
                pinned_revisions=tx.pinned_revisions,
            )
            try:
                replay = replay_duplicate(
                    self.store,
                    principal=ENCOUNTER_PRINCIPAL,
                    idempotency_key=idempotency_key,
                    payload_digest=expected_batch.idempotency_record.payload_digest,
                    error_factory=ValueError,
                    missing_result_code="encounter_idempotency_key_reused",
                    transaction_mismatch_code="encounter_idempotency_key_reused",
                    event_count_mismatch_code="encounter_idempotency_key_reused",
                    event_missing_code="encounter_idempotency_key_reused",
                    expected_event_types=(event_type,),
                    expected_command_id=command_id,
                    expected_transaction_id=prior.transaction_id,
                )
            except ValueError:
                raise ValueError("changed receipt")
            if (replay is None or replay.failure is not None
                    or event.schema_version != 1 or event.visibility_policy != "project"
                    or event.payload != payload
                    or event.stream_id != f"gameplay:combat:encounter:{payload['encounter_ref']}"
                    or not self.store.transaction_owns_event(transaction_id=prior.transaction_id,
                                                            event_id=event.event_id, principal_ref=ENCOUNTER_PRINCIPAL)):
                raise ValueError("changed receipt")
            return replay
        except (KeyError, ValueError, GameplayEventStoreSnapshotError):
            return self._reject(command_id, "encounter_idempotency_key_reused")

    def encounter_projection(self, *, world_ref: str, timeline_ref: str, encounter_ref: str,
                             checkpoint_at: int | None = None) -> dict[str, Any]:
        """Project canonical committed events; a boundary never imports future rows."""
        events = self.store.read_stream(f"gameplay:combat:encounter:{encounter_ref}")
        state, totals, refs = "unavailable", {}, []
        for event in events:
            if checkpoint_at is not None and event.global_sequence > checkpoint_at:
                continue
            if event.event_type == THREAT_EVENT:
                principal = THREAT_PRINCIPAL
            elif event.event_type == "gameplay.combat.embodied_settlement_recorded":
                principal = "authority:embodied:street-combat-settlement"
            else:
                principal = ENCOUNTER_PRINCIPAL
            if (event.schema_version != 1 or event.visibility_policy != "project"
                    or not self.store.transaction_owns_event(transaction_id=event.transaction_id,
                                                            event_id=event.event_id, principal_ref=principal)):
                raise ValueError("combat_projection_source_invalid")
            p = event.payload
            if (event.event_type != "gameplay.combat.embodied_settlement_recorded"
                    and p.get("encounter_ref") != encounter_ref):
                raise ValueError("combat_projection_scope_invalid")
            if event.event_type in (ENCOUNTER_BEGUN, ENCOUNTER_ENDED):
                if p.get("world_ref") != world_ref or p.get("timeline_ref") != timeline_ref:
                    raise ValueError("combat_projection_scope_invalid")
                if event.event_type == ENCOUNTER_BEGUN:
                    if state != "unavailable":
                        raise ValueError("combat_projection_lifecycle_invalid")
                    state = "active"
                else:
                    if state != "active":
                        raise ValueError("combat_projection_lifecycle_invalid")
                    state, totals = "ended", {}
            elif event.event_type == "gameplay.combat.embodied_settlement_recorded":
                source = p.get("source")
                if (not isinstance(source, dict)
                        or source.get("encounter_ref") != encounter_ref
                        or source.get("world_ref") != world_ref
                        or source.get("timeline_ref") != timeline_ref
                        or state != "active"):
                    raise ValueError("combat_projection_scope_invalid")
            elif event.event_type == THREAT_EVENT:
                if state == "ended" or type(p.get("damage")) is not int or p["damage"] <= 0:
                    raise ValueError("combat_projection_lifecycle_invalid")
                faction = self.store.get_event(p["source_event_ids"][-1])
                if faction.payload.get("world_ref") != world_ref or faction.payload.get("timeline_ref") != timeline_ref:
                    raise ValueError("combat_projection_scope_invalid")
                key = (p["actor_ref"], p["target_ref"])
                totals[key] = totals.get(key, 0) + p["damage"]
            else:
                raise ValueError("combat_projection_event_unknown")
            refs.append(event.event_id)
        rows = [{"actor_ref": actor, "target_ref": target, "threat": value}
                for (actor, target), value in sorted(totals.items(), key=lambda pair: (-pair[1], pair[0]))]
        return {"world_ref": world_ref, "timeline_ref": timeline_ref, "encounter_ref": encounter_ref,
                "state": state, "rows": rows, "event_refs": refs}

    def target_eligibility(self, *, attempt: ActionAttempt, **sources) -> dict[str, Any]:
        if len(attempt.target_refs) != 1:
            return {"eligible": False, "reason": "source_unavailable", "source_event_ids": [], "source_revisions": {}}
        return self.source_eligibility(actor_ref=attempt.actor_ref, target_ref=attempt.target_refs[0], **sources)

    def record_confirmed_hit(self, *, attempt: ActionAttempt, authority_result: AuthorityResult,
                             presence_event_ids: tuple[str, str], life_event_ids: tuple[str, str],
                             faction_event_id: str, world_ref: str, timeline_ref: str,
                             encounter_ref: str, actor_incarnation_ref: str,
                             target_incarnation_ref: str, command_id: str, idempotency_key: str) -> AppendBatchResult:
        if (getattr(authority_result, "outcome", None) != "committed" or not isinstance(encounter_ref, str)
                or not encounter_ref.strip() or len(presence_event_ids) != 2 or len(life_event_ids) != 2):
            return self._reject(command_id, "threat_source_unavailable")
        try:
            # A lost response must remain recoverable after sources advance or
            # an encounter ends. Replay is allowed only for the receipt-derived
            # key and an exact payload match; it never appends after end.
            damage = authority_result.committed_projection.get("damage")
            if type(damage) is not int or damage <= 0:
                return self._reject(command_id, "threat_damage_invalid")
            receipt_event_id = authority_result.committed_event_ids[0]
            consumption_key = f"threat:embodied-hit:{receipt_event_id}"
            prior = self.store.get_by_idempotency(THREAT_PRINCIPAL, consumption_key)
            if prior is not None:
                if not self._embodied_receipt_matches(attempt, authority_result):
                    return self._reject(command_id, "embodied_receipt_invalid")
                expected_payload = {
                    "actor_ref": attempt.actor_ref, "target_ref": attempt.target_refs[0],
                    "encounter_ref": encounter_ref, "damage": damage,
                    "source_event_ids": [*presence_event_ids, *life_event_ids, faction_event_id],
                    "policy_revision": "threat:confirmed-hit-1to1@1",
                    "embodied_event_id": receipt_event_id,
                    "embodied_transaction_id": authority_result.transaction_id,
                    "attempt_payload_digest": attempt.payload_digest,
                }
                return self._replay_or_reject(
                    prior, expected_payload, f"gameplay:combat:encounter:{encounter_ref}",
                    consumption_key, consumption_key)
            sources = [self.store.get_event(event_id) for event_id in (*presence_event_ids, *life_event_ids, faction_event_id)]
            # Freeze every source head before revalidation. A revocation or
            # newer source event racing the checks must conflict with append.
            source_revisions = {event.stream_id: self.store.get_stream_head(event.stream_id) for event in sources}
            # LifeState v1 and v2 use different historical stream keys. Both
            # heads participate in the same append CAS as eligibility checks.
            for actor_ref in (attempt.actor_ref, *attempt.target_refs):
                for suffix in {actor_ref, actor_ref.removeprefix("character:")}:
                    stream = f"gameplay:character:life:{suffix}"
                    source_revisions[stream] = self.store.get_stream_head(stream)
            if not self._valid_sources(sources, attempt, world_ref, timeline_ref, actor_incarnation_ref, target_incarnation_ref):
                return self._reject(command_id, "threat_source_unavailable")
            faction = sources[-1]
            if (faction.event_type != FACTION_EVENT or faction.visibility_policy != "project"
                    or not self.store.transaction_owns_event(transaction_id=faction.transaction_id, event_id=faction.event_id, principal_ref=FACTION_PRINCIPAL)
                    or faction.payload.get("hostile") is not True
                    or faction.payload.get("actor_ref") != attempt.actor_ref
                    or faction.payload.get("target_ref") != attempt.target_refs[0]
                    or faction.payload.get("world_ref") != world_ref
                    or faction.payload.get("timeline_ref") != timeline_ref
                    or not self._current_faction(faction, actor_ref=attempt.actor_ref,
                                                 target_ref=attempt.target_refs[0], world_ref=world_ref,
                                                 timeline_ref=timeline_ref)):
                return self._reject(command_id, "target_not_eligible")
            if not self._embodied_receipt_matches(attempt, authority_result):
                return self._reject(command_id, "embodied_receipt_invalid")
            stream_id = f"gameplay:combat:encounter:{encounter_ref}"
            encounter_revision = self.store.get_stream_head(stream_id)
            lifecycle = self.encounter_projection(world_ref=world_ref, timeline_ref=timeline_ref,
                                                  encounter_ref=encounter_ref)
            if lifecycle["state"] == "ended":
                return self._reject(command_id, "encounter_ended")
            if lifecycle["state"] != "active":
                return self._reject(command_id, "encounter_not_active")
            payload = {"actor_ref": attempt.actor_ref, "target_ref": attempt.target_refs[0], "encounter_ref": encounter_ref,
                       "damage": damage, "source_event_ids": [event.event_id for event in sources],
                       "policy_revision": "threat:confirmed-hit-1to1@1",
                       "embodied_event_id": authority_result.committed_event_ids[0],
                       "embodied_transaction_id": authority_result.transaction_id,
                       "attempt_payload_digest": attempt.payload_digest}
            return self.store.append_batch(build_atomic_event_batch(
                command_id=consumption_key, principal_ref=THREAT_PRINCIPAL, stream_id=stream_id,
                expected_revision=encounter_revision, event_specs=((THREAT_EVENT, payload),),
                idempotency_key=consumption_key, causation_id=attempt.causation_id, correlation_id=attempt.correlation_id,
                read_stream_revisions=source_revisions,
            ))
        except (KeyError, GameplayEventStoreSnapshotError, TypeError, ValueError):
            return self._reject(command_id, "threat_source_unavailable")

    def _embodied_receipt_matches(self, attempt: ActionAttempt, result: AuthorityResult) -> bool:
        if len(result.committed_event_ids) != 1 or not result.transaction_id:
            return False
        try:
            event = self.store.get_event(result.committed_event_ids[0])
            tx = self.store.get_transaction(result.transaction_id)
        except (IndexError, KeyError, GameplayEventStoreSnapshotError):
            return False
        persisted = event.payload.get("result") if tx is not None else None
        return bool(tx is not None and tx.idempotency_record.principal_ref == EMBODIED_PRINCIPAL
                    and tx.idempotency_record.idempotency_key == attempt.idempotency_key
                    and event.event_type == EMBODIED_EVENT and event.stream_id == "gameplay:embodied:street-owner"
                    and event.command_id == attempt.attempt_id and event.transaction_id == result.transaction_id
                    and self.store.transaction_owns_event(transaction_id=tx.transaction_id, event_id=event.event_id, principal_ref=EMBODIED_PRINCIPAL)
                    and event.payload.get("attempt_payload_digest") == attempt.payload_digest
                    and isinstance(persisted, dict) and persisted == result.model_dump(mode="json"))

    def _replay_or_reject(self, prior: AppendBatchResult, payload: dict[str, Any], stream_id: str, command_id: str, idempotency_key: str) -> AppendBatchResult:
        if not prior.committed or len(prior.committed_event_ids) != 1:
            return self._reject(command_id, "threat_receipt_invalid")
        try:
            event = self.store.get_event(prior.committed_event_ids[0]); tx = self.store.get_transaction(prior.transaction_id)
        except (KeyError, GameplayEventStoreSnapshotError):
            return self._reject(command_id, "threat_receipt_invalid")
        if tx is None or event.event_type != THREAT_EVENT or event.stream_id != stream_id:
            return self._reject(command_id, "threat_idempotency_key_reused")
        expected_batch = build_atomic_event_batch(
            command_id=command_id,
            principal_ref=THREAT_PRINCIPAL,
            stream_id=stream_id,
            expected_revision=max(0, event.stream_revision - 1),
            event_specs=((THREAT_EVENT, payload),),
            idempotency_key=idempotency_key,
            causation_id=event.causation_id,
            correlation_id=event.correlation_id,
            read_stream_revisions=tx.read_stream_revisions,
            pinned_revisions=tx.pinned_revisions,
        )
        try:
            replay = replay_duplicate(
                self.store,
                principal=THREAT_PRINCIPAL,
                idempotency_key=idempotency_key,
                payload_digest=expected_batch.idempotency_record.payload_digest,
                error_factory=ValueError,
                missing_result_code="threat_receipt_invalid",
                transaction_mismatch_code="threat_idempotency_key_reused",
                event_count_mismatch_code="threat_receipt_invalid",
                event_missing_code="threat_receipt_invalid",
                expected_event_types=(THREAT_EVENT,),
                expected_command_id=command_id,
                expected_transaction_id=prior.transaction_id,
            )
        except ValueError:
            return self._reject(command_id, "threat_idempotency_key_reused")
        if (replay is None or replay.failure is not None
                or event.schema_version != 1 or event.visibility_policy != "project"
                or event.payload != payload
                or not self.store.transaction_owns_event(transaction_id=tx.transaction_id, event_id=event.event_id, principal_ref=THREAT_PRINCIPAL)):
            return self._reject(command_id, "threat_idempotency_key_reused")
        return replay

    @staticmethod
    def _reject(command_id: str, code: str) -> AppendBatchResult:
        from app.gameplay.models import GameplayFailure
        return AppendBatchResult(committed=False, transaction_id=f"rejected:{command_id}", command_id=command_id,
                                 idempotency_status="rejected", failure=GameplayFailure(error_code=code, message=code, failed_stage="combat_threat"))


__all__ = ["CombatFactionRelationAuthority", "CanonicalCombatThreatAuthority", "FactionRelationRequest"]
