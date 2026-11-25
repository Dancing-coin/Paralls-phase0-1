"""跨 worker 的请求只含不可变数据；续执行与结束钩子只留在 owner。"""

from collections.abc import Callable, Generator
from dataclasses import dataclass
from typing import Literal
import json

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator, model_serializer, model_validator


class CognitionInputAdmission(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)

    schema_version: Literal[1] = 1
    actor_id: str
    source_ref: str
    source_kind: Literal['ingest_character_perceived_event']
    turn_id: str
    producer_ts: int
    payload: dict[str, JsonValue]
    input_received_monotonic_ns: int = Field(gt=0)
    parallel_decision: bool
    activation_lock_ref: str = ''
    expires_at_unix: float | None = Field(default=None, gt=0, allow_inf_nan=False)

    @model_serializer(mode='wrap')
    def serialize_receipt(self, handler):
        receipt = handler(self)
        if self.expires_at_unix is None:
            receipt.pop('expires_at_unix', None)
        return receipt

    @model_validator(mode='after')
    def validate_source(self):
        if (not self.actor_id or not self.source_ref or not self.turn_id
                or self.payload.get('actor_id') != self.actor_id
                or self.payload.get('source_candidate_event_id') != self.source_ref
                or self.payload.get('producer_ts') != self.producer_ts):
            raise ValueError('cognition_input_admission_source_invalid')
        return self


class CognitionSlowLaneCheckpoint(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)

    schema_version: Literal[1] = 1
    actor_id: str
    source_ref: str
    turn_id: str
    task_kind: Literal['l2_reasoning']
    stage: int = Field(ge=1)
    request_json: str = Field(min_length=2)
    source_revision_vector: dict[str, str]
    read_set_digest: str = Field(min_length=1)
    policy_id: str = ''
    created_at: float | None = Field(default=None, gt=0, allow_inf_nan=False)

    @field_validator('request_json')
    @classmethod
    def validate_request_json(cls, value: str) -> str:
        if not isinstance(json.loads(value), dict):
            raise ValueError('cognition_slow_lane_request_invalid')
        return value


class CognitionLayaWorkReceipt(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)

    schema_version: Literal[1] = 1
    actor_id: str = Field(min_length=1)
    source_ref: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    request_digest: str = Field(min_length=1)
    read_set_digest: str = Field(min_length=1)
    output: dict[str, JsonValue]


class CognitionFastLaneCommit(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)

    schema_version: Literal[1] = 1
    actor_id: str
    source_ref: str
    turn_id: str
    policy_id: str = ''
    commit_revision_vector: dict[str, str]


@dataclass(frozen=True)
class PreparedCognitionJob:
    job_id: str
    turn_id: str
    stage: int
    task_kind: str
    actor_id: str
    request_json: bytes
    generation: int
    source_revision_vector: tuple[tuple[str, str], ...]
    read_set_digest: str
    idempotency_key: str
    activation_lock_ref: str
    activation_token: str
    deadline_monotonic: float
    token: str
    lane: str = 'serial'
    policy_id: str = ''
    created_at: float | None = None


@dataclass(frozen=True)
class CognitionAdvance:
    status: Literal['pending', 'completed', 'requeued', 'zero_write']
    next_job: PreparedCognitionJob | None = None
    concurrent_jobs: tuple[PreparedCognitionJob, ...] = ()
    result: object = None
    reason: str = ''
    # 重复回执中的 next_job 已交付，调度器不得再次发起该 job 的 provider 调用。
    replayed: bool = False


@dataclass(frozen=True)
class CognitionRequest:
    task_kind: str
    request_json: bytes
    policy_id: str = ''


@dataclass
class PendingCognitionTurn:
    turn_id: str
    actor_id: str
    producer_ts: int
    source_kind: str
    steps: Generator[CognitionRequest, dict[str, object], object]
    deadline_monotonic: float
    activation_lock_ref: str
    activation_token: str
    activation_is_current: Callable[[str, str], bool] | None
    on_finished: Callable[[str, str], None] | None
    owner_thread: int
    admission_ref: str = ''
    stage: int = 0
    job: PreparedCognitionJob | None = None
    parallel_decision: bool = False
    parallel_context: dict | None = None
    parallel_steps: Generator | None = None
    parallel_job: PreparedCognitionJob | None = None
    parallel_stage: int = 0
    parallel_policy_id: str = ''
    parallel_result: object = None
    parallel_done: bool = False
    parallel_commit_pin: tuple[tuple[str, str], ...] | None = None
    pending_slow_completion: tuple[dict | None, Exception | None] | None = None
    attention_job_id: str | None = None
    laya_attention_job_id: str | None = None
    policy_id: str = ''
