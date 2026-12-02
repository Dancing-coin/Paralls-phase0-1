from pydantic import BaseModel


class StateTreeCheckpoint(BaseModel):
    """司命投影检查点。"""

    checkpoint_id: str
    actor_ref: str
    scene_id: str
    world_ts: int
    scoped_state: dict
    public_situation: dict
    narrative_state: dict
    event_count_since_last: int
    created_at: int
