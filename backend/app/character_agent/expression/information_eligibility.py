"""Deterministic information audience policy over source-backed facts, never text."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class InformationParticipant:
    actor_id: str
    scope: tuple[str, str, str, str, int] | None
    alive: bool | None
    evidence_refs: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class InformationSituation:
    intent: str
    receiver_visible: bool | None
    receiver_present: bool | None
    evidence_refs: tuple[str, ...] = ()
    relation_trust: float | None = None
    private_talk_threshold: float | None = None
    relation_evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class InformationEligibility:
    eligible: bool
    reason_code: str
    relation_tier: float | str
    evidence_refs: tuple[str, ...]


def information_eligibility(
    actor: InformationParticipant,
    receiver: InformationParticipant,
    situation: InformationSituation,
) -> InformationEligibility:
    refs = tuple(sorted(set((*actor.evidence_refs, *receiver.evidence_refs,
        *situation.evidence_refs, *situation.relation_evidence_refs))))
    relation_known = (situation.relation_trust is not None
        and bool(situation.relation_evidence_refs)
        and (situation.intent != "speak_private" or situation.private_talk_threshold is not None))
    relation = situation.relation_trust if relation_known else "unknown"

    def result(eligible: bool, reason: str) -> InformationEligibility:
        return InformationEligibility(eligible, reason, relation, refs)

    if actor.actor_id == receiver.actor_id:
        return result(False, "self_receiver")
    if actor.scope is None or receiver.scope is None:
        return result(False, "scene_unknown")
    if actor.scope != receiver.scope:
        return result(False, "scene_mismatch")
    if actor.alive is None or receiver.alive is None:
        return result(False, "life_unknown")
    if not actor.alive or not receiver.alive:
        return result(False, "participant_not_alive")
    if not actor.evidence_refs or not receiver.evidence_refs or not situation.evidence_refs:
        return result(False, "evidence_unknown")
    if situation.receiver_visible is not True and situation.receiver_present is not True:
        unknown = situation.receiver_visible is None or situation.receiver_present is None
        return result(False, "audience_unknown" if unknown else "receiver_not_observed")
    if not relation_known:
        return result(True, "relation_unknown")
    if (situation.intent == "speak_private"
            and situation.relation_trust < situation.private_talk_threshold):
        return result(False, "relation_threshold_unmet")
    return result(True, "eligible")
