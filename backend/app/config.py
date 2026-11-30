import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.world_runtime.embodied_spatial_source import EmbodiedSpatialScope
from app.population_continuity.models import ActivationGrant


SimingLlmProviderName = Literal["disabled", "openai_responses", "deepseek_chat", "seed_doubao", "qwen"]
SimingHeavenlyMode = Literal["off", "shadow", "active"]
DEFAULT_CHARACTER_SUGGESTION_TTL_SECONDS = 30


class SimingLlmRouteSettings(BaseModel):
    route_id: str
    provider: SimingLlmProviderName
    model: str | None = None
    endpoint: str | None = None
    api_key: str | None = Field(default=None, repr=False, exclude=True)
    timeout_seconds: float | None = Field(default=None, gt=0)
    enabled: bool = True


class GameplayMirrorTrustedLocalLaunchProfileSettings(BaseModel):
    profile_ref: str
    principal_ref: str
    allowed_actor_refs: tuple[str, ...]
    credential_ttl_seconds: int = Field(ge=1, le=300)
    allowed_government_drought_advisory_jurisdiction_refs: tuple[str, ...] = ()


class EmbodiedControllerTrustedLocalLaunchProfileSettings(BaseModel):
    profile_ref: str
    actor_id: str
    controller_instance_id: str
    credential_ttl_seconds: int = Field(ge=1, le=300)


class WorldAdminCredentialSettings(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    credential_ref: str = Field(min_length=1)
    principal_ref: str = Field(min_length=1)
    world_refs: tuple[str, ...] = Field(min_length=1)
    secret: str = Field(min_length=32, repr=False, exclude=True)
    expires_at: int = Field(ge=1, strict=True)

    @field_validator("world_refs")
    @classmethod
    def validate_world_refs(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if any(not ref for ref in value) or len(set(value)) != len(value):
            raise ValueError("world_admin_world_scope_invalid")
        return value


class Settings(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    population_activation_grants: list[ActivationGrant] = Field(default_factory=list)
    population_activation_producer_ref: str = "population:siming"

    @field_validator("population_activation_producer_ref")
    @classmethod
    def validate_activation_producer(cls, value: str) -> str:
        if not value.strip() or value != value.strip():
            raise ValueError("population_activation_producer_invalid")
        return value

    dialogue_mode: str = "stub"
    tts_mode: Literal["stub", "openai_compatible", "dashscope_http", "deepseek_http", "minimax_http"] = "stub"
    tts_provider_endpoint: str | None = None
    tts_provider_api_key: str | None = Field(default=None, repr=False, exclude=True)
    tts_provider_model: str | None = None
    tts_provider_timeout_seconds: float = Field(default=15.0, gt=0)
    tts_aigc_watermark: bool = False
    tts_default_voice: str = "default"
    tts_voice_map: dict[str, str] = Field(default_factory=dict)
    tts_voice_profiles_enabled: bool = False
    tts_presentation_instructions_enabled: bool = False
    tts_voice_catalog_path: str | None = None
    tts_voice_bindings_path: str | None = None
    tts_voice_catalog_revision: str | None = None
    tts_voice_required_language: str | None = None
    tts_voice_enrollment_endpoint: str | None = None
    tts_output_sample_rate_hz: int = Field(default=24000, ge=8000, le=48000)
    tts_max_encoded_payload_bytes: int = Field(default=1_000_000, ge=1, le=1_000_000)
    asr_mode: Literal["disabled", "deepseek_http", "minimax_http"] = "disabled"
    asr_provider_endpoint: str | None = None
    asr_provider_api_key: str | None = Field(default=None, repr=False, exclude=True)
    asr_provider_model: str | None = None
    asr_provider_timeout_seconds: float = Field(default=15.0, gt=0)
    asr_max_audio_bytes: int = Field(default=8 * 1024 * 1024, gt=0)
    asr_max_audio_seconds: float = Field(default=120, gt=0)
    character_dialogue_cascade_limit: int = Field(default=180, ge=1)
    character_model_provider_kind: str = "qwen"
    character_model_endpoint: str | None = None
    character_model_api_key: str | None = Field(default=None, repr=False, exclude=True)
    character_model_model: str | None = None
    character_model_timeout_seconds: float = Field(default=20.0, gt=0)
    character_model_require_online: bool = False
    character_attention_policy_revision: str = "character-attention:trial-v1"
    character_attention_profile_revision: str = "character-attention-profile:shared-trial-v1"
    character_attention_durable_l2_enabled: bool = False
    character_attention_durable_laya_enabled: bool = False
    character_attention_capacity_units: float = Field(default=8.0, gt=0)
    character_attention_max_concurrent_tasks: int = Field(default=2, ge=1)
    character_attention_recovery_units_per_minute: float = Field(default=1.0, ge=0)
    character_deep_ordinary_model_ref: str | None = None
    character_deep_ordinary_reasoning_effort: Literal["low", "medium", "high"] | None = None
    character_deep_model_ref: str | None = None
    character_deep_reasoning_effort: Literal["low", "medium", "high"] | None = None
    character_deep_max_model_calls: int = Field(default=3, ge=1)
    character_deep_max_tool_calls: int = Field(default=2, ge=0)
    character_deep_max_output_tokens: int = Field(default=24000, ge=1)
    character_slow_goal_ttl_seconds: int = Field(default=900, gt=0, strict=True)
    character_suggestion_ttl_seconds: int = Field(
        default=DEFAULT_CHARACTER_SUGGESTION_TTL_SECONDS, gt=0, strict=True,
    )
    character_communication_candidate_reservation: int = Field(default=1, ge=0, le=2)
    character_speech_receiver_limit: int = Field(default=4, ge=1, le=8)
    siming_llm_mode: Literal["disabled", "http"] = "disabled"
    siming_llm_api_key: str | None = Field(default=None, repr=False, exclude=True)
    siming_llm_endpoint: str = "https://api.openai.com/v1/responses"
    siming_llm_model: str = "gpt-5.4-mini"
    siming_llm_timeout_seconds: float = Field(default=8.0, gt=0)
    siming_llm_provider_order: list[SimingLlmProviderName] = Field(default_factory=lambda: ["openai_responses"])
    siming_llm_routes: list[SimingLlmRouteSettings] = Field(default_factory=list)
    siming_heavenly_mode: SimingHeavenlyMode = "off"
    heavenly_graph_path: str = Field(default=".runtime/siming-heavenly.sqlite3", min_length=1)
    character_graph_memory_heavy_actor_ids: list[str] = Field(
        default_factory=lambda: ["char_b"]
    )
    population_roster_path: str | None = Field(default=None, min_length=1)
    population_runtime_profile: Literal["production", "benchmark_1x", "benchmark_10x"] = "production"
    vla_provider_mode: Literal["disabled", "http", "local", "blocked"] = "blocked"
    vla_provider_kind: Literal["openai_compatible"] = "openai_compatible"
    vla_provider_endpoint: str | None = None
    vla_provider_api_key: str | None = Field(default=None, repr=False, exclude=True)
    vla_provider_model: str = "qwen3-vl-plus"
    vla_provider_model_version: str = "configured-unverified"
    vla_provider_timeout_seconds: float = Field(default=8.0, gt=0)
    vla_provider_json_mode_enabled: bool = False
    vla_advisory_fast_model: str = "qwen3.7-flash"
    vla_advisory_fast_model_version: str = "configured-unverified"
    vla_advisory_fast_timeout_seconds: float = Field(default=12.0, gt=0)
    vla_advisory_fast_enable_thinking: bool = False
    vla_advisory_deep_enabled: bool = False
    vla_advisory_deep_model: str = "qwen3.7-plus"
    vla_advisory_deep_model_version: str = "configured-unverified"
    vla_advisory_deep_timeout_seconds: float = Field(default=20.0, gt=0)
    vla_advisory_deep_enable_thinking: bool = True
    vla_advisory_deep_confidence_threshold: float = Field(default=0.55, ge=0.0, le=1.0)
    vla_provider_max_queue_size: int = 8
    vla_provider_cache_ttl_seconds: float = 30.0
    vla_provider_required_artifact_refs: str = ""
    vla_live_proof_image_url: str | None = None
    vla_live_proof_image_path: str | None = None
    vla_live_proof_artifact_ref: str = "visual_artifact:vla-live-proof"
    vla_provider_live_proof_run_id: str = ""
    gameplay_mirror_phase3_actor_configs: list[dict[str, object]] = Field(default_factory=list)
    gameplay_mirror_trusted_local_launch_profiles: list[GameplayMirrorTrustedLocalLaunchProfileSettings] = Field(default_factory=list)
    gameplay_mirror_launcher_bootstrap_secret: str | None = Field(default=None, repr=False, exclude=True)
    embodied_controller_trusted_local_launch_profiles: list[EmbodiedControllerTrustedLocalLaunchProfileSettings] = Field(default_factory=list)
    embodied_spatial_scopes: list[EmbodiedSpatialScope] = Field(default_factory=list)
    physics_contact_authority_secrets: dict[str, str] = Field(default_factory=dict, repr=False, exclude=True)
    embodied_controller_launcher_bootstrap_secret: str | None = Field(default=None, repr=False, exclude=True)
    world_admin_credentials: list[WorldAdminCredentialSettings] = Field(default_factory=list, repr=False, exclude=True)
    gameplay_mirror_projection_queue_capacity: int = Field(default=160, ge=1, le=1024)
    gameplay_mirror_control_queue_capacity: int = Field(default=8, ge=1, le=128)
    gameplay_mirror_dirty_actor_limit: int = Field(default=16, ge=1, le=128)
    gameplay_mirror_live_probe_drop_first_delivery: bool = False
    gameplay_mirror_live_probe_delivery_delay_seconds: float = Field(default=0, ge=0, le=1)
    adventure_basic_mirror_live_scenario: Literal["", "scenario-1", "scenario-2", "scenario-3", "scenario-4", "scenario-5"] = ""
    non_runtime_model_mode: Literal["disabled", "http", "local", "blocked"] = "disabled"
    non_runtime_model_endpoint: str | None = None
    non_runtime_model_api_key: str | None = Field(default=None, repr=False, exclude=True)
    non_runtime_model_model: str = "doubao-seed-2.0-lite"
    non_runtime_model_timeout_seconds: float = Field(default=30.0, gt=0)

    @field_validator("heavenly_graph_path")
    @classmethod
    def require_heavenly_graph_path(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("heavenly_graph_path must not be empty")
        return value

    @field_validator("character_graph_memory_heavy_actor_ids")
    @classmethod
    def require_runtime_profile_actors(cls, actor_ids: list[str]) -> list[str]:
        from app.character_agent.profile.registry import CharacterProfileRegistry

        # Character profiles live in the repository-level ``assets`` tree.
        # The backend may be imported from an installed wheel, so also resolve
        # the active checkout from the process working directory.
        candidates = [
            Path(__file__).resolve().parents[2] / "assets" / "characters" / "profiles",
            Path.cwd() / "assets" / "characters" / "profiles",
            Path.cwd().parent / "assets" / "characters" / "profiles",
        ]
        profile_directory = next((path for path in candidates if path.is_dir()), candidates[0])
        known_actor_ids = set(
            CharacterProfileRegistry.from_directory(profile_directory).actor_ids()
        )
        unknown_actor_ids = sorted(set(actor_ids).difference(known_actor_ids))
        if unknown_actor_ids:
            raise ValueError(
                "heavy actor IDs must exist in the runtime profile registry: "
                + ", ".join(unknown_actor_ids)
            )
        return actor_ids


def _read_project_env() -> dict[str, str]:
    values: dict[str, str] = {}
    backend_root = Path(__file__).resolve().parents[2]
    repository_root = backend_root.parent
    for env_path in [
        repository_root / ".env",
        backend_root / ".env",
        backend_root / ".env.vla",
        backend_root / ".env.tts",
    ]:
        if not env_path.exists():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if not key:
                continue
            values[key] = value.strip().strip('"').strip("'")
    return values


_project_env = _read_project_env()


def _env_value(name: str, default: str | None = None) -> str | None:
    return os.getenv(name, _project_env.get(name, default))


def _env_list(name: str, default: list[str]) -> list[str]:
    value = _env_value(name)
    if value is None:
        return list(default)
    parsed = [item.strip() for item in value.split(",") if item.strip()]
    return parsed or list(default)


def _env_optional(name: str) -> str | None:
    value = _env_value(name)
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _env_bool(name: str, default: bool) -> bool:
    value = _env_value(name)
    if value is None or value.strip() == "":
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be one of true/false, 1/0, yes/no, or on/off")


def _env_siming_llm_routes() -> list[SimingLlmRouteSettings]:
    value = _env_value("SIMING_LLM_ROUTES_JSON")
    if not value:
        return []
    parsed = json.loads(value)
    if not isinstance(parsed, list):
        raise ValueError("SIMING_LLM_ROUTES_JSON must be a JSON array")
    return [SimingLlmRouteSettings.model_validate(item) for item in parsed]


def _env_tts_voice_map() -> dict[str, str]:
    value = _env_value("TTS_VOICE_MAP_JSON")
    if not value:
        return {}
    parsed = json.loads(value)
    if not isinstance(parsed, dict) or not all(isinstance(key, str) and isinstance(item, str) for key, item in parsed.items()):
        raise ValueError("TTS_VOICE_MAP_JSON must be a JSON object mapping actor IDs to voice IDs")
    return parsed


def _env_object_list(name: str) -> list[dict[str, object]]:
    value = _env_value(name)
    if not value:
        return []
    parsed = json.loads(value)
    if not isinstance(parsed, list) or not all(isinstance(item, dict) for item in parsed):
        raise ValueError(f"{name} must be a JSON array of objects")
    return [dict(item) for item in parsed]


def _env_secret_map(name: str) -> dict[str, str]:
    value = _env_value(name)
    if not value:
        return {}
    parsed = json.loads(value)
    if not isinstance(parsed, dict) or not all(
        isinstance(key, str) and key.strip() and isinstance(secret, str) and len(secret) >= 32
        for key, secret in parsed.items()
    ):
        raise ValueError(f"{name} must map authority refs to secrets of at least 32 characters")
    return parsed


settings = Settings(
    dialogue_mode=_env_value("DIALOGUE_MODE", "stub") or "stub",
    tts_mode=_env_value("TTS_MODE", "stub") or "stub",
    asr_mode=_env_value("ASR_MODE", "disabled") or "disabled",
    asr_provider_endpoint=_env_optional("ASR_PROVIDER_ENDPOINT"),
    asr_provider_api_key=_env_optional("ASR_PROVIDER_API_KEY"),
    asr_provider_model=_env_optional("ASR_PROVIDER_MODEL"),
    asr_provider_timeout_seconds=float(_env_value("ASR_PROVIDER_TIMEOUT_SECONDS", "15") or "15"),
    asr_max_audio_bytes=int(_env_value("ASR_MAX_AUDIO_BYTES", str(8 * 1024 * 1024)) or str(8 * 1024 * 1024)),
    asr_max_audio_seconds=float(_env_value("ASR_MAX_AUDIO_SECONDS", "120") or "120"),
    tts_provider_endpoint=_env_optional("TTS_PROVIDER_ENDPOINT"),
    tts_provider_api_key=_env_optional("TTS_PROVIDER_API_KEY"),
    tts_provider_model=_env_optional("TTS_PROVIDER_MODEL"),
    tts_provider_timeout_seconds=float(_env_value("TTS_PROVIDER_TIMEOUT_SECONDS", "15") or "15"),
    tts_aigc_watermark=_env_bool("TTS_AIGC_WATERMARK", False),
    tts_default_voice=_env_value("TTS_DEFAULT_VOICE", "default") or "default",
    tts_voice_map=_env_tts_voice_map(),
    tts_voice_profiles_enabled=_env_bool("TTS_VOICE_PROFILES_ENABLED", False),
    tts_presentation_instructions_enabled=_env_bool("TTS_PRESENTATION_INSTRUCTIONS_ENABLED", False),
    tts_voice_catalog_path=_env_optional("TTS_VOICE_CATALOG_PATH"),
    tts_voice_bindings_path=_env_optional("TTS_VOICE_BINDINGS_PATH"),
    tts_voice_catalog_revision=_env_optional("TTS_VOICE_CATALOG_REVISION"),
    tts_voice_required_language=_env_optional("TTS_VOICE_REQUIRED_LANGUAGE"),
    tts_voice_enrollment_endpoint=_env_optional("TTS_VOICE_ENROLLMENT_ENDPOINT"),
    tts_output_sample_rate_hz=int(_env_value("TTS_OUTPUT_SAMPLE_RATE_HZ", "24000") or "24000"),
    tts_max_encoded_payload_bytes=int(_env_value("TTS_MAX_ENCODED_PAYLOAD_BYTES", "1000000") or "1000000"),
    character_dialogue_cascade_limit=int(_env_value("CHARACTER_DIALOGUE_CASCADE_LIMIT", "180") or "180"),
    character_model_provider_kind=_env_value("CHARACTER_MODEL_PROVIDER_KIND", "qwen") or "qwen",
    character_model_endpoint=_env_optional("CHARACTER_MODEL_ENDPOINT"),
    character_model_api_key=_env_optional("CHARACTER_MODEL_API_KEY"),
    character_model_model=_env_optional("CHARACTER_MODEL_MODEL"),
    character_model_timeout_seconds=float(_env_value("CHARACTER_MODEL_TIMEOUT_SECONDS", "20.0") or "20.0"),
    character_model_require_online=_env_value("CHARACTER_MODEL_REQUIRE_ONLINE", "0") == "1",
    character_attention_policy_revision=_env_value(
        "CHARACTER_ATTENTION_POLICY_REVISION", "character-attention:trial-v1",
    ) or "character-attention:trial-v1",
    character_attention_profile_revision=_env_value(
        "CHARACTER_ATTENTION_PROFILE_REVISION", "character-attention-profile:shared-trial-v1",
    ) or "character-attention-profile:shared-trial-v1",
    character_attention_durable_l2_enabled=_env_bool("CHARACTER_ATTENTION_DURABLE_L2_ENABLED", False),
    character_attention_durable_laya_enabled=_env_bool("CHARACTER_ATTENTION_DURABLE_LAYA_ENABLED", False),
    character_attention_capacity_units=float(_env_value("CHARACTER_ATTENTION_CAPACITY_UNITS", "8.0") or "8.0"),
    character_attention_max_concurrent_tasks=int(_env_value("CHARACTER_ATTENTION_MAX_CONCURRENT_TASKS", "2") or "2"),
    character_attention_recovery_units_per_minute=float(
        _env_value("CHARACTER_ATTENTION_RECOVERY_UNITS_PER_MINUTE", "1.0") or "1.0",
    ),
    character_deep_ordinary_model_ref=_env_optional("CHARACTER_DEEP_ORDINARY_MODEL_REF"),
    character_deep_ordinary_reasoning_effort=_env_optional("CHARACTER_DEEP_ORDINARY_REASONING_EFFORT"),
    character_deep_model_ref=_env_optional("CHARACTER_DEEP_MODEL_REF"),
    character_deep_reasoning_effort=_env_optional("CHARACTER_DEEP_REASONING_EFFORT"),
    character_deep_max_model_calls=int(_env_value("CHARACTER_DEEP_MAX_MODEL_CALLS", "3") or "3"),
    character_deep_max_tool_calls=int(_env_value("CHARACTER_DEEP_MAX_TOOL_CALLS", "2") or "2"),
    character_deep_max_output_tokens=int(_env_value("CHARACTER_DEEP_MAX_OUTPUT_TOKENS", "24000") or "24000"),
    character_slow_goal_ttl_seconds=int(_env_value("CHARACTER_SLOW_GOAL_TTL_SECONDS", "900")),
    character_suggestion_ttl_seconds=int(_env_value(
        "CHARACTER_SUGGESTION_TTL_SECONDS", str(DEFAULT_CHARACTER_SUGGESTION_TTL_SECONDS),
    )),
    character_communication_candidate_reservation=int(_env_value("CHARACTER_COMMUNICATION_CANDIDATE_RESERVATION", "1") or "1"),
    character_speech_receiver_limit=int(_env_value("CHARACTER_SPEECH_RECEIVER_LIMIT", "4") or "4"),
    siming_llm_mode=_env_value("SIMING_LLM_MODE", "disabled") or "disabled",
    siming_llm_api_key=_env_value("SIMING_LLM_API_KEY"),
    siming_llm_endpoint=_env_value("SIMING_LLM_ENDPOINT", "https://api.openai.com/v1/responses")
    or "https://api.openai.com/v1/responses",
    siming_llm_model=_env_value("SIMING_LLM_MODEL", "gpt-5.4-mini") or "gpt-5.4-mini",
    siming_llm_timeout_seconds=float(_env_value("SIMING_LLM_TIMEOUT_SECONDS", "8.0") or "8.0"),
    siming_llm_provider_order=_env_list(
        "SIMING_LLM_PROVIDER_ORDER",
        [] if _env_value("SIMING_LLM_ROUTES_JSON") else ["openai_responses"],
    ),
    siming_llm_routes=_env_siming_llm_routes(),
    siming_heavenly_mode=_env_value("SIMING_HEAVENLY_MODE", "off") or "off",
    heavenly_graph_path=(
        _env_value("PARALLS_HEAVENLY_GRAPH_PATH", ".runtime/siming-heavenly.sqlite3")
        or ".runtime/siming-heavenly.sqlite3"
    ),
    character_graph_memory_heavy_actor_ids=_env_list(
        "CHARACTER_GRAPH_MEMORY_HEAVY_ACTORS", ["char_b"]
    ),
    population_roster_path=_env_optional("POPULATION_ROSTER_PATH"),
    population_runtime_profile=_env_value("POPULATION_RUNTIME_PROFILE", "production") or "production",
    vla_provider_mode=_env_value("VLA_PROVIDER_MODE", "blocked") or "blocked",
    vla_provider_kind=_env_value("VLA_PROVIDER_KIND", "openai_compatible") or "openai_compatible",
    vla_provider_endpoint=_env_value("VLA_PROVIDER_ENDPOINT"),
    vla_provider_api_key=_env_value("VLA_PROVIDER_API_KEY"),
    vla_provider_model=_env_value("VLA_PROVIDER_MODEL", "qwen3-vl-plus") or "qwen3-vl-plus",
    vla_provider_model_version=_env_value("VLA_PROVIDER_MODEL_VERSION", "configured-unverified") or "configured-unverified",
    vla_provider_timeout_seconds=float(_env_value("VLA_PROVIDER_TIMEOUT_SECONDS", "8.0") or "8.0"),
    vla_provider_json_mode_enabled=_env_bool("VLA_PROVIDER_JSON_MODE_ENABLED", False),
    vla_advisory_fast_model=_env_value("VLA_ADVISORY_FAST_MODEL", "qwen3.7-flash") or "qwen3.7-flash",
    vla_advisory_fast_model_version=_env_value("VLA_ADVISORY_FAST_MODEL_VERSION", "configured-unverified") or "configured-unverified",
    vla_advisory_fast_timeout_seconds=float(_env_value("VLA_ADVISORY_FAST_TIMEOUT_SECONDS", "12.0") or "12.0"),
    vla_advisory_fast_enable_thinking=_env_bool("VLA_ADVISORY_FAST_ENABLE_THINKING", False),
    vla_advisory_deep_enabled=_env_bool("VLA_ADVISORY_DEEP_ENABLED", False),
    vla_advisory_deep_model=_env_value("VLA_ADVISORY_DEEP_MODEL", "qwen3.7-plus") or "qwen3.7-plus",
    vla_advisory_deep_model_version=_env_value("VLA_ADVISORY_DEEP_MODEL_VERSION", "configured-unverified") or "configured-unverified",
    vla_advisory_deep_timeout_seconds=float(_env_value("VLA_ADVISORY_DEEP_TIMEOUT_SECONDS", "20.0") or "20.0"),
    vla_advisory_deep_enable_thinking=_env_bool("VLA_ADVISORY_DEEP_ENABLE_THINKING", True),
    vla_advisory_deep_confidence_threshold=float(_env_value("VLA_ADVISORY_DEEP_CONFIDENCE_THRESHOLD", "0.55") or "0.55"),
    vla_provider_max_queue_size=int(_env_value("VLA_PROVIDER_MAX_QUEUE_SIZE", "8") or "8"),
    vla_provider_cache_ttl_seconds=float(_env_value("VLA_PROVIDER_CACHE_TTL_SECONDS", "30.0") or "30.0"),
    vla_provider_required_artifact_refs=_env_value("VLA_PROVIDER_REQUIRED_ARTIFACT_REFS", "") or "",
    vla_live_proof_image_url=_env_optional("VLA_LIVE_PROOF_IMAGE_URL"),
    vla_live_proof_image_path=_env_optional("VLA_LIVE_PROOF_IMAGE_PATH"),
    vla_live_proof_artifact_ref=_env_value("VLA_LIVE_PROOF_ARTIFACT_REF", "visual_artifact:vla-live-proof")
    or "visual_artifact:vla-live-proof",
    vla_provider_live_proof_run_id=_env_value("VLA_PROVIDER_LIVE_PROOF_RUN_ID", "") or "",
    gameplay_mirror_phase3_actor_configs=_env_object_list("GAMEPLAY_MIRROR_PHASE3_ACTORS_JSON"),
    gameplay_mirror_trusted_local_launch_profiles=[
        GameplayMirrorTrustedLocalLaunchProfileSettings.model_validate(item)
        for item in _env_object_list("GAMEPLAY_MIRROR_TRUSTED_LOCAL_LAUNCH_PROFILES_JSON")
    ],
    gameplay_mirror_launcher_bootstrap_secret=_env_optional("GAMEPLAY_MIRROR_LAUNCHER_BOOTSTRAP_SECRET"),
    embodied_controller_trusted_local_launch_profiles=[
        EmbodiedControllerTrustedLocalLaunchProfileSettings.model_validate(item)
        for item in _env_object_list("EMBODIED_CONTROLLER_TRUSTED_LOCAL_LAUNCH_PROFILES_JSON")
    ],
    embodied_controller_launcher_bootstrap_secret=_env_optional("EMBODIED_CONTROLLER_LAUNCHER_BOOTSTRAP_SECRET"),
    embodied_spatial_scopes=[EmbodiedSpatialScope.model_validate(item)
                             for item in _env_object_list("EMBODIED_SPATIAL_SCOPES_JSON")],
    physics_contact_authority_secrets=_env_secret_map("PHYSICS_CONTACT_AUTHORITY_SECRETS_JSON"),
    population_activation_grants=[ActivationGrant.model_validate(item)
                                  for item in _env_object_list("POPULATION_ACTIVATION_GRANTS_JSON")],
    population_activation_producer_ref=_env_value("POPULATION_ACTIVATION_PRODUCER_REF", "population:siming"),
    world_admin_credentials=[WorldAdminCredentialSettings.model_validate(item)
                             for item in _env_object_list("WORLD_ADMIN_CREDENTIALS_JSON")],
    gameplay_mirror_projection_queue_capacity=int(_env_value("GAMEPLAY_MIRROR_PROJECTION_QUEUE_CAPACITY", "160") or "160"),
    gameplay_mirror_control_queue_capacity=int(_env_value("GAMEPLAY_MIRROR_CONTROL_QUEUE_CAPACITY", "8") or "8"),
    gameplay_mirror_dirty_actor_limit=int(_env_value("GAMEPLAY_MIRROR_DIRTY_ACTOR_LIMIT", "16") or "16"),
    gameplay_mirror_live_probe_drop_first_delivery=_env_bool("GAMEPLAY_MIRROR_LIVE_PROBE_DROP_FIRST_DELIVERY", False),
    gameplay_mirror_live_probe_delivery_delay_seconds=float(_env_value("GAMEPLAY_MIRROR_LIVE_PROBE_DELIVERY_DELAY_SECONDS", "0") or "0"),
    adventure_basic_mirror_live_scenario=_env_value("ADVENTURE_BASIC_MIRROR_LIVE_SCENARIO", "") or "",
    non_runtime_model_mode=_env_value("NON_RUNTIME_MODEL_MODE", "disabled") or "disabled",
    non_runtime_model_endpoint=_env_value("NON_RUNTIME_MODEL_ENDPOINT"),
    non_runtime_model_api_key=_env_value("NON_RUNTIME_MODEL_API_KEY"),
    non_runtime_model_model=_env_value("NON_RUNTIME_MODEL_MODEL", "doubao-seed-2.0-lite") or "doubao-seed-2.0-lite",
    non_runtime_model_timeout_seconds=float(_env_value("NON_RUNTIME_MODEL_TIMEOUT_SECONDS", "30.0") or "30.0"),
)
