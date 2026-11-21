import hashlib
import json

from app.models.candidate_percept import CandidatePerceptEvent
from app.models.character_perceived import CharacterPerceivedEvent


def filter_candidate_for_actor(
    candidate: CandidatePerceptEvent,
    *,
    actor_id: str,
    context: dict[str, object] | None = None,
) -> CharacterPerceivedEvent | None:
    if candidate.percept_channel == "tactile":
        tactile_actor_id = candidate.target_actor_id or candidate.source_actor_id
        if tactile_actor_id != actor_id:
            return None
    elif candidate.percept_channel == "visual":
        if candidate.source_actor_id and candidate.source_actor_id != actor_id:
            return None
    elif candidate.target_actor_id != "" and candidate.target_actor_id != actor_id:
        return None

    ctx = context or {}
    signal = candidate.coordination_signal
    if signal is not None:
        now_ts = ctx.get("now_ts")
        if (candidate.percept_channel != "auditory" or candidate.observability.get("auditory") is not True
                or candidate.auditory_reachability != "audible" or not isinstance(now_ts, int)
                or not signal.admits(actor_id=actor_id, source_actor_id=candidate.source_actor_id,
                    now_ts=now_ts, context_revision=str(ctx.get("context_revision", "")),
                    participant_state=str(ctx.get("participant_state", "proposed")))):
            return None
    is_facing_target = bool(ctx.get("is_facing_target", True))
    distance_m = float(ctx.get("distance_m", 0.0) or 0.0)

    if candidate.percept_channel == "visual" and not is_facing_target:
        return None

    clarity_score = 1.0
    certainty_score = 1.0 if distance_m <= 3.0 else 0.6
    stable_source_identity = [
        candidate.capture_root_id,
        candidate.capture_id,
        candidate.clock_domain,
        candidate.monotonic_tick,
        candidate.source_frame_index,
        candidate.wall_clock_ts,
        candidate.sample_ref_id,
        candidate.world_anchor_id,
        candidate.subject_ref,
        candidate.target_ref,
        candidate.source_ref_lineage,
        candidate.room_id,
        candidate.scene_id,
        candidate.zone_id,
        candidate.source_actor_id,
        candidate.source_object_id,
        candidate.source_environment_id,
        candidate.target_actor_id,
        candidate.target_object_id,
        candidate.target_environment_id,
        candidate.causation_id,
        candidate.correlation_id,
    ]
    source_identity_suffix = ""
    if any(value not in ("", None, []) for value in stable_source_identity):
        identity_json = json.dumps(stable_source_identity, separators=(",", ":"))
        source_identity_suffix = ":" + hashlib.sha256(identity_json.encode("utf-8")).hexdigest()

    return CharacterPerceivedEvent(
        coordination_signal=signal,
        actor_id=actor_id,
        percept_channel=candidate.percept_channel,
        producer_ts=candidate.producer_ts,
        tactile_intensity_band=candidate.tactile_intensity_band,
        tactile_expires_at=candidate.tactile_expires_at,
        capture_root_id=candidate.capture_root_id,
        capture_id=candidate.capture_id,
        clock_domain=candidate.clock_domain,
        monotonic_tick=candidate.monotonic_tick,
        source_frame_index=candidate.source_frame_index,
        wall_clock_ts=candidate.wall_clock_ts,
        sample_ref_id=candidate.sample_ref_id,
        world_anchor_id=candidate.world_anchor_id,
        subject_ref=candidate.subject_ref,
        target_ref=candidate.target_ref,
        source_ref_lineage=list(candidate.source_ref_lineage),
        room_id=candidate.room_id,
        scene_id=candidate.scene_id,
        zone_id=candidate.zone_id,
        perceived_summary=f"{candidate.source_fact_family}/{candidate.source_fact_type}",
        source_candidate_event_id=(
            f"{candidate.source_fact_family}:{candidate.source_fact_type}:"
            f"{candidate.producer_ts}:{actor_id}{source_identity_suffix}"
        ),
        source_actor_id=candidate.source_actor_id,
        target_actor_id=candidate.target_actor_id,
        target_object_id=candidate.target_object_id,
        target_environment_id=candidate.target_environment_id,
        distance_m=distance_m,
        clarity_score=clarity_score,
        certainty_score=certainty_score,
    )
