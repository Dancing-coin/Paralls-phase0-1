"""Record qualified listeners' private auditory evidence after successful speech.

This is character-side delivery, not information/world-truth settlement. It uses
the existing private percept recorder without starting recursive cognition.
"""
from dataclasses import dataclass, asdict
import logging

from app.character_agent.execution.communication_target_catalog import InformationAudience
from app.character_agent.expression.information_eligibility import InformationEligibility
from app.models.character_perceived import CharacterPerceivedEvent


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ExpressionDelivery:
    receiver_percept_present: tuple[str, ...]
    audience: InformationAudience
    replayed: bool = False


@dataclass(frozen=True)
class PlannedReceiver:
    actor_id: str
    target_ref: str
    lineage: tuple[str, ...]


@dataclass(frozen=True)
class PreparedExpressionDelivery:
    action_ref: str
    intent: str
    room_id: str
    scene_id: str
    zone_id: str
    receivers: tuple[PlannedReceiver, ...]
    audience: InformationAudience
    replayed: bool = False

    def as_record(self) -> dict[str, object]:
        return {
            "contract": "character_expression_delivery.v1",
            "action_ref": self.action_ref,
            "intent": self.intent,
            "room_id": self.room_id,
            "scene_id": self.scene_id,
            "zone_id": self.zone_id,
            "receivers": [
                {"actor_id": receiver.actor_id, "target_ref": receiver.target_ref,
                 "lineage": list(receiver.lineage)}
                for receiver in self.receivers
            ],
            "eligibility": {key: asdict(value) for key, value in self.audience.eligibility.items()},
            "truncated": list(self.audience.truncated),
        }


class CharacterExpressionDelivery:
    def __init__(self, *, runtime, catalog, perceived_input):
        self.runtime, self.catalog, self.perceived_input = runtime, catalog, perceived_input

    def prepare(self, response, *, intent: str, action_ref: str, limit: int) -> PreparedExpressionDelivery:
        snapshot = self.runtime.get_private_snapshot(response.actor_id)
        previous = self._recorded_response(response)
        if previous is not None:
            raw = previous["payload"].get("expression_delivery_plan")
            if not isinstance(raw, dict) or raw.get("contract") != "character_expression_delivery.v1":
                return self._empty_plan(response, action_ref, intent, replayed=True)
            if raw.get("action_ref") != action_ref or raw.get("intent") != intent:
                raise ValueError("speech_percept_idempotency_conflict")
            receivers = tuple(PlannedReceiver(
                actor_id=str(item["actor_id"]), target_ref=str(item["target_ref"]),
                lineage=tuple(str(ref) for ref in item["lineage"]))
                for item in raw.get("receivers", []) if isinstance(item, dict))
            eligibility = {
                str(key): InformationEligibility(
                    eligible=bool(value["eligible"]), reason_code=str(value["reason_code"]),
                    relation_tier=value["relation_tier"],
                    evidence_refs=tuple(str(ref) for ref in value["evidence_refs"]))
                for key, value in raw.get("eligibility", {}).items() if isinstance(value, dict)
            }
            audience = InformationAudience(receivers=(), eligibility=eligibility,
                truncated=tuple(str(ref) for ref in raw.get("truncated", [])))
            return PreparedExpressionDelivery(
                action_ref=action_ref, intent=intent,
                room_id=str(raw["room_id"]), scene_id=str(raw["scene_id"]),
                zone_id=str(raw["zone_id"]), receivers=receivers, audience=audience,
                replayed=True)

        if snapshot is None or response.audio is None:
            logger.info("expression_delivery actor=%s reason=speaker_context_or_audio_unknown",
                        response.actor_id)
            return self._empty_plan(response, action_ref, intent)
        audience = self.catalog.resolve_receivers(snapshot, intent=intent,
            target_ref=response.target_actor_id, limit=limit)
        for receiver, decision in audience.eligibility.items():
            logger.info("expression_eligibility actor=%s receiver=%s result=%s",
                        response.actor_id, receiver, asdict(decision))
        for receiver in audience.truncated:
            logger.info("expression_delivery actor=%s receiver=%s reason=receiver_limit_exceeded",
                        response.actor_id, receiver)
        planned = tuple(PlannedReceiver(
            actor_id=admitted.target.removeprefix("character:"),
            target_ref=admitted.raw_target, lineage=tuple(admitted.lineage))
            for admitted in audience.receivers)
        return PreparedExpressionDelivery(
            action_ref=action_ref, intent=intent, room_id=snapshot.room_id,
            scene_id=snapshot.scene_id, zone_id=snapshot.zone_id,
            receivers=planned, audience=audience)

    def deliver(self, response, *, plan: PreparedExpressionDelivery) -> ExpressionDelivery:
        if response.audio is None:
            return ExpressionDelivery((), plan.audience, replayed=plan.replayed)
        delivered = []
        for planned in plan.receivers:
            receiver = planned.actor_id
            if not self.runtime.supports_actor(receiver):
                logger.info("expression_delivery actor=%s receiver=%s reason=receiver_not_registered",
                            response.actor_id, receiver)
                continue
            event_ref = f"{plan.action_ref}:percept:{receiver}"
            event = CharacterPerceivedEvent(
                actor_id=receiver, percept_channel="auditory", producer_ts=response.producer_ts,
                room_id=plan.room_id, scene_id=plan.scene_id, zone_id=plan.zone_id,
                perceived_summary=f'{response.actor_id}对你说："{response.content}"',
                source_candidate_event_id=event_ref, source_actor_id=response.actor_id,
                target_actor_id=receiver, subject_ref=response.actor_id, target_ref=receiver,
                source_ref_lineage=[plan.action_ref, *planned.lineage],
                clarity_score=1.0, certainty_score=1.0)
            previous = [row["payload"] for row in self.runtime.get_session_timeline(receiver)
                if row["event_type"] == "character_perceived_event"
                and row["payload"].get("source_candidate_event_id") == event_ref]
            if previous:
                expected = {"summary": event.perceived_summary, "source_actor_id": event.source_actor_id,
                    "target_actor_id": receiver, "room_id": event.room_id, "scene_id": event.scene_id,
                    "zone_id": event.zone_id}
                if any(any(old.get(key) != value for key, value in expected.items()) for old in previous):
                    raise ValueError("speech_percept_idempotency_conflict")
            else:
                self.runtime.record_character_perceived_event_without_cognition(event)
            latest = self.perceived_input.get_latest(receiver)
            if (latest is None
                    or latest.source_candidate_event_id == event.source_candidate_event_id
                    or latest.producer_ts < event.producer_ts):
                self.perceived_input.apply_character_perceived_event(event)
            delivered.append(receiver)
        return ExpressionDelivery(tuple(delivered), plan.audience, replayed=plan.replayed)

    def _empty_plan(self, response, action_ref: str, intent: str,
                    *, replayed: bool = False) -> PreparedExpressionDelivery:
        return PreparedExpressionDelivery(action_ref=action_ref, intent=intent,
            room_id=response.room_id, scene_id="", zone_id="", receivers=(),
            audience=InformationAudience((), {}), replayed=replayed)

    def _recorded_response(self, response) -> dict[str, object] | None:
        for row in self.runtime.get_session_timeline(response.actor_id):
            if row.get("event_type") != "character_agent_dialogue_response":
                continue
            payload = row.get("payload", {})
            if response.idempotency_key:
                matches = payload.get("idempotency_key") == response.idempotency_key
            elif response.request_id:
                matches = payload.get("request_id") == response.request_id
            else:
                matches = (
                    payload.get("producer_ts") == response.producer_ts
                    and payload.get("causation_id") == response.causation_id
                    and payload.get("target_actor_id", "") == response.target_actor_id
                )
            if not matches:
                continue
            if (payload.get("content") != response.content
                    or payload.get("target_actor_id", "") != response.target_actor_id):
                raise ValueError("speech_percept_idempotency_conflict")
            return row
        return None
