"""Read-only admission of who an actor may address, from the shared target admission.

The entry only states that the receiver is a current, visible, same-scene,
alive character; it settles no world fact (spec I4). Execution is routed by the
character-side expression dispatch, not by an owner.
"""

import hashlib
import json

from app.character_agent.execution.character_target_admission import admit_visible_character_targets

COMMUNICATION_OWNER_ROUTE = "character_expression_dispatch"
COMMUNICATION_INTENTS = ("speak_private", "share_info", "withhold")


class CharacterCommunicationTargetCatalog:
    def __init__(self, *, store, source, scopes, timeline):
        self._store, self._source, self._timeline = store, source, timeline
        self._scopes = {scope.actor_id: scope for scope in scopes}

    def project_character_targets(self, snapshot):
        descriptors = []
        for admitted in admit_visible_character_targets(
                store=self._store, source=self._source, scopes=self._scopes,
                timeline=self._timeline, snapshot=snapshot):
            for intent in COMMUNICATION_INTENTS:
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
