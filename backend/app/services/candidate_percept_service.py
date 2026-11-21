from app.models.candidate_percept import CandidatePerceptEvent
from app.models.raw_fact import RawFactEvent

AUDITORY_CANDIDATE_POLICY = "targeted_actor_only"


def compile_candidate_percepts(event: RawFactEvent) -> list[CandidatePerceptEvent]:
    if event.fact_family == "auditory_fact":
        if event.fact_type not in {"speaker_active", "auditory_reachability_changed"}:
            return []
        if event.targets.actor_id == "":
            return []
        return [
            CandidatePerceptEvent(
                coordination_signal=event.coordination_signal,
                auditory_reachability=event.acoustics.reachability,
                percept_channel="auditory",
                source_fact_family=event.fact_family,
                source_fact_type=event.fact_type,
                producer_ts=event.producer_ts,
                capture_root_id=event.capture_root_id,
                capture_id=event.capture_id,
                clock_domain=event.clock_domain,
                monotonic_tick=event.monotonic_tick,
                source_frame_index=event.source_frame_index,
                wall_clock_ts=event.wall_clock_ts,
                sample_ref_id=event.sample_ref_id,
                world_anchor_id=event.world_anchor_id,
                subject_ref=event.subject_ref,
                target_ref=event.target_ref,
                source_ref_lineage=list(event.source_ref_lineage),
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                source_actor_id=event.source.actor_id,
                source_object_id=event.source.object_id,
                source_environment_id=event.source.environment_id,
                target_actor_id=event.targets.actor_id,
                target_object_id=event.targets.object_id,
                target_environment_id=event.targets.environment_id,
                audience_scope="candidate",
                observability=event.observability.model_dump(),
                causation_id=event.causation_id,
                correlation_id=event.correlation_id,
            )
        ]

    if event.fact_family == "visual_fact":
        return [
            CandidatePerceptEvent(
                percept_channel="visual",
                source_fact_family=event.fact_family,
                source_fact_type=event.fact_type,
                producer_ts=event.producer_ts,
                capture_root_id=event.capture_root_id,
                capture_id=event.capture_id,
                clock_domain=event.clock_domain,
                monotonic_tick=event.monotonic_tick,
                source_frame_index=event.source_frame_index,
                wall_clock_ts=event.wall_clock_ts,
                sample_ref_id=event.sample_ref_id,
                world_anchor_id=event.world_anchor_id,
                subject_ref=event.subject_ref,
                target_ref=event.target_ref,
                source_ref_lineage=list(event.source_ref_lineage),
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                source_actor_id=event.source.actor_id,
                source_object_id=event.source.object_id,
                source_environment_id=event.source.environment_id,
                target_actor_id=event.targets.actor_id,
                target_object_id=event.targets.object_id,
                target_environment_id=event.targets.environment_id,
                audience_scope="candidate",
                observability=event.observability.model_dump(),
                causation_id=event.causation_id,
                correlation_id=event.correlation_id,
            )
        ]

    if event.fact_family == "spatial_access_fact":
        return [
            CandidatePerceptEvent(
                percept_channel="spatial",
                source_fact_family=event.fact_family,
                source_fact_type=event.fact_type,
                producer_ts=event.producer_ts,
                capture_root_id=event.capture_root_id,
                capture_id=event.capture_id,
                clock_domain=event.clock_domain,
                monotonic_tick=event.monotonic_tick,
                source_frame_index=event.source_frame_index,
                wall_clock_ts=event.wall_clock_ts,
                sample_ref_id=event.sample_ref_id,
                world_anchor_id=event.world_anchor_id,
                subject_ref=event.subject_ref,
                target_ref=event.target_ref,
                source_ref_lineage=list(event.source_ref_lineage),
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                source_actor_id=event.source.actor_id,
                source_object_id=event.source.object_id,
                source_environment_id=event.source.environment_id,
                target_actor_id=event.targets.actor_id,
                target_object_id=event.targets.object_id,
                target_environment_id=event.targets.environment_id,
                audience_scope="candidate",
                observability=event.observability.model_dump(),
                causation_id=event.causation_id,
                correlation_id=event.correlation_id,
            )
        ]

    if event.fact_family in {"olfactory_fact", "thermal_fact", "tactile_fact"}:
        tactile_intensity_band = None
        tactile_expires_at = None
        if event.fact_family == "tactile_fact":
            if event.ttl_ms is not None and event.ttl_ms < 0:
                raise ValueError("tactile_ttl_invalid")
            tactile_intensity_band = "light" if event.world.state_after == "light" else "unknown"
            if event.ttl_ms is not None:
                tactile_expires_at = event.producer_ts + event.ttl_ms
        percept_channel = {
            "olfactory_fact": "olfactory",
            "thermal_fact": "thermal",
            "tactile_fact": "tactile",
        }[event.fact_family]
        return [
            CandidatePerceptEvent(
                percept_channel=percept_channel,
                source_fact_family=event.fact_family,
                source_fact_type=event.fact_type,
                producer_ts=event.producer_ts,
                tactile_intensity_band=tactile_intensity_band,
                tactile_expires_at=tactile_expires_at,
                capture_root_id=event.capture_root_id,
                capture_id=event.capture_id,
                clock_domain=event.clock_domain,
                monotonic_tick=event.monotonic_tick,
                source_frame_index=event.source_frame_index,
                wall_clock_ts=event.wall_clock_ts,
                sample_ref_id=event.sample_ref_id,
                world_anchor_id=event.world_anchor_id,
                subject_ref=event.subject_ref,
                target_ref=event.target_ref,
                source_ref_lineage=list(event.source_ref_lineage),
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                source_actor_id=event.source.actor_id,
                source_object_id=event.source.object_id,
                source_environment_id=event.source.environment_id,
                target_actor_id=event.targets.actor_id,
                target_object_id=event.targets.object_id,
                target_environment_id=event.targets.environment_id,
                audience_scope="candidate",
                observability=event.observability.model_dump(),
                causation_id=event.causation_id,
                correlation_id=event.correlation_id,
            )
        ]

    return []
