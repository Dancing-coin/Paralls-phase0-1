"""Freeze the audience eligible to receive a character speech response.

Audio synthesis does not prove playback or listener perception. Those facts
must enter through the engine's auditory perception path.
"""
from dataclasses import dataclass, asdict
import logging

from app.character_agent.execution.communication_target_catalog import InformationAudience
from app.character_agent.expression.information_eligibility import InformationEligibility
logger = logging.getLogger(__name__)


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
    def __init__(self, *, runtime, catalog):
        self.runtime, self.catalog = runtime, catalog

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

        if snapshot is None:
            logger.info("expression_delivery actor=%s reason=speaker_context_unknown",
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

    def get_replayed_response(self, response):
        previous = self._recorded_response(response)
        if previous is None:
            raise ValueError("speech_response_replay_missing")
        payload = dict(previous["payload"])
        payload.pop("expression_delivery_plan", None)
        return type(response).model_validate(payload)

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
