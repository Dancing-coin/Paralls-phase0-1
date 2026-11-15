"""Read-only neutral social target admission from current owner sources."""

import hashlib
import json

from app.character_agent.execution.character_target_admission import (
    admit_visible_character_targets, canonical_character_ref,
)


_ACTIONS = ("approach", "follow_target", "seek_private_distance", "withdraw", "break_contact")


class CharacterSocialTargetCatalog:
    def __init__(self, *, store, source, scopes, timeline):
        self._store, self._source, self._timeline = store, source, timeline
        self._scopes = {scope.actor_id: scope for scope in scopes}

    def project_character_targets(self, snapshot):
        descriptors = []
        for admitted in admit_visible_character_targets(
                store=self._store, source=self._source, scopes=self._scopes,
                timeline=self._timeline, snapshot=snapshot):
            for action in _ACTIONS:
                payload = {"actor_ref": admitted.actor, "target_ref": admitted.target, "action": action,
                           "context": admitted.admission_context,
                           "source_revisions": admitted.neutral["source_revisions"]}
                digest = "sha256:" + hashlib.sha256(json.dumps(
                    payload, sort_keys=True, separators=(",", ":"),
                ).encode()).hexdigest()
                descriptors.append({
                    "target_ref": admitted.raw_target, "target_refs": {"character": admitted.raw_target},
                    "target_visibility": "visible", "target_provenance": list(admitted.lineage),
                    "supported_intents": [action], "owner_route": "social_spatial_owner",
                    "target_admission_digest": digest, "target_revision_vector": dict(admitted.revisions),
                    "social_source_context": admitted.context,
                    "source_refs": [*admitted.neutral["source_event_ids"], admitted.actor_evidence.event_ref,
                                    admitted.target_evidence.event_ref, *admitted.lineage],
                    "required_conditions": {"visibility": "satisfied", "range": "satisfied",
                                             "authority": "satisfied"},
                    "affordance_result": {"status": "available", "reason": "admitted_social_spatial"},
                })
        return descriptors

    @staticmethod
    def _canonical(actor):
        return canonical_character_ref(actor)
