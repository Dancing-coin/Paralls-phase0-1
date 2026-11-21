from typing import Literal

from pydantic import BaseModel, Field
from app.character_agent.models.local_coordination import LocalCoordinationSignal


class CandidatePerceptEvent(BaseModel):
    coordination_signal: LocalCoordinationSignal | None = None
    auditory_reachability: str = ""
    event_type: str = "candidate_percept_event"
    percept_channel: str
    source_fact_family: str
    source_fact_type: str
    producer_ts: int
    tactile_intensity_band: Literal["light", "unknown"] | None = None
    tactile_expires_at: int | None = Field(default=None, ge=0)
    capture_root_id: str = ""
    capture_id: str = ""
    clock_domain: str = ""
    monotonic_tick: int | None = None
    source_frame_index: int | None = None
    wall_clock_ts: int | None = None
    sample_ref_id: str = ""
    world_anchor_id: str = ""
    subject_ref: str = ""
    target_ref: str = ""
    source_ref_lineage: list[str] = Field(default_factory=list)
    room_id: str
    scene_id: str
    zone_id: str
    source_actor_id: str = ""
    source_object_id: str = ""
    source_environment_id: str = ""
    target_actor_id: str = ""
    target_object_id: str = ""
    target_environment_id: str = ""
    audience_scope: str = "candidate"
    observability: dict[str, object] = Field(default_factory=dict)
    causation_id: str = ""
    correlation_id: str = ""
