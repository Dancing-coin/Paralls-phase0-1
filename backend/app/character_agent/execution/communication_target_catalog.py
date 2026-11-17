"""Read-only admission of who an actor may address, from the shared target admission.

The entry only states that the receiver is a current, visible, same-scene,
alive character; it settles no world fact (spec I4). Execution is routed by the
character-side expression dispatch, not by an owner.
"""

import hashlib
import json
from dataclasses import dataclass
from collections.abc import Callable, Sequence

from app.character_agent.execution.character_target_admission import (
    AdmittedCharacterTarget, admit_visible_character_targets, canonical_character_ref,
)
from app.character_agent.expression.information_eligibility import (
    InformationEligibility, InformationParticipant, InformationSituation, information_eligibility,
)
from app.character_agent.models.social_memory import CharacterSocialMemoryRecord

COMMUNICATION_OWNER_ROUTE = "character_expression_dispatch"
COMMUNICATION_INTENTS = ("speak_private", "share_info", "withhold")


@dataclass(frozen=True)
class InformationAudience:
    receivers: tuple[AdmittedCharacterTarget, ...]
    eligibility: dict[str, InformationEligibility]
    truncated: tuple[str, ...] = ()


class CharacterCommunicationTargetCatalog:
    def __init__(self, *, store, source, scopes, timeline,
                 social_memories: Callable[[str], Sequence[CharacterSocialMemoryRecord]] | None = None,
                 private_talk_threshold: Callable[[str], float | None] | None = None):
        self._store, self._source, self._timeline = store, source, timeline
        self._scopes = {scope.actor_id: scope for scope in scopes}
        self._social_memories = social_memories
        self._private_talk_threshold = private_talk_threshold

    def project_character_targets(self, snapshot):
        descriptors = []
        for admitted in admit_visible_character_targets(
                store=self._store, source=self._source, scopes=self._scopes,
                timeline=self._timeline, snapshot=snapshot):
            for intent in COMMUNICATION_INTENTS:
                if not self._eligibility(admitted, snapshot, intent).eligible:
                    continue
                payload = {"actor_ref": admitted.actor, "target_ref": admitted.target, "intent": intent,
                           "owner_route": COMMUNICATION_OWNER_ROUTE, "context": admitted.admission_context,
                           "source_revisions": admitted.neutral["source_revisions"]}
                digest = "sha256:" + hashlib.sha256(json.dumps(
                    payload, sort_keys=True, separators=(",", ":"),
                ).encode()).hexdigest()
                descriptors.append({
                    "target_ref": admitted.raw_target, "target_refs": {"character": admitted.raw_target},
                    "target_visibility": "visible", "target_provenance": list(admitted.lineage),
                    "supported_intents": [intent], "owner_route": COMMUNICATION_OWNER_ROUTE,
                    "target_admission_digest": digest, "target_revision_vector": dict(admitted.revisions),
                    "source_refs": [*admitted.neutral["source_event_ids"], admitted.actor_evidence.event_ref,
                                    admitted.target_evidence.event_ref, *admitted.lineage],
                    "required_conditions": {"visibility": "satisfied"},
                    "affordance_result": {"status": "available", "reason": "admitted_expression_audience"},
                })
        return descriptors

    def _eligibility(self, admitted, snapshot, intent):
        actor_id = admitted.actor.removeprefix("character:")
        receiver_id = admitted.target.removeprefix("character:")
        actor_scope = self._scopes[actor_id]
        receiver_scope = self._scopes[receiver_id]

        def scope_tuple(scope):
            return (scope.room_id, scope.scene_id, scope.zone_id,
                    scope.scene_instance_id, scope.scene_revision)

        # The shared admission has just re-read alive canonical participants and
        # fresh spatial evidence. Neither a profile default nor affect is a relation.
        refs = tuple(admitted.neutral["source_event_ids"])
        actor = InformationParticipant(actor_id, scope_tuple(actor_scope), True,
                                       (*refs, admitted.actor_evidence.event_ref))
        receiver = InformationParticipant(receiver_id, scope_tuple(receiver_scope), True,
                                          (*refs, admitted.target_evidence.event_ref))
        records = self._social_memories(actor_id) if self._social_memories else ()
        relations = [record for record in records
            if canonical_character_ref(record.actor_id) == admitted.actor
            and canonical_character_ref(record.entity_id) == admitted.target
            and (record.source_event_id or record.source_event_refs)]
        relation = max(relations, key=lambda r: (r.producer_ts, r.memory_id)) if relations else None
        relation_refs = tuple(sorted(set(filter(None,
            [relation.source_event_id, *relation.source_event_refs])))) if relation else ()
        threshold = self._private_talk_threshold(actor_id) if self._private_talk_threshold else None
        return information_eligibility(actor, receiver, InformationSituation(
            intent=intent,
            receiver_visible=admitted.raw_target in snapshot.visible_target_refs,
            receiver_present=True,
            evidence_refs=tuple(admitted.lineage),
            relation_trust=relation.trust_baseline if relation else None,
            private_talk_threshold=threshold, relation_evidence_refs=relation_refs))

    def resolve_receivers(self, snapshot, *, intent, target_ref, limit=4):
        """Re-read receipt-time evidence; public speech resolves every qualified actor."""
        if type(limit) is not int or not 1 <= limit <= 8:
            raise ValueError("speech_receiver_limit_out_of_range")
        public = intent == "speak_public" and not target_ref
        receivers, eligibility = [], {}
        for admitted in admit_visible_character_targets(
                store=self._store, source=self._source, scopes=self._scopes,
                timeline=self._timeline, snapshot=snapshot, include_present=True):
            if not public and admitted.target != canonical_character_ref(target_ref):
                continue
            result = self._eligibility(admitted, snapshot, intent)
            eligibility[admitted.raw_target] = result
            if result.eligible:
                receivers.append(admitted)
        if not public and target_ref and not eligibility:
            eligibility[target_ref] = InformationEligibility(
                False, "audience_evidence_unknown", "unknown", ())
        receivers.sort(key=lambda a: a.raw_target)
        truncated = tuple(a.raw_target for a in receivers[limit:]) if public else ()
        return InformationAudience(tuple(receivers[:limit] if public else receivers), eligibility, truncated)
