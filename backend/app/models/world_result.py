from pydantic import BaseModel, Field


class WorldResultBase(BaseModel):
    request_ref: str = ""
    result_id: str = ""
    room_id: str
    scene_id: str = "scene_demo"
    zone_id: str = "zone_focus"
    actor_id: str = ""
    source_type: str
    entity_id: str = ""
    result_type: str
    causation_id: str
    correlation_id: str = ""
    turn_id: str = ""
    idempotency_key: str = ""
    execution_contract_ref: str = ""
    episode_ref: str = ""
    expected_revision_vector: dict[str, int] = Field(default_factory=dict)
    expected_memory_revision_vector: dict[str, int] = Field(default_factory=dict)
    expected_snapshot_revision: int = 0
    producer_ts: int
    target_actor_id: str | None = None
    target_object_id: str | None = None
    target_environment_id: str | None = None
    settlement_status: str = ""
    settlement_id: str = ""


class ActionResolutionResult(WorldResultBase):
    result_type: str = "action_resolution_result"
    resolution_status: str = ""
    resolved_entities: list[str] = []
    applied_state_changes: list[str] = []
    stable_state_summary: str = ""
    action_profile: str = ""
    source_action_request_type: str = ""
    read_content: str | None = None
    read_source_ref: str | None = None


class EnvironmentStateResult(WorldResultBase):
    result_type: str = "environment_state_result"
    machine_id: str = ""
    previous_state: str
    current_state: str
    change_summary: str
    field_id: str = ""
    source_environment_id: str = ""
    affected_zone_ids: list[str] = []
    field_delta_summary: list[str] = []
    temperature: str = "ambient"
    thermal_level: str = "neutral"
    humidity: str = "stable"
    smoke_density: str = "clear"
    light_level: str = "normal"
    noise_level: str = "quiet"
    visibility_level: str = "clear"
    updated_at: int = 0


class ObjectStateResult(WorldResultBase):
    result_type: str = "object_state_result"
    source_revision: int | None = Field(default=None, gt=0)
    machine_id: str = ""
    interaction_attempt_id: str = ""
    grant_id: str = ""
    previous_state: str
    current_state: str
    change_summary: str


class VisibleFeedbackResult(WorldResultBase):
    result_type: str = "visible_feedback_result"
    feedback_mode: str
    feedback_payload: str


class BodyStateResult(WorldResultBase):
    result_type: str = "body_state_result"
    body_state_class: str
    previous_state: str
    current_state: str
    change_summary: str


class ConstraintStateResult(WorldResultBase):
    result_type: str = "constraint_state_result"
    constraint_type: str
    constraint_code: str = ""
    constraint_summary: str
    blocking_entity_refs: list[str] = []
