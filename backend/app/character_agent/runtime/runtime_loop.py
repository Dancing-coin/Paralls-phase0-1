from copy import deepcopy
from collections import OrderedDict
from collections.abc import Generator
from dataclasses import asdict, dataclass, is_dataclass, replace
from time import monotonic, monotonic_ns, time
from uuid import uuid4
from pydantic import BaseModel
from app.character_agent.models.decision_context import LayaEvidence
from app.character_agent.runtime.cognition_continuation import (
    CognitionAdvance, CognitionFastLaneCommit, CognitionInputAdmission, CognitionLayaWorkReceipt,
    CognitionRequest, CognitionSlowLaneCheckpoint, PendingCognitionTurn, PreparedCognitionJob,
)
import hashlib
import json
import math
import os
from pathlib import Path
from threading import RLock, get_ident
from typing import Callable, Literal
from collections.abc import Mapping

from app.character_agent.logic.affect_engine import AffectEngine
from app.character_agent.logic.drift_accumulator import DriftAccumulator
from app.character_agent.logic.drift_promotion_gate import DriftPromotionGate
from app.character_agent.logic.need_tension_engine import NeedTensionEngine
from app.character_agent.models.drift_candidate import DriftCandidateRecord
from app.character_agent.models.need_tension import NeedTensionState
from app.character_agent.models.dynamic_state import CharacterDynamicState
from app.character_agent.profile.registry import CharacterProfileRegistry
from app.character_agent.profile.effective_profile import resolve_effective_profile
from app.character_agent.models.cognition_delta import (
    CharacterBeliefDelta,
    CharacterHigherOrderDelta,
    CharacterSocialDelta,
)
from app.character_agent.models.background_agenda import CharacterBackgroundAgendaEntry, CharacterBackgroundAgendaState
from app.character_agent.models.goal_runtime import CharacterActiveGoalFrame
from app.character_agent.models.private_world_snapshot import CharacterPrivateWorldSnapshot
from app.character_agent.models.goal_runtime import CharacterGoalStateRecord
from app.character_agent.models.memory_record_bundle import CharacterMemoryRecordBundle
from app.character_agent.models.memory_consistency import (
    MemoryConsistencyResult, MemoryCorrectionRequest, MemoryCorrectionReceipt, MemoryFactClaim,
    MemorySourceRecord, compare_memory_claims, memory_claim_key,
)
from app.character_agent.models.supervision import (
    CharacterBackgroundCognitionResult,
    CharacterBackgroundMode,
    CharacterSupervisionAuthorization,
    CharacterSupervisionConstraints,
    CharacterSupervisionRequest,
    CharacterSupervisionState,
    CharacterUnresolvedTension,
)
from app.character_agent.models.simulation_seed import (
    CharacterModuleDelta,
    CharacterContinuityCommand,
    CharacterContinuityReceipt,
    CharacterMemoryCandidate,
    CharacterMemoryMaterializationReceipt,
    CharacterSimulationSeedCandidate,
)
from app.character_agent.mind.frame_builder import CharacterMindFrameBuilder
from app.character_agent.mind.writeback_policy import MindWritebackPolicyRouter
from app.character_agent.models.mind_frame import MindDeltaLedger
from app.character_agent.skills.catalog import create_runtime_skill_registry
from app.character_agent.skills.learning_authority import RegisteredLearningAuthority
from app.character_agent.skills.models import ActionSettlementResult
from app.character_agent.skills.service import CharacterSkillService
from app.models.character_agent_runtime import CharacterGoalCommand
from app.models.character_agent_runtime import CHARACTER_AGENT_CONTROL_MODES
from app.models.character_agent_runtime import CHARACTER_ACTOR_AUTONOMY_MODES
from app.models.character_agent_runtime import SHARED_CHARACTER_COMMANDS
from app.models.character_agent_runtime import CharacterInterpretation
from app.models.character_agent_runtime import CharacterIntentDecision
from app.models.character_agent_runtime import CharacterSuggestionDecision
from app.models.character_agent_runtime import CharacterSuggestionLifecycleReceipt
from app.models.character_agent_runtime import CharacterSuggestionPacket
from app.models.character_perceived import CharacterPerceivedEvent
from app.models.self_body_perceived import SelfBodyPerceivedEvent
from app.models.siming_heavenly_graph import HeavenlyGraphScope
from app.character_agent.reasoning.l1_perception import CharacterAgentL1Service
from app.character_agent.reasoning.active_perception import ActivePerceptionPlanner, ActivePerceptionRequest, ActivePerceptionResult
from app.character_agent.reasoning.actor_scene_knowledge import ActorSceneKnowledgeEntry
from app.character_agent.reasoning.l2_reasoner import CharacterAgentL2Service
from app.character_agent.planning.l3_planner import CharacterAgentL3Service, require_cognitive_capability_layer
from app.character_agent.gateway.memory_recall import MissingRequiredMemoryEvidence
from app.character_agent.gateway.model_gateway import CharacterPreparedCompletion
from app.character_agent.execution.l4_adapter import CharacterAgentL4Adapter
from app.character_agent.execution.l4_executor import CharacterAgentL4Executor
from app.character_agent.models.character_execution import CharacterExecutionContract
from app.character_agent.models.speech_lease import SpeechLease
from app.character_agent.models.action_capability import (
    ActionCapabilityProjection,
    CompositeActionPlan,
    validate_composite_action_plan,
)
from app.character_agent.models.speech_content import ShareInfoContentProposal, SpeechRevisionPin
from app.character_agent.models.speech_lifecycle import SpeechPlaybackReceipt
from app.character_agent.models.turn_context import CharacterTurnContext
from app.character_agent.models.embodied_episode import CandidateActionObservation, EmbodiedEpisodeRecord
from app.character_agent.models.self_state_snapshot import SelfStateSnapshot
from app.character_agent.models.external_percept_snapshot import ExternalPerceptSnapshot
from app.character_agent.models.private_percept_projection import (
    PlayerTactileProjection,
    TactilePerceptForPlayerProjection,
    project_tactile_percept_for_player,
)
from app.character_agent.mind.self_state_normalizer import SelfStateNormalizer
from app.models.behavior_turn import CharacterTurnStageEvent
from app.character_agent.services.character_turn_coordinator import CharacterTurnCoordinator
from app.character_agent.services.embodied_episode_service import EmbodiedEpisodeService
from app.character_agent.services.character_turn_recovery import (
    CharacterTurnRecoveryResult,
    CharacterTurnRecoveryService,
)
from app.character_agent.storage.session_store import CharacterAgentSessionStore
from app.character_agent.memory.working_memory import CharacterWorkingMemory
from app.character_agent.storage.behavior_policy_store import BehaviorPolicyStore
from app.character_agent.models.behavior_policy import BehaviorPolicyRecord
from app.character_agent.storage.memory_store import CharacterAgentMemoryStore, CharacterMemoryStorePort
from app.character_agent.storage.dynamic_state_store import CharacterDynamicStateStore
from app.character_agent.storage.graph_continuity_store import CharacterGraphContinuityStore
from app.character_agent.storage.goal_state_store import CharacterGoalStateStore
from app.character_agent.storage.need_tension_store import CharacterNeedTensionStore
from app.character_agent.storage.unresolved_tension_store import CharacterUnresolvedTensionStore
from app.gameplay.runtime_state import StateGroupRegistry, StateGroupRegistryError
from app.population_continuity.activation import ProfileActivationAuthority
from app.population_continuity.models import ActivationDecision, ActivationReceipt
from app.character_agent.services.character_behavior_evaluation import CharacterBehaviorEvaluationService
from app.character_agent.services.behavior_turn_projection import CharacterBehaviorTurnProjection
from app.character_agent.services.character_continuity import CharacterContinuityService
from app.character_agent.services.character_semantic_recall import CharacterSemanticRecallService
from app.services.character_agent_debug_projection import CharacterAgentDebugProjection
from app.services.behavior_turn_recorder import BehaviorTurnRecorder
from app.models.siming_character_bridge import SimingCharacterCompatibilityInput
from app.world_runtime.intelligence_upgrade import CanonicalPerceptBundle
from app.world_runtime.continuity import RuntimeContinuityState
from app.world_runtime.scheduling import (
    RuntimeCadencePolicy,
    RuntimePopulationPolicy,
    RuntimeWakeUpCandidate,
    select_schedulable_actor_ids,
)
from app.character_agent.services.slow_goal_trigger import derive_goal_proposal_trigger


@dataclass(frozen=True)
class ActivationHandle:
    actor_id: str
    world_ref: str
    lock_ref: str
    token: str
    generation: str
    deadline_monotonic: float
    activation_kind: str = "foreground"


class CharacterAgentRuntime:
    COGNITION_WORKING_MEMORY_LIMIT = CharacterWorkingMemory.DEFAULT_RECENT_ENTRY_LIMIT
    AWAY_CONSERVATIVE_ALLOWED_COMMANDS = {"look_at", "observe", "speak"}
    _RECENT_HISTORY_LIMIT = 4
    _PROFILE_DIRECTORY = Path(__file__).resolve().parents[4] / "assets" / "characters" / "profiles"
    _SOCIAL_ENGAGEMENT_CHANNELS = {"auditory", "dialogue", "social", "speech", "verbal"}

    def __init__(
        self,
        storage_root: str | Path | None = None,
        *,
        continuity_actor_ids: set[str] | frozenset[str] | None = None,
        session_store: CharacterAgentSessionStore | None = None,
        skill_service: CharacterSkillService | None = None,
        learning_authority: RegisteredLearningAuthority | None = None,
        learning_world_ref: str | None = None,
        memory_store: CharacterMemoryStorePort | None = None,
        continuity_store: CharacterGraphContinuityStore | None = None,
        activation_authority: ProfileActivationAuthority | None = None,
        activation_world_ref: str | None = None,
        behavior_turn_recorder: BehaviorTurnRecorder | None = None,
        behavior_turn_scope_resolver: Callable[[str], HeavenlyGraphScope] | None = None,
        memory_correction_authorizer: Callable[[str, MemoryCorrectionRequest], bool] | None = None,
        memory_source_resolver: Callable[[str], MemorySourceRecord | None] | None = None,
        memory_now_ts_provider: Callable[[], int] | None = None,
        memory_known_time_provider: Callable[[str], int | None] | None = None,
        state_group_registry: StateGroupRegistry | None = None,
        target_catalog_resolver: Callable[[CharacterPrivateWorldSnapshot], list[dict[str, object]]] | None = None,
        suggestion_ttl_seconds: int | None = None,
    ) -> None:
        if (learning_authority is None) != (learning_world_ref is None) or learning_world_ref == "":
            raise ValueError("learning_reader_world_binding_required")
        self._learning_authority = learning_authority
        self._suggestion_ttl_seconds = suggestion_ttl_seconds
        self._action_capability_reader: Callable[[str], tuple[ActionCapabilityProjection, int, int] | None] | None = self._read_published_action_capability_snapshot
        self._action_capability_snapshot_lock = RLock()
        self._action_capability_snapshots: dict[str, tuple[ActionCapabilityProjection, int, int]] = {}
        self._action_capability_snapshot_identity: dict[str, dict[str, object]] = {}
        self._learning_world_ref = learning_world_ref
        if os.getenv("CHARACTER_GRAPH_REQUIRE_CONTINUITY", "").strip() == "1" and continuity_store is None:
            raise ValueError("graph continuity store is required in production continuity mode")
        # ponytail: 仅旧同步调用串行 drain；生产异步入口由 owner 调度，不在等待 I/O 时持此锁。
        self._sync_cognition_lock = RLock()
        self._cognition_generation = 0
        self._pending_cognition: dict[str, PendingCognitionTurn] = {}
        self._cognition_receipts: OrderedDict[str, tuple[PreparedCognitionJob, str, CognitionAdvance]] = OrderedDict()
        self._profile_registry = CharacterProfileRegistry.from_directory(self._PROFILE_DIRECTORY)
        # ponytail: 单 runtime 的低频修复串行执行；多进程写入时需使用 owner 事务锁。
        self._memory_correction_lock = RLock()
        # A canonical turn spans many append-only events.  The session-store
        # lock protects each append, but cannot make the complete turn atomic;
        # serialize turns per actor so concurrent perceptions cannot invalidate
        # one another's optimistic revision pins mid-turn.
        self._actor_turn_locks_guard = RLock()
        self._actor_turn_locks: dict[str, RLock] = {}
        self._memory_correction_authorizer = memory_correction_authorizer
        self._memory_source_resolver = memory_source_resolver
        self._memory_now_ts_provider = memory_now_ts_provider
        self._memory_known_time_provider = memory_known_time_provider
        self._supported_actor_ids = set(self._profile_registry.actor_ids())
        self._continuity_actor_ids = set(continuity_actor_ids or ())
        if activation_world_ref is not None and not activation_world_ref.startswith("world:"):
            raise ValueError("activation_world_ref_invalid")
        self._activation_world_ref = activation_world_ref if activation_world_ref is not None else "world:default"
        self._activation_authority = activation_authority
        self._activation_generation = uuid4().hex
        self._activation_handles: dict[str, ActivationHandle] = {}
        self._activation_ending: set[str] = set()
        self._activation_owner_thread: int | None = None
        self._activation_receipts: OrderedDict[str, tuple[ActivationHandle, ActivationReceipt]] = OrderedDict()
        self._sync_activation_handles: dict[str, ActivationHandle] = {}
        self._l1 = CharacterAgentL1Service(target_catalog_resolver=target_catalog_resolver)
        self._l2 = CharacterAgentL2Service(profile_registry=self._profile_registry)
        self._l3 = CharacterAgentL3Service(committed_affect_reader=self.get_committed_affect)
        self._l4 = CharacterAgentL4Adapter()
        self._l4_admitted_execution_contracts: dict[str, CharacterExecutionContract] = {}
        self._l4_executor = CharacterAgentL4Executor()
        self._skill_service = skill_service or CharacterSkillService(
            registry=create_runtime_skill_registry()
        )
        self._mind_frame_builder = CharacterMindFrameBuilder()
        self._self_state_normalizer = SelfStateNormalizer()
        self._self_state_snapshots: dict[str, SelfStateSnapshot] = {}
        self._external_percept_snapshots: dict[str, list[ExternalPerceptSnapshot]] = {}
        self._mind_event_inbox: dict[str, list[dict[str, object]]] = {}
        self._mind_writeback_policy = MindWritebackPolicyRouter()
        self._observatory_projection = CharacterAgentDebugProjection()
        self._control_modes = self._build_default_control_modes()
        self._pending_suggestions: list[CharacterSuggestionPacket] = []
        self._pending_observatory_messages: list[dict[str, object]] = []
        self._observatory_actor_context: dict[str, dict[str, str]] = {}
        self._cadence_policy = RuntimeCadencePolicy(
            perception_interval_ms=200,
            cognition_interval_ms=500,
            degraded_mode=False,
        )
        self._population_policy = RuntimePopulationPolicy(
            max_active_actors_per_tick=4,
            wake_up_batch_size=2,
            degraded_population_threshold=6,
            prioritize_continuity_recovery=True,
        )
        self._last_perception_tick_ms: dict[str, int] = {}
        self._last_cognition_tick_ms: dict[str, int] = {}
        self._slow_goal_trigger_handler = None
        self._perceived_l2_attention = None
        self._perceived_laya_attention = None
        self._slow_goal_already_delegated = None
        self._last_background_tick_ms: dict[str, int] = {}
        self._last_social_request_tick_ms: dict[tuple[str, str, str], int] = {}
        self._continuity_state: dict[str, RuntimeContinuityState] = {}
        self._wake_up_signals: dict[str, dict[str, object]] = {}
        self._background_cognition_enabled = False
        self._background_modes = self._build_default_background_modes()
        self._supervision_states: dict[str, CharacterSupervisionState] = {}
        self._background_agenda_states: dict[str, CharacterBackgroundAgendaState] = {}
        self._scheduling_round_id = 0
        self._scheduling_round_started_at = 0
        self._last_scheduling_tick_ts = 0
        self._last_emitted_scheduling_round_id = 0
        self._last_skill_affordance_summaries: dict[str, dict[str, object]] = {}
        self._session_store = session_store or CharacterAgentSessionStore(storage_root=storage_root,
            database_path=getattr(continuity_store, 'session_database_path', None))
        try:
            self._behavior_policy_store = BehaviorPolicyStore(
                session_store=self._session_store, project_event=self._project_session_event)
            self._turn_coordinator = CharacterTurnCoordinator(
                self._session_store, project_event=self._project_session_event)
            self._embodied_episode_service = EmbodiedEpisodeService()
            self._embodied_episodes: dict[str, EmbodiedEpisodeRecord] = {}
            self._turn_recovery_service = (
                CharacterTurnRecoveryService(session_store=self._session_store, continuity_store=continuity_store)
                if continuity_store is not None and getattr(continuity_store, "_require_complete_snapshot", False)
                else None
            )
            self._recovery_blocked_actor_ids: set[str] = set()
            self._restored_active_turns: dict[str, dict[str, dict[str, object]]] = {}
            self._last_committed_turn_ids: dict[str, str] = {}
            self._graph_session_timelines: dict[str, list[dict[str, object]]] = {}
            self._graph_session_local_overlap_counts: dict[str, int] = {}
            self._graph_session_replay_offsets: dict[str, int] = {}
            self._projected_memory_scene_events: set[tuple[str, str]] = set()
            self._memory_store = memory_store or CharacterAgentMemoryStore()
            graph = getattr(self._memory_store, "graph", None)
            if graph is not None:
                semantic_recall = CharacterSemanticRecallService(
                    graph=graph,
                    scope_resolver=(getattr(self._memory_store, "scope_for_actor", None) or getattr(self._memory_store, "_scope_for_actor", None)),
                    memory_reader=self._memory_store.retrieval_bundle,
                    graph_policy_revision=getattr(self._memory_store, "graph_policy_revision", "policy:v1"),
                )
                self._l2._semantic_recall_service = semantic_recall
                self._l3._semantic_recall_service = semantic_recall
            self._dynamic_state_store = CharacterDynamicStateStore()
            self._need_tension_store = CharacterNeedTensionStore()
            self._goal_state_store = CharacterGoalStateStore()
            self._unresolved_tension_store = CharacterUnresolvedTensionStore()
            self._behavior_evaluation = CharacterBehaviorEvaluationService()
            self._continuity_store = continuity_store
            self._state_group_registry = state_group_registry
            self._shared_module_states: dict[str, dict[str, dict[str, object]]] = {}
            self._continuity_flush_locks: dict[str, RLock] = {}
            self._continuity_revisions: dict[str, int] = {}
            self._seed_projection_commands: dict[str, tuple[CharacterGoalCommand, ...]] = {}
            self._continuity_service = CharacterContinuityService(
                apply_command=self._apply_continuity_command,
                materialize=self.materialize_pending_seed_memories,
            )
            self._behavior_turn_projection = (
                CharacterBehaviorTurnProjection(
                    recorder=behavior_turn_recorder,
                    scope_resolver=behavior_turn_scope_resolver,
                )
                if behavior_turn_recorder is not None
                and behavior_turn_scope_resolver is not None
                else None
            )
            self._need_tension_engine = NeedTensionEngine()
            self._affect_engine = AffectEngine()
            self._drift_accumulator = DriftAccumulator()
            self._drift_promotion_gate = DriftPromotionGate()
            self._legacy_runtime_extras = {}
            self._runtime_field_versions = {}
            self._rehydrate_graph_continuity()
            self._rehydrate_runtime_state_from_timeline()
            if self._turn_recovery_service is not None:
                for actor_id in self._continuity_actor_ids:
                    if self._continuity_store.read_snapshot(actor_id) is not None:
                        self.reconcile_character_turn(actor_id)
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        """释放持久会话连接；pending 与 activation 由原 owner 先收口。"""
        self._session_store.close()

    def ingest_character_perceived_event(self, event: CharacterPerceivedEvent) -> list[CharacterGoalCommand]:
        return self._drain_cognition(source_kind="ingest_character_perceived_event", payload=event)

    def ingest_self_body_perceived_event(self, event: SelfBodyPerceivedEvent) -> list[CharacterGoalCommand]:
        return self._drain_cognition(source_kind="ingest_self_body_perceived_event", payload=event)

    def ingest_siming_output(
        self, payload: dict[str, object] | SimingCharacterCompatibilityInput,
    ) -> list[CharacterGoalCommand]:
        return self._drain_cognition(source_kind="ingest_siming_output", payload=payload)

    def run_background_cognition_tick(
        self, *, actor_id: str, producer_ts: int,
    ) -> CharacterBackgroundCognitionResult:
        return self._drain_cognition(source_kind="run_background_cognition_tick",
            actor_id=actor_id, producer_ts=producer_ts)

    def prepare_cognition_job(
        self, *, source_kind: str,
        payload: CharacterPerceivedEvent | SelfBodyPerceivedEvent | SimingCharacterCompatibilityInput | dict[str, object] | None = None,
        actor_id: str = "", producer_ts: int = 0,
        deadline_monotonic: float | None = None,
        activation_lock_ref: str = "", activation_token: str = "",
        activation_is_current: Callable[[str, str], bool] | None = None,
        on_finished: Callable[[str, str], None] | None = None,
        parallel_decision: bool = False,
        _admission: CognitionInputAdmission | None = None,
        _slow_lane_checkpoint: CognitionSlowLaneCheckpoint | None = None,
        _fast_lane_commit: CognitionFastLaneCommit | None = None,
    ) -> CognitionAdvance:
        """Owner 先预留容量，再接收感知；worker 仅获不可变请求，不获续执行对象。"""
        self._assert_cognition_owner()
        if bool(activation_lock_ref) != bool(activation_token):
            raise ValueError("activation lock and token must be provided together")
        if activation_lock_ref and activation_is_current is None:
            raise ValueError("activation lock requires owner validation")
        if source_kind == "ingest_character_perceived_event":
            event = CharacterPerceivedEvent.model_validate(payload).model_copy(deep=True)
            actor_id, producer_ts = event.actor_id, event.producer_ts
            parallel_context = {} if parallel_decision else None
            steps = self._ingest_character_perceived_event_steps(
                event,
                slow_only=parallel_decision,
                parallel_context=parallel_context,
                frozen_l2_request=(
                    _slow_lane_checkpoint.request_json.encode("utf-8")
                    if _slow_lane_checkpoint is not None else None
                ),
            )
        elif source_kind == "ingest_self_body_perceived_event":
            event = SelfBodyPerceivedEvent.model_validate(payload).model_copy(deep=True)
            actor_id, producer_ts = event.actor_id, event.producer_ts
            steps = self._ingest_self_body_perceived_event_steps(event)
        elif source_kind == "ingest_siming_output":
            event = SimingCharacterCompatibilityInput.model_validate(payload).model_copy(deep=True)
            actor_id, producer_ts = event.target_actor_id or event.actor_id, event.producer_ts
            steps = self._ingest_siming_output_steps(event)
        elif source_kind == "run_background_cognition_tick":
            steps = self._run_background_cognition_tick_steps(actor_id=actor_id, producer_ts=producer_ts)
        else:
            raise ValueError("unsupported cognition source_kind")
        reason = ""
        now_monotonic = monotonic()
        deadline = deadline_monotonic if deadline_monotonic is not None else now_monotonic + 60.0
        if not math.isfinite(deadline):
            raise ValueError("cognition deadline must be finite")
        expires_at_unix = (
            time() + (deadline - now_monotonic)
            if source_kind == "ingest_character_perceived_event" and deadline_monotonic is not None
            else None
        )
        held_activation = self._activation_handles.get(actor_id)
        if held_activation is not None and (
            activation_lock_ref != held_activation.lock_ref or activation_token != held_activation.token
        ):
            reason = "activation_invalid"
        elif now_monotonic >= deadline:
            reason = "deadline_expired"
        elif actor_id in self._pending_cognition:
            reason = "actor_busy"
        elif len(self._pending_cognition) >= 4:
            reason = "pending_capacity"
        elif activation_lock_ref and not activation_is_current(activation_lock_ref, activation_token):
            reason = "activation_invalid"
        if reason:
            if (source_kind == "ingest_character_perceived_event"
                    and reason in {"actor_busy", "pending_capacity"}):
                admission, _ = self._admit_cognition_input(
                    event, parallel_decision=parallel_decision,
                    activation_lock_ref=activation_lock_ref, expires_at_unix=expires_at_unix,
                )
            steps.close()
            result = CharacterBackgroundCognitionResult(actor_id=actor_id, producer_ts=producer_ts,
                ran=False, reason=reason) if source_kind == "run_background_cognition_tick" else []
            return CognitionAdvance("requeued", result=result, reason=reason)

        admission = None
        if source_kind == "ingest_character_perceived_event":
            admission, created = self._admit_cognition_input(
                event, parallel_decision=parallel_decision,
                activation_lock_ref=activation_lock_ref, expires_at_unix=expires_at_unix, admitted=_admission,
            )
            terminal = self._session_store.read_receipt(
                actor_id, kind="cognition_turn_terminal", key=admission.source_ref,
            )
            if terminal is not None:
                steps.close()
                return CognitionAdvance("zero_write", reason="input_already_terminal")
            if not created and _admission is None:
                steps.close()
                return CognitionAdvance("requeued", reason="input_already_admitted")

        turn = PendingCognitionTurn(turn_id=admission.turn_id if admission else uuid4().hex,
            actor_id=actor_id, producer_ts=producer_ts, source_kind=source_kind,
            steps=steps, deadline_monotonic=deadline, activation_lock_ref=activation_lock_ref,
            activation_token=activation_token, activation_is_current=activation_is_current,
            on_finished=on_finished, owner_thread=get_ident(), parallel_decision=parallel_decision,
            admission_ref=admission.source_ref if admission else "",
            parallel_context=parallel_context if source_kind == "ingest_character_perceived_event" else None)
        if admission is not None and parallel_context is not None:
            parallel_context["input_received_monotonic_ns"] = admission.input_received_monotonic_ns
        self._pending_cognition[actor_id] = turn
        advance = self._advance_cognition(turn)
        if (parallel_decision and advance.status == "pending" and advance.next_job is not None
                and advance.next_job.task_kind == "l2_reasoning"):
            turn.job = advance.next_job
            if _slow_lane_checkpoint is not None:
                if (_slow_lane_checkpoint.actor_id, _slow_lane_checkpoint.source_ref,
                        _slow_lane_checkpoint.turn_id) != (turn.actor_id, turn.admission_ref, turn.turn_id):
                    self._finish_cognition_turn(turn, "checkpoint_conflict")
                    raise ValueError("cognition_slow_lane_checkpoint_conflict")
                expected_revision_vector = tuple(sorted(
                    _slow_lane_checkpoint.source_revision_vector.items()
                ))
                if (turn.job.stage != _slow_lane_checkpoint.stage
                        or turn.job.task_kind != _slow_lane_checkpoint.task_kind
                        or turn.job.request_json.decode("utf-8") != _slow_lane_checkpoint.request_json):
                    self._finish_cognition_turn(turn, "checkpoint_conflict")
                    raise ValueError("cognition_slow_lane_checkpoint_conflict")
                turn.job = replace(
                    turn.job,
                    source_revision_vector=expected_revision_vector,
                    read_set_digest=_slow_lane_checkpoint.read_set_digest,
                    policy_id=_slow_lane_checkpoint.policy_id,
                    created_at=_slow_lane_checkpoint.created_at or turn.job.created_at,
                )
                if _fast_lane_commit is not None:
                    turn.parallel_done = True
                    turn.parallel_result = []
                    turn.parallel_commit_pin = tuple(sorted(
                        _fast_lane_commit.commit_revision_vector.items()
                    ))
                    turn.parallel_policy_id = _fast_lane_commit.policy_id
                    return CognitionAdvance("pending", next_job=turn.job)
            fast_job = self._prepare_parallel_decision_job(turn)
            if fast_job is not None:
                revisions = self._capture_cognition_pin(turn.actor_id, policy_id=turn.job.policy_id)
                turn.job = replace(turn.job, source_revision_vector=revisions,
                    read_set_digest=self._cognition_digest(revisions))
                if admission is not None and _slow_lane_checkpoint is None:
                    self._save_slow_lane_checkpoint(admission, turn.job)
                return CognitionAdvance("pending", next_job=fast_job, concurrent_jobs=(turn.job,))
            turn.parallel_decision = False
        return advance

    def _save_slow_lane_checkpoint(self, admission, job: PreparedCognitionJob) -> None:
        checkpoint = CognitionSlowLaneCheckpoint(
            actor_id=admission.actor_id,
            source_ref=admission.source_ref,
            turn_id=job.turn_id,
            task_kind="l2_reasoning",
            stage=job.stage,
            request_json=job.request_json.decode("utf-8"),
            source_revision_vector=dict(job.source_revision_vector),
            read_set_digest=job.read_set_digest,
            policy_id=job.policy_id,
            created_at=job.created_at,
        )
        self._session_store.save_receipt(
            admission.actor_id,
            kind="cognition_turn_lane",
            key=f"{admission.source_ref}:slow_analysis",
            receipt=checkpoint.model_dump(mode="json"),
        )

    def _admit_cognition_input(
        self, event, *, parallel_decision, activation_lock_ref, expires_at_unix, admitted=None,
    ):
        source_ref = event.source_candidate_event_id
        turn_id = "cognition-input:" + hashlib.sha256(
            f"{event.actor_id}\0{source_ref}".encode("utf-8")
        ).hexdigest()
        if admitted is not None:
            admission = CognitionInputAdmission.model_validate(admitted)
            if (admission.actor_id != event.actor_id or admission.source_ref != source_ref
                    or admission.payload != event.model_dump(mode="json")
                    or admission.parallel_decision != parallel_decision):
                raise ValueError("cognition_input_admission_conflict")
            return admission, False

        existing = self._session_store.read_receipt(
            event.actor_id, kind="cognition_turn_admission", key=source_ref,
        )
        if existing is not None:
            admission = CognitionInputAdmission.model_validate(existing)
            if (admission.actor_id != event.actor_id or admission.source_kind != "ingest_character_perceived_event"
                    or admission.turn_id != turn_id or admission.payload != event.model_dump(mode="json")
                    or admission.parallel_decision != parallel_decision
                    or admission.activation_lock_ref != activation_lock_ref):
                raise ValueError("cognition_input_admission_conflict")
            return admission, False

        admission = CognitionInputAdmission(
            actor_id=event.actor_id,
            source_ref=source_ref,
            source_kind="ingest_character_perceived_event",
            turn_id=turn_id,
            producer_ts=event.producer_ts,
            payload=event.model_dump(mode="json"),
            input_received_monotonic_ns=monotonic_ns(),
            parallel_decision=parallel_decision,
            activation_lock_ref=activation_lock_ref,
            expires_at_unix=expires_at_unix,
        )
        with self._session_store.transaction():
            existing = self._session_store.read_receipt(
                event.actor_id, kind="cognition_turn_admission", key=source_ref,
            )
            if existing is None:
                self._session_store.save_receipt(
                    event.actor_id, kind="cognition_turn_admission", key=source_ref,
                    receipt=admission.model_dump(mode="json"),
                )
                return admission, True
        saved_admission = CognitionInputAdmission.model_validate(existing)
        if (saved_admission.actor_id != event.actor_id
                or saved_admission.source_ref != source_ref
                or saved_admission.turn_id != turn_id
                or saved_admission.payload != admission.payload
                or saved_admission.parallel_decision != parallel_decision
                or saved_admission.activation_lock_ref != activation_lock_ref):
            raise ValueError("cognition_input_admission_conflict")
        return saved_admission, False

    def pending_cognition_input_admissions(self):
        self._assert_cognition_owner()
        pending = []
        for actor_id in self._session_store.actor_ids():
            if actor_id in self._pending_cognition:
                continue
            for source_ref, raw in self._session_store.list_receipts(
                    actor_id, "cognition_turn_admission").items():
                if self._session_store.read_receipt(
                        actor_id, kind="cognition_turn_terminal", key=source_ref) is None:
                    pending.append(CognitionInputAdmission.model_validate(raw))
        return tuple(sorted(pending, key=lambda item: (
            item.input_received_monotonic_ns, item.actor_id, item.source_ref,
        )))

    def resume_admitted_cognition_input(
        self, admission: CognitionInputAdmission, *, activation_lock_ref="", activation_token="",
        activation_is_current=None, on_finished=None,
    ):
        self._assert_cognition_owner()
        frozen = CognitionInputAdmission.model_validate(admission)
        saved = self._session_store.read_receipt(
            frozen.actor_id, kind="cognition_turn_admission", key=frozen.source_ref,
        )
        if saved != frozen.model_dump(mode="json"):
            raise ValueError("cognition_input_admission_conflict")
        if self._session_store.read_receipt(
                frozen.actor_id, kind="cognition_turn_terminal", key=frozen.source_ref) is not None:
            return CognitionAdvance("zero_write", reason="input_already_terminal")
        if self._character_turn_has_stage(frozen.actor_id, frozen.source_ref, "execution"):
            self._session_store.save_receipt(
                frozen.actor_id,
                kind="cognition_turn_terminal",
                key=frozen.source_ref,
                receipt={"schema_version": 1, "turn_id": frozen.turn_id,
                    "status": "completed", "reason": "execution_already_committed"},
            )
            return CognitionAdvance("zero_write", reason="input_already_committed")
        if frozen.actor_id in self._pending_cognition:
            return CognitionAdvance("requeued", reason="actor_busy")
        fast_raw = self._session_store.read_receipt(
            frozen.actor_id,
            kind="cognition_turn_lane",
            key=f"{frozen.source_ref}:fast_decision",
        )
        slow_raw = self._session_store.read_receipt(
            frozen.actor_id,
            kind="cognition_turn_lane",
            key=f"{frozen.source_ref}:slow_analysis",
        )
        fast_commit = CognitionFastLaneCommit.model_validate(fast_raw) if fast_raw is not None else None
        slow_checkpoint = CognitionSlowLaneCheckpoint.model_validate(slow_raw) if slow_raw is not None else None
        decision_execution_committed = self._character_turn_has_stage(
            frozen.actor_id, f"decision:{frozen.source_ref}", "execution",
        )
        if (decision_execution_committed
                and self._character_turn_has_stage(frozen.actor_id, frozen.source_ref, "interpretation")):
            self._session_store.save_receipt(
                frozen.actor_id,
                kind="cognition_turn_terminal",
                key=frozen.source_ref,
                receipt={"schema_version": 1, "turn_id": frozen.turn_id,
                    "status": "completed", "reason": "both_lanes_already_committed"},
            )
            return CognitionAdvance("zero_write", reason="input_already_committed")
        if decision_execution_committed and fast_commit is None:
            self._session_store.save_receipt(
                frozen.actor_id,
                kind="cognition_turn_terminal",
                key=frozen.source_ref,
                receipt={"schema_version": 1, "turn_id": frozen.turn_id,
                    "status": "stale", "reason": "fast_lane_checkpoint_missing"},
            )
            return CognitionAdvance("zero_write", reason="fast_lane_checkpoint_missing")
        if fast_commit is not None:
            if (fast_commit.actor_id != frozen.actor_id
                    or fast_commit.source_ref != frozen.source_ref
                    or fast_commit.turn_id != frozen.turn_id):
                raise ValueError("cognition_fast_lane_checkpoint_conflict")
            if slow_checkpoint is None:
                raise ValueError("cognition_slow_lane_checkpoint_missing")
            if (slow_checkpoint.actor_id != frozen.actor_id
                    or slow_checkpoint.source_ref != frozen.source_ref
                    or slow_checkpoint.turn_id != frozen.turn_id):
                raise ValueError("cognition_slow_lane_checkpoint_conflict")
            effects_key = f"{frozen.turn_id}:{slow_checkpoint.stage}/effects"
            if self._session_store.read_receipt(
                    frozen.actor_id, kind="cognition_stage", key=effects_key) is not None:
                self._finish_session_projections(frozen.actor_id)
                self._install_recovery_state(frozen.actor_id)
                self._session_store.save_receipt(
                    frozen.actor_id, kind="cognition_turn_terminal", key=frozen.source_ref,
                    receipt={"schema_version": 1, "turn_id": frozen.turn_id,
                        "status": "completed", "reason": "both_lanes_already_committed"},
                )
                return CognitionAdvance("zero_write", reason="input_already_committed")
        deadline = None
        if frozen.expires_at_unix is not None:
            remaining = frozen.expires_at_unix - time()
            if remaining <= 0:
                return self._reject_recovered_cognition_input(
                    frozen, slow_checkpoint, status="terminal", reason="deadline_expired",
                )
            deadline = monotonic() + remaining
        handle = self._activation_handles.get(frozen.actor_id)
        if frozen.activation_lock_ref:
            if handle is None or handle.lock_ref != frozen.activation_lock_ref:
                return self._reject_recovered_cognition_input(
                    frozen, slow_checkpoint, status="stale", reason="activation_invalid",
                )
            activation = dict(activation_lock_ref=handle.lock_ref, activation_token=handle.token,
                activation_is_current=self.activation_is_current)
        elif activation_lock_ref:
            activation = dict(activation_lock_ref=activation_lock_ref,
                activation_token=activation_token, activation_is_current=activation_is_current)
        else:
            activation = {}
        return self.prepare_cognition_job(
            source_kind=frozen.source_kind,
            payload=frozen.payload,
            producer_ts=frozen.producer_ts,
            parallel_decision=frozen.parallel_decision,
            deadline_monotonic=deadline,
            _admission=frozen,
            _slow_lane_checkpoint=(slow_checkpoint if fast_commit is not None
                                   or self._perceived_laya_attention is not None else None),
            _fast_lane_commit=fast_commit,
            on_finished=on_finished,
            **activation,
        )

    def _reject_recovered_cognition_input(self, admission, checkpoint, *, status, reason):
        with self._session_store.transaction():
            self._release_unfinished_laya_attention(admission.actor_id, admission.turn_id, reason)
            if self._perceived_l2_attention is not None and checkpoint is not None:
                if (checkpoint.actor_id, checkpoint.source_ref, checkpoint.turn_id) != (
                    admission.actor_id, admission.source_ref, admission.turn_id,
                ):
                    raise ValueError("cognition_slow_lane_checkpoint_conflict")
                self._release_perceived_attention(
                    admission.actor_id, f"{admission.turn_id}:{checkpoint.stage}", reason, self._perceived_l2_attention,
                )
            self._session_store.save_receipt(
                admission.actor_id, kind="cognition_turn_terminal", key=admission.source_ref,
                receipt={"schema_version": 1, "turn_id": admission.turn_id,
                    "status": status, "reason": reason},
            )
        return CognitionAdvance("zero_write", reason=reason)

    def _character_turn_has_stage(self, actor_id: str, source_event_ref: str, stage: str) -> bool:
        turn_id = None
        for event in self._session_store.list_events(actor_id):
            payload = event.get("payload")
            if event.get("event_type") == "character_turn_context_created" and isinstance(payload, dict):
                if payload.get("source_event_ref") == source_event_ref:
                    turn_id = payload.get("turn_id")
            elif turn_id is not None and event.get("event_type") == "character_turn_stage_recorded":
                if not isinstance(payload, dict) or payload.get("turn_id") != turn_id:
                    continue
                stage_event = payload.get("stage_event")
                if isinstance(stage_event, dict) and stage_event.get("stage") == stage:
                    return True
        return False

    def commit_cognition_result(
        self, job: PreparedCognitionJob, *, output: dict[str, object] | CharacterPreparedCompletion | None = None,
        error: Exception | None = None,
    ) -> CognitionAdvance:
        """验证阶段凭证后才恢复业务；stale 不作为 provider 异常触发 continuity floor。"""
        self._assert_cognition_owner()
        if (output is None) == (error is None):
            raise ValueError("provide exactly one of output or error")
        actual_model_ref = None
        if isinstance(output, CharacterPreparedCompletion):
            actual_model_ref = output.actual_model_ref
            output = output.output
        completion = {"output": output} if error is None else {
            "error_type": f"{type(error).__module__}.{type(error).__qualname__}", "error": str(error)}
        if actual_model_ref is not None:
            completion["actual_model_ref"] = actual_model_ref
        fingerprint = self._cognition_digest(completion)
        receipt = self._cognition_receipts.get(job.job_id)
        if receipt is not None:
            recorded_job, recorded_fingerprint, advance = receipt
            if recorded_job != job or recorded_fingerprint != fingerprint:
                return CognitionAdvance("zero_write", reason="conflicting_completion")
            return replace(deepcopy(advance), replayed=True)
        turn = self._pending_cognition.get(job.actor_id)
        if turn is None or job not in {turn.job, turn.parallel_job}:
            return CognitionAdvance("zero_write", reason="unknown_or_invalid_job")
        try:
            reason = self._cognition_job_rejection(turn, job)
            if reason:
                self._finish_cognition_turn(turn, reason)
                advance = CognitionAdvance("requeued", reason=reason)
            elif job.lane == "fast_decision":
                if turn.laya_attention_job_id == job.job_id:
                    self._finish_perceived_laya_work(turn, job, output if error is None else None)
                turn.parallel_job = None
                advance = self._advance_parallel_decision(turn, output=deepcopy(output), error=error)
                if advance.status == "completed":
                    turn.parallel_result = deepcopy(advance.result)
                    turn.parallel_commit_pin = self._capture_cognition_pin(
                        job.actor_id, policy_id=turn.parallel_policy_id)
                if turn.pending_slow_completion is not None and turn.parallel_done:
                    slow_output, slow_error = turn.pending_slow_completion
                    turn.pending_slow_completion = None
                    advance = self._advance_cognition(turn, output=slow_output, error=slow_error)
                    if advance.status == "completed":
                        advance = CognitionAdvance("completed", result=turn.parallel_result)
                elif turn.parallel_done and turn.job is not None:
                    advance = CognitionAdvance("pending", next_job=turn.job, result=turn.parallel_result)
            else:
                if job.lane == "slow_analysis":
                    turn.parallel_context["accepted_l2_job"] = job
                    turn.parallel_context["accepted_l2_model_ref"] = actual_model_ref
                if turn.parallel_decision and not turn.parallel_done:
                    turn.pending_slow_completion = (deepcopy(output), error)
                    turn.job = None
                    advance = CognitionAdvance("pending", next_job=turn.parallel_job)
                else:
                    # 先消费凭证；任何业务异常也不能使同一阶段再次执行。
                    turn.job = None
                    advance = self._advance_cognition(turn, output=deepcopy(output), error=error)
                    if turn.parallel_decision and advance.status == "completed":
                        advance = CognitionAdvance("completed", result=turn.parallel_result)
        except BaseException as failure:
            self._remember_cognition_receipt(job, fingerprint, CognitionAdvance("zero_write", reason="turn_failed"))
            try:
                self._finish_cognition_turn(turn, "failed")
            except BaseException as cleanup_failure:
                raise failure from cleanup_failure
            raise
        if (job.lane == "fast_decision" and turn.admission_ref and turn.parallel_done
                and advance.status == "pending"):
            if turn.parallel_commit_pin is None:
                raise RuntimeError("parallel_decision_commit_pin_missing")
            committed = CognitionFastLaneCommit(
                actor_id=turn.actor_id,
                source_ref=turn.admission_ref,
                turn_id=turn.turn_id,
                policy_id=turn.parallel_policy_id,
                commit_revision_vector=dict(turn.parallel_commit_pin),
            )
            self._session_store.save_receipt(
                turn.actor_id,
                kind="cognition_turn_lane",
                key=f"{turn.admission_ref}:fast_decision",
                receipt=committed.model_dump(mode="json"),
            )
        self._remember_cognition_receipt(job, fingerprint, advance)
        return deepcopy(advance)

    def cognition_dispatch_rejection(self, job: PreparedCognitionJob) -> str:
        self._assert_cognition_owner()
        turn = self._pending_cognition.get(job.actor_id)
        if turn is None or job not in {turn.job, turn.parallel_job}:
            return "unknown_or_invalid_job"
        return self._cognition_job_rejection(turn, job)

    def set_perceived_l2_attention(self, owner, *, profile_revision: str) -> None:
        self._perceived_l2_attention = owner, profile_revision

    def reserve_perceived_l2_attention(self, job: PreparedCognitionJob) -> None:
        if job.lane != "slow_analysis" or self._perceived_l2_attention is None:
            return
        self._assert_cognition_owner()
        turn = self._pending_cognition[job.actor_id]
        self._reserve_perceived_attention(job, turn, self._perceived_l2_attention, "l2_full", "full")
        turn.attention_job_id = job.job_id

    def _reserve_perceived_attention(self, job, turn, attention, task_class, effort):
        owner, profile_revision = attention
        now = time()
        remaining = job.deadline_monotonic - monotonic()
        if remaining <= 0:
            raise ValueError("attention_reservation_expired")
        policy = owner.resource_policy
        if policy is None:
            raise ValueError("attention_resource_values_unknown")
        with self._session_store.transaction():
            reservation = owner.read_reservation(job.actor_id, job.job_id)
            if reservation is None:
                reservation = owner.admit(
                    actor_id=job.actor_id, job_id=job.job_id, source_ref=turn.admission_ref,
                    task_class=task_class, profile_revision=profile_revision,
                    policy_revision=policy.policy_revision, priority="normal", effort=effort,
                    now=now, expires_at=now + remaining,
                )
            if (reservation["policy_revision"] != policy.policy_revision
                    or reservation["profile_revision"] != profile_revision):
                raise ValueError("attention_policy_revision_stale")
            if now >= reservation["expires_at"]:
                owner.recover(actor_id=job.actor_id, now=now)
                expired = True
            else:
                expired = reservation["status"] == "expired"
            if not expired and reservation["status"] != "admitted":
                raise ValueError("attention_reservation_inactive")
        if expired:
            raise ValueError("attention_reservation_expired")
    def set_perceived_laya_attention(self, owner, *, profile_revision: str) -> None:
        self._perceived_laya_attention = owner, profile_revision

    def prepare_perceived_laya_attention(self, job: PreparedCognitionJob):
        if self._perceived_laya_attention is None or job.lane != "fast_decision" or job.task_kind != "l3_planning":
            return None
        self._assert_cognition_owner()
        turn = self._pending_cognition[job.actor_id]
        if not turn.admission_ref:
            return None
        saved = self._session_store.read_receipt(job.actor_id, kind="cognition_laya_work", key=job.job_id)
        if saved is not None:
            receipt = CognitionLayaWorkReceipt.model_validate(saved)
            if (receipt.actor_id, receipt.source_ref, receipt.job_id,
                    receipt.request_digest, receipt.read_set_digest) != (
                    job.actor_id, turn.admission_ref, job.job_id,
                    self._cognition_digest(job.request_json.decode("utf-8")), job.read_set_digest,
            ):
                raise ValueError("cognition_laya_work_stale")
            return receipt.output
        if json.loads(job.request_json)["route"]["provider_kind"] != "laya":
            return None
        self._reserve_perceived_attention(job, turn, self._perceived_laya_attention, "laya_choice", "fast")
        turn.laya_attention_job_id = job.job_id
        return None

    def _finish_perceived_laya_work(self, turn, job, output):
        owner, _ = self._perceived_laya_attention
        if not output or output.get("planning_status") != "model" or output.get("laya_evidence") is None:
            with self._session_store.transaction():
                self._release_perceived_attention(job.actor_id, job.job_id, "failed", self._perceived_laya_attention)
        else:
            LayaEvidence.model_validate(output["laya_evidence"])
            receipt = CognitionLayaWorkReceipt(
                actor_id=job.actor_id, source_ref=turn.admission_ref, job_id=job.job_id,
                request_digest=self._cognition_digest(job.request_json.decode("utf-8")),
                read_set_digest=job.read_set_digest, output=output,
            )
            with self._session_store.transaction():
                reservation = owner.read_reservation(job.actor_id, job.job_id)
                self._session_store.save_receipt(job.actor_id, kind="cognition_laya_work", key=job.job_id,
                                                 receipt=receipt.model_dump(mode="json"))
                owner.settle(actor_id=job.actor_id, job_id=job.job_id, expected_revision=reservation["revision"],
                             outcome="completed", work_receipt_ref=f"laya-work:{job.job_id}", now=time())
        turn.laya_attention_job_id = None

    def _cognition_job_rejection(self, turn: PendingCognitionTurn, job: PreparedCognitionJob) -> str:
        if job.generation != self._cognition_generation:
            return "generation_invalid"
        if monotonic() >= job.deadline_monotonic:
            return "deadline_expired"
        if turn.activation_lock_ref and not turn.activation_is_current(turn.activation_lock_ref, turn.activation_token):
            return "activation_invalid"
        if job.lane == "slow_analysis":
            current = self._parallel_source_is_current(turn, job)
        else:
            policy_id = job.policy_id if job.lane == "fast_decision" else turn.policy_id
            current = self._capture_cognition_pin(job.actor_id, policy_id=policy_id) == job.source_revision_vector
        return "" if current else "stale_context"

    def cancel_cognition_turn(self, turn_id: str, *, reason: str = "cancelled") -> CognitionAdvance:
        self._assert_cognition_owner()
        turn = next((turn for turn in self._pending_cognition.values() if turn.turn_id == turn_id), None)
        if turn is None:
            return CognitionAdvance("zero_write", reason="unknown_turn")
        self._finish_cognition_turn(turn, reason)
        return CognitionAdvance("requeued", reason=reason)

    def reset_cognition_jobs(self) -> None:
        self._assert_cognition_owner()
        self._cognition_generation += 1
        first_error = None
        for turn in tuple(self._pending_cognition.values()):
            try:
                self._finish_cognition_turn(turn, "reset")
            except Exception as error:
                first_error = first_error or error
        self._cognition_receipts.clear()
        if first_error is not None:
            raise first_error

    def pending_cognition_jobs(self) -> tuple[PreparedCognitionJob, ...]:
        self._assert_cognition_owner()
        return tuple(job for turn in self._pending_cognition.values()
            for job in (turn.job, turn.parallel_job) if job is not None)

    def _assert_cognition_owner(self) -> None:
        if self._activation_handles and self._activation_owner_thread != get_ident():
            raise RuntimeError("activation must run on its owner thread")
        if any(turn.owner_thread != get_ident() for turn in self._pending_cognition.values()):
            raise RuntimeError("cognition continuation must run on its owner thread")

    def _advance_cognition(self, turn: PendingCognitionTurn, *, output=None, error=None) -> CognitionAdvance:
        try:
            if error is not None:
                request = turn.steps.throw(error)
            elif turn.stage:
                request = turn.steps.send(output)
            else:
                request = next(turn.steps)
            turn.stage += 1
            turn.policy_id = request.policy_id
            # 日志使用同一请求；存储失败必须终止，不能注入模型 fallback。
            if request.task_kind == "l2_reasoning":
                saved_slow_lane = (
                    self._session_store.read_receipt(
                        turn.actor_id,
                        kind="cognition_turn_lane",
                        key=f"{turn.admission_ref}:slow_analysis",
                    )
                    if turn.admission_ref else None
                )
                if saved_slow_lane is None:
                    self._record_reasoning_request(turn.actor_id, turn.producer_ts, json.loads(request.request_json))
            revisions = self._capture_cognition_pin(turn.actor_id, policy_id=request.policy_id)
            if request.task_kind in {"l2_reasoning", "l3_planning"}:
                self._validate_learning_contract(turn.actor_id, json.loads(request.request_json)["context"],
                    actor_pins=dict(revisions))
            job_id = f"{turn.turn_id}:{turn.stage}"
            turn.job = PreparedCognitionJob(job_id=job_id, turn_id=turn.turn_id, stage=turn.stage,
                task_kind=request.task_kind, actor_id=turn.actor_id, request_json=request.request_json,
                generation=self._cognition_generation, source_revision_vector=revisions,
                read_set_digest=self._cognition_digest(revisions), idempotency_key=job_id,
                activation_lock_ref=turn.activation_lock_ref, activation_token=turn.activation_token,
                deadline_monotonic=turn.deadline_monotonic, token=uuid4().hex,
                lane="slow_analysis" if turn.parallel_decision else "serial",
                policy_id=request.policy_id, created_at=time())
            return CognitionAdvance("pending", next_job=turn.job)
        except StopIteration as done:
            self._finish_cognition_turn(turn, "completed")
            return CognitionAdvance("completed", result=done.value)
        except BaseException:
            self._finish_cognition_turn(turn, "failed")
            raise

    def _latest_committed_interpretation(self, actor_id: str):
        for event in reversed(self.get_session_timeline(actor_id)):
            if event.get("event_type") != "character_interpretation_event":
                continue
            payload = event.get("payload")
            if isinstance(payload, dict) and payload.get("actor_id") == actor_id:
                return CharacterInterpretation.model_validate(payload), str(event.get("event_id", ""))
        return None, None

    def _prepare_parallel_decision_job(self, turn: PendingCognitionTurn):
        context = turn.parallel_context
        turn.parallel_steps = self._parallel_decision_steps(context)
        request = next(turn.parallel_steps)
        turn.parallel_stage = 1
        turn.parallel_policy_id = request.policy_id
        revisions = self._capture_cognition_pin(turn.actor_id, policy_id=request.policy_id)
        self._validate_learning_contract(turn.actor_id,
            json.loads(request.request_json)["context"], actor_pins=dict(revisions))
        job_id = self._fast_decision_job_id(turn.turn_id, turn.parallel_stage)
        turn.parallel_job = PreparedCognitionJob(
            job_id=job_id, turn_id=turn.turn_id, stage=turn.parallel_stage,
            task_kind=request.task_kind, actor_id=turn.actor_id, request_json=request.request_json,
            generation=self._cognition_generation, source_revision_vector=revisions,
            read_set_digest=self._cognition_digest(revisions), idempotency_key=job_id,
            activation_lock_ref=turn.activation_lock_ref, activation_token=turn.activation_token,
            deadline_monotonic=turn.deadline_monotonic, token=uuid4().hex,
            lane="fast_decision", policy_id=request.policy_id)
        return turn.parallel_job

    def _advance_parallel_decision(self, turn: PendingCognitionTurn, *, output=None, error=None):
        try:
            if error is not None:
                request = turn.parallel_steps.throw(error)
            else:
                request = turn.parallel_steps.send(output)
            turn.parallel_stage += 1
            turn.parallel_policy_id = request.policy_id
            revisions = self._capture_cognition_pin(turn.actor_id, policy_id=request.policy_id)
            if request.task_kind == "l3_planning":
                self._validate_learning_contract(turn.actor_id,
                    json.loads(request.request_json)["context"], actor_pins=dict(revisions))
            job_id = self._fast_decision_job_id(turn.turn_id, turn.parallel_stage)
            turn.parallel_job = PreparedCognitionJob(
                job_id=job_id, turn_id=turn.turn_id, stage=turn.parallel_stage,
                task_kind=request.task_kind, actor_id=turn.actor_id, request_json=request.request_json,
                generation=self._cognition_generation, source_revision_vector=revisions,
                read_set_digest=self._cognition_digest(revisions), idempotency_key=job_id,
                activation_lock_ref=turn.activation_lock_ref, activation_token=turn.activation_token,
                deadline_monotonic=turn.deadline_monotonic, token=uuid4().hex,
                lane="fast_decision", policy_id=request.policy_id)
            return CognitionAdvance("pending", next_job=turn.parallel_job,
                concurrent_jobs=(turn.job,) if turn.job is not None else ())
        except StopIteration as done:
            turn.parallel_result = done.value
            turn.parallel_done = True
            turn.parallel_job = None
            turn.parallel_commit_pin = self._capture_cognition_pin(
                turn.actor_id, policy_id=turn.parallel_policy_id)
            return CognitionAdvance("completed", result=done.value)

    def _parallel_source_is_current(self, turn: PendingCognitionTurn, job: PreparedCognitionJob):
        if turn.parallel_done:
            expected, policy_id = turn.parallel_commit_pin, turn.parallel_policy_id
        elif turn.parallel_job is not None:
            # Each fast stage captures the owner state after the previous fast stage's own writes.
            expected = turn.parallel_job.source_revision_vector
            policy_id = turn.parallel_job.policy_id
        else:
            expected, policy_id = job.source_revision_vector, job.policy_id
        return expected is not None and self._capture_cognition_pin(
            job.actor_id, policy_id=policy_id
        ) == expected

    def _parallel_decision_steps(self, frozen: dict[str, object]):
        event = frozen["event"]
        snapshot = frozen["snapshot"]
        source_turn = frozen["turn_context"]
        interpretation = frozen["previous_interpretation"]
        actor_id = event.actor_id
        producer_ts = event.producer_ts
        interpretation_payload = (
            interpretation.model_dump(mode="json") if interpretation is not None else None
        )
        if interpretation is None:
            interpretation = CharacterInterpretation(
                actor_id=actor_id,
                interpreted_summary="",
                interpretation_type="unknown",
                salience_score=0.0,
                ambiguity_level="unknown",
                risk_level="unknown",
                opportunity_level="unknown",
                cognition_status="continuity_floor",
                fallback_mode="interpretation_unavailable",
            )
        turn = self._begin_canonical_turn(
            actor_id=actor_id,
            source_event_ref=f"decision:{event.source_candidate_event_id}",
            producer_ts=producer_ts,
            causation_id=f"character_perceived_decision:{actor_id}:{event.source_candidate_event_id}",
            correlation_id=f"character_perceived_decision:{actor_id}:{event.source_candidate_event_id}",
        )
        turn = self._turn_coordinator.append_stage(
            context=turn, stage="context", producer_ts=producer_ts,
            payload={"source_event_ref": event.source_candidate_event_id,
                "shared_turn_id": source_turn.turn_id,
                "shared_context_digest": self._cognition_digest({
                    "source": event.model_dump(mode="json"),
                    "interpretation": interpretation_payload,
                    "interpretation_ref": frozen["previous_interpretation_ref"],
                    "input_received_monotonic_ns": frozen["input_received_monotonic_ns"],
                })})
        turn = self._turn_coordinator.append_stage(
            context=turn, stage="interpretation", producer_ts=producer_ts,
            payload={"interpretation_ref": frozen["previous_interpretation_ref"],
                "interpretation_source": (
                    "previously_committed" if interpretation_payload is not None else "unavailable"
                ),
                "interpretation": interpretation_payload})
        memory_record_bundle = frozen["memory_record_bundle"]
        working_memory_state = frozen["working_memory_state"]
        effective_profile = frozen["effective_profile"]
        current_goal_state = frozen["current_goal_state"]
        goal_state_history = frozen["goal_state_history"]
        supervision_state = frozen["supervision_state"]
        unresolved_tensions = frozen["unresolved_tensions"]
        need_tension_state = frozen["need_tension_state"]
        behavior_policy_snapshot = frozen["behavior_policy_snapshot"]
        cognition_contract = frozen["cognition_contract"]
        control_mode = self.get_control_mode(actor_id)
        decision = yield from self._select_intent_with_continuity_floor(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=snapshot,
            interpretation=interpretation,
            control_mode=control_mode,
            source_stage="character_perceived_event_fast_decision",
            run_model=lambda memory_override=None: self._l3.prepare_intent_plan(
                interpretation=interpretation,
                snapshot=snapshot.model_dump(),
                commitment_revision=self._active_execution_revision(actor_id),
                profile=self._profile_payload(actor_id),
                effective_profile=effective_profile,
                memory_bundle=memory_override if memory_override is not None else memory_record_bundle,
                control_mode=control_mode,
                working_memory_state=working_memory_state,
                current_goal_state=current_goal_state,
                goal_state_history=goal_state_history,
                supervision_state=supervision_state,
                unresolved_tensions=unresolved_tensions,
                background_agenda_state=self.get_background_agenda_state(actor_id),
                need_tension_state=need_tension_state,
                dynamic_state=self.get_dynamic_state_record(actor_id).model_dump(),
                behavior_policy_snapshot=behavior_policy_snapshot,
                turn_context=source_turn,
                capability_envelope=cognition_contract["capability_envelope"],
                cognition_policy=cognition_contract["cognition_policy"],
                frame=self._restore_cognition_mind_frame(dict(cognition_contract, turn_context=source_turn)),
                input_received_monotonic_ns=frozen["input_received_monotonic_ns"],
            ),
        )
        self._consume_behavior_policy_for_turn(
            behavior_policy_snapshot, turn_id=turn.turn_id, producer_ts=producer_ts, decision=decision,
            causation_id=turn.causation_id, correlation_id=turn.correlation_id,
        )
        turn = self._turn_coordinator.append_stage(
            context=turn, stage="goal", producer_ts=producer_ts,
            payload=(decision.active_goal_frame or self._decision_goal_frame(decision)).model_dump(mode="json"))
        turn = self._turn_coordinator.append_stage(
            context=turn, stage="intent", producer_ts=producer_ts,
            payload={"selected_intent": decision.selected_intent, "rationale": decision.rationale,
                "planning_status": decision.planning_status})
        self._record_goal_state_event(actor_id, producer_ts, decision)
        self._set_observatory_context(actor_id, "decision_summary", decision.selected_intent)
        self._queue_observatory_stage_event(
            actor_id=actor_id, producer_ts=producer_ts, stage="decision",
            summary=decision.rationale or interpretation.interpreted_summary,
            focus_target=str(interpretation.attention_target or self._snapshot_focus_target(snapshot)),
            intent_label=decision.selected_intent,
            participants=self._participants_for_actor(actor_id,
                str(interpretation.attention_target or self._snapshot_focus_target(snapshot))),
            detail=decision.model_dump())
        if control_mode == "player_priority_assisted":
            packet = (
                self._continuity_floor_suggestion_packet(
                    actor_id=actor_id, producer_ts=producer_ts,
                    interpretation=interpretation, decision=decision)
                if decision.planning_status == "continuity_floor"
                else (yield from self._planner_suggestion_packet(
                    actor_id=actor_id, producer_ts=producer_ts, interpretation=interpretation,
                    working_memory_state=working_memory_state, turn_context=source_turn,
                    cognition_contract={key: cognition_contract[key] for key in
                        ("effective_profile", "capability_envelope", "cognition_policy")}))
            )
            self._pending_suggestions.append(packet)
            return []
        execution_plan = self._record_execution_plan(
            actor_id, producer_ts, snapshot, interpretation, decision, turn_context=turn)
        return self.filter_commands_for_actor(
            actor_id, self._l4.build_commands_from_execution_plan(execution_plan))

    def _finish_cognition_turn(self, turn: PendingCognitionTurn, reason: str) -> None:
        if self._pending_cognition.get(turn.actor_id) is not turn:
            return
        self._pending_cognition.pop(turn.actor_id)
        try:
            if turn.admission_ref:
                with self._session_store.transaction():
                    if turn.attention_job_id is not None:
                        self._release_perceived_attention(turn.actor_id, turn.attention_job_id, reason, self._perceived_l2_attention)
                    self._release_unfinished_laya_attention(turn.actor_id, turn.turn_id, reason)
                    self._session_store.save_receipt(
                        turn.actor_id, kind="cognition_turn_terminal", key=turn.admission_ref,
                        receipt={"schema_version": 1, "turn_id": turn.turn_id,
                            "status": "completed" if reason == "completed" else "terminal",
                            "reason": reason},
                    )
        finally:
            try:
                turn.steps.close()
                if turn.parallel_steps is not None:
                    turn.parallel_steps.close()
            finally:
                if turn.on_finished is not None:
                    turn.on_finished(turn.turn_id, reason)

    @staticmethod
    def _fast_decision_job_id(turn_id: str, stage: int) -> str:
        return f"{turn_id}:fast_decision:{stage}"

    def _release_unfinished_laya_attention(self, actor_id: str, turn_id: str, reason: str) -> None:
        if self._perceived_laya_attention is not None:
            # The perceived fast decision yields a single L3 request.
            self._release_perceived_attention(
                actor_id, self._fast_decision_job_id(turn_id, 1), reason, self._perceived_laya_attention,
            )

    def _release_perceived_attention(self, actor_id, job_id, reason, attention):
        owner, _ = attention
        now = time()
        reservation = owner.read_reservation(actor_id, job_id)
        if reservation is None or reservation["status"] != "admitted":
            return
        if now >= reservation["expires_at"]:
            outcome = "expired"
        elif reason in {"completed", "failed"}:
            outcome = "failed"
        elif reason in {"generation_invalid", "stale_context", "activation_invalid"}:
            outcome = "stale"
        else:
            outcome = "cancelled"
        owner.release(actor_id=actor_id, job_id=job_id,
            expected_revision=reservation["revision"], reason=outcome, now=now)

    def _remember_cognition_receipt(self, job, fingerprint, advance) -> None:
        self._cognition_receipts[job.job_id] = (job, fingerprint, deepcopy(advance))
        while len(self._cognition_receipts) > 32:
            self._cognition_receipts.popitem(last=False)

    @staticmethod
    def _cognition_digest(value) -> str:
        def encode(item):
            if isinstance(item, BaseModel):
                return item.model_dump(mode="json")
            if is_dataclass(item):
                return asdict(item)
            raise TypeError(f"unsupported cognition pin value: {type(item).__name__}")
        return hashlib.sha256(json.dumps(value, default=encode, sort_keys=True,
            separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()

    def _cognition_social_ticks(self, actor_id):
        return [[*key[1:], value] for key, value in sorted(self._last_social_request_tick_ms.items()) if key[0] == actor_id]

    def _capture_cognition_pin(self, actor_id: str, *, policy_id: str = "") -> tuple[tuple[str, str], ...]:
        # memory 的生产写入口同步推进本人 timeline/continuity；外置 store 独立写入需另加 actor revision。
        # 只读现有状态，不调 recall、working-memory builder 或会隐式创建状态的 helper。
        values = {
            "timeline": self.get_memory_revision(actor_id),
            "continuity_revision": self._continuity_revisions.get(actor_id, 0),
            "l1": self._l1.get_snapshot(actor_id),
            "control_mode": self.get_control_mode(actor_id),
            "background_mode": self.get_background_mode(actor_id),
            "background_enabled": self._background_cognition_enabled,
            "supervision": self._supervision_states.get(actor_id),
            "profile": self._profile_payload(actor_id),
            "effective_profile": self._effective_profile_payload(actor_id),
            "l2_profile": self._l2._profile_cache.get(actor_id,
                self._profile_payload(actor_id) if self._l2._profile_registry is self._profile_registry else None),
            "needs": self._need_tension_store.read(actor_id),
            "dynamic": self._dynamic_state_store.read_record(actor_id),
            "goal": self._goal_state_store.read(actor_id),
            "goal_history": self._goal_state_store.history(actor_id),
            "tensions": self._unresolved_tension_store.recall(actor_id),
            "agenda": self._background_agenda_states.get(actor_id),
            "continuity": self._continuity_state.get(actor_id, RuntimeContinuityState(actor_id=actor_id)),
            "wake_up": self._wake_up_signals.get(actor_id),
            "last_background": self._last_background_tick_ms.get(actor_id),
            "last_cognition": self._last_cognition_tick_ms.get(actor_id),
            "cadence": self._cadence_policy,
            "social_ticks": self._cognition_social_ticks(actor_id),
            "policy_consumed": bool(policy_id and policy_id in self._l3._consumed_behavior_policy_ids),
        }
        if self._learning_authority is not None:
            values["learning"] = self._learning_snapshot(actor_id).model_dump(mode="json")
        return tuple((key, self._cognition_digest(value)) for key, value in sorted(values.items()))

    def _learning_snapshot(self, actor_id):
        if self._learning_authority is None:
            return None
        return self._learning_authority.read_snapshot(world_ref=self._learning_world_ref, actor_id=actor_id)

    def _validate_learning_contract(self, actor_id, context, *, actor_pins):
        if self._learning_authority is None:
            return
        frozen = context.get("capability_envelope", {}).get("revision_pins", {}).get("learning_revision")
        if frozen is None or frozen != actor_pins.get("learning"):
            raise ValueError("learning_contract_stale")

    def _drain_cognition(self, **kwargs):
        with self._sync_cognition_lock:
            payload = kwargs.get("payload")
            fields = payload if isinstance(payload, dict) else (payload.model_dump() if payload is not None else {})
            actor_id = kwargs.get("actor_id") or fields.get("actor_id", "")
            if kwargs["source_kind"] == "ingest_siming_output":
                actor_id = fields.get("target_actor_id") or actor_id
            handle = self._sync_activation_handles.get(actor_id)
            if handle is not None:
                kwargs.update(activation_lock_ref=handle.lock_ref, activation_token=handle.token,
                              activation_is_current=self.activation_is_current)
            advance = self.prepare_cognition_job(**kwargs)
            while advance.status == "pending":
                job = advance.next_job
                gateway = self._l2._gateway if job.task_kind == "l2_reasoning" else self._l3._gateway
                try:
                    output = gateway.complete_prepared_request(job.request_json)
                except Exception as error:
                    advance = self.commit_cognition_result(job, error=error)
                else:
                    advance = self.commit_cognition_result(job, output=output)
            if advance.result is not None:
                return advance.result
            if kwargs["source_kind"] == "run_background_cognition_tick":
                return CharacterBackgroundCognitionResult(actor_id=kwargs["actor_id"],
                    producer_ts=kwargs["producer_ts"], ran=False, reason=advance.reason)
            return []

    def _ingest_character_perceived_event_steps(
        self, event: CharacterPerceivedEvent, *, slow_only: bool = False,
        parallel_context: dict[str, object] | None = None,
        frozen_l2_request: bytes | None = None,
    ) -> Generator[CognitionRequest, dict[str, object], list[CharacterGoalCommand]]:
        input_received_monotonic_ns = (
            parallel_context.get("input_received_monotonic_ns")
            if parallel_context is not None else None
        ) or monotonic_ns()
        if not self.supports_actor(event.actor_id):
            return []
        previous_interpretation, previous_interpretation_ref = self._latest_committed_interpretation(event.actor_id)
        turn = self._begin_canonical_turn(
            actor_id=event.actor_id,
            source_event_ref=event.source_candidate_event_id,
            producer_ts=event.producer_ts,
            causation_id=f"character_perceived:{event.actor_id}:{event.source_candidate_event_id}",
            correlation_id=f"character_perceived:{event.actor_id}:{event.source_candidate_event_id}",
        )
        if "execution" in turn.stage_refs:
            return []
        input_context_committed = "context" in turn.stage_refs
        if not input_context_committed and self._should_defer_perception(event.actor_id, event.producer_ts):
            snapshot = self._get_snapshot_for_observatory(event.actor_id, event.producer_ts)
            self._queue_observatory_stage_event(
                actor_id=event.actor_id,
                producer_ts=event.producer_ts,
                stage="perception_deferred",
                summary="degraded cadence defers perception refresh",
                focus_target=self._snapshot_focus_target(snapshot),
                intent_label="degraded_mode",
                participants=self._participants_for_actor(event.actor_id, self._snapshot_focus_target(snapshot)),
                detail={
                    "perception_interval_ms": self._cadence_policy.perception_interval_ms,
                    "degraded_mode": self._cadence_policy.degraded_mode,
                },
            )
            return []
        if input_context_committed:
            context_stage = turn.stage_events.get("context")
            frozen_snapshot = context_stage.payload.get("l1_snapshot") if context_stage is not None else None
            if not isinstance(frozen_snapshot, Mapping):
                raise ValueError("cognition_input_context_checkpoint_invalid")
            snapshot = CharacterPrivateWorldSnapshot.model_validate(dict(frozen_snapshot))
        else:
            self._record_character_perceived_event(event)
            self._record_relational_belief_from_perceived_event(event)
            self._record_mind_projection_for_percept(event)
            snapshot = self._l1.apply_character_perceived_event(event)
            turn = self._turn_coordinator.append_stage(
                context=turn,
                stage="context",
                payload={"l1_snapshot": snapshot.model_dump(mode="json")},
                producer_ts=event.producer_ts,
            )
            self._refresh_weak_supervision_state(
                actor_id=event.actor_id,
                producer_ts=event.producer_ts,
                reason_summary="weak supervision refreshed after perceived event",
            )
            if event.clarity_score < 0.85 or event.certainty_score < 0.85:
                self._remember_unresolved_tension(
                    actor_id=event.actor_id,
                    category="ambiguous_signal",
                    summary=event.perceived_summary,
                    target_ref=self._resolve_target_ref(
                        event.target_actor_id,
                        event.target_object_id,
                        event.target_environment_id,
                    ),
                    producer_ts=event.producer_ts,
                    source_event_id=event.source_candidate_event_id,
                    source_stage="character_perceived_event",
                    priority=max(0.4, 1.0 - min(event.clarity_score, event.certainty_score)),
                )
            self._queue_observatory_stage_event(
                actor_id=event.actor_id,
                producer_ts=event.producer_ts,
                stage="character_perceived_event",
                summary=event.perceived_summary,
                focus_target=self._snapshot_focus_target(snapshot),
                intent_label="",
                participants=self._participants_for_actor(event.actor_id, self._snapshot_focus_target(snapshot)),
                detail=event.model_dump(),
            )
        effective_profile = self._effective_profile_payload(event.actor_id)
        if input_context_committed:
            need_tension_state = self._need_tension_store.read(event.actor_id)
        else:
            need_tension_event = self._need_tension_event_payload(event, snapshot)
            need_delta = self._need_tension_engine.evaluate(
                effective_profile=effective_profile,
                event=need_tension_event,
            )
            need_tension_state = self._need_tension_store.merge_delta(
                event.actor_id,
                self._need_tension_delta_payload(need_delta),
            )
            self._record_need_tension_state_event(
                actor_id=event.actor_id,
                producer_ts=event.producer_ts,
                need_tension_state=need_tension_state,
            )
            dynamic_delta: dict[str, object] = dict(
                self._affect_engine.evaluate(
                    effective_profile=effective_profile,
                    need_delta=need_delta,
                ).get("dynamic_state_delta", {})
            )
            if dynamic_delta:
                self._dynamic_state_store.merge_delta(event.actor_id, dynamic_delta)
        memory_record_bundle = self.get_memory_record_bundle(event.actor_id)
        working_memory_state = self.get_working_memory_state_record(
            event.actor_id, snapshot.model_dump(), max_entries=self.COGNITION_WORKING_MEMORY_LIMIT
        )
        if not input_context_committed:
            self._queue_observatory_snapshot(
                actor_id=event.actor_id,
                producer_ts=event.producer_ts,
                snapshot=snapshot,
                memory_bundle=memory_record_bundle,
            )
        current_goal_state = self.get_goal_state(event.actor_id)
        goal_state_history = self.get_goal_state_history(event.actor_id)
        supervision_state = self.get_supervision_state(event.actor_id)
        unresolved_tensions = self.get_unresolved_tensions(event.actor_id)
        behavior_policy_snapshot = self._behavior_policy_store.accepted_snapshot(
            event.actor_id, now=event.producer_ts
        )
        if not input_context_committed and self._should_defer_cognition(event.actor_id, event.producer_ts):
            self._queue_observatory_stage_event(
                actor_id=event.actor_id,
                producer_ts=event.producer_ts,
                stage="cognition_deferred",
                summary="degraded cadence defers cognition refresh",
                focus_target=self._snapshot_focus_target(snapshot),
                intent_label="degraded_mode",
                participants=self._participants_for_actor(event.actor_id, self._snapshot_focus_target(snapshot)),
                detail={
                    "cognition_interval_ms": self._cadence_policy.cognition_interval_ms,
                    "degraded_mode": self._cadence_policy.degraded_mode,
                },
            )
            return []
        cognition_contract = {}
        cognition_contract_error = None
        try:
            frozen_cognition_contract = self._freeze_turn_cognition_contract(event.actor_id, snapshot, turn)
        except ValueError as exc:
            if not str(exc).startswith("cognition_capability_layer_missing:"):
                raise
            cognition_contract_error = exc
        else:
            cognition_contract.update(frozen_cognition_contract)
        if parallel_context is not None:
            parallel_context.update(
                event=event,
                snapshot=snapshot,
                turn_context=turn,
                previous_interpretation=previous_interpretation,
                previous_interpretation_ref=previous_interpretation_ref,
                memory_record_bundle=memory_record_bundle,
                working_memory_state=working_memory_state,
                current_goal_state=current_goal_state,
                goal_state_history=goal_state_history,
                supervision_state=supervision_state,
                unresolved_tensions=unresolved_tensions,
                effective_profile=effective_profile,
                need_tension_state=need_tension_state,
                behavior_policy_snapshot=behavior_policy_snapshot,
                cognition_contract=dict(cognition_contract),
                input_received_monotonic_ns=input_received_monotonic_ns,
            )
        interpretation = yield from self._interpret_with_continuity_floor(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            snapshot=snapshot,
            control_mode=self.get_control_mode(event.actor_id),
            source_stage="character_perceived_event",
            frozen_context=cognition_contract,
            preparation_error=cognition_contract_error,
            run_model=lambda memory_override=None: self._l2.prepare_perceived_event(
                snapshot,
                event,
                memory_bundle=memory_override if memory_override is not None else memory_record_bundle,
                control_mode=self.get_control_mode(event.actor_id),
                working_memory_state=working_memory_state,
                current_goal_state=current_goal_state,
                goal_state_history=goal_state_history,
                supervision_state=supervision_state,
                unresolved_tensions=unresolved_tensions,
                background_agenda_state=self.get_background_agenda_state(event.actor_id),
                effective_profile=effective_profile,
                need_tension_state=need_tension_state,
                turn_context=turn,
                capability_envelope=cognition_contract["capability_envelope"],
                cognition_policy=cognition_contract["cognition_policy"],
            ),
            frozen_request_json=frozen_l2_request,
        )
        accepted_job = parallel_context.get("accepted_l2_job") if parallel_context is not None else None
        durable_proposal = (
            accepted_job is not None and interpretation.cognition_status == "model"
            and self._session_store._database_path not in (None, ":memory:")
        )
        if durable_proposal:
            turn = self._commit_perceived_l2_proposal(
                turn, event, accepted_job, interpretation,
                model_ref=parallel_context["accepted_l2_model_ref"],
            )
        else:
            turn = self._turn_coordinator.append_stage(
                context=turn, stage="interpretation", payload=interpretation.model_dump(mode="json"),
                producer_ts=event.producer_ts,
            )
        if interpretation.cognition_status == "model":
            if not durable_proposal:
                self._apply_cognition_update(
                    actor_id=event.actor_id, producer_ts=event.producer_ts, interpretation=interpretation,
                )
            self._observe_and_record_drift_promotion(
                actor_id=event.actor_id,
                producer_ts=event.producer_ts,
                effective_profile=effective_profile,
                interpretation=interpretation,
            )
            working_memory_state = self.get_working_memory_state_record(
                event.actor_id, snapshot.model_dump(), max_entries=self.COGNITION_WORKING_MEMORY_LIMIT
            )
        if not durable_proposal:
            self._record_interpretation_event(event.actor_id, event.producer_ts, interpretation)
        self._set_observatory_context(event.actor_id, "interpretation_summary", interpretation.interpreted_summary)
        self._queue_observatory_stage_event(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            stage="interpretation",
            summary=interpretation.interpreted_summary,
            focus_target=str(interpretation.attention_target or self._snapshot_focus_target(snapshot)),
            intent_label=interpretation.interpretation_type,
            participants=self._participants_for_actor(event.actor_id, str(interpretation.attention_target or self._snapshot_focus_target(snapshot))),
            detail=interpretation.model_dump(),
        )
        self._queue_observatory_snapshot(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            snapshot=snapshot,
            memory_bundle=memory_record_bundle,
        )
        if slow_only:
            return []
        decision = yield from self._select_intent_with_continuity_floor(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            snapshot=snapshot,
            interpretation=interpretation,
            control_mode=self.get_control_mode(event.actor_id),
            source_stage="character_perceived_event",
            preparation_error=cognition_contract_error,
            run_model=lambda memory_override=None: self._l3.prepare_intent_plan(
                interpretation=interpretation,
                snapshot=snapshot.model_dump(),
                commitment_revision=self._active_execution_revision(event.actor_id),
                profile=self._profile_payload(event.actor_id),
                effective_profile=effective_profile,
                memory_bundle=memory_override if memory_override is not None else memory_record_bundle,
                control_mode=self.get_control_mode(event.actor_id),
                working_memory_state=working_memory_state,
                current_goal_state=current_goal_state,
                goal_state_history=goal_state_history,
                supervision_state=supervision_state,
                unresolved_tensions=unresolved_tensions,
                background_agenda_state=self.get_background_agenda_state(event.actor_id),
                need_tension_state=need_tension_state,
                dynamic_state=self.get_dynamic_state_record(event.actor_id).model_dump(),
                behavior_policy_snapshot=behavior_policy_snapshot,
                turn_context=turn,
                capability_envelope=cognition_contract["capability_envelope"],
                cognition_policy=cognition_contract["cognition_policy"],
                frame=self._restore_cognition_mind_frame(dict(cognition_contract, turn_context=turn)),
                input_received_monotonic_ns=input_received_monotonic_ns,
            ),
        )
        self._consume_behavior_policy_for_turn(
            behavior_policy_snapshot, turn_id=turn.turn_id, producer_ts=event.producer_ts, decision=decision,
            causation_id=turn.causation_id, correlation_id=turn.correlation_id,
        )
        turn = self._turn_coordinator.append_stage(
            context=turn,
            stage="goal",
            payload=(decision.active_goal_frame or self._decision_goal_frame(decision)).model_dump(mode="json"),
            producer_ts=event.producer_ts,
        )
        turn = self._turn_coordinator.append_stage(
            context=turn,
            stage="intent",
            payload={
                "selected_intent": decision.selected_intent,
                "rationale": decision.rationale,
                "planning_status": decision.planning_status,
            },
            producer_ts=event.producer_ts,
        )
        self._record_goal_state_event(event.actor_id, event.producer_ts, decision)
        self._set_observatory_context(event.actor_id, "decision_summary", decision.selected_intent)
        self._queue_observatory_stage_event(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            stage="decision",
            summary=decision.rationale or interpretation.interpreted_summary,
            focus_target=str(interpretation.attention_target or self._snapshot_focus_target(snapshot)),
            intent_label=decision.selected_intent,
            participants=self._participants_for_actor(event.actor_id, str(interpretation.attention_target or self._snapshot_focus_target(snapshot))),
            detail=decision.model_dump(),
        )
        self._queue_observatory_snapshot(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            snapshot=snapshot,
            memory_bundle=memory_record_bundle,
        )
        if self.get_control_mode(event.actor_id) == "player_priority_assisted":
            packet = (
                self._continuity_floor_suggestion_packet(
                    actor_id=event.actor_id,
                    producer_ts=event.producer_ts,
                    interpretation=interpretation,
                    decision=decision,
                )
                if decision.planning_status == "continuity_floor"
                else (yield from self._planner_suggestion_packet(
                    actor_id=event.actor_id,
                    producer_ts=event.producer_ts,
                    interpretation=interpretation,
                    working_memory_state=working_memory_state,
                    turn_context=turn,
                    cognition_contract={key: cognition_contract[key] for key in
                        ("effective_profile", "capability_envelope", "cognition_policy")},
                ))
            )
            self._pending_suggestions.append(packet)
            return []
        execution_plan = self._record_execution_plan(
            event.actor_id,
            event.producer_ts,
            snapshot,
            interpretation,
            decision,
            turn_context=turn,
        )
        return self.filter_commands_for_actor(
            event.actor_id,
            self._l4.build_commands_from_execution_plan(execution_plan),
        )

    def is_command_allowed_for_mode(self, mode: str, command: str) -> bool:
        if command not in SHARED_CHARACTER_COMMANDS:
            return False
        if mode in CHARACTER_AGENT_CONTROL_MODES:
            if mode == "away_conservative_takeover":
                return command in self.AWAY_CONSERVATIVE_ALLOWED_COMMANDS
            return True
        if mode not in CHARACTER_ACTOR_AUTONOMY_MODES:
            return False
        if mode == "away_conservative_takeover":
            return command in self.AWAY_CONSERVATIVE_ALLOWED_COMMANDS
        return True

    def is_valid_control_mode(self, mode: str) -> bool:
        return mode in CHARACTER_AGENT_CONTROL_MODES

    def get_control_mode(self, actor_id: str) -> str:
        return self._control_modes.get(actor_id, "agent_full_auto")

    def set_control_mode(self, actor_id: str, mode: str) -> None:
        if not self.supports_actor(actor_id):
            raise ValueError(f"unsupported actor_id: {actor_id}")
        if not self.is_valid_control_mode(mode):
            raise ValueError(f"unsupported control mode: {mode}")
        self._control_modes[actor_id] = mode

    def is_valid_background_mode(self, mode: str) -> bool:
        return mode in {"off", "passive", "active", "quiet"}

    def get_background_cognition_enabled(self) -> bool:
        return self._background_cognition_enabled

    def set_background_cognition_enabled(self, enabled: bool) -> None:
        self._background_cognition_enabled = bool(enabled)

    def get_background_mode(self, actor_id: str) -> CharacterBackgroundMode:
        return self._background_modes.get(actor_id, "passive")

    def set_background_mode(self, actor_id: str, mode: CharacterBackgroundMode) -> None:
        if not self.supports_actor(actor_id):
            raise ValueError(f"unsupported actor_id: {actor_id}")
        if not self.is_valid_background_mode(mode):
            raise ValueError(f"unsupported background mode: {mode}")
        self._background_modes[actor_id] = mode

    def get_supervision_state(self, actor_id: str) -> dict[str, object]:
        return self._supervision_state_for(actor_id).model_dump()

    def get_supervision_state_record(self, actor_id: str) -> CharacterSupervisionState:
        return self._supervision_state_for(actor_id).model_copy(deep=True)

    def request_supervision_upgrade(
        self,
        *,
        actor_id: str,
        requested_level: str,
        reason_code: str,
        reason_summary: str,
        requested_constraints: dict[str, object] | CharacterSupervisionConstraints | None = None,
        requested_duration_ms: int = 0,
        producer_ts: int = 0,
    ) -> CharacterSupervisionRequest:
        if requested_level not in {"medium", "strong"}:
            raise ValueError(f"unsupported requested supervision level: {requested_level}")
        request = CharacterSupervisionRequest(
            request_id=f"supervision_request:{actor_id}:{producer_ts}:{requested_level}",
            actor_id=actor_id,
            requested_level=requested_level,
            reason_code=reason_code,
            reason_summary=reason_summary,
            requested_constraints=self._constraints_model(requested_constraints),
            requested_duration_ms=requested_duration_ms,
            producer_ts=producer_ts,
            causation_id=f"supervision_request:{actor_id}:{producer_ts}",
            correlation_id=f"supervision_request:{actor_id}:{producer_ts}",
        )
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_supervision_request",
            producer_ts=producer_ts,
            payload=request.model_dump(),
        )
        self._project_session_event(stored)
        return request

    def apply_supervision_authorization(
        self,
        authorization: dict[str, object] | CharacterSupervisionAuthorization,
    ) -> CharacterSupervisionState:
        record = self._authorization_model(authorization)
        state = CharacterSupervisionState(
            actor_id=record.actor_id,
            current_level=record.approved_level,
            source="strategy_authorized" if record.approved_by == "strategy_service" else "gm_override",
            active_constraints=record.constraints,
            entered_at_ts=record.effective_from_ts,
            expires_at_ts=record.expires_at_ts,
            last_refresh_ts=record.producer_ts or record.effective_from_ts,
            last_reason_summary=record.approval_reason,
        )
        self._supervision_states[record.actor_id] = state
        if self.supports_actor(record.actor_id):
            self._background_modes[record.actor_id] = state.active_constraints.background_mode
        stored = self._append_session_event(
            actor_id=record.actor_id,
            event_type="character_supervision_authorization",
            producer_ts=record.producer_ts or record.effective_from_ts,
            payload=record.model_dump(),
        )
        self._project_session_event(stored)
        return state.model_copy(deep=True)

    def clear_supervision_authorization(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        reason: str,
    ) -> CharacterSupervisionState:
        state = self._supervision_state_for(actor_id)
        if state.current_level == "weak" and state.source == "siming_weak_default":
            return state.model_copy(deep=True)
        refreshed = CharacterSupervisionState(
            actor_id=actor_id,
            current_level="weak",
            source="siming_weak_default",
            active_constraints=self._weak_supervision_constraints_for(actor_id, producer_ts),
            entered_at_ts=producer_ts,
            expires_at_ts=0,
            last_refresh_ts=producer_ts,
            last_reason_summary=reason,
        )
        self._supervision_states[actor_id] = refreshed
        if self.supports_actor(actor_id):
            self._background_modes[actor_id] = refreshed.active_constraints.background_mode
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_supervision_cleared",
            producer_ts=producer_ts,
            payload=refreshed.model_dump(),
        )
        self._project_session_event(stored)
        return refreshed.model_copy(deep=True)

    def get_unresolved_tensions(self, actor_id: str) -> list[dict[str, object]]:
        return self._unresolved_tension_store.recall(actor_id)

    def get_background_agenda_state(self, actor_id: str) -> dict[str, object]:
        state = self._background_agenda_states.get(actor_id)
        return state.model_dump() if state is not None else {}

    def _ingest_self_body_perceived_event_steps(self, event: SelfBodyPerceivedEvent) -> Generator[CognitionRequest, dict[str, object], list[CharacterGoalCommand]]:
        if not self.supports_actor(event.actor_id):
            return []
        turn = self._begin_canonical_turn(
            actor_id=event.actor_id,
            source_event_ref=event.source_body_result_id,
            producer_ts=event.producer_ts,
            causation_id=f"self_body_perceived:{event.actor_id}:{event.source_body_result_id}",
            correlation_id=f"self_body_perceived:{event.actor_id}:{event.source_body_result_id}",
        )
        if "execution" in turn.stage_refs:
            return []
        if self._should_defer_perception(event.actor_id, event.producer_ts):
            snapshot = self._get_snapshot_for_observatory(event.actor_id, event.producer_ts)
            self._queue_observatory_stage_event(
                actor_id=event.actor_id,
                producer_ts=event.producer_ts,
                stage="perception_deferred",
                summary="degraded cadence defers perception refresh",
                focus_target=self._snapshot_focus_target(snapshot),
                intent_label="degraded_mode",
                participants=self._participants_for_actor(event.actor_id, self._snapshot_focus_target(snapshot)),
                detail={
                    "perception_interval_ms": self._cadence_policy.perception_interval_ms,
                    "degraded_mode": self._cadence_policy.degraded_mode,
                },
            )
            return []
        self._record_self_body_event(event)
        self._record_mind_projection_for_self_body(event)
        snapshot = self._l1.apply_self_body_perceived_event(event)
        turn = self._turn_coordinator.append_stage(
            context=turn,
            stage="context",
            payload={"l1_snapshot": snapshot.model_dump(mode="json")},
            producer_ts=event.producer_ts,
        )
        self._refresh_weak_supervision_state(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            reason_summary="weak supervision refreshed after self-body event",
        )
        self._remember_unresolved_tension(
            actor_id=event.actor_id,
            category="body_strain",
            summary=event.perceived_summary,
            target_ref="self",
            producer_ts=event.producer_ts,
            source_event_id=event.source_body_result_id,
            source_stage="self_body_perceived_event",
            priority=0.7,
        )
        self._queue_observatory_stage_event(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            stage="self_body_perceived_event",
            summary=event.perceived_summary,
            focus_target=self._snapshot_focus_target(snapshot),
            intent_label=event.body_state_class,
            participants=self._participants_for_actor(event.actor_id, self._snapshot_focus_target(snapshot)),
            detail=event.model_dump(),
        )
        memory_bundle = self.get_memory_bundle(event.actor_id)
        memory_record_bundle = self.get_memory_record_bundle(event.actor_id)
        working_memory_state = self.get_working_memory_state_record(
            event.actor_id, snapshot.model_dump(), max_entries=self.COGNITION_WORKING_MEMORY_LIMIT
        )
        self._queue_observatory_snapshot(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            snapshot=snapshot,
            memory_bundle=memory_record_bundle,
        )
        current_goal_state = self.get_goal_state(event.actor_id)
        goal_state_history = self.get_goal_state_history(event.actor_id)
        supervision_state = self.get_supervision_state(event.actor_id)
        unresolved_tensions = self.get_unresolved_tensions(event.actor_id)
        if self._should_defer_cognition(event.actor_id, event.producer_ts):
            self._queue_observatory_stage_event(
                actor_id=event.actor_id,
                producer_ts=event.producer_ts,
                stage="cognition_deferred",
                summary="degraded cadence defers cognition refresh",
                focus_target=self._snapshot_focus_target(snapshot),
                intent_label="degraded_mode",
                participants=self._participants_for_actor(event.actor_id, self._snapshot_focus_target(snapshot)),
                detail={
                    "cognition_interval_ms": self._cadence_policy.cognition_interval_ms,
                    "degraded_mode": self._cadence_policy.degraded_mode,
                },
            )
            return []
        cognition_contract = {}
        interpretation = yield from self._interpret_with_continuity_floor(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            snapshot=snapshot,
            control_mode=self.get_control_mode(event.actor_id),
            source_stage="self_body_perceived_event",
            frozen_context=cognition_contract,
            run_model=lambda memory_override=None: (cognition_contract.update(self._freeze_turn_cognition_contract(event.actor_id, snapshot, turn)) or self._l2.prepare_self_body_event(
                snapshot,
                event,
                memory_bundle=memory_override if memory_override is not None else memory_record_bundle,
                control_mode=self.get_control_mode(event.actor_id),
                working_memory_state=working_memory_state,
                current_goal_state=current_goal_state,
                goal_state_history=goal_state_history,
                supervision_state=supervision_state,
                unresolved_tensions=unresolved_tensions,
                background_agenda_state=self.get_background_agenda_state(event.actor_id),
                turn_context=turn,
                capability_envelope=cognition_contract["capability_envelope"],
                cognition_policy=cognition_contract["cognition_policy"],
            )),
        )
        turn = self._turn_coordinator.append_stage(
            context=turn,
            stage="interpretation",
            payload=interpretation.model_dump(mode="json"),
            producer_ts=event.producer_ts,
        )
        if interpretation.cognition_status == "model":
            self._apply_cognition_update(
                actor_id=event.actor_id,
                producer_ts=event.producer_ts,
                interpretation=interpretation,
            )
        self._record_interpretation_event(event.actor_id, event.producer_ts, interpretation)
        self._set_observatory_context(event.actor_id, "interpretation_summary", interpretation.interpreted_summary)
        self._queue_observatory_stage_event(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            stage="interpretation",
            summary=interpretation.interpreted_summary,
            focus_target=str(interpretation.attention_target or self._snapshot_focus_target(snapshot)),
            intent_label=interpretation.interpretation_type,
            participants=self._participants_for_actor(event.actor_id, str(interpretation.attention_target or self._snapshot_focus_target(snapshot))),
            detail=interpretation.model_dump(),
        )
        self._queue_observatory_snapshot(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            snapshot=snapshot,
            memory_bundle=memory_record_bundle,
        )
        behavior_policy_snapshot = self._behavior_policy_store.accepted_snapshot(
            event.actor_id, now=event.producer_ts
        )
        decision = yield from self._select_intent_with_continuity_floor(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            snapshot=snapshot,
            interpretation=interpretation,
            control_mode=self.get_control_mode(event.actor_id),
            source_stage="self_body_perceived_event",
            run_model=lambda memory_override=None: self._l3.prepare_intent_plan(
                interpretation=interpretation,
                snapshot=snapshot.model_dump(),
                commitment_revision=self._active_execution_revision(event.actor_id),
                profile=self._profile_payload(event.actor_id),
                memory_bundle=memory_override if memory_override is not None else memory_record_bundle,
                control_mode=self.get_control_mode(event.actor_id),
                working_memory_state=working_memory_state,
                current_goal_state=current_goal_state,
                goal_state_history=goal_state_history,
                supervision_state=supervision_state,
                unresolved_tensions=unresolved_tensions,
                background_agenda_state=self.get_background_agenda_state(event.actor_id),
                behavior_policy_snapshot=behavior_policy_snapshot,
                turn_context=turn,
                capability_envelope=cognition_contract["capability_envelope"],
                cognition_policy=cognition_contract["cognition_policy"],
                frame=self._restore_cognition_mind_frame(dict(cognition_contract, turn_context=turn)),
            ),
        )
        self._consume_behavior_policy_for_turn(
            behavior_policy_snapshot, turn_id=turn.turn_id, producer_ts=event.producer_ts, decision=decision,
            causation_id=turn.causation_id, correlation_id=turn.correlation_id,
        )
        turn = self._turn_coordinator.append_stage(
            context=turn,
            stage="goal",
            payload=(decision.active_goal_frame or self._decision_goal_frame(decision)).model_dump(mode="json"),
            producer_ts=event.producer_ts,
        )
        turn = self._turn_coordinator.append_stage(
            context=turn,
            stage="intent",
            payload={
                "selected_intent": decision.selected_intent,
                "rationale": decision.rationale,
                "planning_status": decision.planning_status,
            },
            producer_ts=event.producer_ts,
        )
        self._record_goal_state_event(event.actor_id, event.producer_ts, decision)
        self._set_observatory_context(event.actor_id, "decision_summary", decision.selected_intent)
        self._queue_observatory_stage_event(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            stage="decision",
            summary=decision.rationale or interpretation.interpreted_summary,
            focus_target=str(interpretation.attention_target or self._snapshot_focus_target(snapshot)),
            intent_label=decision.selected_intent,
            participants=self._participants_for_actor(event.actor_id, str(interpretation.attention_target or self._snapshot_focus_target(snapshot))),
            detail=decision.model_dump(),
        )
        self._queue_observatory_snapshot(
            actor_id=event.actor_id,
            producer_ts=event.producer_ts,
            snapshot=snapshot,
            memory_bundle=memory_bundle,
        )
        if self.get_control_mode(event.actor_id) == "player_priority_assisted":
            packet = (
                self._continuity_floor_suggestion_packet(
                    actor_id=event.actor_id,
                    producer_ts=event.producer_ts,
                    interpretation=interpretation,
                    decision=decision,
                )
                if decision.planning_status == "continuity_floor"
                else (yield from self._planner_suggestion_packet(
                    actor_id=event.actor_id,
                    producer_ts=event.producer_ts,
                    interpretation=interpretation,
                    working_memory_state=working_memory_state,
                    turn_context=turn,
                    cognition_contract={key: cognition_contract[key] for key in
                        ("effective_profile", "capability_envelope", "cognition_policy")},
                ))
            )
            self._pending_suggestions.append(packet)
            return []
        execution_plan = self._record_execution_plan(
            event.actor_id,
            event.producer_ts,
            snapshot,
            interpretation,
            decision,
            turn_context=turn,
        )
        return self.filter_commands_for_actor(
            event.actor_id,
            self._l4.build_commands_from_execution_plan(execution_plan),
        )

    def _plan_siming_entry(self, payload: dict[str, object] | SimingCharacterCompatibilityInput) -> dict[str, object]:
        validated = payload if isinstance(payload, SimingCharacterCompatibilityInput) else SimingCharacterCompatibilityInput.model_validate(payload)
        normalized = self._normalize_siming_payload(validated.model_dump(exclude_none=True))
        actor_id = str(normalized.get('target_actor_id') or normalized.get('actor_id') or '')
        if not self.supports_actor(actor_id):
            return dict(actor_id=actor_id, supported=False, events=[], after={})
        normalized['target_actor_id'] = actor_id
        producer_ts = int(normalized.get('producer_ts', 0) or 0)
        supervision = self._plan_weak_supervision_from_siming(actor_id=actor_id, payload=normalized, producer_ts=producer_ts)
        events = []
        pressure = str(normalized.get('pressure_hint', '') or '').strip()
        tension = self._plan_unresolved_tension(actor_id=actor_id, category='siming_pressure', summary=pressure,
            target_ref=str(normalized.get('target_environment_id', '') or normalized.get('target_object_id', '') or actor_id),
            producer_ts=producer_ts, source_event_id=str(normalized.get('message_id', '') or ''),
            source_stage='siming_output_event', priority=.8)
        if tension is not None:
            events.append(dict(event_type='character_unresolved_tension_event', producer_ts=producer_ts,
                payload=tension.model_dump(mode='json')))
        events.append(dict(event_type='siming_output_event', producer_ts=producer_ts, payload=self._siming_event_payload(normalized)))
        wake = deepcopy(self._wake_up_signals.get(actor_id))
        if self._is_wake_up_input(normalized):
            wake = dict(wake_up_requested=True, salience=float(normalized.get('salience_boost', 0.) or 0.), producer_ts=producer_ts)
        return dict(actor_id=actor_id, supported=True, normalized_payload=normalized, events=events,
            after=dict(supervision_state=supervision.model_dump(mode='json'), wake_up=wake,
                private_snapshot=self._l1.plan_siming_output(normalized).model_dump(mode='json')))

    def _cognition_entry_self_write_pin(self, actor_id: str, plan: dict[str, object]) -> dict[str, str]:
        after = plan['after']['entry_after']
        tensions = CharacterUnresolvedTensionStore()
        for tension in self._unresolved_tension_store.recall_records(actor_id):
            tensions.upsert(actor_id, tension)
        for event in plan['events']:
            if event['event_type'] == 'character_unresolved_tension_event':
                tensions.upsert(actor_id, event['payload'])
        values = dict(timeline=plan['expected_revision'] + len(plan['events']), tensions=tensions.recall(actor_id),
            l1=after['private_snapshot'], supervision=after['supervision_state'], wake_up=after['wake_up'])
        if 'cadence' in plan['after']:
            values['last_cognition'] = plan['after']['cadence']['last_tick']
        # 首个 session 后正常启动会物化空 continuity；只认可这个确定默认值。
        if actor_id not in self._continuity_state:
            values['continuity'] = RuntimeContinuityState(actor_id=actor_id)
        if plan['after']['source_kind'] == 'ingest_siming_output' and after['supervision_state']['current_level'] not in {'medium', 'strong'}:
            values['background_mode'] = after['supervision_state']['active_constraints']['background_mode']
        return {field: self._cognition_digest(value) for field, value in values.items()}

    def _install_cognition_entry_after(self, actor_id: str, plan: dict[str, object]) -> None:
        after = plan['after']['entry_after']
        if after is None:
            return
        snapshot = CharacterPrivateWorldSnapshot.model_validate(after['private_snapshot'])
        supervision = CharacterSupervisionState.model_validate(after['supervision_state'])
        tensions = [CharacterUnresolvedTension.model_validate(event['payload']) for event in plan['events']
            if event['event_type'] == 'character_unresolved_tension_event']
        if snapshot.actor_id != actor_id or supervision.actor_id != actor_id:
            raise ValueError('cognition_entry_after_actor_mismatch')
        # 安装冻结结果，不调用 L1 感知/监管刷新，也不再次生成 session 事件。
        self._l1._snapshots[actor_id] = snapshot
        self._supervision_states[actor_id] = supervision
        if plan['after']['source_kind'] == 'ingest_siming_output' and supervision.current_level not in {'medium', 'strong'}:
            self._background_modes[actor_id] = supervision.active_constraints.background_mode
        if after['wake_up'] is None:
            self._wake_up_signals.pop(actor_id, None)
        else:
            self._wake_up_signals[actor_id] = deepcopy(after['wake_up'])
        for tension in tensions:
            self._unresolved_tension_store.upsert(actor_id, tension)
        if 'cadence' in plan['after']:
            tick = plan['after']['cadence']['last_tick']
            if tick is not None:
                self._last_cognition_tick_ms[actor_id] = tick
        if 'last_background' in plan['after']:
            tick = plan['after']['last_background']
            if tick is None:
                self._last_background_tick_ms.pop(actor_id, None)
            else:
                self._last_background_tick_ms[actor_id] = tick
        if 'social_ticks' in plan['after']:
            self._last_social_request_tick_ms = {key: value for key, value in self._last_social_request_tick_ms.items() if key[0] != actor_id}
            self._last_social_request_tick_ms.update({(actor_id, kind, target): tick for kind, target, tick in plan['after']['social_ticks']})
        if 'l2_profile' in plan['after']:
            self._l2._profile_cache[actor_id] = deepcopy(plan['after']['l2_profile'])

    def freeze_dialogue_cognition_context(self, event):
        """Freeze an owner-prepared request context without fabricating a percept or turn commit."""
        self._assert_cognition_owner()
        actor_id = event.actor_id if event.player_id == 'character_agent' else event.target_actor_id
        if not self.supports_actor(actor_id):
            raise ValueError('dialogue_speaker_not_registered')
        snapshot = self._l1.get_snapshot(actor_id)
        if snapshot is not None and (snapshot.room_id, snapshot.scene_id, snapshot.zone_id) != (
                event.room_id, event.scene_id, event.zone_id):
            raise ValueError('dialogue_snapshot_scope_mismatch')
        source = 'dialogue:' + self._cognition_digest(event.model_dump(mode='json'))
        turn = CharacterTurnContext.begin(actor_id, source, event.producer_ts,
            causation_id=event.request_id or source, correlation_id=event.request_id or source,
            input_revision_vector={'session': self._session_timeline_event_count(actor_id)},
            memory_revision_vector={'memory': self.get_memory_revision(actor_id)},
            policy_revision='policy:character-runtime:v1',
            snapshot_revision=snapshot.producer_ts if snapshot is not None else 0, branch_id='branch:main')
        contract = self._freeze_turn_cognition_contract(actor_id, snapshot, turn,
            revision_pins={'dialogue_context_digest': self._cognition_digest(self._capture_cognition_pin(actor_id))})
        return {key: contract[key] for key in ('effective_profile', 'capability_envelope', 'cognition_policy')} | {
            'turn_id': turn.turn_id}

    def _freeze_turn_cognition_contract(self, actor_id, snapshot, turn, *, effective_profile=None,
                                       revision_pins=None):
        import logging

        from app.character_agent.cognition.capability_envelope import CapabilityEnvelope
        from app.character_agent.cognition.cognition_policy import CognitionPolicy

        logger = logging.getLogger(__name__)
        if effective_profile is None:
            effective_profile = self._effective_profile_payload(actor_id)
        require_cognitive_capability_layer(actor_id, effective_profile)
        unresolved_profile_skills = self._skill_service.unresolved_profile_skills(profile=effective_profile)
        if unresolved_profile_skills:
            logger.warning(
                "unresolved authored profile skills actor_id=%s skills=%s",
                actor_id,
                unresolved_profile_skills,
            )
        learning = self._learning_snapshot(actor_id)
        skill_states = self._skill_service.initial_skill_states(actor_id=actor_id, profile=effective_profile)
        if learning is not None:
            skill_states.extend(learning.states)
        stable = self._skill_service.compile_stable_snapshot(
            actor_id=actor_id,
            skill_states=skill_states,
            source_refs=[turn.source_event_ref, *(snapshot.recent_perception_source_lineage if snapshot is not None else ()),
                *(learning.source_event_refs if learning is not None else ())],
        )
        revision_pins = {**(revision_pins or {}), 'policy_revision': turn.policy_revision}
        if learning is not None:
            revision_pins['learning_revision'] = self._cognition_digest(learning.model_dump(mode="json"))
        envelope = CapabilityEnvelope.compile(
            actor_id=actor_id, turn_id=turn.turn_id, profile=effective_profile,
            stable_snapshot=stable, dynamic_state=self.get_dynamic_state(actor_id),
            source_refs=tuple(stable.source_refs),
            revision_pins=revision_pins,
        )
        if unresolved_profile_skills:
            envelope_payload = envelope.model_dump(mode="python")
            envelope_payload["degradation_reasons"] = tuple(dict.fromkeys((
                *envelope.degradation_reasons,
                *(f"profile_skill_unresolved:{name}" for name in unresolved_profile_skills),
            )))
            envelope_payload["envelope_digest"] = ""
            envelope = CapabilityEnvelope.model_validate(envelope_payload)
        policy = CognitionPolicy.resolve(
            envelope=envelope, profile=effective_profile,
            event_complexity={'ambiguity': 1.0 - snapshot.certainty_score} if snapshot is not None else {},
            source_refs=tuple(stable.source_refs),
        )
        return dict(effective_profile=effective_profile,
            stable_ability_snapshot=stable.model_dump(mode='json'),
            capability_envelope=envelope.model_dump(mode='json'),
            cognition_policy=policy.model_dump(mode='json'))

    def _prepare_siming_l2_request(self, snapshot, payload, context, *, memory_override=None):
        request_context = {key: value for key, value in context.items() if key != 'stable_ability_snapshot'}
        return self._l2.prepare_siming_output(snapshot, payload,
            **dict(request_context, memory_bundle=context['memory_bundle'] if memory_override is None else memory_override))

    def _freeze_siming_l2_request(self, actor_id: str, frame: dict) -> tuple[bytes, dict]:
        snapshot = CharacterPrivateWorldSnapshot.model_validate(frame['entry_after']['private_snapshot'])
        context = dict(memory_bundle=self.get_memory_record_bundle(actor_id), control_mode=self.get_control_mode(actor_id),
            working_memory_state=self.get_working_memory_state_record(
                actor_id, snapshot.model_dump(), max_entries=self.COGNITION_WORKING_MEMORY_LIMIT
            ),
            current_goal_state=self.get_goal_state(actor_id), goal_state_history=self.get_goal_state_history(actor_id),
            supervision_state=self.get_supervision_state(actor_id), unresolved_tensions=self.get_unresolved_tensions(actor_id),
            background_agenda_state=self.get_background_agenda_state(actor_id))
        if frame['source_kind'] == 'ingest_siming_output':
            turn = self._durable_cognition_turn_context(frame)
            context.update(turn_context=turn, **self._freeze_turn_cognition_contract(actor_id, snapshot, turn))
        if frame['source_kind'] == 'run_background_cognition_tick':
            turn = CharacterTurnContext.begin(
                actor_id=actor_id, source_event_ref=str(frame['source_event_ref']),
                producer_ts=int(frame['producer_ts']), causation_id=str(frame['source_event_ref']),
                correlation_id=str(frame['source_event_ref']),
                input_revision_vector={'l1_input': int(frame['producer_ts'])},
                memory_revision_vector={'memory': 0}, policy_revision='policy:character-runtime:v1',
                snapshot_revision=int(frame['producer_ts']), branch_id='branch:main',
            )
            context.update(turn_context=turn, **self._freeze_turn_cognition_contract(actor_id, snapshot, turn))
            background = self._background_reappraisal_payload(actor_id=actor_id, producer_ts=frame['producer_ts'],
                snapshot=snapshot, current_goal_state=context['current_goal_state'],
                unresolved_tensions=context['unresolved_tensions'], supervision_state=context['supervision_state'])
            request_context = {key: value for key, value in context.items() if key != 'stable_ability_snapshot'}
            request = self._run_with_memory_recall(actor_id, snapshot,
                lambda memory_override=None: self._l2.prepare_background_state(snapshot, background,
                    **dict(request_context, memory_bundle=context['memory_bundle'] if memory_override is None else memory_override)))
            context['background_payload'] = background
        else:
            request = self._run_with_memory_recall(actor_id, snapshot,
                lambda memory_override=None: self._prepare_siming_l2_request(snapshot, frame['normalized_payload'], context,
                    memory_override=memory_override))
        from app.character_agent.gateway.model_gateway import CharacterModelGateway
        prepared_context = json.loads(request)["context"]
        if prepared_context.get("frame") is not None:
            context["mind_frame"] = prepared_context["frame"]
        frozen = json.loads(CharacterModelGateway.freeze_prepared_request(context))
        return request, frozen

    def _prepare_siming_l3_request(self, actor_id, snapshot, interpretation, context, *, memory_override=None):
        from app.character_agent.models.cognition_proposal import CognitionProposal
        from app.character_agent.models.deep_cognition import DeepCognitionProposal

        deep_action_proposals = []
        current_read_set = dict(self._capture_cognition_pin(actor_id))
        for child_key, receipt in self._session_store.list_receipts(
            actor_id, "cognition_deep_proposal",
        ).items():
            proposal = DeepCognitionProposal.model_validate_json(
                json.dumps(receipt["deep_proposal"]), strict=True,
            )
            proposal_identity = CognitionProposal.model_validate_json(
                json.dumps(receipt["proposal"]), strict=True,
            )
            if (proposal.actor_id != actor_id or proposal.job_id != child_key
                    or proposal_identity.actor_id != actor_id
                    or proposal.proposal_id != proposal_identity.proposal_id
                    or proposal.source_refs != proposal_identity.source_refs
                    or proposal.base_read_set != proposal_identity.base_read_set
                    or proposal.read_set_digest != proposal_identity.read_set_digest
                    or proposal_identity.producer != "deep_model"
                    or proposal_identity.task_class != "deep_reasoning"):
                raise ValueError("deep_proposal_receipt_identity_mismatch")
            if proposal_identity.base_read_set != current_read_set:
                continue
            for action_proposal in proposal.action_proposals:
                deep_action_proposals.append({
                    "proposal_ref": child_key,
                    "expires_at": proposal_identity.expires_at,
                    "action_proposal": action_proposal.model_dump(mode="json"),
                })
        return self._l3.prepare_intent_plan(
            interpretation=interpretation, snapshot=snapshot.model_dump(), profile=self._profile_payload(actor_id),
            commitment_revision=self._active_execution_revision(actor_id),
            memory_bundle=memory_override if memory_override is not None else context['memory_bundle'],
            control_mode=self.get_control_mode(actor_id), working_memory_state=context['working_memory_state'],
            current_goal_state=context['current_goal_state'], goal_state_history=context['goal_state_history'],
            supervision_state=context['supervision_state'], unresolved_tensions=context['unresolved_tensions'],
            background_agenda_state=context['background_agenda_state'],
            effective_profile=context.get('effective_profile'),
            turn_context=(CharacterTurnContext.model_validate(context['turn_context'])
                          if context.get('turn_context') else None),
            capability_envelope=context.get('capability_envelope'),
            cognition_policy=context.get('cognition_policy'),
            frame=(self._restore_cognition_mind_frame(context)),
            deep_action_proposals=tuple(deep_action_proposals))

    @staticmethod
    def _restore_cognition_mind_frame(context):
        from app.character_agent.models.mind_frame import CharacterMindFrame
        if context.get('mind_frame') is None:
            return None  # Legacy durable requests predate the shared frame.
        mind_frame = CharacterMindFrame.model_validate(context['mind_frame'])
        mind_frame.validate_turn(CharacterTurnContext.model_validate(context['turn_context']))
        return mind_frame

    def _freeze_siming_l3_request(self, actor_id: str, frame: dict):
        snapshot = CharacterPrivateWorldSnapshot.model_validate(frame['entry_after']['private_snapshot'])
        interpretation = CharacterInterpretation.model_validate(frame['interpretation'])
        return self._run_with_memory_recall(actor_id, snapshot,
            lambda memory_override=None: self._prepare_siming_l3_request(actor_id, snapshot, interpretation,
                self._cognition_frame_value(frame, 'context'), memory_override=memory_override))

    def _cognition_frame_value(self, frame, field):
        from app.character_agent.services.cognition_frame import read_field
        return read_field(self._session_store, frame, field)

    def _plan_l3_effects(self, frame: dict, output: dict, *, fallback=None):
        from app.character_agent.planning.l3_planner import PreparedCharacterIntentPlan
        from app.character_agent.runtime.session_recovery import goal_state_from_event
        prepared = PreparedCharacterIntentPlan.from_json_value(self._cognition_frame_value(frame, 'l3_prepared'))
        if fallback is None:
            result = self._l3.plan_intent_completion(prepared, output)
            decision = self._l3.decision_from_plan(result, interpretation=prepared.interpretation)
        else:
            decision = CharacterIntentDecision.model_validate(fallback)
        actor_id = frame['actor_id']
        goal = self._plan_goal_state_event(actor_id, decision)
        goals = CharacterGoalStateStore()
        for previous in self._goal_state_store.history(actor_id):
            goals.write(actor_id, previous)
        goals.write(actor_id, goal_state_from_event(actor_id, goal))
        own = {field: self._cognition_digest(value) for field, value in dict(
            goal=goals.read(actor_id), goal_history=goals.history(actor_id),
            policy_consumed=bool(frame.get('policy_id')) if fallback is None else bool(frame.get('policy_id') in self._l3._consumed_behavior_policy_ids)).items()}
        return [dict(event_type='goal_state_event', producer_ts=frame['producer_ts'], payload=goal)], decision.model_dump(mode='json'), own

    def _ingest_siming_output_steps(
        self,
        payload: dict[str, object] | SimingCharacterCompatibilityInput,
    ) -> Generator[CognitionRequest, dict[str, object], list[CharacterGoalCommand]]:
        validated_payload = (
            payload
            if isinstance(payload, SimingCharacterCompatibilityInput)
            else SimingCharacterCompatibilityInput.model_validate(payload)
        )
        normalized_payload = self._normalize_siming_payload(
            validated_payload.model_dump(exclude_none=True)
        )
        actor_id = str(
            normalized_payload.get("target_actor_id")
            or normalized_payload.get("actor_id")
            or ""
        )
        if not self.supports_actor(actor_id):
            return []
        normalized_payload["target_actor_id"] = actor_id
        producer_ts = int(normalized_payload.get("producer_ts", 0) or 0)
        self._refresh_weak_supervision_from_siming(
            actor_id=actor_id,
            payload=normalized_payload,
            producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
        )
        pressure_hint = str(normalized_payload.get("pressure_hint", "") or "").strip()
        if pressure_hint != "":
            self._remember_unresolved_tension(
                actor_id=actor_id,
                category="siming_pressure",
                summary=pressure_hint,
                target_ref=str(normalized_payload.get("target_environment_id", "") or normalized_payload.get("target_object_id", "") or normalized_payload.get("target_actor_id", "") or ""),
                producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
                source_event_id=str(normalized_payload.get("message_id", "") or ""),
                source_stage="siming_output_event",
                priority=0.8,
            )
        if self._is_wake_up_input(normalized_payload):
            self._wake_up_signals[actor_id] = {
                "wake_up_requested": True,
                "salience": float(normalized_payload.get("salience_boost", 0.0) or 0.0),
                "producer_ts": int(normalized_payload.get("producer_ts", 0) or 0),
            }
        self._record_siming_event(normalized_payload)
        snapshot = self._l1.apply_siming_output(normalized_payload)
        self._set_observatory_context(
            actor_id,
            "latest_siming_summary",
            str(normalized_payload.get("presentation_hint", "") or ""),
        )
        self._queue_observatory_stage_event(
            actor_id=actor_id,
            producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
            stage="siming_output_event",
            summary=str(normalized_payload.get("presentation_hint", "") or ""),
            focus_target=self._snapshot_focus_target(snapshot),
            intent_label=str(normalized_payload.get("output_type", "siming_output") or "siming_output"),
            participants=self._participants_for_actor(actor_id, self._snapshot_focus_target(snapshot)),
            detail=dict(normalized_payload),
        )
        memory_record_bundle = self.get_memory_record_bundle(actor_id)
        working_memory_state = self.get_working_memory_state_record(
            actor_id, snapshot.model_dump(), max_entries=self.COGNITION_WORKING_MEMORY_LIMIT
        )
        current_goal_state = self.get_goal_state(actor_id)
        goal_state_history = self.get_goal_state_history(actor_id)
        supervision_state = self.get_supervision_state(actor_id)
        unresolved_tensions = self.get_unresolved_tensions(actor_id)
        self._queue_observatory_snapshot(
            actor_id=actor_id,
            producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
            snapshot=snapshot,
            memory_bundle=memory_record_bundle,
        )
        wake_up_input = self._is_wake_up_input(normalized_payload)
        if self._should_defer_cognition(actor_id, producer_ts) and not wake_up_input:
            self._queue_observatory_stage_event(
                actor_id=actor_id,
                producer_ts=producer_ts,
                stage="cognition_deferred",
                summary="degraded cadence defers cognition refresh",
                focus_target=self._snapshot_focus_target(snapshot),
                intent_label="degraded_mode",
                participants=self._participants_for_actor(actor_id, self._snapshot_focus_target(snapshot)),
                detail={
                    "cognition_interval_ms": self._cadence_policy.cognition_interval_ms,
                    "degraded_mode": self._cadence_policy.degraded_mode,
                },
            )
            return []
        if wake_up_input:
            self._last_cognition_tick_ms[actor_id] = producer_ts
            self._queue_observatory_stage_event(
                actor_id=actor_id,
                producer_ts=producer_ts,
                stage="wake_up",
                summary="high-salience siming input wakes cognition inside degraded cadence",
                focus_target=self._snapshot_focus_target(snapshot),
                intent_label="high_salience_siming",
                participants=self._participants_for_actor(actor_id, self._snapshot_focus_target(snapshot)),
                detail={
                    "salience_boost": normalized_payload.get("salience_boost"),
                    "reason_scope": str(normalized_payload.get("reason_scope", "") or ""),
                    "pressure_hint": str(normalized_payload.get("pressure_hint", "") or ""),
                },
            )
        turn = self._begin_canonical_turn(
            actor_id=actor_id,
            source_event_ref=str(normalized_payload.get("message_id", "") or ""),
            producer_ts=producer_ts,
            causation_id=str(normalized_payload.get("causation_id", "") or ""),
            correlation_id=str(normalized_payload.get("correlation_id", "") or ""),
        )
        if "execution" in turn.stage_refs:
            return []
        cognition_contract = {}
        interpretation = yield from self._interpret_with_continuity_floor(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=snapshot,
            control_mode=self.get_control_mode(actor_id),
            source_stage="siming_output_event",
            frozen_context=cognition_contract,
            run_model=lambda memory_override=None: (cognition_contract.update(self._freeze_turn_cognition_contract(actor_id, snapshot, turn)) or self._prepare_siming_l2_request(snapshot, normalized_payload,
                dict(memory_bundle=memory_record_bundle, control_mode=self.get_control_mode(actor_id),
                    working_memory_state=working_memory_state, current_goal_state=current_goal_state,
                    goal_state_history=goal_state_history, supervision_state=supervision_state,
                    unresolved_tensions=unresolved_tensions, background_agenda_state=self.get_background_agenda_state(actor_id),
                    turn_context=turn, **{key: value for key, value in cognition_contract.items() if key != "stable_ability_snapshot"}),
                memory_override=memory_override)),
        )
        turn = self._turn_coordinator.append_stage(
            context=turn,
            stage="context",
            payload={"l1_snapshot": snapshot.model_dump(mode="json")},
            producer_ts=producer_ts,
        )
        turn = self._turn_coordinator.append_stage(
            context=turn,
            stage="interpretation",
            payload=interpretation.model_dump(mode="json"),
            producer_ts=producer_ts,
        )
        if interpretation.cognition_status == "model":
            self._apply_cognition_update(
                actor_id=actor_id,
                producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
                interpretation=interpretation,
            )
        self._record_interpretation_event(
            actor_id,
            int(normalized_payload.get("producer_ts", 0) or 0),
            interpretation,
        )
        self._set_observatory_context(actor_id, "interpretation_summary", interpretation.interpreted_summary)
        self._queue_observatory_stage_event(
            actor_id=actor_id,
            producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
            stage="interpretation",
            summary=interpretation.interpreted_summary,
            focus_target=str(interpretation.attention_target or self._snapshot_focus_target(snapshot)),
            intent_label=interpretation.interpretation_type,
            participants=self._participants_for_actor(actor_id, str(interpretation.attention_target or self._snapshot_focus_target(snapshot))),
            detail=interpretation.model_dump(),
        )
        self._queue_observatory_snapshot(
            actor_id=actor_id,
            producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
            snapshot=snapshot,
            memory_bundle=memory_record_bundle,
        )
        behavior_policy_snapshot = self._behavior_policy_store.accepted_snapshot(
            actor_id, now=producer_ts
        )
        decision = yield from self._select_intent_with_continuity_floor(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=snapshot,
            interpretation=interpretation,
            control_mode=self.get_control_mode(actor_id),
            source_stage="siming_output_event",
            run_model=lambda memory_override=None: self._prepare_siming_l3_request(
                actor_id, snapshot, interpretation,
                dict(memory_bundle=memory_record_bundle, working_memory_state=working_memory_state,
                    current_goal_state=current_goal_state, goal_state_history=goal_state_history,
                    supervision_state=supervision_state, unresolved_tensions=unresolved_tensions,
                    background_agenda_state=self.get_background_agenda_state(actor_id),
                    turn_context=turn, **cognition_contract),
                memory_override=memory_override),
        )
        self._consume_behavior_policy_for_turn(
            behavior_policy_snapshot, turn_id=turn.turn_id, producer_ts=producer_ts, decision=decision,
            causation_id=turn.causation_id, correlation_id=turn.correlation_id,
        )
        turn = self._turn_coordinator.append_stage(
            context=turn,
            stage="goal",
            payload=(decision.active_goal_frame or self._decision_goal_frame(decision)).model_dump(mode="json"),
            producer_ts=producer_ts,
        )
        turn = self._turn_coordinator.append_stage(
            context=turn,
            stage="intent",
            payload={
                "selected_intent": decision.selected_intent,
                "rationale": decision.rationale,
                "planning_status": decision.planning_status,
            },
            producer_ts=producer_ts,
        )
        self._record_goal_state_event(actor_id, int(normalized_payload.get("producer_ts", 0) or 0), decision)
        self._set_observatory_context(actor_id, "decision_summary", decision.selected_intent)
        self._queue_observatory_stage_event(
            actor_id=actor_id,
            producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
            stage="decision",
            summary=decision.rationale or interpretation.interpreted_summary,
            focus_target=str(interpretation.attention_target or self._snapshot_focus_target(snapshot)),
            intent_label=decision.selected_intent,
            participants=self._participants_for_actor(actor_id, str(interpretation.attention_target or self._snapshot_focus_target(snapshot))),
            detail=decision.model_dump(),
        )
        self._queue_observatory_snapshot(
            actor_id=actor_id,
            producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
            snapshot=snapshot,
            memory_bundle=memory_record_bundle,
        )
        if self.get_control_mode(actor_id) == "player_priority_assisted":
            packet = (
                self._continuity_floor_suggestion_packet(
                    actor_id=actor_id,
                    producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
                    interpretation=interpretation,
                    decision=decision,
                )
                if decision.planning_status == "continuity_floor"
                else (yield from self._planner_suggestion_packet(
                    actor_id=actor_id,
                    producer_ts=int(normalized_payload.get("producer_ts", 0) or 0),
                    interpretation=interpretation,
                    working_memory_state=working_memory_state,
                    turn_context=turn,
                    cognition_contract={key: cognition_contract[key] for key in
                        ("effective_profile", "capability_envelope", "cognition_policy")},
                ))
            )
            self._pending_suggestions.append(packet)
            return []
        execution_plan = self._record_execution_plan(
            actor_id,
            int(normalized_payload.get("producer_ts", 0) or 0),
            snapshot,
            interpretation,
            decision,
            causation_id=str(normalized_payload.get("causation_id", "") or ""),
            correlation_id=str(normalized_payload.get("correlation_id", "") or ""),
            turn_context=turn,
        )
        return self.filter_commands_for_actor(
            actor_id,
            self._l4.build_commands_from_execution_plan(execution_plan),
        )

    def supports_actor(self, actor_id: str) -> bool:
        return actor_id in self._supported_actor_ids

    def supports_continuity_actor(self, actor_id: str) -> bool:
        """Return whether Character Core can persist dormant continuity for an actor."""
        return actor_id in self._supported_actor_ids or actor_id in self._continuity_actor_ids

    def character_identity_digest(self, actor_id: str) -> str:
        if not self.supports_actor(actor_id):
            raise ValueError(f"unsupported actor_id: {actor_id}")
        return self._profile_registry.authored_identity_digest(f"character:{actor_id}")

    def get_continuity_revision(self, actor_id: str) -> int:
        if not self.supports_continuity_actor(actor_id):
            raise ValueError(f"unsupported actor_id: {actor_id}")
        return int(self._continuity_revisions.get(actor_id, 0))

    def get_character_continuity_receipt(self, actor_id: str, *, idempotency_key: str) -> CharacterContinuityReceipt | None:
        """从原提交事件核验消费凭据；恢复游标不能接受调用者自签 receipt。"""
        if not self.supports_continuity_actor(actor_id):
            raise ValueError(f"unsupported actor_id: {actor_id}")
        raw = self._session_store.read_receipt(actor_id, kind="continuity", key=idempotency_key)
        if raw is None:
            return None
        receipt = CharacterContinuityReceipt.model_validate(raw)
        event = self._session_store.read_committed_event_for_receipt(actor_id, kind="continuity", key=idempotency_key)
        commit = event.get("payload", {}).get("continuity_commit", {}) if event is not None else {}
        if (event is None or event.get("event_type") != "character_simulation_seed_event"
                or receipt.actor_ref != f"character:{actor_id}" or receipt.status != "committed"
                or commit.get("idempotency_key") != idempotency_key
                or self._cognition_digest(commit.get("receipt")) != self._cognition_digest(raw)):
            raise ValueError("character_continuity_receipt_invalid")
        return receipt

    def get_character_activation_lock(self, actor_id: str):
        """读取 Core 当前绑定的原 authority 凭据，交接不能借用其他 world 的锁。"""
        if not self.supports_continuity_actor(actor_id):
            raise ValueError(f"unsupported actor_id: {actor_id}")
        return self._activation_authority.active_lock(world_ref=self._activation_world_ref,
            profile_ref=f"character:{actor_id}") if self._activation_authority is not None else None

    def _owner_cursor_for(self, command: CharacterContinuityCommand) -> int:
        """Highest confirmed owner stream revision carried by this command.

        ``owner_cursor`` is a logical tick for display, but it must come from the
        owner stream vector rather than from the world tick: collapsing them is
        what previously made all cursors indistinguishable.
        """
        vector = command.source_revision_vector
        if not vector:
            return 0
        return max(int(revision) for revision in vector.values())

    def get_character_memory_cursor(self, actor_id: str) -> int:
        """Highest tick whose memory has actually been materialized.

        Advancing this reflects a committed five-pool write, so it must stay at
        zero until materialization succeeds for at least one candidate.
        """
        receipts = [
            *self._session_store.list_receipts(actor_id, "materialization").values(),
            *self._session_store.list_receipts(actor_id, "materialization_after_defer").values(),
        ]
        committed = [
            CharacterMemoryMaterializationReceipt.model_validate(value)
            for value in receipts
        ]
        cursors = [
            receipt.memory_cursor
            for receipt in committed
            if receipt.status in {"committed", "idempotent_replay"} and receipt.memory_cursor
        ]
        return max(cursors) if cursors else 0

    def get_character_simulation_cursor(self, actor_id: str) -> int:
        """读取原 Core 最近的实际连续性回执，不把世界事件序号当仿真 tick。"""
        revision = self.get_continuity_revision(actor_id)
        if revision == 0:
            return 0
        event = self._session_store.last_event(actor_id, event_type="character_simulation_seed_event")
        key = event.get("payload", {}).get("continuity_commit", {}).get("idempotency_key") if event else None
        receipt = self.get_character_continuity_receipt(actor_id, idempotency_key=key) if key else None
        if receipt is None or receipt.character_revision_after != revision:
            raise ValueError("character_continuity_cursor_unavailable")
        return receipt.simulation_tick_cursor

    def get_shared_module_state(self, actor_id: str) -> dict[str, dict[str, object]]:
        """Return Character Core's replayable shared modules, never private cognition."""
        if not self.supports_continuity_actor(actor_id):
            raise ValueError(f"unsupported actor_id: {actor_id}")
        return deepcopy(self._shared_module_states.get(actor_id, {}))

    def activation_lock_is_active(self, actor_id: str) -> bool:
        """Expose the existing activation lock without leaking authority state."""
        if not self.supports_actor(actor_id):
            raise ValueError(f"unsupported actor_id: {actor_id}")
        authority = self._activation_authority
        return bool(
            authority is not None
            and authority.is_lock_active(
                world_ref=self._activation_world_ref,
                profile_ref=f"character:{actor_id}",
            )
        )

    def activate_actor(
        self,
        actor_id: str,
        decision: ActivationDecision,
        *,
        producer_ts: int,
        cognition_callback: Callable[[], object] | None = None,
    ) -> ActivationReceipt:
        # 旧同步入口沿用相同 lease；异步调用者直接 begin/finish，不在网络等待时持锁。
        with self._sync_cognition_lock:
            handle, receipt = self.begin_actor_activation(actor_id, decision, producer_ts=producer_ts)
            if handle is None:
                return receipt
            try:
                self._sync_activation_handles[actor_id] = handle
                if cognition_callback is not None:
                    cognition_callback()
            except BaseException as error:
                self._abort_actor_activation(handle, error)
                raise
            finally:
                self._sync_activation_handles.pop(actor_id, None)
            return self.finish_actor_activation(handle, reason="completed").model_copy(
                update={"lock_scope": "synchronous_callback"})

    def begin_actor_activation(
        self, actor_id: str, decision: ActivationDecision, *, producer_ts: int,
        deadline_monotonic: float | None = None, activation_kind: str = "foreground",
    ) -> tuple[ActivationHandle | None, ActivationReceipt]:
        """Owner 获取跨阶段 lease；所有 admission 拒绝均先于锁和私有记忆写入。"""
        self._assert_cognition_owner()
        if activation_kind not in {"foreground", "background", "siming"}:
            raise ValueError("unsupported activation_kind")
        profile_ref = f"character:{actor_id}"
        authority = self._activation_authority
        deadline = monotonic() + 60.0 if deadline_monotonic is None else deadline_monotonic
        if not math.isfinite(deadline):
            raise ValueError("activation deadline must be finite")
        reason = None
        if authority is None:
            reason = "activation_authority_unavailable"
        elif not self.supports_actor(actor_id):
            reason = "unsupported_actor"
        elif decision.actor_id != actor_id or decision.state != "active":
            reason = "activation_decision_not_active"
        elif deadline <= monotonic():
            reason = "activation_deadline_expired"
        elif self._activation_ending:
            reason = "activation_cleanup_pending"
        elif actor_id in self._activation_handles or actor_id in self._pending_cognition:
            reason = "activation_lock_conflict"
        elif len(set(self._activation_handles) | set(self._pending_cognition)) >= 4:
            reason = "activation_capacity"
        elif authority.is_lock_active(world_ref=self._activation_world_ref, profile_ref=profile_ref):
            reason = "activation_lock_conflict"
        if reason:
            return None, ActivationReceipt(committed=False, status="requeued", profile_ref=profile_ref,
                                           zero_write=True, stop_reason=reason)
        if decision.load_private_memory:
            self._validate_materialization_tick(producer_ts)
        stream = f"population:{self._activation_world_ref}"
        receipt = authority.lock(
            world_ref=self._activation_world_ref,
            profile_ref=profile_ref,
            expected_revision=authority.store.get_stream_head(stream),
        )
        if not receipt.committed:
            return None, receipt.model_copy(update={"status": "requeued", "stop_reason": "activation_lock_conflict"})
        handle = ActivationHandle(actor_id, self._activation_world_ref, f"lock:{self._activation_world_ref}:{profile_ref}",
                                  uuid4().hex, self._activation_generation, deadline, activation_kind)
        self._activation_handles[actor_id] = handle
        self._activation_owner_thread = get_ident()
        try:
            if decision.load_private_memory:
                self.materialize_pending_seed_memories(actor_id, producer_ts)
        except BaseException as error:
            self._abort_actor_activation(handle, error)
            raise
        return handle, receipt.model_copy(update={"lock_scope": "asynchronous_turn", "lock_released": False})

    def activation_is_current(self, lock_ref: str, token: str) -> bool:
        self._assert_cognition_owner()
        return any(handle.lock_ref == lock_ref and handle.token == token
                   and handle.generation == self._activation_generation
                   and token not in self._activation_ending and monotonic() < handle.deadline_monotonic
                   and self.activation_lock_is_active(handle.actor_id)
                   for handle in self._activation_handles.values())

    def pending_actor_activations(self) -> tuple[ActivationHandle, ...]:
        self._assert_cognition_owner()
        return tuple(self._activation_handles.values())

    def activation_is_background(self, actor_id: str) -> bool:
        """Return whether the actor's current lease belongs to background cognition."""
        self._assert_cognition_owner()
        handle = self._activation_handles.get(actor_id)
        return bool(handle is not None and handle.activation_kind == "background")

    def activation_is_non_player(self, actor_id: str) -> bool:
        """Return whether the current lease is an asynchronous non-player turn."""
        self._assert_cognition_owner()
        handle = self._activation_handles.get(actor_id)
        return bool(handle is not None and handle.activation_kind in {"background", "siming"})

    def finish_actor_activation(self, handle: ActivationHandle, *, reason: str) -> ActivationReceipt:
        """结束请求先失效 token；释放失败保留清理义务，旧 handle 不能释放新持有者。"""
        self._assert_cognition_owner()
        previous = self._activation_receipts.get(handle.token)
        if previous is not None and previous[0] == handle:
            return previous[1].model_copy(update={"zero_write": True, "idempotency_status": "duplicate_replayed"}, deep=True)
        if self._activation_handles.get(handle.actor_id) != handle:
            return ActivationReceipt(committed=False, status="rejected", profile_ref=f"character:{handle.actor_id}",
                                     zero_write=True, stop_reason="activation_token_invalid")
        self._activation_ending.add(handle.token)
        authority = self._activation_authority
        release = authority.release_lock(lock_ref=handle.lock_ref,
            expected_revision=authority.store.get_stream_head(f"population:{handle.world_ref}"))
        if not release.committed:
            return release.model_copy(update={"status": "requeued", "lock_scope": "asynchronous_turn", "lock_released": False})
        receipt = release.model_copy(update={"status": "active" if reason == "completed" else "requeued",
                                             "lock_scope": "asynchronous_turn", "lock_released": True})
        self._activation_handles.pop(handle.actor_id)
        self._activation_ending.discard(handle.token)
        if not self._activation_handles:
            self._activation_owner_thread = None
        self._activation_receipts[handle.token] = (handle, receipt.model_copy(deep=True))
        while len(self._activation_receipts) > 32:
            self._activation_receipts.popitem(last=False)
        return receipt

    def _abort_actor_activation(self, handle: ActivationHandle, error: BaseException) -> None:
        try:
            self.finish_actor_activation(handle, reason="failed")
        except BaseException as cleanup_error:
            raise error from cleanup_error

    def reset_actor_activations(self) -> None:
        self._assert_cognition_owner()
        first_error = None
        for handle in tuple(self._activation_handles.values()):
            try:
                receipt = self.finish_actor_activation(handle, reason="reset")
                if not receipt.lock_released:
                    raise RuntimeError(receipt.stop_reason or "activation_release_failed")
            except Exception as error:
                first_error = first_error or error
        self._activation_generation = uuid4().hex
        self._activation_receipts.clear()
        if first_error is not None:
            raise first_error

    def set_target_catalog_resolver(self, resolver: Callable[[CharacterPrivateWorldSnapshot], list[dict[str, object]]]) -> None:
        self._l1._target_catalog_resolver = resolver

    def set_action_capability_reader(
        self, reader: Callable[[str], tuple[ActionCapabilityProjection, int, int] | None],
    ) -> None:
        """Bind a host reader for the projection, its clock tick and cancellation generation."""
        self._action_capability_reader = reader

    def publish_action_capability_snapshot(
        self,
        projection: ActionCapabilityProjection,
        *,
        actor_ref: str,
        allowed_actor_refs: tuple[str, ...],
        capability_tick: int,
        cancellation_generation: int,
        binding_revision: str,
        connection_epoch: int,
        clock_domain: str,
        session_ref: str = "",
        session_lease_expires_at: int | None = None,
    ) -> dict[str, object]:
        """Publish a session-authorized UE snapshot to this runtime's existing reader owner."""
        actor_id = projection.actor_id
        if actor_ref != f"character:{actor_id}" or actor_ref not in allowed_actor_refs:
            raise ValueError("capability_actor_scope_denied")
        if (type(capability_tick) is not int or type(cancellation_generation) is not int
                or capability_tick < 0 or cancellation_generation < 0
                or type(connection_epoch) is not int or connection_epoch < 1
                or not binding_revision.strip() or not clock_domain.strip()
                or ((session_ref == "") != (session_lease_expires_at is None))
                or (session_lease_expires_at is not None
                    and type(session_lease_expires_at) is not int)):
            raise ValueError("capability_snapshot_identity_invalid")
        if capability_tick >= projection.expires_at:
            raise ValueError("capability_snapshot_expired")
        with self._action_capability_snapshot_lock:
            previous = self._action_capability_snapshot_identity.get(actor_id)
            current = self._action_capability_snapshots.get(actor_id)
            if previous is not None:
                if connection_epoch < previous["connection_epoch"]:
                    raise ValueError("capability_snapshot_epoch_stale")
                if connection_epoch == previous["connection_epoch"] and current is not None:
                    if capability_tick < current[1]:
                        raise ValueError("capability_snapshot_tick_stale")
                    if cancellation_generation < current[2]:
                        raise ValueError("capability_snapshot_generation_stale")
                if (connection_epoch == previous["connection_epoch"]
                        and projection.revision == current[0].revision
                        and projection != current[0]):
                    raise ValueError("capability_snapshot_revision_conflict")
            self._action_capability_snapshots[actor_id] = (
                projection, capability_tick, cancellation_generation,
            )
            self._action_capability_snapshot_identity[actor_id] = {
                "binding_revision": binding_revision,
                "connection_epoch": connection_epoch,
                "clock_domain": clock_domain,
                "session_ref": session_ref,
                "session_lease_expires_at": session_lease_expires_at,
            }
        return {"accepted": True, "actor_ref": actor_ref, "revision": projection.revision}

    def invalidate_action_capability_snapshots(self, *, session_ref: str) -> None:
        with self._action_capability_snapshot_lock:
            actors = [actor_id for actor_id, identity in self._action_capability_snapshot_identity.items()
                      if identity["session_ref"] == session_ref]
            for actor_id in actors:
                self._action_capability_snapshot_identity.pop(actor_id, None)
                self._action_capability_snapshots.pop(actor_id, None)

    def action_capability_snapshot_identity(self, actor_id: str) -> dict[str, object] | None:
        with self._action_capability_snapshot_lock:
            identity = self._action_capability_snapshot_identity.get(actor_id)
            return dict(identity) if identity is not None else None

    def _read_published_action_capability_snapshot(
        self, actor_id: str,
    ) -> tuple[ActionCapabilityProjection, int, int] | None:
        with self._action_capability_snapshot_lock:
            identity = self._action_capability_snapshot_identity.get(actor_id)
            if (identity is not None and identity["session_lease_expires_at"] is not None
                    and time() >= identity["session_lease_expires_at"]):
                self._action_capability_snapshot_identity.pop(actor_id, None)
                self._action_capability_snapshots.pop(actor_id, None)
                return None
            return self._action_capability_snapshots.get(actor_id)

    def read_action_capability_snapshot(self, actor_id: str) -> tuple[ActionCapabilityProjection, int, int] | None:
        if self._action_capability_reader is None:
            return None
        snapshot = self._action_capability_reader(actor_id)
        if snapshot is None:
            return None
        projection, tick, generation = snapshot
        if projection.actor_id != actor_id or tick >= projection.expires_at:
            return None
        return projection, tick, generation

    def review_deep_composite_choice(
        self, *, actor_id: str, child_key: str, action_proposal_id: str,
    ) -> CompositeActionPlan:
        """Review an explicit choice against the committed draft and the current host snapshot."""
        self._assert_cognition_owner()
        receipt = self._session_store.read_receipt(
            actor_id, kind="cognition_deep_proposal", key=child_key,
        )
        if receipt is None:
            raise ValueError("deep_composite_receipt_missing")
        proposal = receipt["deep_proposal"]
        if proposal["actor_id"] != actor_id:
            raise ValueError("deep_composite_actor_mismatch")
        if time() >= receipt["proposal"]["expires_at"]:
            raise ValueError("deep_composite_proposal_expired")
        choices = [
            action for action in proposal["action_proposals"]
            if action["proposal_id"] == action_proposal_id
        ]
        if len(choices) != 1 or choices[0].get("composite_plan") is None:
            raise ValueError("deep_composite_choice_missing")
        plan = CompositeActionPlan.model_validate(choices[0]["composite_plan"])
        snapshot = self.read_action_capability_snapshot(actor_id)
        if snapshot is None:
            raise ValueError("deep_composite_capability_snapshot_unavailable")
        projection, tick, generation = snapshot
        result = validate_composite_action_plan(
            plan, projection, now=tick, cancellation_generation=generation,
        )
        if not result.accepted:
            raise ValueError(",".join(result.errors))
        return plan

    def set_activation_authority(self, authority: ProfileActivationAuthority, *, world_ref: str | None = None) -> None:
        if world_ref is not None and not world_ref.startswith("world:"):
            raise ValueError("activation_world_ref_invalid")
        new_world_ref = world_ref if world_ref is not None else "world:default"
        if self._activation_handles and authority is not self._activation_authority:
            raise RuntimeError("cannot replace authority while activation cleanup is pending")
        if self._activation_handles and new_world_ref != self._activation_world_ref:
            raise RuntimeError("cannot replace world while activation cleanup is pending")
        self._activation_authority = authority
        self._activation_world_ref = new_world_ref

    def record_character_perceived_event_without_cognition(self, event: CharacterPerceivedEvent) -> None:
        if not self.supports_actor(event.actor_id):
            return
        self._record_character_perceived_event(event)
        self._record_relational_belief_from_perceived_event(event)

    def get_private_snapshot(self, actor_id: str):
        return self._l1.get_snapshot(actor_id)

    def ingest_canonical_percept_bundle(self, bundle: CanonicalPerceptBundle) -> CharacterPrivateWorldSnapshot:
        if not self.supports_actor(bundle.subject_id):
            raise ValueError(f"unsupported actor_id: {bundle.subject_id}")
        snapshot = self._l1.apply_canonical_percept_bundle(bundle)
        stored = self._append_session_event(
            actor_id=bundle.subject_id,
            event_type="canonical_percept_bundle",
            producer_ts=snapshot.producer_ts,
            payload=bundle.model_dump(),
        )
        self._project_session_event(stored)
        self._queue_observatory_stage_event(
            actor_id=bundle.subject_id,
            producer_ts=snapshot.producer_ts,
            stage="canonical_percept_bundle_consumed",
            summary="L1 world fact bundle consumed into private snapshot",
            focus_target=self._snapshot_focus_target(snapshot),
            intent_label="l1_world_fact",
            participants=self._participants_for_actor(bundle.subject_id, self._snapshot_focus_target(snapshot)),
            detail=bundle.model_dump(),
        )
        self._queue_observatory_snapshot(
            actor_id=bundle.subject_id,
            producer_ts=snapshot.producer_ts,
            snapshot=snapshot,
        )
        return snapshot

    def get_session_timeline(self, actor_id: str) -> list[dict[str, object]]:
        return self._session_timeline_after(actor_id, 0)

    def read_recorded_execution_contract(
        self, actor_id: str, contract_ref: str,
    ) -> CharacterExecutionContract:
        for event in self.get_session_timeline(actor_id):
            if event.get("event_type") != "character_agent_execution_request":
                continue
            payload = event.get("payload")
            if not isinstance(payload, dict):
                continue
            raw = payload.get("execution_contract", payload)
            if not isinstance(raw, dict) or raw.get("idempotency_key") != contract_ref:
                continue
            contract = CharacterExecutionContract.model_validate(raw)
            if contract.actor_id != actor_id or event.get("actor_id") != actor_id:
                raise ValueError("execution_source_mismatch")
            self.verify_recorded_execution_contract(contract)
            return contract
        raise ValueError("execution_source_missing")

    def verify_recorded_execution_contract(self, contract: CharacterExecutionContract) -> str:
        """Bind ingress to the original session contract; this grants no world authority."""
        actor_id = contract.actor_id
        with self._session_store.transaction():
            if actor_id in self._recovery_blocked_actor_ids:
                raise ValueError("execution_recovery_required")
            expected = contract.model_dump(mode="json")
            source_event_id = ""
            for event in self.get_session_timeline(actor_id):
                if event.get("event_type") != "character_agent_execution_request":
                    continue
                payload = event.get("payload")
                if not isinstance(payload, dict):
                    continue
                raw = payload.get("execution_contract", payload)
                if not isinstance(raw, dict) or raw.get("idempotency_key") != contract.idempotency_key:
                    continue
                if event.get("actor_id") != actor_id:
                    raise ValueError("execution_source_mismatch")
                try:
                    recorded = CharacterExecutionContract.model_validate(raw)
                except ValueError as error:
                    raise ValueError("execution_source_invalid") from error
                if recorded.model_dump(mode="json") != expected:
                    raise ValueError("execution_source_mismatch")
                source_event_id = source_event_id or str(event["event_id"])
            if not source_event_id:
                raise ValueError("execution_source_missing")
            return source_event_id

    def offer_execution_dispatch(self, contract: CharacterExecutionContract, *,
                                 process_epoch: str, now_ms: int) -> dict[str, object]:
        """Internal egress admission, persisted separately from deterministic L4 plans."""
        with self._session_store.transaction():
            source = self.verify_recorded_execution_contract(contract)
            for event in self.get_session_timeline(contract.actor_id):
                if (event.get("event_type") == "character_agent_execution_dispatch_offered"
                        and event["payload"].get("execution_key") == contract.idempotency_key):
                    return deepcopy(event["payload"])
            if (contract.deep_action_proposal_expires_at is not None
                    and time() >= contract.deep_action_proposal_expires_at):
                raise ValueError("deep_composite_proposal_expired")
            if contract.composite_action_plan is not None:
                snapshot = self.read_action_capability_snapshot(contract.actor_id)
                if snapshot is None:
                    raise ValueError("composite_capability_snapshot_required")
                projection, tick, generation = snapshot
                validation = validate_composite_action_plan(
                    contract.composite_action_plan,
                    projection,
                    now=tick,
                    cancellation_generation=generation,
                )
                if not validation.accepted:
                    raise ValueError(",".join(validation.errors))
            payload = dict(execution_key=contract.idempotency_key, source_event_ref=source,
                           process_epoch=process_epoch, offered_at_ms=now_ms, lease_ms=1000)
            self._append_session_event(actor_id=contract.actor_id,
                event_type="character_agent_execution_dispatch_offered",
                producer_ts=contract.producer_ts, payload=payload)
            return deepcopy(payload)

    def revoke_execution_dispatches(self, dispatches, *, reason: str,
                                    producer_ts: int) -> None:
        if (not dispatches or not isinstance(reason, str) or not reason.strip()
                or type(producer_ts) is not int or producer_ts < 0
                or len(set(dispatches)) != len(dispatches)):
            raise ValueError("execution_dispatch_revocation_invalid")
        with self._session_store.transaction():
            timelines = {actor_id: self.get_session_timeline(actor_id)
                         for actor_id, _ in dispatches}
            pending = []
            for actor_id, execution_key in dispatches:
                if not actor_id or not execution_key:
                    raise ValueError("execution_dispatch_revocation_invalid")
                timeline = timelines[actor_id]
                offered = any(
                    event.get("event_type") == "character_agent_execution_dispatch_offered"
                    and event.get("payload", {}).get("execution_key") == execution_key
                    for event in timeline
                )
                prior = next((event.get("payload", {}) for event in timeline
                    if event.get("event_type") == "character_agent_execution_dispatch_revoked"
                    and event.get("payload", {}).get("execution_key") == execution_key), None)
                if prior is not None:
                    continue
                if not offered:
                    raise ValueError("execution_dispatch_offer_missing")
                pending.append((actor_id, execution_key))
            for actor_id, execution_key in pending:
                self._append_session_event(actor_id=actor_id,
                    event_type="character_agent_execution_dispatch_revoked",
                    producer_ts=producer_ts,
                    payload={"execution_key": execution_key, "reason": reason})

    def verify_execution_dispatch(self, contract: CharacterExecutionContract, *,
                                  process_epoch: str, now_ms: int) -> None:
        source = self.verify_recorded_execution_contract(contract)
        latest_key = ""
        offers = []
        revoked = False
        for event in self.get_session_timeline(contract.actor_id):
            payload = event.get("payload", {})
            if event.get("event_type") == "character_agent_execution_request":
                raw = payload.get("execution_contract", payload)
                # A later legacy request also supersedes the old canonical dispatch.
                latest_key = str(raw.get("idempotency_key", "")) if isinstance(raw, dict) else ""
            elif (event.get("event_type") == "character_agent_execution_dispatch_offered"
                  and payload.get("execution_key") == contract.idempotency_key):
                offers.append(payload)
            elif (event.get("event_type") == "character_agent_execution_dispatch_revoked"
                  and payload.get("execution_key") == contract.idempotency_key):
                revoked = True
        if revoked:
            raise ValueError("execution_dispatch_revoked")
        if latest_key != contract.idempotency_key or len(offers) != 1:
            raise ValueError("execution_dispatch_missing_or_superseded")
        offer = offers[0]
        if (offer.get("source_event_ref") != source or offer.get("process_epoch") != process_epoch
                or type(offer.get("offered_at_ms")) is not int or offer.get("lease_ms") != 1000
                or not 0 <= now_ms - offer["offered_at_ms"] <= 1000):
            raise ValueError("execution_dispatch_expired_or_foreign")

    def begin_embodied_episode(
        self,
        *,
        turn: CharacterTurnContext,
        candidate: CandidateActionObservation,
        pre_capture_ref: str,
        producer_ts: int | None = None,
    ) -> EmbodiedEpisodeRecord:
        """Persist an actor-private episode reference before authority execution.

        This is deliberately an actor timeline event, not a settlement write.
        The execution contract and its authority route remain independently
        owned by the existing runtime boundary.
        """
        episode = self._embodied_episode_service.begin(turn, candidate, pre_capture_ref)
        existing = self._embodied_episodes.get(episode.episode_ref)
        if existing is not None:
            if existing != episode:
                raise ValueError("embodied episode idempotency conflict")
            return existing
        timestamp = turn.producer_ts if producer_ts is None else producer_ts
        self._append_session_event(
            actor_id=turn.actor_id,
            event_type="character_embodied_episode_begun",
            producer_ts=timestamp,
            payload={"turn_id": turn.turn_id, "episode_ref": episode.episode_ref, "record": episode.model_dump(mode="json")},
        )
        self._embodied_episodes[episode.episode_ref] = episode
        return episode

    def complete_embodied_episode(
        self,
        *,
        episode: EmbodiedEpisodeRecord,
        authority_result: object | None,
        post_capture_ref: str,
        observed_state: str,
        producer_ts: int,
    ) -> EmbodiedEpisodeRecord:
        """Record evaluated evidence and a recovery candidate without settlement."""
        persisted: EmbodiedEpisodeRecord | None = None
        for event in self.get_session_timeline(episode.actor_id):
            payload = event.get("payload", {}) if isinstance(event, dict) else {}
            if event.get("event_type") != "character_embodied_episode_begun" or not isinstance(payload, dict):
                continue
            if payload.get("episode_ref") != episode.episode_ref:
                continue
            record = payload.get("record")
            if isinstance(record, dict):
                persisted = EmbodiedEpisodeRecord.model_validate(record)
                break
        if persisted is None:
            persisted = self._embodied_episodes.get(episode.episode_ref)
        if persisted is None or persisted.actor_id != episode.actor_id or persisted.turn_id != episode.turn_id:
            raise ValueError("actor-private episode is unknown or does not match persisted begin record")
        if persisted != episode:
            raise ValueError("actor-private episode is unknown or does not match persisted begin record")
        completion_key = self._embodied_episode_service.completion_identity(
            episode, authority_result, post_capture_ref
        )
        completed = self._embodied_episode_service.complete(
            episode, authority_result, post_capture_ref, observed_state
        )
        prior_completion: EmbodiedEpisodeRecord | None = None
        for event in self.get_session_timeline(episode.actor_id):
            payload = event.get("payload", {}) if isinstance(event, dict) else {}
            if not isinstance(payload, dict) or payload.get("episode_ref") != episode.episode_ref:
                continue
            record = payload.get("record")
            if event.get("event_type") == "character_embodied_episode_completed" and isinstance(record, dict):
                candidate_record = EmbodiedEpisodeRecord.model_validate(record)
                if candidate_record.completion_idempotency_key == completion_key:
                    prior_completion = candidate_record
                    break
                raise ValueError("embodied_episode_completion_replay_conflict")
        if prior_completion is not None:
            if prior_completion != completed:
                raise ValueError("embodied_episode_completion_replay_conflict")
            return prior_completion
        self._append_session_event(
            actor_id=completed.actor_id,
            event_type="character_embodied_episode_completed",
            producer_ts=producer_ts,
            payload={
                "turn_id": completed.turn_id,
                "episode_ref": completed.episode_ref,
                "completion_idempotency_key": completed.completion_idempotency_key,
                "record": completed.model_dump(mode="json"),
            },
        )
        self._embodied_episodes[completed.episode_ref] = completed
        if completed.failure_class is not None:
            self._append_session_event(
                actor_id=completed.actor_id,
                event_type="character_embodied_episode_recovery_candidate",
                producer_ts=producer_ts,
                payload={
                    "turn_id": completed.turn_id,
                    "episode_ref": completed.episode_ref,
                    "failure_class": completed.failure_class,
                    "reobserve_required": completed.reobserve_required,
                    "candidate": completed.recovery_candidate,
                    "evidence_refs": list(completed.evidence_refs),
                },
            )
            if completed.reobserve_required:
                self._append_session_event(
                    actor_id=completed.actor_id,
                    event_type="character_embodied_episode_observation_requested",
                    producer_ts=producer_ts,
                    payload={
                        "turn_id": completed.turn_id,
                        "episode_ref": completed.episode_ref,
                        "target_ref": completed.candidate.target_ref,
                        "reason": completed.failure_class,
                        "evidence_refs": list(completed.evidence_refs),
                    },
                )
        return completed

    def get_embodied_episode(self, actor_id: str, episode_ref: str) -> EmbodiedEpisodeRecord | None:
        episode = self._embodied_episodes.get(episode_ref)
        if episode is not None and episode.actor_id == actor_id:
            return episode
        for event in reversed(self.get_session_timeline(actor_id)):
            payload = event.get("payload", {}) if isinstance(event, dict) else {}
            if not isinstance(payload, dict) or payload.get("episode_ref") != episode_ref:
                continue
            record = payload.get("record")
            if isinstance(record, dict):
                return EmbodiedEpisodeRecord.model_validate(record)
        return None

    def _session_timeline_event_count(self, actor_id: str) -> int:
        return self._session_store.event_count(actor_id)

    def _session_timeline_after(self, actor_id: str, event_count: int) -> list[dict[str, object]]:
        return self._session_store.list_events_after(actor_id, event_count)

    def apply_character_continuity_command(
        self, command: CharacterContinuityCommand
    ) -> CharacterContinuityReceipt:
        return self._continuity_service.apply_command(command)

    def get_memory_revision(self, actor_id: str) -> int:
        """使用角色事件时间线的版本，普通认知写入也会使旧修复请求失效。"""
        return self._session_timeline_event_count(actor_id)

    def get_target_memory_record_bundle(self, actor_id: str, subject_refs: set[str]) -> CharacterMemoryRecordBundle:
        """按当前目标补查本人的已获知经历，不访问世界真相或其他角色。"""
        projection = CharacterAgentMemoryStore()
        # ponytail: 按需扫描单个角色时间线；历史量显著增长后增加角色内命题索引。
        for event in self.get_session_timeline(actor_id):
            payload = event.get("payload", {})
            claim = payload.get("fact_claim") if isinstance(payload, dict) else None
            if event.get("event_type") == "character_memory_correction":
                claim = payload.get("knowledge", {}).get("claim")
            if isinstance(claim, dict) and claim.get("subject_ref") in subject_refs:
                projection.write_event(event)
        bundle = projection.retrieval_record_bundle(actor_id)
        sources = {source for record in bundle.knowledge_memories for source in
            (record.source_event_id, record.claim.source_ref if record.claim else "") if source}
        return bundle.model_copy(update={
            "event_memories": [record for record in bundle.event_memories if record.source_event_id in sources or sources.intersection(record.refs)],
            "observation_memories": [record for record in bundle.observation_memories if record.source_event_id in sources or sources.intersection(record.refs)],
        })

    def _run_with_memory_recall(self, actor_id: str, snapshot: CharacterPrivateWorldSnapshot, run_model):
        try:
            return run_model()
        except MissingRequiredMemoryEvidence as error:
            subjects = set(snapshot.current_attention_targets or snapshot.attention_targets)
            focused = self.get_target_memory_record_bundle(actor_id, subjects)
            found = {record.memory_id for name in type(focused).model_fields for record in getattr(focused, name)}
            if not subjects or any(ref.split(":", 1)[-1] not in found for ref in error.missing_required_refs):
                raise
            return run_model(focused)

    def run_memory_consistency_pass(self, actor_id: str, producer_ts: int) -> MemoryConsistencyResult:
        """按需核对一个角色的已知冲突；真相只用于裁决，获知仍须经过感知链。"""
        result = MemoryConsistencyResult(actor_id=actor_id, producer_ts=producer_ts, status="no_conflicts")
        with self._memory_correction_lock:
            if not self._profile_registry.contains(actor_id):
                return result.model_copy(update={"status": "policy_skipped"})
            profile = self._effective_profile_payload(actor_id)
            deliberation = profile["personality_layer"]["facets"]["conscientiousness"]["deliberation"]
            if deliberation < 0.6:
                return result.model_copy(update={"status": "policy_skipped"})
            # 复用严谨性与记忆保持设定；毫秒时钟下普通角色一分钟，强记忆角色五分钟。
            interval = 300_000 if profile["capability_constraint_layer"].get("memory_retention") == "strong" else 60_000
            # ponytail: 按需扫描单个角色的历史；历史量显著增长后改用角色内检查时间索引。
            timeline = self.get_session_timeline(actor_id)
            if producer_ts < max((int(event["producer_ts"]) for event in timeline), default=0):
                raise ValueError("memory consistency pass predates actor events")
            last_check = max((int(event["producer_ts"]) for event in timeline
                if event["event_type"] == "character_memory_consistency_checked"), default=None)
            if last_check is not None and producer_ts < last_check + interval:
                return result.model_copy(update={"status": "rate_limited", "next_check_at": last_check + interval})
            entries = [entry for entry in self._l1.get_actor_scene_knowledge_store().entries_for_actor(actor_id)
                if entry.conflict_state == "conflicted"]
            if not entries:
                return result
            conflict_refs = tuple(conflict.conflict_id for entry in entries for conflict in entry.conflicts if not conflict.resolved)
            truth_wins = False
            if self._memory_source_resolver is not None:
                for entry in entries:
                    for source_ref in dict.fromkeys(source for conflict in entry.conflicts if not conflict.resolved
                        for source in conflict.source_refs):
                        source = self._memory_source_resolver(source_ref)
                        if source is not None and compare_memory_claims(entry.claim, source.claim) == "conflicted":
                            truth_wins = True
            requests = []
            for room_id, scene_id in dict.fromkeys((entry.session_id, entry.scene_id) for entry in entries):
                requests.extend(self.get_memory_verification_requests(actor_id, producer_ts=producer_ts,
                    room_id=room_id, scene_id=scene_id, source_entry_ids={entry.entry_id for entry in entries
                        if entry.session_id == room_id and entry.scene_id == scene_id}))
            result = result.model_copy(update={"status": "truth_wins" if truth_wins else "verification_required",
                "conflict_refs": conflict_refs, "verification_request_refs": tuple(request.request_id for request in requests),
                "next_check_at": producer_ts + interval})
            # 持久化检查时间以便重启后保持限频；不写有效记忆，也不隐式调用 edit。
            self._append_session_event(actor_id=actor_id, event_type="character_memory_consistency_checked",
                producer_ts=producer_ts, payload=result.model_dump(mode="json"))
            self._persist_graph_continuity(actor_id=actor_id, producer_ts=producer_ts)
            return result

    def get_memory_verification_requests(
        self, actor_id: str, *, producer_ts: int, room_id: str = "room_demo",
        scene_id: str = "scene_demo", zone_id: str = "zone_focus",
        source_entry_ids: set[str] | None = None,
    ):
        """只为当前角色已知的异常生成一次感知请求，由现有 provider 链执行。"""
        requests = ActivePerceptionPlanner().requests_for_actor(
            self._l1.get_actor_scene_knowledge_store(), actor_id=actor_id, session_id=room_id,
            room_id=room_id, scene_id=scene_id, zone_id=zone_id)
        if source_entry_ids is not None:
            requests = [request for request in requests if source_entry_ids.intersection(request.source_entry_ids)]
        timeline = self.get_session_timeline(actor_id)
        consumed = {event.get("payload", {}).get("verification_request_ref") for event in timeline}
        pending = [event["payload"] for event in timeline
            if event.get("event_type") == "character_memory_verification_requested"
            and event["payload"]["request_id"] not in consumed]
        created = False
        for index, request in enumerate(requests):
            existing = next((item for item in pending if all(item.get(key) == getattr(request, key)
                for key in ("session_id", "scene_id", "subject_ref", "reason", "source_entry_ids"))), None)
            if existing is not None:
                requests[index] = ActivePerceptionRequest.model_validate(existing)
                continue
            request.request_id += f":{self.get_memory_revision(actor_id)}"
            request.to_pqf(started_at=producer_ts, ended_at=producer_ts)
            self._session_append_event(actor_id=actor_id, event_type="character_memory_verification_requested",
                producer_ts=producer_ts, payload=request.model_dump())
            created = True
        if created:
            self._persist_graph_continuity(actor_id=actor_id, producer_ts=producer_ts)
        return requests

    def apply_memory_verification_result(self, result: ActivePerceptionResult, *, producer_ts: int) -> None:
        """消费可信后端 provider 的实际回执；不接受客户端或模型自报的感知结果。"""
        result = ActivePerceptionResult.model_validate(result.model_dump())
        timeline = self.get_session_timeline(result.actor_id)
        request_event = next((event for event in timeline if event.get("event_type") == "character_memory_verification_requested"
            and event.get("payload", {}).get("request_id") == result.request_id), None)
        if request_event is None:
            raise ValueError("memory verification request not found")
        request = request_event["payload"]
        if any(request.get(key) != getattr(result, key) for key in ("actor_id", "session_id", "scene_id", "subject_ref", "pqf_query_id")):
            raise ValueError("memory verification result does not match request")
        if producer_ts < int(request_event["producer_ts"]):
            raise ValueError("memory verification result predates request")
        for event in timeline:
            payload = event.get("payload", {})
            if payload.get("verification_request_ref") == result.request_id:
                if payload.get("verification_result") != result.model_dump() or event["producer_ts"] != producer_ts:
                    raise ValueError("memory verification request already consumed with different result")
                self._persist_graph_continuity(actor_id=result.actor_id, producer_ts=producer_ts)
                self._project_session_event(event)
                self._update_memory_scene_knowledge(event)
                return
        store = self._l1.get_actor_scene_knowledge_store()
        entries = [entry for entry in store.entries_for_actor(result.actor_id, session_id=result.session_id, scene_id=result.scene_id)
            if entry.entry_id in request["source_entry_ids"] and entry.subject_ref == result.subject_ref]
        if result.fact_claim is not None:
            if any(entry.claim and (entry.claim.scope_ref, entry.claim.predicate) !=
                (result.fact_claim.scope_ref, result.fact_claim.predicate) for entry in entries):
                raise ValueError("memory verification claim scope does not match request")
            if result.fact_claim.valid_at < int(request_event["producer_ts"]):
                raise ValueError("memory verification claim predates request")
        conflict_refs = [conflict.conflict_id for entry in entries for conflict in entry.conflicts if not conflict.resolved]
        if result.conflict_refs and not set(result.conflict_refs).issubset(conflict_refs):
            raise ValueError("memory verification references unrelated conflict")
        projected_result = result.model_copy(update={"conflict_refs": result.conflict_refs or conflict_refs})
        # 先在副本检查；持久事件成功提交后，才修改角色的可重建认知投影。
        ActivePerceptionPlanner().apply_result(deepcopy(store), projected_result, producer_ts=producer_ts)
        self._record_character_perceived_event(CharacterPerceivedEvent(
            actor_id=result.actor_id, percept_channel="visual", producer_ts=producer_ts,
            room_id=request["room_id"], scene_id=result.scene_id, zone_id=request["zone_id"],
            perceived_summary=result.summary, source_candidate_event_id=result.result_id,
            target_object_id=result.subject_ref, certainty_score=result.confidence,
            source_ref_lineage=[result.result_id, result.request_id, result.pqf_query_id, *result.provider_result_refs],
            fact_claim=result.fact_claim,
        ), verification_result=result, verification_conflict_refs=projected_result.conflict_refs)

    def apply_memory_correction(
        self, request: MemoryCorrectionRequest, *, principal_ref: str,
    ) -> MemoryCorrectionReceipt:
        """按次修复已知证据；授权与源版本由服务端 owner 提供。"""
        request = MemoryCorrectionRequest.model_validate(request.model_dump())
        with self._memory_correction_lock:
            actor_id = request.actor_id
            timeline = self.get_session_timeline(actor_id)
            revision = len(timeline)
            local_revision = self._session_store.event_count(actor_id)
            def reject(reason: str) -> MemoryCorrectionReceipt:
                return MemoryCorrectionReceipt(request_id=request.request_id, actor_id=actor_id,
                    status="rejected", reason=reason, before_revision=revision, after_revision=revision)

            if not self.supports_continuity_actor(actor_id):
                return reject("target_unavailable")
            if self._memory_correction_authorizer is None or not self._memory_correction_authorizer(principal_ref, request):
                return reject("permission_denied")
            digest = hashlib.sha256(json.dumps(request.model_dump(mode="json"), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            for event in timeline:
                payload = event.get("payload", {})
                if event.get("event_type") != "character_memory_correction" or not isinstance(payload, dict):
                    continue
                if payload.get("idempotency_key") == request.idempotency_key or payload.get("request_id") == request.request_id:
                    if payload.get("request_digest") != digest:
                        return reject("idempotency_conflict")
                    # 已提交事件是回执和投影的共同来源，投影失败可以再次重建。
                    self._project_session_event(event)
                    self._persist_graph_continuity(actor_id=actor_id, producer_ts=int(event["producer_ts"]))
                    return MemoryCorrectionReceipt.model_validate(payload["receipt"])
            now = self._memory_now_ts_provider() if self._memory_now_ts_provider else max((int(event.get("producer_ts", 0)) for event in timeline), default=0)
            if now < request.requested_at or now >= request.expires_at:
                return reject("request_expired")
            if revision != request.expected_character_revision:
                return reject("character_revision_conflict")
            target = next((record for record in self.get_memory_record_bundle(actor_id).knowledge_memories
                if record.memory_id == request.target_memory_refs[0]), None)
            if target is None:
                return reject("target_memory_not_found")
            known: dict[str, MemoryFactClaim] = {}
            for event in timeline:
                payload = event.get("payload", {})
                if event.get("event_type") != "character_perceived_event" or not isinstance(payload, dict):
                    continue
                claim_payload = payload.get("fact_claim")
                if isinstance(claim_payload, dict) and int(event.get("producer_ts", 0)) <= now:
                    claim = MemoryFactClaim.model_validate(claim_payload)
                    if claim.source_ref in known and known[claim.source_ref] != claim:
                        return reject("source_conflict")
                    known[claim.source_ref] = claim
            if any(source not in known for source in request.source_refs):
                return reject("source_not_known")
            claims = [known[source] for source in request.source_refs]
            if any(memory_claim_key(claim) != target.proposition_key for claim in claims):
                return reject("source_target_mismatch")
            selected = max(claims, key=lambda claim: claim.valid_at)
            if any(memory_claim_key(claim) == target.proposition_key and claim.valid_at > selected.valid_at for claim in known.values()):
                return reject("source_superseded")
            if any(claim.valid_at == selected.valid_at and claim.value != selected.value for claim in claims):
                return reject("source_conflict")
            if self._memory_source_resolver is None:
                return reject("source_validation_unavailable")
            for source in request.source_refs:
                authoritative = self._memory_source_resolver(source)
                if authoritative is None or authoritative.revision != request.source_revision_vector[source]:
                    return reject("source_revision_conflict")
                if authoritative.claim != known[source]:
                    return reject("source_content_mismatch")
            receipt = MemoryCorrectionReceipt(request_id=request.request_id, actor_id=actor_id,
                status="applied", before_revision=revision, after_revision=revision + 1,
                applied_memory_refs=request.target_memory_refs, source_refs=request.source_refs)
            knowledge = target.model_copy(update={"claim": selected,
                "proposition": f"{selected.subject_ref}:{selected.predicate}={selected.value}",
                "state": "high_confidence_believed", "confidence": 1.0, "producer_ts": now})
            try:
                stored = self._append_session_event(actor_id=actor_id,
                    event_type="character_memory_correction", producer_ts=now,
                    expected_revision=local_revision, payload={
                        "request_id": request.request_id, "idempotency_key": request.idempotency_key,
                        "request_digest": digest, "principal_ref": principal_ref, "reason": request.reason,
                        "source_refs": list(request.source_refs), "source_revision_vector": request.source_revision_vector,
                        "supersedes": target.source_event_id, "knowledge": knowledge.model_dump(mode="json"),
                        "receipt": receipt.model_dump(mode="json"),
                    })
            except ValueError as error:
                if str(error) == "character_revision_conflict":
                    return reject("character_revision_conflict")
                raise
            # 图模式也先提交可回放时间线；有效记忆只是该事件的派生投影。
            self._persist_graph_continuity(actor_id=actor_id, producer_ts=now)
            self._project_session_event(stored)
            return receipt

    def ingest_seed_projection(self, seed: object) -> list[CharacterGoalCommand]:
        """Parse a simulation seed into actor-local goal commands.

        The seed is presentation/activation input, not a world fact.  This parser
        therefore never derives intent from presentation-only fields: it emits a
        command only when the seed explicitly declares an already-registered
        ``command_type``.  Nothing here calls a model; L1-L4 builders consume the
        committed projection instead.
        """
        try:
            candidate = (
                seed
                if isinstance(seed, CharacterSimulationSeedCandidate)
                else CharacterSimulationSeedCandidate.model_validate(seed)
            )
        except Exception:
            return []
        actor_id = candidate.actor_ref.removeprefix("character:")
        if not actor_id or not self.supports_actor(actor_id):
            return []
        # Idempotent by seed identity: a replayed seed yields the same commands.
        digest = self._cognition_digest(
            {
                "seed": candidate.idempotency_key,
                "actor": candidate.actor_ref,
                "from_tick": candidate.from_tick,
                "to_tick": candidate.to_tick,
            }
        )
        cached = self._seed_projection_commands.get(digest)
        if cached is not None:
            return [command.model_copy(deep=True) for command in cached]
        presentation = candidate.presentation_seed if isinstance(candidate.presentation_seed, dict) else {}
        command_type = str(presentation.get("command_type") or "")
        if command_type not in SHARED_CHARACTER_COMMANDS:
            # No registered command is declared: this seed only carries
            # presentation/activation hints, which must not become actions.
            self._seed_projection_commands[digest] = ()
            return []
        target_actor_id = presentation.get("target_actor_id")
        target_object_id = presentation.get("target_object_id")
        target_environment_id = presentation.get("target_environment_id")
        command = CharacterGoalCommand(
            actor_id=actor_id,
            command_type=command_type,
            ttl_ms=int(presentation.get("ttl_ms") or 1000),
            causation_id=candidate.seed_id,
            correlation_id=f"seed:{candidate.idempotency_key}",
            producer_ts=candidate.to_tick,
            target_actor_id=str(target_actor_id) if target_actor_id else None,
            target_object_id=str(target_object_id) if target_object_id else None,
            target_environment_id=str(target_environment_id) if target_environment_id else None,
            dialogue_text=str(presentation["dialogue_text"]) if presentation.get("dialogue_text") else None,
            idempotency_key=candidate.idempotency_key,
        )
        commands: tuple[CharacterGoalCommand, ...] = (command,)
        self._seed_projection_commands[digest] = commands
        return [item.model_copy(deep=True) for item in commands]

    def get_seed_projection(self, actor_id: str) -> dict[str, object]:
        state = self._session_store.read_runtime_state(actor_id)
        event_id = state.get('seed_event_id') if state else None
        event = self._session_store.read_event(actor_id,event_id=event_id) if event_id else None
        return {key:deepcopy(value) for key,value in event['payload'].items() if key != 'continuity_commit'} if event else {}

    def get_pending_seed_candidates(self, actor_id: str) -> list[dict[str, object]]:
        return self._session_store.list_candidates(actor_id)

    @staticmethod
    def _validate_materialization_tick(producer_ts: int) -> None:
        if type(producer_ts) is not int or producer_ts < 0:
            raise ValueError("materialization_tick_invalid")

    def materialize_pending_seed_memories(
        self, actor_id: str, producer_ts: int
    ) -> list[CharacterMemoryMaterializationReceipt]:
        self._validate_materialization_tick(producer_ts)
        candidates = {value["candidate_id"]: CharacterMemoryCandidate.model_validate(value) for value in self.get_pending_seed_candidates(actor_id)}
        candidate_worlds: dict[str, str] = {}
        if candidates and self._memory_known_time_provider is not None:
            observed_worlds: dict[str, str | None] = {}
            conflicting_worlds: set[str] = set()
            for event in self._session_store.list_events(actor_id):
                commit = event.get("payload", {}).get("continuity_commit", {})
                if not isinstance(commit, dict):
                    continue
                world_ref = commit.get("memory_world_ref")
                world = world_ref if isinstance(world_ref, str) and world_ref else None
                for raw in commit.get("memory_candidates", []):
                    candidate_id = raw.get("candidate_id")
                    if candidate_id in observed_worlds and observed_worlds[candidate_id] != world:
                        conflicting_worlds.add(candidate_id)
                    observed_worlds[candidate_id] = world
            candidate_worlds = {candidate_id: world for candidate_id, world in observed_worlds.items()
                                if world is not None and candidate_id not in conflicting_worlds}
        receipts: list[CharacterMemoryMaterializationReceipt] = []
        for candidate_id, candidate in list(candidates.items()):
            authorization_tick = producer_ts
            if self._memory_known_time_provider is not None:
                world_ref = candidate_worlds.get(candidate_id)
                known_time = self._memory_known_time_provider(world_ref) if world_ref else None
                authorization_tick = known_time if type(known_time) is int else -1
            receipt_kind = "materialization"
            prior_payload = self._session_store.read_receipt(actor_id, kind=receipt_kind, key=candidate_id)
            prior = CharacterMemoryMaterializationReceipt.model_validate(prior_payload) if prior_payload else None
            if prior is not None and prior.status == "rejected" and prior.refusal_reason == "temporal_knowledge_denied":
                if authorization_tick < candidate.knowledge_available_at:
                    receipts.append(prior.model_copy(update={"status": "idempotent_replay"}))
                    continue
                receipt_kind = "materialization_after_defer"
                prior_payload = self._session_store.read_receipt(actor_id, kind=receipt_kind, key=candidate_id)
                prior = CharacterMemoryMaterializationReceipt.model_validate(prior_payload) if prior_payload else None
            if prior is not None:
                if prior.status == "committed":
                    committed_event = self._session_store.read_committed_event_for_receipt(actor_id, kind=receipt_kind, key=candidate_id)
                    if committed_event is None:
                        raise ValueError("character_materialization_commit_missing")
                    if authorization_tick < candidate.knowledge_available_at:
                        receipts.append(CharacterMemoryMaterializationReceipt(
                            candidate_id=candidate_id, actor_ref=actor_id, status="rejected",
                            refusal_reason="temporal_knowledge_denied"))
                        continue
                    self._project_session_event(committed_event)
                receipts.append(
                    prior.model_copy(update={"status": "idempotent_replay"})
                )
                continue
            if candidate.exposure_basis not in {
                "affected_directly",
                "public_propagation",
                "observed",
                "participated",
            }:
                receipt = CharacterMemoryMaterializationReceipt(
                    candidate_id=candidate_id,
                    actor_ref=actor_id,
                    status="rejected",
                    refusal_reason="memory_materialization_denied",
                )
                self._remember_materialization_receipt(candidate_id, receipt)
                receipts.append(receipt)
                continue
            if authorization_tick < candidate.knowledge_available_at:
                receipt = CharacterMemoryMaterializationReceipt(
                    candidate_id=candidate_id,
                    actor_ref=actor_id,
                    status="rejected",
                    refusal_reason="temporal_knowledge_denied",
                )
                receipts.append(receipt)
                continue
            event_type, payload = self._memory_materialization_event(candidate, actor_id, candidate_id)
            receipt = CharacterMemoryMaterializationReceipt(
                candidate_id=candidate_id,
                actor_ref=actor_id,
                status="committed",
                selected_pool=self._memory_pool_for_candidate(candidate),
                memory_cursor=producer_ts,
            )
            event = self._append_session_event(
                actor_id=actor_id,
                event_type=event_type,
                producer_ts=producer_ts,
                payload={
                    **payload,
                    "materialization_receipt": receipt.model_dump(mode="json"),
                    **({"materialization_receipt_kind": receipt_kind} if receipt_kind != "materialization" else {}),
                },
            )
            self._project_session_event(event)
            receipts.append(receipt)
        self._persist_graph_continuity(actor_id=actor_id, producer_ts=producer_ts)
        return receipts

    def _memory_pool_for_candidate(self, candidate: CharacterMemoryCandidate) -> str:
        return {
            "event_experience": "event_memory",
            "perceptual_observation": "observation_memory",
            "factual_knowledge": "knowledge_memory",
            "social_impression": "social_memory",
            "higher_order_belief": "higher_order_memory",
        }[candidate.candidate_kind]

    def _memory_materialization_event(
        self, candidate: CharacterMemoryCandidate, actor_id: str, candidate_id: str
    ) -> tuple[str, dict[str, object]]:
        source = candidate.source_event_refs[0]
        base = {"summary": candidate.summary, "candidate_id": candidate_id, "source_ref_lineage": list(candidate.source_event_refs)}
        if candidate.candidate_kind == "event_experience":
            return "character_agent_settlement_result", {**base, "result_type": "simulation_memory_materialized", "change_summary": candidate.summary}
        if candidate.candidate_kind == "perceptual_observation":
            return "character_perceived_event", {**base, "percept_channel": "simulation", "source_candidate_event_id": source, "clarity_score": candidate.confidence, "certainty_score": candidate.confidence}
        if candidate.candidate_kind == "factual_knowledge":
            return "knowledge_belief_event", {**base, "proposition_key": candidate.dedup_key, "proposition": candidate.summary, "confidence": candidate.confidence}
        if candidate.candidate_kind == "social_impression":
            return "social_cognition_event", {**base, "entity_id": source, "trust_baseline": candidate.confidence, "suspicion_baseline": 1.0 - candidate.confidence, "unresolved_tension": 0.0}
        return "higher_order_belief_event", {**base, "subject_actor_id": actor_id, "proposition_key": candidate.dedup_key, "meta_belief": candidate.summary, "confidence": candidate.confidence}

    def _apply_continuity_command(
        self, command: CharacterContinuityCommand
    ) -> CharacterContinuityReceipt:
        actor_id = command.actor_ref.removeprefix("character:")
        if not self.supports_continuity_actor(actor_id):
            return CharacterContinuityReceipt(
                receipt_ref=f"rejected:{command.command_id}",
                command_id=command.command_id,
                actor_ref=command.actor_ref,
                status="rejected",
                character_revision_before=0,
                character_revision_after=0,
                refusal_reason="unsupported_actor",
            )
        prior_payload = self._session_store.read_receipt(actor_id, kind='continuity', key=command.idempotency_key)
        prior = CharacterContinuityReceipt.model_validate(prior_payload) if prior_payload else None
        if prior is not None:
            event = self._session_store.read_committed_event_for_receipt(actor_id, kind='continuity', key=command.idempotency_key)
            if event is None:
                raise ValueError('character_continuity_commit_missing')
            commit = event['payload']['continuity_commit']
            stored_world = commit.get('memory_world_ref')
            if stored_world is not None and command.world_ref != stored_world:
                raise ValueError('character_continuity_world_conflict')
            digest = commit.get('command_digest')
            if digest is not None:
                matches = digest == self._cognition_digest(command.model_dump(mode='json', exclude={'expected_character_revision', 'world_ref'}))
            else:
                # 旧事件没有 digest，只比较当时确实持久化的命令事实。
                delta = deepcopy(command.state_delta)
                projection = {k:v for k,v in event['payload'].items() if k != 'continuity_commit'}
                presentation = delta.pop('presentation_seed', None)
                hints = delta.pop('activation_hints', ())
                need = delta.pop('need_tension', None)
                dynamic = delta.pop('dynamic_state', None)
                matches = (command.command_id == prior.command_id
                    and command.to_tick == event['producer_ts'] and dict(command.source_revision_vector) == prior.source_revision_vector
                    and command.simulation_tick_cursor == prior.simulation_tick_cursor and command.source_owner_receipt_refs == prior.source_owner_receipt_refs
                    and command.policy_revision == 'policy:character-continuity:v1'
                    and projection.get('state_deltas') == delta and projection.get('memory_candidate_refs') == list(command.memory_candidate_refs)
                    and projection.get('supersedes') == (command.exposure_evidence.get('supersedes') or delta.get('supersedes'))
                    and projection.get('presentation_seed') == (presentation if isinstance(presentation,dict) else {})
                    and projection.get('activation_hints') == (list(hints) if isinstance(hints,(list,tuple)) else list(command.exposure_evidence.get('activation_hints',[])))
                    and commit.get('need_tension_delta',{}) == (need or {}) and commit.get('dynamic_state_delta',{}) == (dynamic or {})
                    and commit.get('memory_candidates',[]) == command.exposure_evidence.get('memory_candidates',[]))
            if not matches:
                raise ValueError('character_continuity_command_conflict')
            self._finish_session_projections(actor_id)
            self._persist_graph_continuity(actor_id=actor_id, producer_ts=prior.recorded_at)
            return prior.model_copy(update={'status':'idempotent_replay'}, deep=True)
        current_revision = self._continuity_revisions.get(actor_id, 0)
        if command.expected_character_revision != current_revision:
            return CharacterContinuityReceipt(
                receipt_ref=f"requeued:{command.command_id}",
                command_id=command.command_id,
                actor_ref=command.actor_ref,
                status="requeued",
                character_revision_before=current_revision,
                character_revision_after=current_revision,
                refusal_reason="character_revision_conflict",
            )
        authority = self._activation_authority
        lock = authority.active_lock(
            world_ref=self._activation_world_ref, profile_ref=f"character:{actor_id}",
        ) if authority is not None else None
        if command.activation_lock_ref is not None or command.activation_lock_revision is not None or lock is not None:
            if (
                type(command.activation_lock_ref) is not str
                or type(command.activation_lock_revision) is not int
                or lock is None
                or command.activation_lock_ref != lock.lock_ref
                or command.activation_lock_revision != lock.held_revision
            ):
                return self._continuity_refusal(command, current_revision, "handoff_lock_stale")
        if command.policy_revision != "policy:character-continuity:v1":
            return self._continuity_refusal(command, current_revision, "schema_revision_unsupported")
        if not command.source_revision_vector or any(int(v) < 0 for v in command.source_revision_vector.values()):
            return self._continuity_refusal(command, current_revision, "source_revision_vector_invalid")
        if any(not str(ref).strip() for ref in command.source_owner_receipt_refs):
            return self._continuity_refusal(command, current_revision, "owner_receipt_invalid")
        evidence = command.exposure_evidence
        basis = evidence.get("exposure_basis")
        if basis is not None and not isinstance(basis, str):
            return self._continuity_refusal(command, current_revision, "exposure_evidence_invalid")
        if evidence.get("visibility_scope", "actor:self") != "actor:self":
            return self._continuity_refusal(command, current_revision, "visibility_denied")
        if evidence.get("privacy_disposition", "actor_private") != "actor_private":
            return self._continuity_refusal(command, current_revision, "privacy_denied")
        if not command.source_owner_receipt_refs and command.state_delta.get("world_effect"):
            return CharacterContinuityReceipt(
                receipt_ref=f"rejected:{command.command_id}",
                command_id=command.command_id,
                actor_ref=command.actor_ref,
                status="rejected",
                character_revision_before=current_revision,
                character_revision_after=current_revision,
                refusal_reason="owner_settlement_required",
            )
        state_delta = deepcopy(command.state_delta)
        presentation_seed = state_delta.pop("presentation_seed", None)
        activation_hints = state_delta.pop("activation_hints", ())
        supersedes = state_delta.get("supersedes")
        need_delta = state_delta.pop("need_tension", None)
        dynamic_delta = state_delta.pop("dynamic_state", None)
        candidates = command.exposure_evidence.get("memory_candidates", [])
        if not isinstance(candidates, list):
            return self._continuity_refusal(command, current_revision, "memory_candidates_invalid")
        if set(command.memory_candidate_refs) != {
            str(item.get("candidate_id", "")) for item in candidates if isinstance(item, dict)
        }:
            return self._continuity_refusal(command, current_revision, "memory_candidate_refs_mismatch")
        staged_candidates: list[CharacterMemoryCandidate] = []
        for raw in candidates:
            if not isinstance(raw, dict):
                return self._continuity_refusal(command, current_revision, "memory_candidate_invalid")
            try:
                candidate = CharacterMemoryCandidate.model_validate(raw)
            except Exception:
                return self._continuity_refusal(command, current_revision, "memory_candidate_schema_invalid")
            if candidate.actor_ref != command.actor_ref or candidate.visibility_scope != "actor:self" or candidate.privacy_disposition != "actor_private":
                return self._continuity_refusal(command, current_revision, "memory_candidate_scope_denied")
            if candidate.event_valid_at > candidate.knowledge_available_at:
                return self._continuity_refusal(command, current_revision, "memory_candidate_temporal_invalid")
            if basis is not None and candidate.exposure_basis != basis:
                return self._continuity_refusal(command, current_revision, "exposure_basis_mismatch")
            if self._session_store.has_other_candidate(actor_id, candidate.candidate_id, candidate.dedup_key):
                return self._continuity_refusal(command, current_revision, "memory_candidate_duplicate")
            staged_candidates.append(candidate)
        reused_ids = {candidate.candidate_id for candidate in staged_candidates
                      if self._session_store.has_candidate(actor_id, candidate.candidate_id)}
        if reused_ids:
            worlds: dict[str, str | None] = dict.fromkeys(reused_ids)
            for event in self._session_store.list_events(actor_id):
                commit = event.get("payload", {}).get("continuity_commit", {})
                if isinstance(commit, dict):
                    for raw in commit.get("memory_candidates", []):
                        candidate_id = raw.get("candidate_id")
                        if candidate_id in reused_ids:
                            worlds[candidate_id] = commit.get("memory_world_ref")
            if any(world != command.world_ref for world in worlds.values()):
                return self._continuity_refusal(command, current_revision, "memory_candidate_world_conflict")
        try:
            if isinstance(need_delta, dict):
                staged_need = {**self._need_tension_store.read(actor_id), **deepcopy(need_delta), "actor_id": actor_id}
                NeedTensionState(**staged_need)
            if isinstance(dynamic_delta, dict):
                probe = CharacterDynamicStateStore()
                probe.write(actor_id, self._dynamic_state_store.read_record(actor_id).model_dump())
                probe.merge_delta(actor_id, deepcopy(dynamic_delta))
        except Exception:
            return self._continuity_refusal(command, current_revision, "state_delta_invalid")
        try:
            staged_modules = self._stage_shared_module_deltas(
                actor_id,
                command.module_deltas,
            )
        except ValueError as exc:
            return self._continuity_refusal(
                command,
                current_revision,
                str(exc) or "module_delta_invalid",
            )
        # 保留原授权/隐私/载荷拒绝顺序；新提交仍不能覆盖较新的个人确认态。
        if command.simulation_tick_cursor < self.get_character_simulation_cursor(actor_id):
            return self._continuity_refusal(command, current_revision, "simulation_cursor_stale").model_copy(
                update={"status": "requeued", "receipt_ref": f"requeued:{command.command_id}"})
        projection = {
            "actor_ref": command.actor_ref,
            "state_deltas": deepcopy(state_delta),
            "module_deltas": [
                delta.model_dump(mode="json") for delta in command.module_deltas
            ],
            "shared_modules": deepcopy(staged_modules),
            "presentation_seed": deepcopy(presentation_seed) if isinstance(presentation_seed, dict) else {},
            "activation_hints": list(activation_hints) if isinstance(activation_hints, (list, tuple)) else list(command.exposure_evidence.get("activation_hints", [])),
            "memory_candidate_refs": list(command.memory_candidate_refs),
            "supersedes": command.exposure_evidence.get("supersedes") or supersedes,
        }
        simulation_tick_cursor = command.simulation_tick_cursor
        receipt = CharacterContinuityReceipt(
            receipt_ref=f"continuity:{command.command_id}",
            command_id=command.command_id,
            actor_ref=command.actor_ref,
            status="committed",
            character_revision_before=current_revision,
            character_revision_after=current_revision + 1,
            seed_delta_refs=(f"seed-delta:{command.command_id}",),
            materialization_status="pending",
            simulation_tick_cursor=simulation_tick_cursor,
            source_revision_vector=dict(command.source_revision_vector),
            cursor_vector={
                # Four distinct cursors, per the continuity contract.  They must
                # not move together: state settles with the command, experience
                # tracks recorded history separately, memory only advances once
                # five-pool materialization succeeds, and owner_cursor mirrors
                # the confirmed owner stream revisions this command carried.
                "owner_cursor": self._owner_cursor_for(command),
                "state_cursor": simulation_tick_cursor,
                "experience_cursor": self.get_memory_revision(actor_id),
                "memory_cursor": self.get_character_memory_cursor(actor_id),
            },
            source_owner_receipt_refs=command.source_owner_receipt_refs,
            recorded_at=command.to_tick,
        )
        event = self._append_session_event(
            actor_id=actor_id,
            event_type="character_simulation_seed_event",
            producer_ts=command.to_tick,
            payload={
                **projection,
                "continuity_commit": {
                    "idempotency_key": command.idempotency_key,
                    "command_digest": self._cognition_digest(command.model_dump(mode='json', exclude={'expected_character_revision', 'world_ref'})),
                    "receipt": receipt.model_dump(mode="json"),
                    "need_tension_delta": deepcopy(need_delta) if isinstance(need_delta, dict) else {},
                    "dynamic_state_delta": deepcopy(dynamic_delta) if isinstance(dynamic_delta, dict) else {},
                    "memory_candidates": [
                        candidate.model_dump(mode="json") for candidate in staged_candidates
                    ],
                    **({"memory_world_ref": command.world_ref} if staged_candidates and command.world_ref else {}),
                },
            },
        )
        self._continuity_revisions[actor_id] = current_revision + 1
        self._persist_graph_continuity(actor_id=actor_id, producer_ts=receipt.recorded_at)
        return receipt

    def _stage_shared_module_deltas(
        self,
        actor_id: str,
        module_deltas,
    ) -> dict[str, dict[str, object]]:
        staged = deepcopy(self._shared_module_states.get(actor_id, {}))
        for delta in module_deltas:
            if self._state_group_registry is not None:
                try:
                    self._state_group_registry.validate_module_payload(
                        delta.group_id,
                        delta.definition_version,
                        delta.projection_schema_version,
                        delta.payload,
                    )
                except StateGroupRegistryError as exc:
                    reason = {
                        "state_group_definition_unknown": "module_definition_unknown",
                        "state_group_definition_version_unknown": "module_definition_unknown",
                        "state_group_projection_schema_mismatch": "module_schema_version_conflict",
                        "state_group_field_unknown": "module_field_unknown",
                    }.get(str(exc), "module_definition_invalid")
                    raise ValueError(reason) from exc
            previous = staged.get(delta.group_id)
            current_revision = int(previous.get("revision", 0)) if previous else 0
            if delta.expected_group_revision != current_revision:
                raise ValueError("module_revision_conflict")
            if previous and (
                previous.get("definition_version") != delta.definition_version
                or previous.get("projection_schema_version")
                != delta.projection_schema_version
            ):
                raise ValueError("module_definition_conflict")
            previous_payload = previous.get("payload", {}) if previous else {}
            if not isinstance(previous_payload, dict):
                raise ValueError("module_state_invalid")
            staged[delta.group_id] = {
                "definition_version": delta.definition_version,
                "projection_schema_version": delta.projection_schema_version,
                "revision": current_revision + 1,
                "payload": {**deepcopy(previous_payload), **deepcopy(delta.payload)},
                "source_ref": delta.source_ref,
            }
        return staged

    def _remember_materialization_receipt(self, key: str, receipt: CharacterMemoryMaterializationReceipt) -> None:
        self._session_store.save_receipt(receipt.actor_ref.removeprefix('character:'), kind='materialization', key=key, receipt=receipt.model_dump(mode='json'))

    def _continuity_refusal(self, command: CharacterContinuityCommand, revision: int, reason: str) -> CharacterContinuityReceipt:
        return CharacterContinuityReceipt(
            receipt_ref=f"rejected:{command.command_id}", command_id=command.command_id,
            actor_ref=command.actor_ref, status="rejected",
            character_revision_before=revision, character_revision_after=revision,
            refusal_reason=reason,
        )

    def apply_mind_delta_ledger(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        ledger: MindDeltaLedger | dict[str, object],
        frame=None,
        turn_context: CharacterTurnContext | None = None,
    ) -> None:
        if not self.supports_actor(actor_id):
            raise ValueError(f"unsupported actor_id: {actor_id}")
        typed_ledger = ledger if isinstance(ledger, MindDeltaLedger) else MindDeltaLedger(**ledger)
        if typed_ledger.actor_id != actor_id:
            raise ValueError("ledger actor_id mismatch")
        self._mind_writeback_policy.apply(
            runtime=self,
            actor_id=actor_id,
            producer_ts=producer_ts,
            ledger=typed_ledger,
            frame=frame,
            turn_context=turn_context,
        )

    def get_memory_bundle(self, actor_id: str) -> dict[str, list[dict[str, object]]]:
        return self._memory_store.retrieval_bundle(actor_id)

    def get_memory_record_bundle(
        self,
        actor_id: str,
        *,
        story_branch_id: str | None = None,
        valid_at: int | None = None,
    ) -> CharacterMemoryRecordBundle:
        bundle = self._memory_store.retrieval_record_bundle(
            actor_id,
            story_branch_id=story_branch_id,
            valid_at=valid_at,
        )
        snapshot = self._l1.get_snapshot(actor_id)
        if valid_at is None and story_branch_id is None and snapshot is not None and self.supports_actor(actor_id):
            capability = self._effective_profile_payload(actor_id).get("capability_constraint_layer", {})
            if isinstance(capability, dict) and capability.get("memory_retention") == "strong":
                focused = self.get_target_memory_record_bundle(actor_id, set(snapshot.current_attention_targets or snapshot.attention_targets))
                for field in type(bundle).model_fields:
                    records = {record.memory_id: record for record in getattr(bundle, field)}
                    records.update({record.memory_id: record for record in getattr(focused, field)})
                    setattr(bundle, field, list(records.values()))
        return bundle

    def memory_record_read_token(self, actor_id: str):
        """显式分支和时间的记忆读取可复用原图谱版本，轻投影沿原读取。"""
        reader = getattr(self._memory_store, 'read_cache_token', None)
        return reader(actor_id) if callable(reader) else None

    def get_working_memory_state(self, actor_id: str, private_snapshot: dict[str, object] | None = None) -> dict[str, object]:
        return self.get_working_memory_state_record(
            actor_id,
            private_snapshot=private_snapshot,
        ).model_dump()

    def get_working_memory_state_record(
        self,
        actor_id: str,
        private_snapshot: dict[str, object] | None = None,
        max_entries: int | None = None,
    ):
        return self._memory_store.working_memory_state(
            actor_id,
            private_snapshot=private_snapshot,
            dynamic_state=self.get_dynamic_state_record(actor_id),
            max_entries=max_entries,
        )

    def get_dynamic_state(self, actor_id: str) -> dict[str, object]:
        return self._dynamic_state_store.read(actor_id)

    def get_dynamic_state_record(self, actor_id: str):
        return self._dynamic_state_store.read_record(actor_id)

    def get_committed_affect(self, actor_id: str) -> dict[str, float]:
        revision = self._runtime_field_versions.get(actor_id, {}).get("dynamic_state")
        if revision is None:
            return {}
        events = self._session_store.read_events_page(
            actor_id, after_index=revision - 1, through_index=revision,
            event_types=("dynamic_state_event",), limit=1,
        )
        if not events:
            return {}
        payload = events[0]["payload"]
        affect = payload.get("affect_state", {})
        tension = payload.get("tension_state")
        fields = {}
        # Recovery fills legacy defaults; use the event to distinguish omitted values from zero.
        if "fear" in affect:
            fields["fear"] = float(affect["fear"])
        if "stress_load" in payload:
            fields["stress_load"] = float(payload["stress_load"])
        elif isinstance(tension, dict) and "stress_load" in tension:
            fields["stress_load"] = float(tension["stress_load"])
        return fields

    def get_need_tension_state(self, actor_id: str) -> dict[str, object]:
        return self._need_tension_store.read(actor_id)

    def get_need_tension_state_record(self, actor_id: str) -> NeedTensionState:
        return self._need_tension_store.read_record(actor_id)

    def get_goal_state(self, actor_id: str) -> dict[str, object]:
        return self._goal_state_store.read(actor_id)

    def get_goal_state_record(self, actor_id: str) -> CharacterGoalStateRecord | None:
        return self._goal_state_store.read_record(actor_id)

    def get_goal_state_history(self, actor_id: str) -> list[dict[str, object]]:
        return self._goal_state_store.history(actor_id)

    def get_goal_state_history_records(self, actor_id: str) -> list[CharacterGoalStateRecord]:
        return self._goal_state_store.history_records(actor_id)

    def build_shadow_mind_frame(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        trigger_event: dict[str, object] | None = None,
        turn_context: CharacterTurnContext | None = None,
        source_refs: list[str] | None = None,
    ) -> dict[str, object]:
        snapshot = self._l1.get_snapshot(actor_id)
        snapshot_payload = snapshot.model_dump() if snapshot is not None else {}
        if snapshot is not None:
            focus_target = self._snapshot_focus_target(snapshot)
            if focus_target:
                snapshot_payload.setdefault("current_focus_target", focus_target)
        effective_profile = self._effective_profile_payload(actor_id)
        frame = self._mind_frame_builder.build_frame(
            actor_id=actor_id,
            producer_ts=producer_ts,
            trigger_event=trigger_event or {},
            turn_context=turn_context,
            self_state_snapshot=self._self_state_snapshots.get(actor_id),
            external_percepts=list(self._external_percept_snapshots.get(actor_id, [])),
            event_inbox=list(self._mind_event_inbox.get(actor_id, [])),
            snapshot=snapshot_payload,
            effective_profile=effective_profile,
            memory_bundle=self.get_memory_bundle(actor_id),
            need_tension_state=self.get_need_tension_state(actor_id),
            dynamic_state=self.get_dynamic_state(actor_id),
            current_goal_state=self.get_goal_state(actor_id),
            goal_state_history=self.get_goal_state_history(actor_id),
            unresolved_tensions=self.get_unresolved_tensions(actor_id),
            supervision_state=self.get_supervision_state(actor_id),
            skill_affordance_summary=self._skill_affordance_summary_payload(
                actor_id=actor_id,
                effective_profile=effective_profile,
            ),
            source_refs=source_refs,
        )
        return frame.model_dump()

    def _record_mind_projection_for_self_body(self, event: SelfBodyPerceivedEvent) -> None:
        self._self_state_snapshots[event.actor_id] = self._self_state_normalizer.from_body_event(event)
        inbox = self._mind_event_inbox.setdefault(event.actor_id, [])
        inbox.append({
            "event_type": event.event_type,
            "source_ref": event.source_body_result_id,
            "captured_at": event.producer_ts,
            "producer_ts": event.producer_ts,
            "revision": event.source_body_result_id,
            "visibility": "actor_private",
            "summary": event.perceived_summary,
        })
        self._mind_event_inbox[event.actor_id] = inbox[-8:]

    def get_player_tactile_projection(
        self, *, viewer_actor_id: str, now: int, clock_domain: str,
    ) -> PlayerTactileProjection | None:
        """Project the bound viewer actor using a tick from the same clock domain."""
        percepts = self._external_percept_snapshots.get(viewer_actor_id, ())
        tactile = []
        for percept in percepts:
            if isinstance(percept, TactilePerceptForPlayerProjection) and percept.clock_domain == clock_domain:
                capture_tick = percept.effective_capture_tick
                if capture_tick <= now:
                    tactile.append((capture_tick, percept))
        seen_subjects = set()
        for _, percept in sorted(tactile, key=lambda item: (item[0], item[1].producer_ts), reverse=True):
            # Expiry of a newer reading cannot revive an older reading for the same contact.
            if percept.subject_ref in seen_subjects:
                continue
            seen_subjects.add(percept.subject_ref)
            result = project_tactile_percept_for_player(
                percept, viewer_actor_id=viewer_actor_id, now=now, clock_domain=clock_domain,
            )
            if result is not None:
                return result
        return None

    def _record_mind_projection_for_percept(self, event: CharacterPerceivedEvent) -> None:
        subject_ref = event.subject_ref or event.target_ref or event.target_actor_id or event.target_object_id or event.target_environment_id
        if subject_ref:
            percepts = self._external_percept_snapshots.setdefault(event.actor_id, [])
            if event.percept_channel == "tactile" and event.clock_domain:
                intensity = event.tactile_intensity_band or "unknown"
                expiry = event.tactile_expires_at
                displayable = (event.tactile_intensity_band is not None
                               and expiry is not None and expiry > event.producer_ts)
                known = intensity != "unknown"
                percept = TactilePerceptForPlayerProjection(
                    actor_id=event.actor_id,
                    subject_ref=subject_ref,
                    source=event.source_candidate_event_id,
                    captured_at=event.producer_ts,
                    producer_ts=event.producer_ts,
                    revision=event.source_candidate_event_id,
                    freshness="current" if displayable else "unknown",
                    visibility="actor_private",
                    uncertainty="known" if known else "unknown",
                    summary=event.perceived_summary,
                    intensity_band=intensity,
                    knowability="known" if known else "unknown",
                    clock_domain=event.clock_domain,
                    expires_at=expiry if displayable else None,
                    capture_tick=event.monotonic_tick,
                )
            else:
                percept = ExternalPerceptSnapshot(
                    actor_id=event.actor_id,
                    subject_ref=subject_ref,
                    source=event.source_candidate_event_id,
                    captured_at=event.producer_ts,
                    producer_ts=event.producer_ts,
                    revision=event.source_candidate_event_id,
                    freshness="unknown",
                    visibility="actor_private",
                    uncertainty="unknown",
                    summary=event.perceived_summary,
                )
            percepts = [*percepts, percept]
            if len(percepts) > 8:
                evicted = percepts.pop(0)
                if isinstance(evicted, TactilePerceptForPlayerProjection):
                    # A late delivery still in the cache must not outlive its superseding reading.
                    evicted_order = (evicted.effective_capture_tick, evicted.producer_ts)
                    percepts = [
                        item for item in percepts if not (
                            isinstance(item, TactilePerceptForPlayerProjection)
                            and item.subject_ref == evicted.subject_ref
                            and item.clock_domain == evicted.clock_domain
                            and (item.effective_capture_tick, item.producer_ts) <= evicted_order
                        )
                    ]
            self._external_percept_snapshots[event.actor_id] = percepts
        inbox = self._mind_event_inbox.setdefault(event.actor_id, [])
        inbox.append({
            "event_type": event.event_type,
            "source_ref": event.source_candidate_event_id,
            "captured_at": event.producer_ts,
            "producer_ts": event.producer_ts,
            "revision": event.source_candidate_event_id,
            "visibility": "actor_private",
            "summary": event.perceived_summary,
        })
        self._mind_event_inbox[event.actor_id] = inbox[-8:]

    def _skill_affordance_summary_payload(
        self,
        *,
        actor_id: str,
        effective_profile: dict[str, object],
    ) -> dict[str, object]:
        cached = self._last_skill_affordance_summaries.get(actor_id)
        if cached is not None:
            return dict(cached)
        return self._build_skill_affordance_summary(
            actor_id=actor_id,
            effective_profile=effective_profile,
        )

    def _build_skill_affordance_summary(
        self,
        *,
        actor_id: str,
        effective_profile: dict[str, object],
    ) -> dict[str, object]:
        skill_states = self._skill_service.initial_skill_states(
            actor_id=actor_id,
            profile=effective_profile,
        )
        return self._skill_service.build_affordance_summary(
            actor_id=actor_id,
            skill_states=skill_states,
        ).model_dump()

    def _background_entry_reason(self, actor_id, producer_ts, supervision, snapshot):
        if not self.supports_actor(actor_id):
            return 'unsupported_actor'
        if not self._background_cognition_enabled:
            return 'background_disabled'
        if self.get_background_mode(actor_id) == 'off':
            return 'actor_background_off'
        if not supervision.active_constraints.allow_background_loop:
            return 'supervision_blocked_background_loop'
        interval = int(supervision.active_constraints.min_tick_interval_ms or 0)
        previous = self._last_background_tick_ms.get(actor_id)
        if interval > 0 and previous is not None and producer_ts - previous < interval:
            return 'tick_not_due'
        return 'missing_snapshot' if snapshot is None else ''

    def _plan_background_entry(self, actor_id, producer_ts):
        if not self.supports_actor(actor_id):
            return dict(supported=False, events=[], normalized_payload={}, after=None,
                result=CharacterBackgroundCognitionResult(actor_id=actor_id, producer_ts=producer_ts, ran=False, reason='unsupported_actor').model_dump(mode='json'))
        supervision = self._supervision_states.get(actor_id) or self._default_supervision_state(actor_id)
        snapshot = self.get_private_snapshot(actor_id)
        reason = self._background_entry_reason(actor_id, producer_ts, supervision, snapshot)
        result = CharacterBackgroundCognitionResult(actor_id=actor_id, producer_ts=producer_ts,
            ran=False, reason=reason, current_level=supervision.current_level).model_dump(mode='json') if reason else None
        return dict(supported=True, events=[], normalized_payload={}, result=result,
            after=None if snapshot is None else dict(private_snapshot=snapshot.model_dump(mode='json'),
                supervision_state=supervision.model_dump(mode='json'), wake_up=deepcopy(self._wake_up_signals.get(actor_id))))

    def _run_background_cognition_tick_steps(
        self,
        *,
        actor_id: str,
        producer_ts: int,
    ) -> Generator[CognitionRequest, dict[str, object], CharacterBackgroundCognitionResult]:
        if self.supports_actor(actor_id):
            self._supervision_state_for(actor_id)
        planned = self._plan_background_entry(actor_id, producer_ts)
        if planned['result'] is not None:
            return CharacterBackgroundCognitionResult.model_validate(planned['result'])
        supervision_state = self._supervision_state_for(actor_id)
        background_mode = self.get_background_mode(actor_id)
        snapshot = self.get_private_snapshot(actor_id)
        memory_record_bundle = self.get_memory_record_bundle(actor_id)
        working_memory_state = self.get_working_memory_state_record(
            actor_id, snapshot.model_dump(), max_entries=self.COGNITION_WORKING_MEMORY_LIMIT
        )
        current_goal_state = self.get_goal_state(actor_id)
        goal_state_history = self.get_goal_state_history(actor_id)
        unresolved_tensions = self.get_unresolved_tensions(actor_id)
        background_agenda_state = self.get_background_agenda_state(actor_id)
        background_payload = self._background_reappraisal_payload(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=snapshot,
            current_goal_state=current_goal_state,
            unresolved_tensions=unresolved_tensions,
            supervision_state=supervision_state.model_dump(),
        )
        background_turn = CharacterTurnContext.begin(
            actor_id=actor_id, source_event_ref=f"background:{actor_id}:{producer_ts}",
            producer_ts=producer_ts, causation_id=f"background:{actor_id}:{producer_ts}",
            correlation_id=f"background:{actor_id}:{producer_ts}",
            input_revision_vector={"l1_input": producer_ts}, memory_revision_vector={"memory": 0},
            policy_revision="policy:character-runtime:v1", snapshot_revision=producer_ts,
            branch_id="branch:main",
        )
        background_contract = {}
        interpretation = yield from self._interpret_with_continuity_floor(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=snapshot,
            control_mode=self.get_control_mode(actor_id),
            source_stage="background_cognition_tick",
            frozen_context=background_contract,
            run_model=lambda memory_override=None: (background_contract.update(self._freeze_turn_cognition_contract(actor_id, snapshot, background_turn)) or self._l2.prepare_background_state(
                snapshot,
                background_payload,
                memory_bundle=memory_override if memory_override is not None else memory_record_bundle,
                control_mode=self.get_control_mode(actor_id),
                working_memory_state=working_memory_state,
                current_goal_state=current_goal_state,
                goal_state_history=goal_state_history,
                supervision_state=supervision_state.model_dump(),
                unresolved_tensions=unresolved_tensions,
                background_agenda_state=background_agenda_state,
                effective_profile=background_contract["effective_profile"],
                turn_context=background_turn,
                capability_envelope=background_contract["capability_envelope"],
                cognition_policy=background_contract["cognition_policy"],
            )),
        )
        if interpretation.cognition_status == "model":
            self._apply_cognition_update(
                actor_id=actor_id,
                producer_ts=producer_ts,
                interpretation=interpretation,
            )
        self._record_interpretation_event(actor_id, producer_ts, interpretation)
        behavior_policy_snapshot = self._behavior_policy_store.accepted_snapshot(
            actor_id, now=producer_ts
        )
        decision = yield from self._select_intent_with_continuity_floor(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=snapshot,
            interpretation=interpretation,
            control_mode=self.get_control_mode(actor_id),
            source_stage="background_cognition_tick",
            run_model=lambda memory_override=None: self._l3.prepare_intent_plan(
                interpretation=interpretation,
                snapshot=snapshot.model_dump(),
                commitment_revision=self._active_execution_revision(actor_id),
                profile=self._profile_payload(actor_id),
                memory_bundle=memory_override if memory_override is not None else memory_record_bundle,
                control_mode=self.get_control_mode(actor_id),
                working_memory_state=working_memory_state,
                current_goal_state=current_goal_state,
                goal_state_history=goal_state_history,
                supervision_state=supervision_state.model_dump(),
                unresolved_tensions=unresolved_tensions,
                background_agenda_state=background_agenda_state,
                behavior_policy_snapshot=behavior_policy_snapshot,
                effective_profile=background_contract["effective_profile"],
                turn_context=background_turn,
                capability_envelope=background_contract["capability_envelope"],
                cognition_policy=background_contract["cognition_policy"],
                frame=self._restore_cognition_mind_frame(dict(background_contract, turn_context=background_turn)),
            ),
        )
        self._consume_behavior_policy_for_turn(
            behavior_policy_snapshot,
            turn_id=f"background:{actor_id}:{producer_ts}",
            producer_ts=producer_ts,
            decision=decision,
            causation_id=f"background:{actor_id}:{producer_ts}",
            correlation_id=f"background:{actor_id}:{producer_ts}",
        )
        self._record_goal_state_event(actor_id, producer_ts, decision)
        self._last_background_tick_ms[actor_id] = producer_ts
        agenda_state = self._build_background_agenda_state(
            actor_id=actor_id,
            producer_ts=producer_ts,
            interpretation=interpretation,
            decision=decision,
            supervision_state=supervision_state.model_dump(),
            unresolved_tensions=unresolved_tensions,
        )
        self._background_agenda_states[actor_id] = agenda_state
        self._record_background_cognition_event(
            actor_id=actor_id,
            producer_ts=producer_ts,
            background_payload=background_payload,
            interpretation=interpretation,
            decision=decision,
            supervision_state=supervision_state.model_dump(),
            unresolved_tensions=unresolved_tensions,
            agenda_state=agenda_state,
        )
        self._queue_observatory_stage_event(
            actor_id=actor_id,
            producer_ts=producer_ts,
            stage="background_cognition_tick",
            summary=interpretation.interpreted_summary,
            focus_target=str(interpretation.attention_target or self._snapshot_focus_target(snapshot)),
            intent_label=decision.selected_intent,
            participants=self._participants_for_actor(actor_id, str(interpretation.attention_target or self._snapshot_focus_target(snapshot))),
            detail={
                "background_mode": background_mode,
                "supervision_state": supervision_state.model_dump(),
                "background_payload": background_payload,
                "interpretation": interpretation.model_dump(),
                "decision": decision.model_dump(),
                "background_agenda_state": agenda_state.model_dump(),
            },
        )
        self._queue_observatory_snapshot(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=snapshot,
            memory_bundle=memory_record_bundle,
        )
        return CharacterBackgroundCognitionResult(
            actor_id=actor_id,
            ran=True,
            producer_ts=producer_ts,
            reason="background_tick_completed",
            interpretation_summary=interpretation.interpreted_summary,
            selected_intent=decision.selected_intent,
            current_level=supervision_state.current_level,
        )

    def run_background_cognition_ticks(self, producer_ts: int) -> list[CharacterBackgroundCognitionResult]:
        return [
            self.run_background_cognition_tick(actor_id=actor_id, producer_ts=producer_ts)
            for actor_id in sorted(self._supported_actor_ids)
            if self.get_background_mode(actor_id) in {"active", "quiet"}
        ]

    def run_scheduled_background_cognition_ticks(self, producer_ts: int) -> list[CharacterBackgroundCognitionResult]:
        return [
            self.run_background_cognition_tick(actor_id=actor_id, producer_ts=producer_ts)
            for actor_id in self.get_schedulable_actor_ids()
            if self.get_background_mode(actor_id) in {"active", "quiet"}
        ]

    def get_runtime_cadence_policy(self) -> dict[str, object]:
        return self._cadence_policy.model_dump()

    def set_runtime_cadence_policy(
        self,
        *,
        perception_interval_ms: int | None = None,
        cognition_interval_ms: int | None = None,
        degraded_mode: bool | None = None,
    ) -> None:
        self._cadence_policy = RuntimeCadencePolicy(
            perception_interval_ms=(
                perception_interval_ms
                if perception_interval_ms is not None
                else self._cadence_policy.perception_interval_ms
            ),
            cognition_interval_ms=(
                cognition_interval_ms
                if cognition_interval_ms is not None
                else self._cadence_policy.cognition_interval_ms
            ),
            degraded_mode=(
                degraded_mode
                if degraded_mode is not None
                else self._cadence_policy.degraded_mode
            ),
        )

    def get_runtime_continuity_state(self, actor_id: str) -> dict[str, object]:
        return self._continuity_state_for(actor_id).model_dump()

    def get_runtime_population_policy(self) -> dict[str, object]:
        return self._population_policy.model_dump()

    def set_runtime_population_policy(
        self,
        *,
        max_active_actors_per_tick: int | None = None,
        wake_up_batch_size: int | None = None,
        degraded_population_threshold: int | None = None,
        prioritize_continuity_recovery: bool | None = None,
    ) -> None:
        self._population_policy = RuntimePopulationPolicy(
            max_active_actors_per_tick=(
                max_active_actors_per_tick
                if max_active_actors_per_tick is not None
                else self._population_policy.max_active_actors_per_tick
            ),
            wake_up_batch_size=(
                wake_up_batch_size
                if wake_up_batch_size is not None
                else self._population_policy.wake_up_batch_size
            ),
            degraded_population_threshold=(
                degraded_population_threshold
                if degraded_population_threshold is not None
                else self._population_policy.degraded_population_threshold
            ),
            prioritize_continuity_recovery=(
                prioritize_continuity_recovery
                if prioritize_continuity_recovery is not None
                else self._population_policy.prioritize_continuity_recovery
            ),
        )

    def get_schedulable_actor_ids(self) -> list[str]:
        return select_schedulable_actor_ids(
            candidates=self._runtime_wake_up_candidates(),
            policy=self._population_policy,
            actor_population=len(self._supported_actor_ids),
        )

    def get_runtime_scheduling_state(self) -> dict[str, object]:
        actor_population = len(self._supported_actor_ids)
        candidates = self._runtime_wake_up_candidates()
        active_actor_ids = select_schedulable_actor_ids(
            candidates=candidates,
            policy=self._population_policy,
            actor_population=actor_population,
        )
        degraded_population = actor_population >= self._population_policy.degraded_population_threshold
        active_limit = (
            self._population_policy.wake_up_batch_size
            if degraded_population
            else self._population_policy.max_active_actors_per_tick
        )
        per_actor: dict[str, dict[str, object]] = {}
        active_actor_reason_map: dict[str, list[str]] = {}
        for candidate in candidates:
            selection_reason_tags = self._scheduling_reason_tags(
                candidate=candidate,
                active_actor_ids=active_actor_ids,
            )
            per_actor[candidate.actor_id] = {
                "actor_selected": candidate.actor_id in active_actor_ids,
                "wake_up_requested": candidate.wake_up_requested,
                "continuity_priority": candidate.continuity_priority,
                "salience": candidate.salience,
                "last_active_ts": candidate.last_active_ts,
                "selection_reason_tags": selection_reason_tags,
            }
            if candidate.actor_id in active_actor_ids:
                active_actor_reason_map[candidate.actor_id] = selection_reason_tags
        round_reason_tags = self._round_reason_tags(
            active_actor_ids=active_actor_ids,
            active_actor_reason_map=active_actor_reason_map,
        )
        lead_actor_id = active_actor_ids[0] if active_actor_ids else ""
        return {
            "round_id": self._scheduling_round_id,
            "round_started_at": self._scheduling_round_started_at,
            "actor_population": actor_population,
            "active_limit": active_limit,
            "degraded_population": degraded_population,
            "active_actor_ids": active_actor_ids,
            "lead_actor_id": lead_actor_id,
            "round_reason_tags": round_reason_tags,
            "round_summary": self._round_summary(
                round_id=self._scheduling_round_id,
                active_actor_ids=active_actor_ids,
                round_reason_tags=round_reason_tags,
            ),
            "active_actor_reason_map": active_actor_reason_map,
            "per_actor": per_actor,
        }

    def drain_suggestion_packets(self, actor_id: str | None = None) -> list[CharacterSuggestionPacket]:
        if actor_id is None:
            packets = self._pending_suggestions
            self._pending_suggestions = []
            return packets
        matched = [packet for packet in self._pending_suggestions if packet.actor_id == actor_id]
        self._pending_suggestions = [packet for packet in self._pending_suggestions if packet.actor_id != actor_id]
        return matched

    def _discard_pending_suggestion(self, actor_id: str, suggestion_ref: str) -> None:
        self._pending_suggestions = [
            packet for packet in self._pending_suggestions
            if (packet.actor_id, packet.suggestion_ref) != (actor_id, suggestion_ref)
        ]

    def resolve_suggestion_decision(
        self,
        decision: CharacterSuggestionDecision | dict[str, object],
        *,
        now_server_epoch_s: int,
        acceptance_revalidator=None,
    ) -> CharacterSuggestionLifecycleReceipt:
        self._assert_cognition_owner()
        decision = CharacterSuggestionDecision.model_validate(decision)
        if type(now_server_epoch_s) is not int or now_server_epoch_s < 0:
            raise ValueError("suggestion_server_time_invalid")
        receipt, _ = self._resolve_suggestion_lifecycle(
            actor_id=decision.actor_id,
            suggestion_ref=decision.suggestion_ref,
            now_server_epoch_s=now_server_epoch_s,
            decision=decision,
            acceptance_revalidator=acceptance_revalidator,
        )
        if receipt.status != "pending":
            self._discard_pending_suggestion(decision.actor_id, decision.suggestion_ref)
        return receipt

    def expire_pending_suggestions(
        self,
        *,
        now_server_epoch_s: int,
    ) -> tuple[CharacterSuggestionLifecycleReceipt, ...]:
        self._assert_cognition_owner()
        if type(now_server_epoch_s) is not int or now_server_epoch_s < 0:
            raise ValueError("suggestion_server_time_invalid")
        expired = []
        for actor_id, suggestion_ref in self._session_store.list_expired_suggestion_receipts(
            now_server_epoch_s,
        ):
            receipt, committed = self._resolve_suggestion_lifecycle(
                actor_id=actor_id,
                suggestion_ref=suggestion_ref,
                now_server_epoch_s=now_server_epoch_s,
                decision=None,
                acceptance_revalidator=None,
            )
            if receipt.status != "pending":
                self._discard_pending_suggestion(actor_id, suggestion_ref)
            if committed and receipt.status == "expired":
                expired.append(receipt)
        return tuple(expired)

    def _resolve_suggestion_lifecycle(
        self,
        *,
        actor_id: str,
        suggestion_ref: str,
        now_server_epoch_s: int,
        decision: CharacterSuggestionDecision | None,
        acceptance_revalidator,
    ) -> tuple[CharacterSuggestionLifecycleReceipt, bool]:
        store = self._session_store
        with store.transaction():
            terminal = store.read_receipt(
                actor_id,
                kind="character_suggestion_terminal",
                key=suggestion_ref,
            )
            if terminal is not None:
                previous = CharacterSuggestionLifecycleReceipt.model_validate(terminal)
                if decision is None:
                    return previous, False
                if (previous.status == decision.decision == "accepted"
                        and previous.accepted_candidate_id != decision.candidate_id):
                    raise ValueError("suggestion_candidate_mismatch")
                if previous.status in {decision.decision, "expired", "superseded"}:
                    return previous, False
                raise ValueError("suggestion_terminal_conflict")

            pending = store.read_receipt(
                actor_id,
                kind="character_suggestion_pending",
                key=suggestion_ref,
            )
            if pending is None:
                raise ValueError("suggestion_not_found")
            pending_receipt = CharacterSuggestionLifecycleReceipt.model_validate(pending)
            packet_event = store.read_committed_event_for_receipt(
                actor_id,
                kind="character_suggestion_pending",
                key=suggestion_ref,
            )
            if packet_event is None or packet_event.get("event_type") != "character_agent_suggestion_packet":
                raise ValueError("suggestion_source_missing")
            packet = CharacterSuggestionPacket.model_validate(packet_event["payload"])
            if (packet.actor_id != actor_id or packet.suggestion_ref != suggestion_ref
                    or self._suggestion_packet_digest(packet_event["payload"]) != pending_receipt.packet_digest):
                raise ValueError("suggestion_source_conflict")

            latest = store.last_event(actor_id, event_type="character_agent_suggestion_packet")
            revalidation: dict[str, object] = {}
            contract_digest = None
            if latest is None or latest.get("payload", {}).get("suggestion_ref") != suggestion_ref:
                status, reason = "superseded", "newer_suggestion_exists"
            elif (packet.expires_at_server_epoch_s is not None
                    and now_server_epoch_s >= packet.expires_at_server_epoch_s):
                status, reason = "expired", "suggestion_expired"
            elif decision is None:
                return pending_receipt, False
            elif decision.decision == "rejected":
                status, reason = "rejected", "player_rejected"
            else:
                if packet.expires_at_server_epoch_s is None:
                    raise ValueError("suggestion_expiry_unconfigured")
                if decision.candidate_id != packet.candidate_id:
                    raise ValueError("suggestion_candidate_mismatch")
                if acceptance_revalidator is None:
                    raise ValueError("suggestion_revalidation_unavailable")
                revalidation = acceptance_revalidator(packet)
                if not isinstance(revalidation, dict):
                    raise ValueError("suggestion_revalidation_invalid")
                contract_digest = revalidation.get("execution_contract_digest")
                candidate_proof_matches = bool(
                    packet.candidate_digest
                    and packet.candidate_revision_pins
                    and revalidation.get("candidate_digest") == packet.candidate_digest
                    and revalidation.get("candidate_revision_pins") == packet.candidate_revision_pins
                )
                if (revalidation.get("valid") is True
                        and revalidation.get("l3_revalidated") is True
                        and revalidation.get("l4_revalidated") is True
                        and revalidation.get("candidate_id") == packet.candidate_id
                        and candidate_proof_matches
                        and isinstance(contract_digest, str) and contract_digest):
                    status, reason = "accepted", ""
                else:
                    status = "superseded"
                    reason = str(revalidation.get("reason", "suggestion_revalidation_failed")
                                 or "suggestion_revalidation_failed")

            receipt = CharacterSuggestionLifecycleReceipt(
                actor_id=actor_id,
                suggestion_ref=suggestion_ref,
                status=status,
                packet_digest=pending_receipt.packet_digest,
                created_producer_ts=pending_receipt.created_producer_ts,
                expires_at_server_epoch_s=pending_receipt.expires_at_server_epoch_s,
                source_cognition_task_ref=pending_receipt.source_cognition_task_ref,
                request_id=decision.request_id if decision is not None else None,
                accepted_candidate_id=(
                    decision.candidate_id
                    if decision is not None and status == "accepted"
                    else None
                ),
                decided_at_server_epoch_s=now_server_epoch_s,
                reason=reason,
                l3_revalidated=revalidation.get("l3_revalidated") is True,
                l4_revalidated=revalidation.get("l4_revalidated") is True,
                revalidated_candidate_digest=(
                    packet.candidate_digest if status == "accepted" else None
                ),
                revalidated_candidate_revision_pins=(
                    dict(packet.candidate_revision_pins) if status == "accepted" else None
                ),
                execution_contract_digest=(
                    str(contract_digest)
                    if status == "accepted" and isinstance(contract_digest, str) and contract_digest
                    else None
                ),
            )
            self._append_session_event(
                actor_id=actor_id,
                event_type="character_agent_suggestion_lifecycle",
                producer_ts=now_server_epoch_s,
                expected_revision=store.event_count(actor_id),
                payload={"receipt": receipt.model_dump(mode="json", exclude_none=True)},
            )
        return receipt, True

    @staticmethod
    def _suggestion_packet_digest(payload: object) -> str:
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    def drain_observatory_messages(self, actor_id: str | None = None) -> list[dict[str, object]]:
        if actor_id is None:
            messages = self._pending_observatory_messages
            self._pending_observatory_messages = []
            return messages
        matched: list[dict[str, object]] = []
        remaining: list[dict[str, object]] = []
        for message in self._pending_observatory_messages:
            payload = message.get("payload", {})
            if isinstance(payload, dict) and str(payload.get("actor_id", "") or "") == actor_id:
                matched.append(message)
            else:
                remaining.append(message)
        self._pending_observatory_messages = remaining
        return matched

    def filter_commands_for_actor(
        self,
        actor_id: str,
        commands: list[CharacterGoalCommand],
    ) -> list[CharacterGoalCommand]:
        mode = self.get_control_mode(actor_id)
        if mode == "player_priority_assisted":
            return []
        return [command for command in commands if self.is_command_allowed_for_mode(mode, command.command_type)]

    def _record_character_perceived_event(self, event: CharacterPerceivedEvent, *,
        verification_result: ActivePerceptionResult | None = None, verification_conflict_refs: list[str] | None = None,
    ) -> None:
        event = CharacterPerceivedEvent.model_validate(event.model_dump())
        stored = self._append_session_event(
            actor_id=event.actor_id,
            event_type="character_perceived_event",
            producer_ts=event.producer_ts,
            payload={
                "percept_channel": event.percept_channel,
                "room_id": event.room_id, "scene_id": event.scene_id, "zone_id": event.zone_id,
                **({"verification_request_ref": verification_result.request_id,
                    "verification_result": verification_result.model_dump(),
                    "verification_conflict_refs": verification_conflict_refs or []} if verification_result else {}),
                "summary": event.perceived_summary,
                "tags": [event.percept_channel],
                "source_candidate_event_id": event.source_candidate_event_id,
                "source_actor_id": event.source_actor_id,
                "target_actor_id": event.target_actor_id,
                "target_object_id": event.target_object_id,
                "target_environment_id": event.target_environment_id,
                "target_ref": event.target_ref,
                "world_anchor_id": event.world_anchor_id,
                "capture_id": event.capture_id,
                "capture_root_id": event.capture_root_id,
                "source_ref_lineage": list(event.source_ref_lineage),
                "clarity_score": event.clarity_score,
                "certainty_score": event.certainty_score,
                **({"fact_claim": event.fact_claim.model_dump()} if event.fact_claim is not None else {}),
            },
        )
        if verification_result is not None:
            self._persist_graph_continuity(actor_id=event.actor_id, producer_ts=event.producer_ts)
        self._project_session_event(stored)
        self._update_memory_scene_knowledge(stored)
        if event.fact_claim is not None:
            subject_ref = (event.subject_ref or event.target_ref or event.target_actor_id
                           or event.target_object_id or event.target_environment_id)
            knowledge = self._l1.get_actor_scene_knowledge_store().entries_for_actor(event.actor_id)
            conflict_refs = [conflict.conflict_id for entry in knowledge
                             if entry.subject_ref == subject_ref
                             for conflict in entry.conflicts if not conflict.resolved]
            if conflict_refs:
                self._maybe_emit_slow_goal_trigger(
                    actor_id=event.actor_id, producer_ts=event.producer_ts,
                    payload={"slow_goal_trigger_kind": "context_conflict", "conflict_refs": conflict_refs},
                    source_event=stored, source_stage="percept_conflict",
                )

    def _update_memory_scene_knowledge(self, event: dict[str, object]) -> None:
        actor_id, index = str(event['actor_id']), int(event['event_index'])
        # 已完成投影的重复调用只需读取；避免无业务更新仍竞争 SQLite 写锁。
        if self._session_store.projection_cursor(actor_id, 'ask') >= index:
            return
        with self._session_store.transaction():
            if self._session_store.projection_cursor(actor_id, 'ask') >= index:
                return
            self._update_memory_scene_knowledge_unchecked(event)
            self._session_store.set_projection_cursor(actor_id, 'ask', index)

    def _update_memory_scene_knowledge_unchecked(self, event: dict[str, object]) -> None:
        payload = event.get("payload", {})
        if not isinstance(payload, dict):
            return
        if event.get("event_type") == "character_agent_settlement_result":
            target = str(payload.get("target_object_id", "") or payload.get("target_actor_id", "") or "")
            if target and payload.get("result_type") == "constraint_state_result":
                self._l1.get_actor_scene_knowledge_store().record(ActorSceneKnowledgeEntry(
                    entry_id=f"ask:{event['actor_id']}:{target}:failure", actor_id=str(event["actor_id"]),
                    session_id=str(payload.get("room_id", "room_demo")), scene_id=str(payload.get("scene_id", "scene_demo")),
                    subject_ref=target, knowledge_type="space", summary=str(payload.get("constraint_summary", "interaction failed")),
                    source_kind="interaction_failure", source_refs=[str(event["event_id"])], confidence=1.0,
                ), producer_ts=int(event["producer_ts"]))
            return
        if payload.get("verification_result"):
            result = ActivePerceptionResult.model_validate(payload["verification_result"])
            result.conflict_refs = list(payload.get("verification_conflict_refs", result.conflict_refs))
            ActivePerceptionPlanner().apply_result(self._l1.get_actor_scene_knowledge_store(), result,
                producer_ts=int(event["producer_ts"]))
            return
        claim_payload = payload.get("fact_claim") if isinstance(payload, dict) else None
        if not isinstance(claim_payload, dict):
            return
        claim = MemoryFactClaim.model_validate(claim_payload)
        self._l1.get_actor_scene_knowledge_store().record(ActorSceneKnowledgeEntry(
            entry_id=f"ask:{event['actor_id']}:{claim.subject_ref}:memory",
            actor_id=str(event["actor_id"]), session_id=str(payload.get("room_id", "room_demo")),
            scene_id=str(payload.get("scene_id", "scene_demo")), subject_ref=claim.subject_ref,
            knowledge_type="space", summary=str(payload.get("summary", "")), source_kind="canonical_percept_bundle",
            source_refs=[str(event["event_id"]), claim.source_ref], confidence=float(payload.get("certainty_score", 1.0)), claim=claim,
        ), producer_ts=int(event["producer_ts"]))

    def _record_relational_belief_from_perceived_event(self, event: CharacterPerceivedEvent) -> None:
        entity_id = str(event.source_actor_id or "")
        if entity_id == "" or entity_id == event.actor_id:
            return
        value = self._infer_relational_belief_value(event)
        stored = self._append_session_event(
            actor_id=event.actor_id,
            event_type="relational_belief_event",
            producer_ts=event.producer_ts,
            payload={
                "entity_id": entity_id,
                "belief_type": "trust_level",
                "value": value,
            },
        )
        self._project_session_event(stored)

    def _infer_relational_belief_value(self, event: CharacterPerceivedEvent) -> str:
        if event.certainty_score < 0.75 or event.clarity_score < 0.85:
            return "guarded"
        return "noticed"

    def _record_self_body_event(self, event: SelfBodyPerceivedEvent) -> None:
        stored = self._append_session_event(
            actor_id=event.actor_id,
            event_type="self_body_perceived_event",
            producer_ts=event.producer_ts,
            payload={
                "body_state_class": event.body_state_class,
                "summary": event.perceived_summary,
                "source_body_result_id": event.source_body_result_id,
            },
        )
        self._project_session_event(stored)

    def _record_siming_event(self, payload: dict[str, object]) -> None:
        actor_id = str(payload.get("target_actor_id", "") or "")
        if actor_id == "":
            return
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="siming_output_event",
            producer_ts=int(payload.get("producer_ts", 0) or 0),
            payload=self._siming_event_payload(payload),
        )
        self._project_session_event(stored)

    @staticmethod
    def _siming_event_payload(payload: dict[str, object]) -> dict[str, object]:
        return {
            "summary": str(payload.get("presentation_hint", "") or ""),
            "pressure_hint": str(payload.get("pressure_hint", "") or ""),
            "salience_boost": payload.get("salience_boost"),
            "reason_scope": str(payload.get("reason_scope", "") or ""),
            "target_object_id": str(payload.get("target_object_id", "") or ""),
            "target_environment_id": str(payload.get("target_environment_id", "") or ""),
        }

    def _plan_execution_request_state(self, actor_id, producer_ts, payload):
        request = self._primary_requested_action(payload)
        request_type = str(request.get('request_type', '') or '')
        target_actor_id = str(request.get('target_actor_id', '') or '')
        ticks = dict(self._last_social_request_tick_ms)
        deferred = self._defer_social_request(ticks, actor_id, request_type, target_actor_id, producer_ts)
        continuity = deepcopy(self._continuity_state.get(actor_id, RuntimeContinuityState(actor_id=actor_id)))
        if not deferred:
            previous_transition = continuity.last_transition_kind
            continuity.interrupted_action = request_type
            continuity.last_transition_kind = "execution_requested"
            if (
                request_type in {"approach", "follow_target"}
                and target_actor_id != ""
                and previous_transition in {"accepted", "rejected"}
            ):
                continuity.last_transition_kind = "recovering"
            if target_actor_id != "":
                continuity.ongoing_contact_target = target_actor_id
        return dict(deferred=deferred, continuity=continuity.model_dump(mode='json'),
            social_ticks=[[*key[1:], value] for key, value in sorted(ticks.items()) if key[0] == actor_id])

    def _install_execution_request_state(self, actor_id, state):
        if not state['deferred']:
            self._continuity_state[actor_id] = RuntimeContinuityState.model_validate(state['continuity'])
        self._last_social_request_tick_ms = {key: value for key, value in self._last_social_request_tick_ms.items() if key[0] != actor_id}
        self._last_social_request_tick_ms.update({(actor_id, kind, target): tick for kind, target, tick in state['social_ticks']})

    def _begin_canonical_turn(
        self,
        *,
        actor_id: str,
        source_event_ref: str,
        producer_ts: int,
        causation_id: str,
        correlation_id: str,
    ) -> CharacterTurnContext:
        return self._turn_coordinator.begin_or_replay(
            actor_id=actor_id,
            source_event_ref=source_event_ref,
            producer_ts=producer_ts,
            causation_id=causation_id,
            correlation_id=correlation_id,
            input_revision_vector={"l1_input": producer_ts},
            memory_revision_vector={"memory": 0},
            policy_revision="policy:character-runtime:v1",
            snapshot_revision=producer_ts,
            branch_id="branch:main",
        )

    # These helpers deliberately construct only durable canonical records.  They
    # are test seams; normal execution remains owned by the cognition runtime.
    def begin_test_turn_awaiting_settlement(
        self, actor_id: str, request_ref: str
    ) -> CharacterTurnContext:
        turn = self._begin_canonical_turn(
            actor_id=actor_id,
            source_event_ref=f"test-pending:{request_ref}",
            producer_ts=1,
            causation_id=f"test-cause:{request_ref}",
            correlation_id=f"test-correlation:{request_ref}",
        )
        for stage in ("context", "interpretation", "goal", "intent"):
            turn = self._turn_coordinator.append_stage(
                context=turn,
                stage=stage,
                payload={"test_stage": stage},
                producer_ts=1,
            )
        expected_revision = self._session_timeline_event_count(actor_id)
        return self._turn_coordinator.append_stage(
            context=turn,
            stage="execution",
            payload={
                "execution_ref": f"execution:{turn.turn_id}",
                "authority_request_ref": request_ref,
                "expected_revision": expected_revision,
            },
            producer_ts=1,
        )

    def flush_continuity_snapshot(self, actor_id: str) -> None:
        """Force a complete recovery checkpoint; unlike the hot current state."""
        self._persist_graph_continuity(
            actor_id=actor_id,
            producer_ts=max(
                (
                    int(event.get("producer_ts", 0) or 0)
                    for event in self.get_session_timeline(actor_id)
                ),
                default=0,
            ),
            force_checkpoint=True,
        )

    def reconcile_character_turn(self, actor_id: str) -> CharacterTurnRecoveryResult:
        if self._turn_recovery_service is None:
            return CharacterTurnRecoveryResult("no_pending_turn", actor_id)
        result = self._turn_recovery_service.reconcile(actor_id)
        if result.status == "recovery_required":
            self._recovery_blocked_actor_ids.add(actor_id)
        elif result.status in {"resumed", "already_committed"} and result.reason is None:
            self._recovery_blocked_actor_ids.discard(actor_id)
        elif result.status == "no_pending_turn" and result.reason is not None:
            self._recovery_blocked_actor_ids.add(actor_id)
        return result

    def outgoing_authority_request_count(self, turn_id: str) -> int:
        return sum(
            1
            for actor_id in self._session_store.actor_ids()
            for event in self.get_session_timeline(actor_id)
            if event.get("event_type") == "character_agent_execution_request"
            and isinstance(event.get("payload"), dict)
            and event["payload"].get("turn_id") == turn_id
        )

    def record_execution_request(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        payload: dict[str, object],
    ) -> None:
        if actor_id in self._recovery_blocked_actor_ids:
            return
        request = self._primary_requested_action(payload)
        request_type = str(request.get("request_type", "") or "")
        target_actor_id = str(request.get("target_actor_id", "") or "")
        state = self._plan_execution_request_state(actor_id, producer_ts, payload)
        self._install_execution_request_state(actor_id, state)
        if state['deferred']:
            snapshot = self._get_snapshot_for_observatory(actor_id, producer_ts)
            self._queue_observatory_stage_event(
                actor_id=actor_id,
                producer_ts=producer_ts,
                stage="cooldown_deferred",
                summary="degraded cooldown defers repeated social-spatial request",
                focus_target=self._snapshot_focus_target(snapshot),
                intent_label="degraded_mode",
                participants=self._participants_for_actor(actor_id, target_actor_id),
                detail={
                    "request_type": request_type,
                    "target_actor_id": target_actor_id,
                    "cooldown_window_ms": self._cadence_policy.cognition_interval_ms,
                },
            )
            return
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_agent_execution_request",
            producer_ts=producer_ts,
            payload=payload,
        )
        self._project_session_event(stored)
        self._queue_observatory_snapshot(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=self._get_snapshot_for_observatory(actor_id, producer_ts),
        )
        self._persist_graph_continuity(actor_id=actor_id, producer_ts=producer_ts)

    def record_settlement_result(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        payload: dict[str, object],
    ) -> None:
        replay_result_id = str(payload.get("result_id", "") or "")
        if replay_result_id:
            for event in self.get_session_timeline(actor_id):
                if (
                    not isinstance(event, dict)
                    or event.get("event_type") != "character_agent_settlement_result"
                    or not isinstance(event.get("payload"), dict)
                    or str(event["payload"].get("result_id", "") or "") != replay_result_id
                ):
                    continue
                prior_payload = self._normalize_settlement_replay_payload(event["payload"])
                incoming_payload = self._normalize_settlement_replay_payload(payload)
                if prior_payload != incoming_payload:
                    raise ValueError("character_settlement_replay_conflict")
                return
        self._refresh_weak_supervision_state(
            actor_id=actor_id,
            producer_ts=producer_ts,
            reason_summary="weak supervision refreshed after settlement result",
        )
        continuity = self._continuity_state_for(actor_id)
        settlement_status = str(payload.get("settlement_status", "") or "")
        action_profile = str(payload.get("action_profile", "") or "")
        continuity.last_transition_kind = settlement_status or str(payload.get("result_type", "") or "")
        if settlement_status in {"accepted", "rejected", "applied"}:
            continuity.interrupted_action = ""
        target_actor_id = str(payload.get("target_actor_id", "") or "")
        if target_actor_id != "":
            continuity.ongoing_contact_target = target_actor_id
        if settlement_status in {"accepted", "rejected"} and action_profile in {"break_contact", "withdraw"}:
            continuity.ongoing_contact_target = ""
        snapshot = self._l1.get_snapshot(actor_id)
        if snapshot is not None:
            result_type = str(payload.get("result_type", "") or "")
            if result_type == "constraint_state_result":
                constraint_summary = str(payload.get("constraint_summary", "") or "")
                snapshot.recent_constraint_results = self._append_recent_entry(
                    snapshot.recent_constraint_results,
                    constraint_summary,
                )
                self._remember_unresolved_tension(
                    actor_id=actor_id,
                    category="constraint_result",
                    summary=constraint_summary or result_type or "constraint_result",
                    target_ref=str(payload.get("target_actor_id", "") or payload.get("target_object_id", "") or payload.get("target_environment_id", "") or ""),
                    producer_ts=producer_ts,
                    source_event_id=str(payload.get("result_id", "") or ""),
                    source_stage="settlement_result",
                    priority=0.85,
                )
            else:
                change_summary = str(payload.get("change_summary", "") or result_type or "world_result")
                snapshot.recent_world_changes = self._append_recent_entry(
                    snapshot.recent_world_changes,
                    change_summary,
                )
                self._remember_unresolved_tension(
                    actor_id=actor_id,
                    category="world_outcome",
                    summary=change_summary,
                    target_ref=str(payload.get("target_actor_id", "") or payload.get("target_object_id", "") or payload.get("target_environment_id", "") or ""),
                    producer_ts=producer_ts,
                    source_event_id=str(payload.get("result_id", "") or ""),
                    source_stage="settlement_result",
                    priority=0.55,
                )
        stored_payload = deepcopy(payload)
        stored_payload.pop("private_snapshot", None)
        stored_payload["action_settlement_result"] = self._action_settlement_result_metadata(stored_payload)
        if snapshot is not None:
            stored_payload["private_snapshot"] = snapshot.model_dump(mode="json")
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_agent_settlement_result",
            producer_ts=producer_ts,
            payload=stored_payload,
        )
        self._project_session_event(stored)
        target = str(payload.get("target_object_id", "") or payload.get("target_actor_id", "") or "")
        self._update_memory_scene_knowledge(stored)
        if (payload.get("result_type") == "action_resolution_result" and payload.get("resolution_status") == "accepted"
            and payload.get("actor_id") == actor_id and target and payload.get("read_content") and payload.get("read_source_ref")):
            source = str(payload["read_source_ref"])
            self._record_character_perceived_event(CharacterPerceivedEvent(
                actor_id=actor_id, percept_channel="record", producer_ts=producer_ts,
                room_id=str(payload.get("room_id", "room_demo")), scene_id=str(payload.get("scene_id", "scene_demo")),
                zone_id=str(payload.get("zone_id", "zone_focus")), target_object_id=target,
                perceived_summary=f"record {target}: {payload['read_content']}",
                source_candidate_event_id=str(payload["result_id"]), source_ref_lineage=[source, str(payload["result_id"])],
                fact_claim=MemoryFactClaim(scope_ref=f"record:{payload.get('room_id', 'room_demo')}", subject_ref=target,
                    predicate="record_content", value=str(payload["read_content"]), valid_at=producer_ts, source_ref=source),
            ))
        behavior_timeline = self._session_store.read_events_page(
            actor_id,
            through_index=int(stored["event_index"]),
            event_types=(
                "l2_reasoning_request",
                "character_interpretation_event",
                "goal_state_event",
                "character_agent_execution_request",
            ),
            limit=max(1, int(stored["event_index"])),
        )
        evaluation = self._record_behavior_evaluation(
            actor_id=actor_id,
            producer_ts=producer_ts,
            settlement_event=stored,
            timeline=behavior_timeline,
        )
        if self._behavior_turn_projection is not None:
            self._behavior_turn_projection.record(
                actor_id=actor_id,
                producer_ts=producer_ts,
                settlement_event=stored,
                evaluation=evaluation,
                timeline=behavior_timeline,
            )
        self._maybe_emit_slow_goal_trigger(actor_id=actor_id, producer_ts=producer_ts,
            payload=stored_payload, source_event=stored)
        outcome_summary = str(stored_payload.get("constraint_summary", "") or stored_payload.get("change_summary", "") or stored_payload.get("stable_state_summary", "") or stored_payload.get("result_type", "") or "")
        self._set_observatory_context(actor_id, "latest_outcome_summary", outcome_summary)
        self._queue_observatory_stage_event(
            actor_id=actor_id,
            producer_ts=producer_ts,
            stage="settlement_result",
            summary=outcome_summary,
            focus_target=self._snapshot_focus_target(self._get_snapshot_for_observatory(actor_id, producer_ts)),
            intent_label=str(stored_payload.get("result_type", "") or ""),
            participants=self._participants_for_actor(actor_id, str(stored_payload.get("target_actor_id", "") or str(stored_payload.get("target_object_id", "") or str(stored_payload.get("target_environment_id", "") or "")))),
            detail=dict(stored_payload),
        )
        self._queue_observatory_snapshot(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=self._get_snapshot_for_observatory(actor_id, producer_ts),
        )
        # The settlement refreshed supervision and continuity above; persist
        # them unconditionally.  The slow-goal trigger persists only when a
        # handler is installed and a trigger fires, so it cannot stand in.
        self._persist_graph_continuity(actor_id=actor_id, producer_ts=producer_ts)

    def set_slow_goal_trigger_handler(self, handler, *, already_delegated=None) -> None:
        """Install the owner admission bridge; ``None`` disables dispatch."""
        if handler is not None and not callable(handler):
            raise TypeError("slow_goal_trigger_handler_must_be_callable")
        self._slow_goal_trigger_handler = handler
        self._slow_goal_already_delegated = already_delegated

    def _maybe_emit_slow_goal_trigger(self, *, actor_id: str, producer_ts: int,
                                      payload: dict[str, object], source_event: dict[str, object],
                                      source_stage: str = "settlement_result") -> None:
        handler = self._slow_goal_trigger_handler
        if handler is None:
            return
        history = [event.get("payload", {}) for event in self._session_store.list_events(actor_id)
                   if event.get("event_type") == "character_agent_settlement_result"
                   and event.get("event_id") != source_event.get("event_id")]
        goal_revision = sum(1 for event in self._session_store.list_events(actor_id)
                            if event.get("event_type") == "goal_state_event")
        source_event_id = str(source_event.get("event_id", "") or "")
        next_index = self._session_store.event_count(actor_id) + 1
        trigger_source_ref = f"{actor_id}:character_goal_proposal_trigger:{producer_ts}:{self._session_store._runtime_id}:{next_index}"
        snapshot = self._get_snapshot_for_observatory(actor_id, producer_ts)
        turn = CharacterTurnContext.begin(
            actor_id=actor_id, source_event_ref=trigger_source_ref,
            producer_ts=producer_ts, causation_id=source_event_id,
            correlation_id=source_event_id,
            input_revision_vector={"session": self._session_store.event_count(actor_id)},
            memory_revision_vector={"memory": self.get_memory_revision(actor_id)},
            policy_revision="policy:character-runtime:v1",
            snapshot_revision=snapshot.producer_ts, branch_id="branch:main",
        )
        contract = self._freeze_turn_cognition_contract(actor_id, snapshot, turn)
        trigger = derive_goal_proposal_trigger(
            payload, history=history, frame_digest="pending",
            goal_revision=goal_revision, source_event_id=trigger_source_ref,
        )
        if trigger is None:
            return
        if source_stage == "percept_conflict":
            trigger["evidence_refs"] = list(dict.fromkeys([*trigger["evidence_refs"], source_event_id]))
        already_delegated = self._slow_goal_already_delegated
        if already_delegated is not None and already_delegated(actor_id, trigger):
            return
        frame = self.build_shadow_mind_frame(
            actor_id=actor_id, producer_ts=producer_ts,
            trigger_event={"event_id": trigger_source_ref,
                           "event_type": "character_goal_proposal_trigger",
                           "source_stage": source_stage},
            turn_context=turn, source_refs=list(dict.fromkeys(
                [trigger_source_ref, *trigger.get("evidence_refs", [])]
            )),
        )
        trigger["frame_digest"] = str(frame["frame_digest"])
        # Persist a distinct actor-private source event carrying the contract.
        # Admission validates this committed source; settlement payloads remain
        # immutable and L2 hints never become trigger authority.
        trigger_source = self._append_session_event(
            actor_id=actor_id, event_type="character_goal_proposal_trigger",
            producer_ts=producer_ts,
            payload={"goal_proposal_trigger": trigger,
                     "settlement_event_ref": source_event.get("event_id", "")},
        )
        if trigger_source.get("event_id") != trigger_source_ref:
            raise ValueError("character_goal_proposal_trigger_id_mismatch")
        self._project_session_event(trigger_source)
        handler(actor_id=actor_id, producer_ts=producer_ts, source_event=trigger_source,
                trigger=trigger, frame=frame, cognition_contract=contract)
        self._persist_graph_continuity(actor_id=actor_id, producer_ts=producer_ts)

    def _record_behavior_evaluation(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        settlement_event: dict[str, object],
        timeline: list[dict[str, object]] | None = None,
    ) -> dict[str, object]:
        timeline_before_evaluation = self.get_session_timeline(actor_id)
        turn = self._canonical_turn_context_for_settlement(
            settlement_event=settlement_event,
            timeline=timeline_before_evaluation,
        )
        evaluation_model = self._behavior_evaluation.evaluate(
            turn=turn,
            actor_id=actor_id,
            settlement_event=settlement_event,
            timeline=timeline if timeline is not None else timeline_before_evaluation,
        )
        evaluation = evaluation_model.model_dump(mode="json")
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_behavior_evaluation_event",
            producer_ts=producer_ts,
            payload=evaluation,
        )
        self._project_session_event(stored)
        candidate = evaluation.get("candidate_policy")
        if isinstance(candidate, dict):
            settlement_payload = settlement_event.get("payload", {})
            if not isinstance(settlement_payload, dict):
                return evaluation
            canonical_turn_id = str(settlement_payload.get("turn_id", "") or "")
            canonical_branch_id = str(settlement_payload.get("branch_id", "") or "")
            canonical_causation_id = str(settlement_payload.get("causation_id", "") or "")
            canonical_correlation_id = str(settlement_payload.get("correlation_id", "") or "")
            if not all((canonical_turn_id, canonical_branch_id, canonical_causation_id, canonical_correlation_id)):
                return evaluation
            raw_source_revision = settlement_event.get("event_index")
            if not isinstance(raw_source_revision, int) or isinstance(raw_source_revision, bool) or raw_source_revision < 1:
                return evaluation
            canonical_source_revision = raw_source_revision
            supplied_source_revision = settlement_payload.get("source_revision")
            if supplied_source_revision is not None:
                if (
                    not isinstance(supplied_source_revision, int)
                    or isinstance(supplied_source_revision, bool)
                    or supplied_source_revision != canonical_source_revision
                ):
                    return evaluation
            timeline = self.get_session_timeline(actor_id)
            if not any(
                isinstance(event, dict)
                and event.get("event_id") == settlement_event.get("event_id")
                and event.get("event_index") == canonical_source_revision
                for event in timeline
            ):
                return evaluation
            canonical_valid_at = int(
                settlement_payload.get("valid_at", settlement_event.get("producer_ts", producer_ts))
                or producer_ts
            )
            if canonical_valid_at != int(settlement_event.get("producer_ts", producer_ts) or producer_ts):
                return evaluation
            policy_id = str(candidate.get("candidate_id", "") or "")
            policy_type = str(candidate.get("policy_type", "") or "")
            evidence = candidate.get("evidence", {})
            evidence_refs = [
                str(ref)
                for ref in evaluation.get("source_refs", [])
                if isinstance(ref, str) and ref
            ]
            if policy_id == "" or policy_type not in {"recovery", "recall", "skill_calibration", "cadence"}:
                return evaluation
            policy = self._behavior_policy_store.propose(
                BehaviorPolicyRecord(
                    policy_id=policy_id,
                    actor_id=actor_id,
                    source_turn_id=canonical_turn_id,
                    branch_id=canonical_branch_id,
                    valid_at=canonical_valid_at,
                    causation_id=canonical_causation_id,
                    correlation_id=canonical_correlation_id,
                    source_revision=canonical_source_revision,
                    policy_type=policy_type,
                    failed_intent=str(candidate.get("failed_intent", "") or ""),
                    hypothesis=str(candidate.get("hypothesis", "") or ""),
                    status="candidate",
                    created_at=producer_ts,
                    expires_at=producer_ts + 60_000,
                    max_consumptions=1,
                    failure_window=60_000,
                    failure_count=1,
                    evidence_refs=evidence_refs,
                    idempotency_key=f"behavior-policy:{policy_id}",
                )
            )
            evidence_qualified = self._behavior_evidence_is_qualified(
                evidence=evidence,
                evidence_refs=evidence_refs,
                settlement_event=settlement_event,
                timeline=timeline,
            )
            accepted = self._behavior_policy_store.reconcile_outcome(
                actor_id,
                policy.policy_id,
                policy.source_turn_id,
                "evidence_qualified" if evidence_qualified else "rejected",
                now=producer_ts,
            )
            evaluation["policy_id"] = accepted.policy_id
            evaluation["policy_status"] = accepted.status
        return evaluation

    @staticmethod
    def _canonical_turn_context_for_settlement(
        *,
        settlement_event: dict[str, object],
        timeline: list[dict[str, object]],
    ) -> CharacterTurnContext | None:
        settlement_payload = settlement_event.get("payload", {})
        if not isinstance(settlement_payload, dict):
            return None
        turn_id = str(settlement_payload.get("turn_id", "") or "")
        if not turn_id:
            return None
        context: CharacterTurnContext | None = None
        for entry in timeline:
            if entry.get("event_type") != "character_turn_context_created":
                continue
            payload = entry.get("payload")
            if not isinstance(payload, dict) or payload.get("turn_id") != turn_id:
                continue
            raw_context = payload.get("context")
            if isinstance(raw_context, dict):
                context = CharacterTurnContext.model_validate(raw_context)
                break
        if context is None:
            return None
        stage_entries = [
            entry for entry in timeline
            if entry.get("event_type") == "character_turn_stage_recorded"
            and isinstance(entry.get("payload"), dict)
            and entry["payload"].get("turn_id") == turn_id
        ]
        for entry in stage_entries:
            payload = entry["payload"]
            assert isinstance(payload, dict)
            raw_event = payload.get("stage_event")
            if not isinstance(raw_event, dict):
                continue
            stage_event = CharacterTurnStageEvent.model_validate(raw_event)
            canonical_payload = CharacterAgentRuntime._thaw_json_value(stage_event.payload)
            context, _ = context.stage_event(
                stage_event.stage,
                stage_ref=stage_event.stage_ref,
                idempotency_key=stage_event.idempotency_key,
                producer_ts=stage_event.producer_ts,
                outcome=stage_event.outcome,
                payload=canonical_payload,
            )
        return context

    @staticmethod
    def _thaw_json_value(value: object) -> object:
        if isinstance(value, Mapping):
            return {
                str(key): CharacterAgentRuntime._thaw_json_value(nested)
                for key, nested in value.items()
            }
        if isinstance(value, (list, tuple)):
            return [CharacterAgentRuntime._thaw_json_value(nested) for nested in value]
        return value

    def _behavior_evidence_is_qualified(
        self,
        *,
        evidence: object,
        evidence_refs: list[str],
        settlement_event: dict[str, object],
        timeline: list[dict[str, object]],
    ) -> bool:
        if not isinstance(evidence, dict):
            return False
        if not bool(evidence.get("qualified", False)) or not bool(evidence.get("complete", False)):
            return False
        confidence = evidence.get("confidence")
        if not isinstance(confidence, (int, float)) or float(confidence) < 0.8:
            return False
        if len(evidence_refs) < 2 or len(set(evidence_refs)) != len(evidence_refs):
            return False
        if evidence.get("evidence_refs") != evidence_refs:
            return False
        settlement_payload = settlement_event.get("payload")
        if not isinstance(settlement_payload, dict):
            return False
        event_by_id = {
            str(event.get("event_id", "")): event
            for event in timeline
            if isinstance(event, dict) and str(event.get("event_id", ""))
        }
        settlement_event_id = str(
            settlement_payload.get("result_id", "")
            or settlement_event.get("event_id", "")
            or ""
        )
        if str(evidence.get("settlement_event_id", "") or "") != settlement_event_id:
            return False
        settlement_status = str(
            settlement_payload.get("settlement_status", "")
            or settlement_payload.get("resolution_status", "")
            or ""
        )
        if settlement_status not in {"accepted", "applied", "observed", "rejected", "blocked", "denied"}:
            return False
        if not any(
            str(settlement_payload.get(key, "") or "")
            for key in ("result_type", "constraint_summary", "change_summary", "stable_state_summary")
        ) and not (
            isinstance(settlement_payload.get("action_settlement_result"), dict)
            and bool(settlement_payload.get("action_settlement_result"))
        ):
            return False
        context_hash = str(evidence.get("context_hash", "") or "")
        if not context_hash:
            return False
        result_id = str(settlement_payload.get("result_id", "") or "")
        if result_id:
            collision = event_by_id.get(result_id)
            if collision is not None:
                if not isinstance(collision, dict) or not isinstance(collision.get("payload"), dict):
                    return False
                collision_payload = collision["payload"]
                if str(collision_payload.get("result_id", "") or "") != result_id:
                    return False
                if self._normalize_settlement_replay_payload(collision_payload) != self._normalize_settlement_replay_payload(settlement_payload):
                    return False
            for event in timeline:
                if not isinstance(event, dict) or not isinstance(event.get("payload"), dict):
                    continue
                event_payload = event["payload"]
                if str(event_payload.get("result_id", "") or "") != result_id:
                    continue
                if self._normalize_settlement_replay_payload(event_payload) != self._normalize_settlement_replay_payload(settlement_payload):
                    return False
        for ref in evidence_refs:
            if result_id and ref == result_id:
                event = settlement_event
            else:
                event = event_by_id.get(ref)
            if not isinstance(event, dict) or not isinstance(event.get("payload"), dict) or not event["payload"]:
                return False
        actual_event_id = str(settlement_event.get("event_id", "") or "")
        if settlement_event_id not in evidence_refs:
            return False
        if (
            settlement_event_id not in event_by_id
            and settlement_event_id != str(settlement_payload.get("result_id", "") or "")
            and actual_event_id not in evidence_refs
        ):
            return False
        if not any(ref != settlement_event_id for ref in evidence_refs):
            return False
        return True

    @staticmethod
    def _normalize_settlement_replay_payload(payload: dict[str, object]) -> dict[str, object]:
        normalized = dict(payload)
        # This field is derived by the runtime from the substantive settlement
        # payload; callers may include the equivalent derived value on replay.
        normalized.pop("action_settlement_result", None)
        normalized.pop("private_snapshot", None)
        return normalized

    def _consume_behavior_policy_for_turn(
        self,
        policy_snapshot: dict[str, object],
        *,
        turn_id: str,
        producer_ts: int,
        decision: CharacterIntentDecision,
        causation_id: str,
        correlation_id: str,
    ) -> None:
        raw_record = policy_snapshot.get("record") if isinstance(policy_snapshot, dict) else None
        if not isinstance(raw_record, dict):
            return
        actor_id = str(policy_snapshot.get("actor_id", "") or "")
        policy_id = str(raw_record.get("policy_id", "") or "")
        if actor_id == "" or policy_id == "":
            return
        self._behavior_policy_store.consume(
            actor_id, policy_id, turn_id, producer_ts,
            branch_id=str(raw_record.get("branch_id", "") or "") or None,
            causation_id=causation_id,
            correlation_id=correlation_id,
        )

    def _action_settlement_result_metadata(self, payload: dict[str, object]) -> dict[str, object]:
        advisory_metadata = self._settlement_advisory_metadata(payload)
        outcome_band = self._settlement_outcome_band(payload)
        failure_domains = self._settlement_failure_domains(
            payload=payload,
            advisory_metadata=advisory_metadata,
            outcome_band=outcome_band,
        )
        skill_path_id = self._settlement_skill_path_id(advisory_metadata)
        missing_requirements = self._settlement_missing_requirements(advisory_metadata)
        change_summary = str(payload.get("change_summary", "") or "")
        stable_state_summary = str(payload.get("stable_state_summary", "") or "")
        constraint_summary = str(payload.get("constraint_summary", "") or "")
        result_type = str(payload.get("result_type", "") or "")
        skill_contributions = self._settlement_skill_contributions(advisory_metadata)
        realization_hints = self._settlement_realization_hints(advisory_metadata)
        risk_tags = self._settlement_risk_tags(advisory_metadata)
        semantic_effects = [stable_state_summary] if stable_state_summary != "" else []
        if result_type == "constraint_state_result" and constraint_summary != "":
            semantic_effects.append(constraint_summary)
        physical_effects = (
            [change_summary]
            if result_type in {"object_state_result", "body_state_result", "environment_state_result"} and change_summary != ""
            else []
        )
        costs = [change_summary] if result_type == "body_state_result" and change_summary != "" else []
        settlement_result = ActionSettlementResult(
            outcome_band=outcome_band,
            failure_domains=failure_domains,
            primary_failure_domain=failure_domains[0] if failure_domains else "none",
            semantic_effects=semantic_effects,
            physical_effects=physical_effects,
            social_effects=[],
            costs=costs,
            realization_hints=realization_hints,
            skill_path_id=skill_path_id,
            skill_contributions=skill_contributions,
            risk_tags=risk_tags,
            missing_requirements=missing_requirements,
        )
        return settlement_result.model_dump()

    def _settlement_advisory_metadata(self, payload: dict[str, object]) -> dict[str, object]:
        advisory_payload = payload.get("advisory_metadata")
        advisory_metadata = deepcopy(advisory_payload) if isinstance(advisory_payload, dict) else {}
        for key in ("skill_evaluation_result", "primitive_action_plan"):
            value = payload.get(key)
            if isinstance(value, dict) and key not in advisory_metadata:
                advisory_metadata[key] = deepcopy(value)
        return advisory_metadata

    def _settlement_outcome_band(self, payload: dict[str, object]) -> str:
        settlement_status = str(payload.get("settlement_status", "") or payload.get("resolution_status", "") or "")
        result_type = str(payload.get("result_type", "") or "")
        if settlement_status in {"accepted", "applied", "observed"}:
            if result_type == "body_state_result":
                return "success_with_cost"
            return "clean_success"
        if settlement_status in {"rejected", "blocked", "denied"}:
            if result_type == "constraint_state_result":
                return "blocked"
            return "failed"
        return "partial"

    def _settlement_failure_domains(
        self,
        *,
        payload: dict[str, object],
        advisory_metadata: dict[str, object],
        outcome_band: str,
    ) -> list[str]:
        failure_domains: list[str] = []
        result_type = str(payload.get("result_type", "") or "")
        if outcome_band in {"blocked", "failed", "misfire", "partial"}:
            if result_type == "constraint_state_result":
                failure_domains.append("world_constraint")
            elif result_type in {"object_state_result", "body_state_result", "environment_state_result"}:
                failure_domains.append("physical_failure")
            missing_requirements = self._settlement_missing_requirements(advisory_metadata)
            if missing_requirements:
                failure_domains.append("missing_requirement")
            elif self._settlement_has_blocked_skill_path(advisory_metadata):
                failure_domains.append("skill_failure")
        return list(dict.fromkeys(failure_domains))

    def _settlement_skill_path_id(self, advisory_metadata: dict[str, object]) -> str:
        skill_evaluation = advisory_metadata.get("skill_evaluation_result")
        if not isinstance(skill_evaluation, dict):
            return ""
        selected_path = skill_evaluation.get("selected_path")
        if not isinstance(selected_path, dict):
            return ""
        return str(selected_path.get("binding_id", "") or "")

    def _settlement_skill_contributions(self, advisory_metadata: dict[str, object]) -> list[str]:
        primitive_action_plan = advisory_metadata.get("primitive_action_plan")
        if isinstance(primitive_action_plan, dict):
            contributions = primitive_action_plan.get("primitive_actions")
            if isinstance(contributions, list):
                return [str(entry) for entry in contributions if str(entry or "") != ""]
        skill_evaluation = advisory_metadata.get("skill_evaluation_result")
        if not isinstance(skill_evaluation, dict):
            return []
        selected_path = skill_evaluation.get("selected_path")
        if not isinstance(selected_path, dict):
            return []
        contributions = selected_path.get("skill_path_tags")
        if not isinstance(contributions, list):
            return []
        return [str(entry) for entry in contributions if str(entry or "") != ""]

    def _settlement_realization_hints(self, advisory_metadata: dict[str, object]) -> list[str]:
        primitive_action_plan = advisory_metadata.get("primitive_action_plan")
        if not isinstance(primitive_action_plan, dict):
            return []
        hints = primitive_action_plan.get("realization_keys")
        if not isinstance(hints, list):
            return []
        return [str(entry) for entry in hints if str(entry or "") != ""]

    def _settlement_risk_tags(self, advisory_metadata: dict[str, object]) -> list[str]:
        skill_evaluation = advisory_metadata.get("skill_evaluation_result")
        if not isinstance(skill_evaluation, dict):
            return []
        selected_path = skill_evaluation.get("selected_path")
        if not isinstance(selected_path, dict):
            return []
        risk_tags = selected_path.get("risk_tags")
        if not isinstance(risk_tags, list):
            return []
        return [str(entry) for entry in risk_tags if str(entry or "") != ""]

    def _settlement_missing_requirements(self, advisory_metadata: dict[str, object]) -> list[str]:
        skill_evaluation = advisory_metadata.get("skill_evaluation_result")
        if not isinstance(skill_evaluation, dict):
            return []
        blocked_paths = skill_evaluation.get("blocked_paths")
        if not isinstance(blocked_paths, list):
            return []
        missing_requirements: list[str] = []
        for blocked_path in blocked_paths:
            if not isinstance(blocked_path, dict):
                continue
            entries = blocked_path.get("missing_requirements")
            if not isinstance(entries, list):
                continue
            for entry in entries:
                requirement = str(entry or "")
                if requirement != "":
                    missing_requirements.append(requirement)
        return list(dict.fromkeys(missing_requirements))

    def _settlement_has_blocked_skill_path(self, advisory_metadata: dict[str, object]) -> bool:
        skill_evaluation = advisory_metadata.get("skill_evaluation_result")
        if not isinstance(skill_evaluation, dict):
            return False
        blocked_paths = skill_evaluation.get("blocked_paths")
        if not isinstance(blocked_paths, list) or not blocked_paths:
            return False
        return self._settlement_skill_path_id(advisory_metadata) == ""

    def record_dialogue_response(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        payload: dict[str, object],
    ) -> None:
        self._refresh_weak_supervision_state(
            actor_id=actor_id,
            producer_ts=producer_ts,
            reason_summary="weak supervision refreshed after dialogue response",
        )
        snapshot = self._l1.get_snapshot(actor_id)
        if snapshot is not None:
            dialogue_summary = str(payload.get("content", "") or payload.get("summary", "") or "").strip()
            snapshot.recent_world_changes = self._append_recent_entry(
                snapshot.recent_world_changes,
                "dialogue_response:%s" % dialogue_summary if dialogue_summary != "" else "dialogue_response",
            )
            if dialogue_summary != "":
                self._remember_unresolved_tension(
                    actor_id=actor_id,
                    category="dialogue_aftereffect",
                    summary=dialogue_summary,
                    target_ref=str(payload.get("target_actor_id", "") or ""),
                    producer_ts=producer_ts,
                    source_event_id=str(payload.get("response_id", "") or ""),
                    source_stage="dialogue_response",
                    priority=0.45,
                )
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_agent_dialogue_response",
            producer_ts=producer_ts,
            payload=payload,
        )
        self._project_session_event(stored)
        dialogue_summary = str(payload.get("content", "") or payload.get("summary", "") or "")
        self._set_observatory_context(actor_id, "latest_outcome_summary", dialogue_summary)
        self._queue_observatory_stage_event(
            actor_id=actor_id,
            producer_ts=producer_ts,
            stage="dialogue_writeback",
            summary=dialogue_summary,
            focus_target=self._snapshot_focus_target(self._get_snapshot_for_observatory(actor_id, producer_ts)),
            intent_label="dialogue_response",
            participants=self._participants_for_actor(actor_id, ""),
            detail={
                **dict(payload),
                "spoken_content": dialogue_summary,
                "interpreted_summary": self._observatory_context(actor_id).get("interpretation_summary", ""),
                "perceived_summary": self._get_snapshot_for_observatory(actor_id, producer_ts).visible_entities[0]
                if self._get_snapshot_for_observatory(actor_id, producer_ts).visible_entities
                else "",
                "alignment_label": "alignment",
                "target_actor_id": str(payload.get("target_actor_id", "") or ""),
            },
        )
        self._queue_observatory_snapshot(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=self._get_snapshot_for_observatory(actor_id, producer_ts),
        )

    def record_speech_playback_receipt(
        self,
        receipt: SpeechPlaybackReceipt | dict[str, object],
    ) -> dict[str, object]:
        receipt = (
            receipt if isinstance(receipt, SpeechPlaybackReceipt)
            else SpeechPlaybackReceipt.model_validate(receipt)
        )
        response_events = self._session_store.read_events_page(
            receipt.speaker_actor_id,
            event_types=("character_agent_dialogue_response",),
            limit=max(self._session_store.event_count(receipt.speaker_actor_id), 1),
        )
        response_event = next((
            event for event in response_events
            if event["payload"].get("idempotency_key") == receipt.speech_ref
            or event["payload"].get("request_id") == receipt.speech_ref
            or (isinstance(event["payload"].get("expression_delivery_plan"), dict)
                and event["payload"]["expression_delivery_plan"].get("action_ref") == receipt.speech_ref)
        ), None)
        if response_event is None:
            raise ValueError("speech_playback_response_unavailable")

        response = response_event["payload"]
        if (response.get("actor_id") != receipt.speaker_actor_id
                or not isinstance(response.get("audio"), dict)):
            raise ValueError("speech_playback_response_unavailable")
        if receipt.schema_version == "character-speech-playback.v1":
            audio = response["audio"]
            payload = audio.get("payload")
            if not isinstance(payload, str) or not payload:
                raise ValueError("speech_playback_audio_unavailable")
            expected_audio_ref = "audio:sha256:" + hashlib.sha256(payload.encode("ascii")).hexdigest()
            expected_lease_ref = str(
                response.get("speech_lease_ref") or response.get("request_id")
                or response.get("idempotency_key") or ""
            )
            if receipt.audio_ref != expected_audio_ref:
                raise ValueError("speech_playback_audio_ref_mismatch")
            if receipt.speech_lease_ref != expected_lease_ref:
                raise ValueError("speech_playback_lease_ref_mismatch")
            if receipt.playback_observer_actor_ref != f"character:{receipt.receiver_actor_id}":
                raise ValueError("speech_playback_observer_mismatch")
        delivery_plan = response.get("expression_delivery_plan")
        receivers = delivery_plan.get("receivers") if isinstance(delivery_plan, dict) else None
        admitted_receivers = {
            str(item.get("actor_id", ""))
            for item in receivers if isinstance(item, dict)
        } if isinstance(receivers, list) else set()
        if (receipt.receiver_actor_id not in admitted_receivers
                and receipt.stage != "playback_startup_failed"):
            raise ValueError("speech_playback_receiver_not_admitted")

        self._finish_session_projections(receipt.speaker_actor_id)
        event = self._session_store.commit_speech_playback_receipt(
            actor_id=receipt.speaker_actor_id,
            response_event_id=str(response_event["event_id"]),
            receipt=receipt.model_dump(mode="json", exclude_unset=True),
        )
        self._project_session_event(event)
        return event

    def record_execution_feedback(
        self,
        contract: CharacterExecutionContract,
        feedback,
        *,
        identity: dict[str, object],
    ) -> dict[str, object]:
        from app.character_agent.models.character_execution import CharacterExecutionFeedback

        if not isinstance(feedback, CharacterExecutionFeedback):
            feedback = CharacterExecutionFeedback.model_validate(feedback)
        if feedback.schema_version != "character-execution-feedback.v1" or not all((
            feedback.feedback_id, feedback.plan_ref, feedback.step_ref,
            feedback.binding_revision, feedback.clock_domain,
        )) or feedback.connection_epoch is None:
            raise ValueError("execution_feedback_identity_required")
        if (feedback.binding_revision != identity.get("binding_revision")
                or feedback.connection_epoch != identity.get("connection_epoch")
                or feedback.clock_domain != identity.get("clock_domain")):
            raise ValueError("execution_feedback_binding_mismatch")
        if contract.composite_action_plan is None:
            if feedback.plan_ref != contract.idempotency_key or feedback.step_ref != "step:single":
                raise ValueError("execution_feedback_step_mismatch")
        elif (feedback.plan_ref != contract.composite_action_plan.plan_id
              or feedback.step_ref not in {
                  step.step_id for step in contract.composite_action_plan.steps
              }):
            raise ValueError("execution_feedback_step_mismatch")

        actor_id = contract.actor_id
        receipt = feedback.model_dump(mode="json")
        receipt_key = feedback.feedback_id
        with self._session_store.transaction():
            previous = self._session_store.read_receipt(
                actor_id, kind="execution_feedback", key=receipt_key,
            )
            if previous is not None:
                event = self._session_store.read_committed_event_for_receipt(
                    actor_id, kind="execution_feedback", key=receipt_key,
                )
                if previous != receipt or event is None or event["payload"].get("feedback") != receipt:
                    raise ValueError("execution_feedback_receipt_conflict")
                self._l4.admit_execution_contract(contract)
                self._l4.accept_execution_feedback(contract, feedback)
                self._l4_admitted_execution_contracts[contract.idempotency_key] = contract
                return event
            source_event_id = self.verify_recorded_execution_contract(contract)
            contract_event = self._session_store.read_committed_event_for_receipt(
                actor_id, kind="execution_contract", key=contract.idempotency_key,
            )
            if contract_event is None:
                self._session_store.save_receipt(
                    actor_id, kind="execution_contract", key=contract.idempotency_key,
                    receipt={"contract": contract.model_dump(mode="json")},
                    event_id=source_event_id,
                )
                self._l4.admit_execution_contract(contract)
            self.verify_recorded_execution_contract(contract)
            if contract.idempotency_key not in self._l4_admitted_execution_contracts:
                self._l4.admit_execution_contract(contract)
            admission = self._l4.accept_execution_feedback(contract, feedback)
            if not admission.accepted:
                raise ValueError(admission.reason)
            self._l4_admitted_execution_contracts[contract.idempotency_key] = contract
            event = self._append_session_event(
                actor_id=actor_id,
                event_type="character_agent_execution_feedback",
                producer_ts=feedback.producer_ts,
                payload={"feedback": receipt, "admission": {
                    "accepted": True, "lifecycle": admission.lifecycle,
                    "authority_receipt_ref": admission.authority_receipt_ref,
                }},
            )
            self._session_store.save_receipt(
                actor_id, kind="execution_feedback", key=receipt_key,
                receipt=receipt, event_id=str(event["event_id"]),
            )
        self._project_session_event(event)
        return event

    def admit_observer_evidence(
        self,
        event,
        *,
        identity: dict[str, object],
    ) -> dict[str, object]:
        from app.models.raw_fact import RawFactEvent

        if not isinstance(event, RawFactEvent):
            event = RawFactEvent.model_validate(event)
        evidence = event.observer_evidence
        if evidence is None:
            raise ValueError("observer_evidence_required")
        if event.ttl_ms is not None and (type(event.ttl_ms) is not int or event.ttl_ms < 0):
            raise ValueError("observer_ttl_invalid")
        expected_family = {
            "vision": "visual", "hearing": "auditory_fact",
            "spatial": "spatial_access_fact", "gameplay": event.fact_family,
        }[evidence.sensor_channel]
        if event.fact_family != expected_family:
            raise ValueError("observer_sensor_channel_mismatch")
        expected_results = {
            "vision": {"visible", "not_visible", "unknown"},
            "hearing": {"audible", "not_audible", "unknown"},
            "spatial": {"detected", "not_detected", "unknown"},
            "gameplay": {"detected", "not_detected", "unknown"},
        }
        if evidence.sample_result not in expected_results[evidence.sensor_channel]:
            raise ValueError("observer_sample_result_mismatch")
        actor_id = evidence.observer_actor_ref.removeprefix("character:")
        if (evidence.observer_actor_ref != f"character:{actor_id}"
                or event.source.actor_id != actor_id
                or evidence.binding_revision != identity.get("binding_revision")
                or evidence.connection_epoch != identity.get("connection_epoch")
                or evidence.source_clock_domain != event.clock_domain):
            raise ValueError("observer_binding_mismatch")
        store = self._session_store
        receipt = {"event": event.model_dump(mode="json"), "sequence": evidence.sequence,
                   "binding_revision": evidence.binding_revision,
                   "connection_epoch": evidence.connection_epoch,
                   "sensor_channel": evidence.sensor_channel}
        with store.transaction():
            previous = store.read_receipt(actor_id, kind="ue_observer_admission", key=evidence.event_id)
            if previous is not None:
                if previous != receipt:
                    raise ValueError("observer_event_id_conflict")
                committed_event = store.read_committed_event_for_receipt(
                    actor_id, kind="ue_observer_admission", key=evidence.event_id,
                )
                expected_payload = {
                    "event_id": evidence.event_id, "phenomenon_ref": evidence.phenomenon_ref,
                    "sensor_channel": evidence.sensor_channel, "sample_result": evidence.sample_result,
                    "sequence": evidence.sequence, "binding_revision": evidence.binding_revision,
                    "connection_epoch": evidence.connection_epoch,
                }
                if (committed_event is None
                        or committed_event.get("event_type") != "character_agent_observer_admission"
                        or committed_event.get("payload") != expected_payload):
                    raise ValueError("observer_receipt_corrupt")
                return {"accepted": True, "event_id": evidence.event_id, "replayed": True}
            latest_sequence = max((
                saved["sequence"] for saved in store.list_receipts(actor_id, "ue_observer_admission").values()
                if saved.get("binding_revision") == evidence.binding_revision
                and saved.get("connection_epoch") == evidence.connection_epoch
                and saved.get("sensor_channel") == evidence.sensor_channel
            ), default=0)
            if evidence.sequence <= latest_sequence:
                raise ValueError("observer_sequence_stale")
            admission_event = self._append_session_event(
                actor_id=actor_id,
                event_type="character_agent_observer_admission",
                producer_ts=event.producer_ts,
                payload={"event_id": evidence.event_id, "phenomenon_ref": evidence.phenomenon_ref,
                         "sensor_channel": evidence.sensor_channel,
                         "sample_result": evidence.sample_result,
                         "sequence": evidence.sequence,
                         "binding_revision": evidence.binding_revision,
                         "connection_epoch": evidence.connection_epoch},
            )
            store.save_receipt(actor_id, kind="ue_observer_admission", key=evidence.event_id,
                               receipt=receipt, event_id=str(admission_event["event_id"]))
        return {"accepted": True, "event_id": evidence.event_id, "replayed": False}

    def record_speech_synthesis_failure(
        self,
        receipt: dict[str, object],
    ) -> dict[str, object]:
        from app.character_agent.models.speech_lifecycle import SpeechSynthesisFailureReceipt

        parsed = SpeechSynthesisFailureReceipt.model_validate(receipt)
        self._finish_session_projections(parsed.actor_id)
        event = self._session_store.commit_speech_synthesis_failure(
            receipt=parsed.model_dump(mode="json"),
        )
        self._project_session_event(event)
        return event

    def _record_reasoning_request(
        self,
        actor_id: str,
        producer_ts: int,
        request: dict[str, object],
    ) -> None:
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="l2_reasoning_request",
            producer_ts=producer_ts,
            payload=request,
        )
        self._project_session_event(stored)

    def _commit_perceived_l2_proposal(self, context, event, job, interpretation, *, model_ref):
        from app.character_agent.models.cognition_proposal import CognitionProposal

        actor_id = context.actor_id
        store = self._session_store
        self._finish_session_projections(actor_id)
        with store.transaction():
            pending = self._pending_cognition[actor_id]
            reason = self._cognition_job_rejection(pending, job)
            if reason:
                raise ValueError(reason)
            read_set = dict(job.source_revision_vector)
            proposal = CognitionProposal(
                proposal_id=job.job_id, actor_id=actor_id, source_refs=(event.source_candidate_event_id,),
                producer="l2_reasoner", task_class="l2_full", base_read_set=read_set, model_ref=model_ref,
                read_set_digest=self._cognition_digest(read_set), created_at=job.created_at,
                expires_at=time() + (job.deadline_monotonic - monotonic()), cancel_generation=job.generation,
                interpretation=interpretation.model_dump(mode="json"),
            ).model_dump(mode="json")
            advanced, stage_event = self._turn_coordinator.plan_stage(
                context=context, stage="interpretation", payload=proposal["interpretation"],
                producer_ts=event.producer_ts,
            )
            if stage_event is None:
                return advanced
            events = self._plan_cognition_update(
                actor_id=actor_id, producer_ts=event.producer_ts, interpretation=interpretation,
            )
            events.append(self._plan_interpretation_event(event.producer_ts, interpretation))
            store.commit_cognition_stage(
                actor_id=actor_id, key=f"{job.job_id}/effects", expected_revision=store.event_count(actor_id),
                events=[stage_event, *events], before={},
                after={"source_kind": "ingest_character_perceived_event", "cognition_proposal": proposal},
            )
            if self._perceived_l2_attention is not None:
                owner, _ = self._perceived_l2_attention
                reservation = owner.read_reservation(actor_id, job.job_id)
                if reservation is None or pending.attention_job_id != job.job_id:
                    raise ValueError("attention_reservation_missing")
                owner.settle(actor_id=actor_id, job_id=job.job_id,
                    expected_revision=reservation["revision"], outcome="completed",
                    work_receipt_ref=f"{job.job_id}/effects", now=time())
        self._finish_session_projections(actor_id)
        self._install_recovery_state(actor_id)
        return advanced

    def _record_interpretation_event(
        self,
        actor_id: str,
        producer_ts: int,
        interpretation: CharacterInterpretation,
    ) -> None:
        stored = self._append_session_event(actor_id=actor_id,
            **self._plan_interpretation_event(producer_ts, interpretation))
        self._project_session_event(stored)

    @staticmethod
    def _plan_interpretation_event(producer_ts: int, interpretation: CharacterInterpretation) -> dict:
        return dict(event_type='character_interpretation_event', producer_ts=producer_ts,
            payload=interpretation.model_dump(mode='json'))

    def _plan_provider_failure(self, frame, stage, error):
        if os.getenv('CHARACTER_MODEL_REQUIRE_ONLINE', '').strip() == '1':
            raise error
        args = dict(actor_id=frame['actor_id'],
            snapshot=CharacterPrivateWorldSnapshot.model_validate(frame['entry_after']['private_snapshot']),
            control_mode=self._cognition_frame_value(frame, 'context')['control_mode'], error=error)
        if stage == 'l2':
            result = self._continuity_floor_interpretation(**args)
        else:
            result = self._continuity_floor_decision(**args,
                interpretation=CharacterInterpretation.model_validate(frame['interpretation']))
        return result.model_dump(mode='json')

    def _plan_l2_effects(self, frame: dict, output: dict, *, fallback=None) -> tuple[list[dict], dict]:
        interpretation = (self._l2.map_reasoning_output(actor_id=frame['actor_id'], output=output)
            if fallback is None else CharacterInterpretation.model_validate(fallback))
        events = self._plan_cognition_update(actor_id=frame['actor_id'], producer_ts=frame['producer_ts'],
            interpretation=interpretation) if interpretation.cognition_status == 'model' else []
        events.append(self._plan_interpretation_event(frame['producer_ts'], interpretation))
        return events, interpretation.model_dump(mode='json')

    def _record_goal_state_event(
        self,
        actor_id: str,
        producer_ts: int,
        decision: CharacterIntentDecision,
    ) -> None:
        event_payload = self._plan_goal_state_event(actor_id, decision)
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="goal_state_event",
            producer_ts=producer_ts,
            payload=event_payload,
        )
        self._project_session_event(stored)
        self._record_shadow_skill_affordance_summary(
            actor_id=actor_id,
            producer_ts=producer_ts,
        )

    def _plan_goal_state_event(self, actor_id: str, decision: CharacterIntentDecision) -> dict[str, object]:
        """冻结目标转换；同步写入和持久阶段共用同一领域计算。"""
        active_goal_frame = decision.active_goal_frame or self._decision_goal_frame(decision)
        return {**self._plan_goal_frame_transition(actor_id, active_goal_frame),
                "selected_intent": decision.selected_intent}

    def _plan_goal_proposal_event(self, context, output: dict[str, object]) -> dict[str, object]:
        from app.character_agent.gateway.goal_proposal import (
            GoalProposalContext, validate_proposal_output,
        )
        from app.character_agent.models.goal_provenance import GoalProposalProvenance
        frozen = GoalProposalContext.model_validate(context.model_dump(mode="json"))
        proposal = validate_proposal_output(output, frozen.evidence_refs)
        provenance = GoalProposalProvenance(
            contract="goal_proposal:v1", request_id=frozen.request_id,
            turn_id=frozen.frame.turn_id, source_ref=frozen.trigger_source_ref,
            goal_revision=frozen.goal_revision, frame_digest=frozen.frame.frame_digest,
            evidence_refs=list(dict.fromkeys([frozen.trigger_source_ref, *proposal["evidence_refs"]])),
        )
        return {
            **self._plan_goal_frame_transition(
                frozen.actor_id, CharacterActiveGoalFrame.model_validate(proposal["active_goal_frame"])),
            "goal_provenance": provenance.model_dump(mode="json"),
        }

    def _plan_goal_frame_transition(self, actor_id: str, active_goal_frame: CharacterActiveGoalFrame) -> dict[str, object]:
        previous_goal_state = self._goal_state_store.read(actor_id)
        goal_state = active_goal_frame.model_dump()
        changed_fields = [
            key
            for key, value in goal_state.items()
            if previous_goal_state.get(key) != value
        ]
        transition_kind = self._goal_transition_kind(previous_goal_state, goal_state)
        transition_reason_tags = self._goal_transition_reason_tags(
            changed_fields,
            transition_kind,
            previous_goal_state=previous_goal_state,
            goal_state=goal_state,
        )
        return {
            **goal_state,
            "goal_changed": bool(changed_fields),
            "changed_fields": changed_fields,
            "transition_kind": transition_kind,
            "transition_reason_tags": transition_reason_tags,
        }

    def _record_shadow_skill_affordance_summary(
        self,
        *,
        actor_id: str,
        producer_ts: int,
    ) -> None:
        summary = self._build_skill_affordance_summary(
            actor_id=actor_id,
            effective_profile=self._effective_profile_payload(actor_id),
        )
        self._last_skill_affordance_summaries[actor_id] = summary
        snapshot = self._get_snapshot_for_observatory(actor_id, producer_ts)
        self._queue_observatory_stage_event(
            actor_id=actor_id,
            producer_ts=producer_ts,
            stage="skill_affordance_shadow",
            summary="skill affordance summary observed",
            focus_target=self._snapshot_focus_target(snapshot),
            intent_label="shadow_only",
            participants=self._participants_for_actor(actor_id, self._snapshot_focus_target(snapshot)),
            detail={"skill_affordance_summary": summary},
        )

    def _record_need_tension_state_event(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        need_tension_state: dict[str, object],
    ) -> None:
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="need_tension_state_event",
            producer_ts=producer_ts,
            payload=need_tension_state,
        )
        self._project_session_event(stored)

    def _goal_transition_kind(
        self,
        previous_goal_state: dict[str, object],
        goal_state: dict[str, object],
    ) -> str:
        if not previous_goal_state:
            return "initial"
        previous_primary = str(previous_goal_state.get("primary_goal", "") or "")
        current_primary = str(goal_state.get("primary_goal", "") or "")
        if previous_primary != current_primary:
            return "shifted"
        previous_strategy = str(previous_goal_state.get("mid_term_strategy", "") or "")
        current_strategy = str(goal_state.get("mid_term_strategy", "") or "")
        strategy_changed = previous_strategy != current_strategy
        previous_blockers = previous_goal_state.get("blockers")
        current_blockers = goal_state.get("blockers")
        previous_has_blockers = isinstance(previous_blockers, list) and bool(previous_blockers)
        current_has_blockers = isinstance(current_blockers, list) and bool(current_blockers)
        if strategy_changed and current_has_blockers:
            return "repairing"
        if strategy_changed and previous_has_blockers and not current_has_blockers:
            return "recovering"
        supporting_changed = previous_goal_state.get("supporting_goals") != goal_state.get("supporting_goals")
        blockers_changed = previous_goal_state.get("blockers") != goal_state.get("blockers")
        sources_changed = previous_goal_state.get("goal_sources") != goal_state.get("goal_sources")
        urgency_rank = {"low": 0, "medium": 1, "high": 2}
        previous_urgency = urgency_rank.get(str(previous_goal_state.get("urgency", "low") or "low"), 0)
        current_urgency = urgency_rank.get(str(goal_state.get("urgency", "low") or "low"), 0)
        if current_urgency > previous_urgency:
            return "escalated"
        if current_urgency < previous_urgency:
            return "deescalated"
        if supporting_changed or blockers_changed or sources_changed:
            return "reorganized"
        return "maintained"

    def _goal_transition_reason_tags(
        self,
        changed_fields: list[str],
        transition_kind: str,
        *,
        previous_goal_state: dict[str, object] | None = None,
        goal_state: dict[str, object] | None = None,
    ) -> list[str]:
        tags: list[str] = []
        if "primary_goal" in changed_fields:
            tags.append("primary_goal_changed")
        if "supporting_goals" in changed_fields:
            tags.append("supporting_goals_changed")
        if "blockers" in changed_fields:
            tags.append("blockers_changed")
        if "goal_sources" in changed_fields:
            tags.append("goal_sources_changed")
        if "mid_term_strategy" in changed_fields:
            if transition_kind == "repairing":
                tags.append("strategy_blocked")
            elif transition_kind == "recovering":
                tags.append("strategy_recovered")
            else:
                tags.append("strategy_shifted")
        if "urgency" in changed_fields:
            if transition_kind == "escalated":
                tags.append("urgency_raised")
            elif transition_kind == "deescalated":
                tags.append("urgency_lowered")
            else:
                tags.append("urgency_changed")
        previous_sources = previous_goal_state.get("goal_sources", []) if isinstance(previous_goal_state, dict) else []
        current_sources = goal_state.get("goal_sources", []) if isinstance(goal_state, dict) else []
        if "goal_sources" in changed_fields:
            if "l2_goal_hint:social_signal" in current_sources and "l2_goal_hint:social_signal" not in previous_sources:
                tags.append("social_signal_reappraisal")
            if "knowledge_state" in previous_sources and "knowledge_state" not in current_sources:
                tags.append("knowledge_state_reappraisal")
        return tags

    def _interpret_with_continuity_floor(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        snapshot: CharacterPrivateWorldSnapshot,
        control_mode: str,
        source_stage: str,
        run_model,
        frozen_context: dict | None = None,
        frozen_request_json: bytes | None = None,
        preparation_error: Exception | None = None,
    ) -> Generator[CognitionRequest, dict[str, object], CharacterInterpretation]:
        try:
            if preparation_error is not None:
                raise preparation_error
            request_json = (
                frozen_request_json
                if frozen_request_json is not None
                else self._run_with_memory_recall(actor_id, snapshot, run_model)
            )
            if frozen_context is not None:
                prepared_context = json.loads(request_json)["context"]
                if prepared_context.get("frame") is not None:
                    frozen_context["mind_frame"] = prepared_context["frame"]
            output = yield CognitionRequest("l2_reasoning", request_json)
            return self._l2.map_reasoning_output(actor_id=actor_id, output=output)
        except Exception as exc:
            if os.getenv("CHARACTER_MODEL_REQUIRE_ONLINE", "").strip() == "1":
                raise
            interpretation = self._continuity_floor_interpretation(
                actor_id=actor_id,
                snapshot=snapshot,
                control_mode=control_mode,
                error=exc,
            )
            self._queue_observatory_stage_event(
                actor_id=actor_id,
                producer_ts=producer_ts,
                stage="cognition_unavailable",
                summary=interpretation.interpreted_summary,
                focus_target=self._snapshot_focus_target(snapshot),
                intent_label="continuity_floor",
                participants=self._participants_for_actor(actor_id, self._snapshot_focus_target(snapshot)),
                detail={
                    "source_stage": source_stage,
                    "error": str(exc),
                    "cognition_status": interpretation.cognition_status,
                    "fallback_mode": interpretation.fallback_mode,
                },
            )
            return interpretation

    def _select_intent_with_continuity_floor(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        snapshot: CharacterPrivateWorldSnapshot,
        interpretation: CharacterInterpretation,
        control_mode: str,
        source_stage: str,
        run_model,
        preparation_error: Exception | None = None,
    ) -> Generator[CognitionRequest, dict[str, object], CharacterIntentDecision]:
        try:
            if preparation_error is not None:
                raise preparation_error
            prepared = self._run_with_memory_recall(actor_id, snapshot, run_model)
            output = yield CognitionRequest("l3_planning", prepared.request_json,
                str(prepared.behavior_policy.get("candidate_id", "") or ""))
            plan = self._l3.finish_intent_plan(prepared, output)
            return self._l3.decision_from_plan(plan, interpretation=interpretation)
        except Exception as exc:
            if isinstance(exc, MissingRequiredMemoryEvidence):
                self._session_append_event(actor_id=actor_id, event_type="character_memory_recall_deferred",
                    producer_ts=producer_ts, payload={"missing_required_refs": exc.missing_required_refs})
                return self._continuity_floor_decision(actor_id=actor_id, snapshot=snapshot,
                    interpretation=interpretation, control_mode=control_mode, error=exc).model_copy(update={
                        "selected_intent": "stay_silent", "fallback_mode": "memory_evidence_pending",
                        "rationale": "关键已知证据仍未进入上下文，延后依赖该证据的决策。",
                    })
            if os.getenv("CHARACTER_MODEL_REQUIRE_ONLINE", "").strip() == "1":
                raise
            decision = self._continuity_floor_decision(
                actor_id=actor_id,
                snapshot=snapshot,
                interpretation=interpretation,
                control_mode=control_mode,
                error=exc,
            )
            self._queue_observatory_stage_event(
                actor_id=actor_id,
                producer_ts=producer_ts,
                stage="planning_unavailable",
                summary=decision.rationale,
                focus_target=str(interpretation.attention_target or self._snapshot_focus_target(snapshot)),
                intent_label="continuity_floor",
                participants=self._participants_for_actor(actor_id, str(interpretation.attention_target or self._snapshot_focus_target(snapshot))),
                detail={
                    "source_stage": source_stage,
                    "error": str(exc),
                    "planning_status": decision.planning_status,
                    "fallback_mode": decision.fallback_mode,
                    "selected_intent": decision.selected_intent,
                },
            )
            return decision

    def _continuity_floor_interpretation(
        self,
        *,
        actor_id: str,
        snapshot: CharacterPrivateWorldSnapshot,
        control_mode: str,
        error: Exception,
    ) -> CharacterInterpretation:
        risk_level = "medium" if self._continuity_floor_requires_guarding(snapshot) else "low"
        return CharacterInterpretation(
            actor_id=actor_id,
            interpreted_summary="model cognition unavailable; continuity floor active",
            interpretation_type="cognition_unavailable",
            salience_score=max(0.0, float(snapshot.attention_pressure or 0.0)),
            ambiguity_level="high",
            risk_level=risk_level,
            opportunity_level="low",
            attention_target=self._snapshot_focus_target(snapshot) or None,
            inner_prompt_candidate="continuity_floor",
            reasoning_trace_summary=f"continuity_floor:{control_mode}:{type(error).__name__}",
            cognition_status="continuity_floor",
            fallback_mode="continuity_floor",
        )

    def _continuity_floor_decision(
        self,
        *,
        actor_id: str,
        snapshot: CharacterPrivateWorldSnapshot,
        interpretation: CharacterInterpretation,
        control_mode: str,
        error: Exception,
    ) -> CharacterIntentDecision:
        selected_intent = self._continuity_floor_intent(
            actor_id=actor_id,
            snapshot=snapshot,
            control_mode=control_mode,
        )
        active_goal_frame = self._continuity_floor_goal_frame(actor_id)
        return CharacterIntentDecision(
            actor_id=actor_id,
            selected_intent=selected_intent,
            persona_passed=False,
            logic_passed=False,
            gain_loss_passed=False,
            rationale=f"planning unavailable; continuity floor selects {selected_intent} ({type(error).__name__})",
            primary_goal=active_goal_frame.primary_goal,
            long_term_goal=active_goal_frame.long_term_goal,
            mid_term_strategy=active_goal_frame.mid_term_strategy,
            immediate_goal=active_goal_frame.immediate_goal,
            supporting_goals=list(active_goal_frame.supporting_goals),
            blockers=list(active_goal_frame.blockers),
            goal_sources=list(active_goal_frame.goal_sources),
            urgency=active_goal_frame.urgency,
            active_goal_frame=active_goal_frame,
            planning_status="continuity_floor",
            fallback_mode="continuity_floor",
        )

    def _continuity_floor_intent(
        self,
        *,
        actor_id: str,
        snapshot: CharacterPrivateWorldSnapshot,
        control_mode: str,
    ) -> str:
        if control_mode == "player_priority_assisted":
            return "stay_silent"
        if self._continuity_floor_requires_guarding(snapshot):
            continuity = self._continuity_state_for(actor_id)
            if continuity.ongoing_contact_target != "":
                return "withdraw"
            return "self_protect"
        return "observe"

    def _continuity_floor_requires_guarding(self, snapshot: CharacterPrivateWorldSnapshot) -> bool:
        return (
            bool(snapshot.body_state_hints)
            or bool(snapshot.recent_constraint_results)
            or snapshot.vigilance_level == "elevated"
            or snapshot.distraction_level == "elevated"
        )

    def _continuity_floor_goal_frame(self, actor_id: str) -> CharacterActiveGoalFrame:
        existing = self.get_goal_state_record(actor_id)
        if existing is not None:
            payload = existing.model_dump()
            payload.pop("actor_id", None)
            payload.pop("transition_kind", None)
            payload.pop("transition_reason_tags", None)
            return CharacterActiveGoalFrame(**payload)
        return CharacterActiveGoalFrame(
            primary_goal="preserve_continuity",
            long_term_goal="preserve_continuity",
            mid_term_strategy="hold_position",
            immediate_goal="preserve_continuity",
            supporting_goals=[],
            blockers=["model_unavailable"],
            goal_sources=["continuity_floor"],
            urgency="low",
            dominant_goal_id="goal_preserve_continuity",
            preserved_goal_ids=[],
            suppressed_goal_ids=[],
            goal_arbitration_summary="model-unavailable continuity floor keeps only a low-risk continuity goal active",
            goal_portfolio=[
                {
                    "goal_id": "goal_preserve_continuity",
                    "goal": "preserve_continuity",
                    "horizon": "long",
                    "status": "active",
                    "priority": 0.5,
                    "urgency": "low",
                    "source": "continuity_floor",
                    "blockers": ["model_unavailable"],
                    "supporting_evidence": ["continuity_floor"],
                }
            ],
        )

    def _apply_cognition_update(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        interpretation: CharacterInterpretation,
    ) -> None:
        for event in self._plan_cognition_update(
                actor_id=actor_id, producer_ts=producer_ts, interpretation=interpretation):
            stored = self._append_session_event(actor_id=actor_id, **event)
            self._project_session_event(stored)

    def _plan_cognition_update(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        interpretation: CharacterInterpretation,
    ) -> list[dict[str, object]]:
        events = []
        for index, delta in enumerate(interpretation.belief_deltas, start=1):
            if isinstance(delta, CharacterBeliefDelta):
                proposition_key = delta.proposition_key
                proposition = delta.proposition or proposition_key
                state = delta.state
                confidence = delta.confidence
            else:
                proposition_key = str(delta.get("proposition_key", "") or "")
                proposition = str(delta.get("proposition", "") or proposition_key)
                state = str(delta.get("state", "suspected") or "suspected")
                confidence = float(delta.get("confidence", 0.0) or 0.0)
            if proposition_key == "":
                continue
            # 模型摘要不能覆盖已经获得的结构化事实；新证据走感知/核验入口。
            if any(record.proposition_key == proposition_key and record.claim is not None
                   for record in self.get_memory_record_bundle(actor_id).knowledge_memories):
                continue
            events.append(dict(
                event_type="knowledge_belief_event",
                producer_ts=producer_ts,
                payload={
                    "proposition_key": proposition_key,
                    "proposition": proposition,
                    "state": state,
                    "confidence": confidence,
                    "event_index": index,
                },
            ))
        for index, delta in enumerate(interpretation.social_deltas, start=1):
            if isinstance(delta, CharacterSocialDelta):
                entity_id = delta.entity_id
                trust_baseline = delta.trust_baseline
                suspicion_baseline = delta.suspicion_baseline
                intimacy = delta.intimacy
                dependency = delta.dependency
                unresolved_tension = delta.unresolved_tension
                shared_secret_refs = list(delta.shared_secret_refs)
            else:
                entity_id = str(delta.get("entity_id", "") or "")
                trust_baseline = float(delta.get("trust_baseline", 0.5) or 0.5)
                suspicion_baseline = float(delta.get("suspicion_baseline", 0.0) or 0.0)
                intimacy = float(delta.get("intimacy", 0.0) or 0.0)
                dependency = float(delta.get("dependency", 0.0) or 0.0)
                unresolved_tension = float(delta.get("unresolved_tension", 0.0) or 0.0)
                shared_secret_refs = list(delta.get("shared_secret_refs", [])) if isinstance(delta.get("shared_secret_refs", []), list) else []
            if entity_id == "":
                continue
            events.append(dict(
                event_type="social_cognition_event",
                producer_ts=producer_ts,
                payload={
                    "entity_id": entity_id,
                    "trust_baseline": trust_baseline,
                    "suspicion_baseline": suspicion_baseline,
                    "intimacy": intimacy,
                    "dependency": dependency,
                    "unresolved_tension": unresolved_tension,
                    "shared_secret_refs": shared_secret_refs,
                    "event_index": index,
                },
            ))
        for index, delta in enumerate(interpretation.higher_order_deltas, start=1):
            if isinstance(delta, CharacterHigherOrderDelta):
                subject_actor_id = delta.subject_actor_id
                proposition_key = delta.proposition_key
                meta_belief = delta.meta_belief
                confidence = delta.confidence
            else:
                subject_actor_id = str(delta.get("subject_actor_id", "") or "")
                proposition_key = str(delta.get("proposition_key", "") or "")
                meta_belief = str(delta.get("meta_belief", "") or "")
                confidence = float(delta.get("confidence", 0.0) or 0.0)
            if subject_actor_id == "" or proposition_key == "" or meta_belief == "":
                continue
            events.append(dict(
                event_type="higher_order_belief_event",
                producer_ts=producer_ts,
                payload={
                    "subject_actor_id": subject_actor_id,
                    "proposition_key": proposition_key,
                    "meta_belief": meta_belief,
                    "confidence": confidence,
                    "event_index": index,
                },
            ))
        delta_payload = interpretation.dynamic_state_delta.as_mapping()
        if delta_payload:
            # 仅复制本 actor 的当前值，在局部 typed store 计算确定 after-state。
            state = CharacterDynamicStateStore()
            state.write(actor_id, self._dynamic_state_store.read_record(actor_id).storage_dump())
            state.merge_delta(actor_id, delta_payload)
            updated_state = state.read_record(actor_id).storage_dump()
            events.append(dict(
                event_type="dynamic_state_event",
                producer_ts=producer_ts,
                payload=updated_state,
            ))
        return events

    def _session_append_event(
        self,
        *,
        actor_id: str,
        event_type: str,
        producer_ts: int,
        payload: dict[str, object],
    ) -> None:
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type=event_type,
            producer_ts=producer_ts,
            payload=payload,
        )
        self._project_session_event(stored)

    def _observe_and_record_drift_promotion(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        effective_profile: dict[str, object],
        interpretation: CharacterInterpretation,
    ) -> None:
        candidate = self._drift_accumulator.observe(
            actor_id=actor_id,
            effective_profile=effective_profile,
            interpretation=interpretation,
            dynamic_state=self.get_dynamic_state_record(actor_id),
            need_tension_state=self.get_need_tension_state_record(actor_id),
        )
        if candidate is not None and self._drift_promotion_gate.should_promote(candidate):
            self._record_drift_promotion(actor_id, producer_ts, candidate)

    def _record_drift_promotion(
        self,
        actor_id: str,
        producer_ts: int,
        candidate: DriftCandidateRecord,
    ) -> None:
        for entry in self._session_timeline_after(actor_id, 0):
            if entry.get("event_type") != "character_personality_drift_promotion_event":
                continue
            payload = entry.get("payload", {})
            if not isinstance(payload, dict):
                continue
            if (
                str(payload.get("key", "") or "") == candidate.key
                and str(payload.get("direction", "") or "") == candidate.direction
            ):
                return
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_personality_drift_promotion_event",
            producer_ts=producer_ts,
            payload=candidate.model_dump(),
        )
        self._project_session_event(stored)

    def _build_execution_plan(self, actor_id, snapshot, interpretation, decision, *, causation_id='', correlation_id='',
                              producer_ts=0, turn_context: CharacterTurnContext | None = None,
                              speech_validation=None, revision_pins=None):
        if decision.admission_status is not None and decision.commitment_revision != self._active_execution_revision(actor_id):
            return {
                "actor_id": actor_id,
                "execution_status": "stale_commitment_revision",
                "admission_status": decision.admission_status,
            }
        if decision.admission_status in {"preserve_commitment", "reject"}:
            return {
                "actor_id": actor_id,
                "execution_status": "admission_rejected",
                "admission_status": decision.admission_status,
                "admission_contract_ref": decision.admission_contract_ref,
            }
        if actor_id in self._recovery_blocked_actor_ids:
            return {"actor_id": actor_id, "execution_status": "recovery_required", "recovery_required": True}
        if speech_validation is None and turn_context is not None:
            speech_validation = self._share_info_validation(
                snapshot, interpretation, decision, turn_context,
            )
        speech_validation = speech_validation or {}
        effective_revision_pins = revision_pins
        if effective_revision_pins is None and turn_context is not None:
            effective_revision_pins = turn_context.input_revision_vector
        plan = self._l4_executor.build_execution_plan(
            snapshot=snapshot,
            interpretation=interpretation,
            decision=decision,
            share_info_proposal=speech_validation.get("proposal"),
            available_source_refs=speech_validation.get("available_source_refs", set()),
            available_recipient_relevance_refs=speech_validation.get(
                "available_recipient_relevance_refs", set(),
            ),
            now_monotonic=speech_validation.get("now_monotonic"),
            revision_pins=effective_revision_pins,
        )
        frames = plan.get("actor_control_frames", [])
        if isinstance(frames, list):
            for frame in frames:
                if not isinstance(frame, dict):
                    continue
                frame["causation_id"] = (
                    turn_context.causation_id if turn_context is not None else causation_id
                ) or str(frame.get("causation_id", "") or "")
                frame["correlation_id"] = (
                    turn_context.correlation_id if turn_context is not None else correlation_id
                ) or str(frame.get("correlation_id", "") or "")
                if turn_context is not None:
                    frame["turn_id"] = turn_context.turn_id
                    frame["authority_request_ref"] = (
                        f"authority-request:{turn_context.turn_id}"
                    )
        self._attach_skill_shadow_fields(actor_id=actor_id, plan=plan)
        self._attach_skill_behavior_guardrail(actor_id=actor_id, plan=plan)
        return plan

    def _speech_lease_for_turn(self, actor_id, decision, turn_context):
        if decision.selected_intent not in {"speak_public", "speak_private", "share_info", "withhold"}:
            return None
        handle = self._activation_handles.get(actor_id)
        if handle is None:
            return None
        audience_scope = "public" if decision.selected_intent == "speak_public" else "target"
        if audience_scope == "public":
            target_actor_id = None
        elif len(decision.target_refs) == 1:
            target_actor_id = decision.target_refs[0].removeprefix("character:")
        else:
            return None
        return self.speech_lease_for_activation(
            handle,
            request_id=f"execution:{turn_context.turn_id}",
            target_actor_id=target_actor_id,
            audience_scope=audience_scope,
        )

    def _share_info_validation(self, snapshot, interpretation, decision, turn_context):
        now = monotonic()
        lease = self._speech_lease_for_turn(decision.actor_id, decision, turn_context)
        target_ref = decision.target_refs[0] if len(decision.target_refs) == 1 else ""
        target_actor_id = target_ref.removeprefix("character:")
        visible_sources = set(snapshot.visible_target_sources.get(target_ref, []))
        visible_sources.update(snapshot.visible_target_sources.get(target_actor_id, []))
        draft = interpretation.share_info_draft
        available_sources = {
            turn_context.source_event_ref,
            *(draft.frozen_evidence_refs if draft is not None else ()),
            *snapshot.recent_perception_source_lineage,
            *(source for refs in snapshot.visible_target_sources.values() for source in refs),
        }
        proposal = None
        if (decision.selected_intent == "share_info" and draft is not None
                and draft.producer_task_ref is not None
                and target_actor_id and lease is not None
                and now < lease.expires_at_monotonic
                and turn_context.input_revision_vector):
            proposal = ShareInfoContentProposal(
                proposal_id=f"share-info:{turn_context.turn_id}",
                actor_id=decision.actor_id,
                target_actor_id=target_actor_id,
                producer=draft.producer,
                task_ref=draft.producer_task_ref,
                model_ref=draft.model_ref,
                text=draft.text,
                claim_kind=draft.claim_kind,
                source_refs=draft.evidence_refs,
                recipient_relevance_refs=draft.recipient_relevance_refs,
                revision_pins=tuple(
                    SpeechRevisionPin(revision_ref=ref, revision=revision)
                    for ref, revision in turn_context.input_revision_vector.items()
                ),
                created_at_monotonic=now,
                expires_at_monotonic=lease.expires_at_monotonic,
            )
        return {
            "proposal": proposal,
            "available_source_refs": available_sources,
            "available_recipient_relevance_refs": visible_sources,
            "now_monotonic": now,
            "speech_lease": lease,
        }

    def speech_lease_for_activation(
        self,
        handle: ActivationHandle,
        *,
        request_id: str,
        target_actor_id: str | None,
        audience_scope: Literal["target", "public"] = "target",
        actor_id: str | None = None,
    ) -> SpeechLease | None:
        self._assert_cognition_owner()
        if self._activation_handles.get(handle.actor_id) != handle or not self.activation_is_current(
            handle.lock_ref, handle.token,
        ):
            return None
        speaker_actor_id = actor_id or handle.actor_id
        if speaker_actor_id != handle.actor_id and target_actor_id != handle.actor_id:
            return None
        return SpeechLease(
            request_id=request_id,
            actor_id=speaker_actor_id,
            target_actor_id=target_actor_id,
            expires_at_monotonic=handle.deadline_monotonic,
            activation_token=handle.token,
            audience_scope=audience_scope,
        )

    def speech_lease_is_current(self, lease: SpeechLease) -> bool:
        self._assert_cognition_owner()
        return any(
            handle.token == lease.activation_token
            and handle.deadline_monotonic == lease.expires_at_monotonic
            and monotonic() < handle.deadline_monotonic
            and self.activation_is_current(handle.lock_ref, handle.token)
            for handle in self._activation_handles.values()
            if lease.activation_token is not None
        )

    def _durable_cognition_turn_context(self, frame: dict[str, object]) -> CharacterTurnContext:
        """Prepare canonical identity before durable model work."""
        payload = frame.get("normalized_payload", {})
        payload = payload if isinstance(payload, dict) else {}
        actor_id = str(frame.get("actor_id", "") or "")
        producer_ts = int(frame.get("producer_ts", 0) or 0)
        source_event_ref = str(payload.get("message_id", "") or payload.get("delivery_id", "") or f"siming:{producer_ts}:{actor_id}")
        causation_id = str(payload.get("causation_id", "") or f"siming:{producer_ts}")
        correlation_id = str(payload.get("correlation_id", "") or causation_id)
        context = CharacterTurnContext.begin(
            actor_id=actor_id, source_event_ref=source_event_ref, producer_ts=producer_ts,
            causation_id=causation_id, correlation_id=correlation_id,
            input_revision_vector={"l1_input": producer_ts}, memory_revision_vector={"memory": 0},
            policy_revision="policy:character-runtime:v1", snapshot_revision=producer_ts,
            branch_id="branch:main",
        )
        return context

    def _durable_execution_turn_context(self, frame: dict[str, object]) -> CharacterTurnContext:
        frozen = self._cognition_frame_value(frame, "context")
        context = (CharacterTurnContext.model_validate(frozen["turn_context"])
                   if frozen.get("turn_context") else self._durable_cognition_turn_context(frame))
        actor_id = str(frame["actor_id"])
        producer_ts = int(frame["producer_ts"])
        decision = CharacterIntentDecision.model_validate(frame["decision"])
        stages = (
            ("context", {"l1_snapshot": frame["entry_after"]["private_snapshot"]}),
            ("interpretation", frame["interpretation"]),
            ("goal", (decision.active_goal_frame or self._decision_goal_frame(decision)).model_dump(mode="json")),
            ("intent", {"selected_intent": decision.selected_intent, "rationale": decision.rationale, "planning_status": decision.planning_status}),
        )
        for stage, raw_payload in stages:
            canonical = self._turn_coordinator._canonical_payload(raw_payload)
            digest = self._turn_coordinator._payload_digest(canonical)
            context, _ = context.stage_event(
                stage, stage_ref=f"stage:{context.turn_id}:{stage}:{digest}",
                idempotency_key=f"{context.turn_id}:{stage}:{digest}", producer_ts=producer_ts,
                payload=canonical,
            )
        execution_payload = {
            "execution_ref": f"execution:{context.turn_id}",
            "authority_request_ref": f"authority-request:{context.turn_id}",
            "expected_revision": self._session_timeline_event_count(actor_id),
        }
        canonical = self._turn_coordinator._canonical_payload(execution_payload)
        digest = self._turn_coordinator._payload_digest(canonical)
        context, _ = context.stage_event(
            "execution", stage_ref=f"stage:{context.turn_id}:execution:{digest}",
            idempotency_key=f"{context.turn_id}:execution:{digest}", producer_ts=producer_ts,
            payload=canonical,
        )
        return context
    def _plan_execution_effects(self, frame):
        actor_id, producer_ts = frame['actor_id'], frame['producer_ts']
        payload = frame['normalized_payload']
        snapshot = CharacterPrivateWorldSnapshot.model_validate(frame['entry_after']['private_snapshot'])
        interpretation = CharacterInterpretation.model_validate(frame['interpretation'])
        decision = CharacterIntentDecision.model_validate(frame['decision'])
        turn_context = self._durable_execution_turn_context(frame)
        speech_validation = self._share_info_validation(
            snapshot, interpretation, decision, turn_context,
        )
        plan = self._build_execution_plan(
            actor_id, snapshot, interpretation, decision,
            causation_id=str(payload.get('causation_id', '') or ''),
            correlation_id=str(payload.get('correlation_id', '') or ''),
            speech_validation=speech_validation,
            revision_pins=turn_context.input_revision_vector)
        if plan.get("execution_status") in {"admission_rejected", "stale_commitment_revision"}:
            return dict(execution_plan=plan, commands=[], events=[])
        composite_arguments = {}
        if decision.composite_action_plan is not None:
            if (decision.deep_action_proposal_expires_at is None
                    or time() >= decision.deep_action_proposal_expires_at):
                plan.update(execution_status="admission_rejected",
                            execution_rejection_reason="deep_composite_proposal_expired")
                return dict(execution_plan=plan, commands=[], events=[])
            capability_snapshot = self.read_action_capability_snapshot(actor_id)
            if capability_snapshot is None:
                plan.update(execution_status="admission_rejected",
                            execution_rejection_reason="deep_composite_capability_snapshot_unavailable")
                return dict(execution_plan=plan, commands=[], events=[])
            projection, capability_tick, cancellation_generation = capability_snapshot
            composite_arguments = {
                "composite_action_plan": decision.composite_action_plan,
                "action_capability_projection": projection,
                "capability_tick": capability_tick,
                "cancellation_generation": cancellation_generation,
            }
        # Durable children must use the same canonical contract egress as the
        # direct ingest path.  Keep planning read-only; only the admission
        # coordinator commits the resulting execution event.
        plan['turn_id'] = turn_context.turn_id
        plan['causation_id'] = turn_context.causation_id
        plan['correlation_id'] = turn_context.correlation_id
        plan['authority_request_ref'] = f"authority-request:{turn_context.turn_id}"
        contract = self._l4_executor.build_execution_contract(
            snapshot=snapshot, interpretation=interpretation, decision=decision,
            turn_context=turn_context,
            share_info_proposal=speech_validation.get('proposal'),
            available_source_refs=speech_validation.get('available_source_refs', set()),
            available_recipient_relevance_refs=speech_validation.get(
                'available_recipient_relevance_refs', set(),
            ),
            now_monotonic=speech_validation.get('now_monotonic', monotonic()),
            speech_lease=speech_validation.get('speech_lease'),
            **composite_arguments,
        )
        realization_metadata = self._l4.realization_metadata_from_execution_plan(plan)
        dumped_contract = contract.model_dump(mode='json')
        allowed_hints = dict(dumped_contract['allowed_realization_hints'])
        allowed_hints['skill'] = realization_metadata
        plan['execution_contract'] = CharacterExecutionContract.model_validate({
            **dumped_contract, 'allowed_realization_hints': allowed_hints,
        }).model_dump(mode='json')
        state = self._plan_execution_request_state(actor_id, producer_ts, plan)
        commands = self.filter_commands_for_actor(actor_id, self._l4.build_commands_from_execution_plan(deepcopy(plan)))
        return dict(state, execution_plan=plan, commands=[command.model_dump(mode='json') for command in commands],
            events=[] if state['deferred'] else [dict(event_type='character_agent_execution_request',
                producer_ts=producer_ts, payload=plan)])
    def _record_execution_plan(
        self,
        actor_id: str,
        producer_ts: int,
        snapshot: CharacterPrivateWorldSnapshot,
        interpretation: CharacterInterpretation,
        decision: CharacterIntentDecision,
        *,
        causation_id: str = "",
        correlation_id: str = "",
        turn_context: CharacterTurnContext | None = None,
    ) -> dict[str, object]:
        speech_validation = (
            self._share_info_validation(snapshot, interpretation, decision, turn_context)
            if turn_context is not None else {}
        )
        plan = self._build_execution_plan(actor_id, snapshot, interpretation, decision,
            causation_id=causation_id, correlation_id=correlation_id,
            producer_ts=producer_ts, turn_context=turn_context,
            speech_validation=speech_validation)
        if plan.get("recovery_required") or plan.get("execution_status") in {
            "admission_rejected", "stale_commitment_revision"
        }:
            return plan
        composite_arguments = {}
        if decision.composite_action_plan is not None:
            if (decision.deep_action_proposal_expires_at is None
                    or time() >= decision.deep_action_proposal_expires_at):
                plan.update(execution_status="admission_rejected",
                            execution_rejection_reason="deep_composite_proposal_expired")
                return plan
            capability_snapshot = self.read_action_capability_snapshot(actor_id)
            if capability_snapshot is None:
                plan.update(execution_status="admission_rejected",
                            execution_rejection_reason="deep_composite_capability_snapshot_unavailable")
                return plan
            projection, capability_tick, cancellation_generation = capability_snapshot
            composite_arguments = {
                "composite_action_plan": decision.composite_action_plan,
                "action_capability_projection": projection,
                "capability_tick": capability_tick,
                "cancellation_generation": cancellation_generation,
            }
        if turn_context is not None and not plan.get("recovery_required"):
            speech_channel = plan.get("speech_channel", {})
            speech_channel = speech_channel if isinstance(speech_channel, dict) else {}
            speech_lease = speech_validation.get("speech_lease")
            if speech_channel.get("utterance_request") and speech_lease is None:
                reason = "speech_lease_required"
                speech_channel.update({
                    "utterance_request": "",
                    "utterance_template_id": "",
                    "rejection_reason_code": reason,
                })
                presentation = plan.get("presentation_plan", {})
                if isinstance(presentation, dict):
                    speech_state = presentation.get("speech_state", {})
                    if isinstance(speech_state, dict):
                        speech_state.update({
                            "active_command_type": "",
                            "utterance_request": "",
                            "utterance_template_id": "",
                        })
                action_bundle = plan.get("action_request_bundle", {})
                if isinstance(action_bundle, dict):
                    requested_actions = action_bundle.get("requested_actions", [])
                    if isinstance(requested_actions, list):
                        action_bundle["requested_actions"] = [
                            action for action in requested_actions
                            if not (
                                isinstance(action, dict)
                                and action.get("request_type") in {
                                    "speak_public", "speak_private", "share_info", "withhold",
                                }
                            )
                        ]
                remaining_actions = (
                    action_bundle.get("requested_actions", [])
                    if isinstance(action_bundle, dict) else []
                )
                if not isinstance(remaining_actions, list) or not remaining_actions:
                    plan["execution_status"] = "rejected"
                    plan["execution_rejection_reason"] = reason
                    self._turn_coordinator.reject_execution(
                        context=turn_context, producer_ts=producer_ts, reason=reason,
                    )
                    self._persist_graph_continuity(
                        actor_id=actor_id, producer_ts=producer_ts, force_checkpoint=True,
                    )
                    return plan
            execution_contract = self._l4_executor.build_execution_contract(
                snapshot=snapshot, interpretation=interpretation, decision=decision,
                turn_context=turn_context,
                share_info_proposal=speech_validation.get("proposal"),
                available_source_refs=speech_validation.get("available_source_refs", set()),
                available_recipient_relevance_refs=speech_validation.get(
                    "available_recipient_relevance_refs", set(),
                ),
                now_monotonic=speech_validation.get("now_monotonic", monotonic()),
                speech_lease=speech_lease,
                **composite_arguments,
            )
            realization_metadata = self._l4.realization_metadata_from_execution_plan(plan)
            dumped_contract = execution_contract.model_dump(mode="json")
            allowed_hints = dict(dumped_contract["allowed_realization_hints"])
            allowed_hints["skill"] = realization_metadata
            execution_contract = CharacterExecutionContract.model_validate({
                **dumped_contract, "allowed_realization_hints": allowed_hints,
            })
            laya_evidence = decision.laya_evidence
            if laya_evidence is not None and laya_evidence.measurement is not None:
                measurement = laya_evidence.measurement.model_copy(update={
                    "l4_accepted_monotonic_ns": monotonic_ns(),
                })
                measurement = measurement.model_copy(update={
                    "commitment_started_monotonic_ns": monotonic_ns(),
                })
                laya_evidence = laya_evidence.model_copy(update={"measurement": measurement})
            authority_request_ref = f"authority-request:{turn_context.turn_id}"
            turn_context = self._turn_coordinator.mark_awaiting_settlement(
                context=turn_context,
                execution_ref=f"execution:{turn_context.turn_id}",
                authority_request_ref=authority_request_ref,
                producer_ts=producer_ts,
                expected_revision=self._session_timeline_event_count(actor_id),
                laya_evidence=(laya_evidence.model_dump(mode="json", exclude_none=True)
                    if laya_evidence is not None else None),
            )
            self._persist_graph_continuity(actor_id=actor_id, producer_ts=producer_ts, force_checkpoint=True)
            plan["turn_id"] = turn_context.turn_id
            plan["causation_id"] = turn_context.causation_id
            plan["correlation_id"] = turn_context.correlation_id
            plan["authority_request_ref"] = authority_request_ref
            # Completed behavior-turn projection is written after authoritative
            # settlement so evaluation/unknown dimensions share the same graph
            # anchor and replay identity. Canonical stage events remain durable
            # in the session timeline while awaiting settlement.
            plan["execution_contract"] = execution_contract.model_dump(mode="json")
        self._set_observatory_context(actor_id, "execution_summary", str(plan.get("social_spatial_channel", {}).get("spacing_behavior", "") if isinstance(plan.get("social_spatial_channel"), dict) else ""))
        self.record_execution_request(
            actor_id=actor_id,
            producer_ts=producer_ts,
            payload=(
                execution_contract.model_dump(mode="json")
                if turn_context is not None and not plan.get("recovery_required")
                else plan
            ),
        )
        self._queue_observatory_stage_event(
            actor_id=actor_id,
            producer_ts=producer_ts,
            stage="execution_request",
            summary=self._observatory_context(actor_id).get("execution_summary", "") or "execution request staged",
            focus_target=self._snapshot_focus_target(snapshot),
            intent_label=decision.selected_intent,
            participants=self._participants_for_actor(actor_id, self._snapshot_focus_target(snapshot)),
            detail=plan,
        )
        self._queue_observatory_snapshot(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=snapshot,
        )
        return plan

    def _attach_skill_shadow_fields(
        self,
        *,
        actor_id: str,
        plan: dict[str, object],
    ) -> None:
        shadow_payload = self._skill_evaluation_payload(actor_id=actor_id, plan=plan)
        plan["skill_evaluation_result"] = shadow_payload["skill_evaluation_result"]
        shadow_metadata = shadow_payload.get("skill_evaluation_shadow")
        if isinstance(shadow_metadata, dict):
            plan["skill_evaluation_shadow"] = shadow_metadata
        primitive_action_plan = shadow_payload.get("primitive_action_plan")
        if isinstance(primitive_action_plan, dict):
            plan["primitive_action_plan"] = primitive_action_plan
        else:
            plan.pop("primitive_action_plan", None)

    def _skill_evaluation_payload(
        self,
        *,
        actor_id: str,
        plan: dict[str, object],
    ) -> dict[str, object]:
        proposal = plan.get("composite_action_proposal", {})
        if not isinstance(proposal, dict):
            proposal = {}
        action_id = str(proposal.get("action_id", "") or "")
        preferred_strategy_tags = proposal.get("preferred_strategy_tags", [])
        profile = self._effective_profile_payload(actor_id)
        skill_states = self._skill_service.initial_skill_states(
            actor_id=actor_id,
            profile=profile,
        )
        evaluation_result = self._skill_service.evaluate_action(
            actor_id=actor_id,
            action_id=action_id,
            skill_states=skill_states,
            preferred_strategy_tags=preferred_strategy_tags if isinstance(preferred_strategy_tags, list) else [],
        )
        payload: dict[str, object] = {
            "skill_evaluation_result": evaluation_result.model_dump(),
            "skill_evaluation_shadow": {
                "advisory": True,
                "evaluation_mode": "shadow",
            },
        }
        selected_path = evaluation_result.selected_path
        if not isinstance(selected_path, dict):
            return payload
        binding_id = str(selected_path.get("binding_id", "") or "")
        if binding_id == "":
            return payload
        try:
            primitive_action_plan = self._skill_service.expand_primitive_plan(
                action_id=action_id,
                skill_path_id=binding_id,
            )
        except KeyError:
            pass
        else:
            if primitive_action_plan.primitive_actions:
                payload["primitive_action_plan"] = primitive_action_plan.model_dump()
        return payload

    def _attach_skill_behavior_guardrail(self, *, actor_id: str, plan: dict[str, object]) -> None:
        proposal = plan.get("composite_action_proposal", {})
        if not isinstance(proposal, dict):
            return
        action_id = str(proposal.get("action_id", "") or "")
        action_id = {"observe": "survey_scene", "inspect_object": "survey_scene", "self_protect": "assess_visible_threat"}.get(action_id, action_id)
        if not action_id:
            return
        skill_states = self._skill_service.initial_skill_states(actor_id=actor_id, profile=self._profile_payload(actor_id))
        strategy_tags = proposal.get("preferred_strategy_tags", [])
        evaluation = self._skill_service.evaluate_action(
            actor_id=actor_id,
            action_id=action_id,
            skill_states=skill_states,
            preferred_strategy_tags=[str(tag) for tag in strategy_tags if str(tag)] if isinstance(strategy_tags, list) else [],
        )
        selected_path = evaluation.selected_path
        primitive_action_plan = None
        if selected_path:
            status = "selected_path"
            candidate = self._skill_service.expand_primitive_plan(
                action_id=action_id,
                skill_path_id=str(selected_path.get("binding_id", "") or ""),
            )
            if candidate.primitive_actions:
                primitive_action_plan = candidate
                plan["primitive_action_plan"] = candidate.model_dump()
            else:
                plan.pop("primitive_action_plan", None)
        elif evaluation.blocked_paths:
            status = "no_eligible_path"
        else:
            status = "no_registered_path"
        self._l4.attach_skill_realization_metadata(
            plan=plan,
            skill_evaluation_result=evaluation,
            primitive_action_plan=primitive_action_plan,
        )
        plan["skill_guardrail"] = {
            "status": status,
            "advisory_only": True,
            "execution_preserved": True,
            "source_intent": str(proposal.get("source_intent", "") or ""),
            "action_id": action_id,
            "selected_path": dict(selected_path),
        }

    def _continuity_state_for(self, actor_id: str) -> RuntimeContinuityState:
        if actor_id not in self._continuity_state:
            self._continuity_state[actor_id] = RuntimeContinuityState(actor_id=actor_id)
        return self._continuity_state[actor_id]

    def _primary_requested_action(self, payload: dict[str, object]) -> dict[str, object]:
        bundle = payload.get("action_request_bundle", {})
        if not isinstance(bundle, dict):
            return {}
        requested_actions = bundle.get("requested_actions", [])
        if not isinstance(requested_actions, list) or not requested_actions:
            return {}
        first = requested_actions[0]
        if not isinstance(first, dict):
            return {}
        return first


    def _normalize_siming_payload(self, payload: dict[str, object]) -> dict[str, object]:
        normalized = dict(payload)
        presentation_hint = str(normalized.get("presentation_hint", "") or "").strip()
        if presentation_hint != "":
            normalized["presentation_hint"] = presentation_hint
            normalized.setdefault("perceived_summary", presentation_hint)
        else:
            normalized.pop("presentation_hint", None)
        normalized.setdefault("percept_channel", "siming")

        pressure_hint = str(normalized.get("pressure_hint", "") or "").strip()
        if pressure_hint != "":
            normalized["pressure_hint"] = pressure_hint
        else:
            normalized.pop("pressure_hint", None)

        reason_scope = str(normalized.get("reason_scope", "") or "").strip()
        if reason_scope != "":
            normalized["reason_scope"] = reason_scope
        else:
            normalized.pop("reason_scope", None)

        salience_boost = normalized.get("salience_boost")
        if isinstance(salience_boost, int | float):
            normalized_boost = min(1.0, max(0.0, float(salience_boost)))
            normalized["salience_boost"] = normalized_boost
            normalized.setdefault("clarity_score", normalized_boost if normalized_boost >= 0.5 else 0.5)
        return normalized

    def _prepare_suggestion_request(self, actor_id, interpretation, working_memory_state, *,
                                    turn_context=None, cognition_contract=None):
        snapshot_record = self._l1.get_snapshot(actor_id)
        original_snapshot = snapshot_record.model_dump() if snapshot_record is not None else {}
        original_memory = self.get_memory_record_bundle(actor_id)
        prepared = self._run_with_memory_recall(actor_id, snapshot_record,
            lambda memory_override=None: self._l3.prepare_intent_plan(
                interpretation=interpretation,
                control_mode="player_priority_assisted",
                commitment_revision=self._active_execution_revision(actor_id),
                snapshot=original_snapshot,
                profile=self._profile_payload(actor_id),
                memory_bundle=memory_override if memory_override is not None else original_memory,
                working_memory_state=working_memory_state or {},
                current_goal_state=self.get_goal_state(actor_id),
                goal_state_history=self.get_goal_state_history(actor_id),
                supervision_state=self.get_supervision_state(actor_id),
                unresolved_tensions=self.get_unresolved_tensions(actor_id),
                background_agenda_state=self.get_background_agenda_state(actor_id),
                turn_context=turn_context,
                **(cognition_contract or {}),
            )
        )
        return prepared, original_snapshot, original_memory

    def _freeze_suggestion_request(self, actor_id, frame):
        interpretation = CharacterInterpretation.model_validate(frame['interpretation'])
        frozen = self._cognition_frame_value(frame, 'context')
        prepared, snapshot, memory = self._prepare_suggestion_request(actor_id, interpretation,
            frozen['working_memory_state'], turn_context=CharacterTurnContext.model_validate(frozen['turn_context']) if frozen.get('turn_context') else None,
            cognition_contract={key: frozen[key] for key in
                ('effective_profile', 'capability_envelope', 'cognition_policy') if key in frozen})
        context = json.loads(json.dumps(dict(snapshot=snapshot, memory=memory),
            default=lambda value: value.model_dump(mode='json'), allow_nan=False))
        return prepared, context

    def _plan_suggestion_effects(self, frame, output):
        from app.character_agent.planning.l3_planner import PreparedCharacterIntentPlan
        prepared = PreparedCharacterIntentPlan.from_json_value(self._cognition_frame_value(frame, 'l3_prepared'))
        plan = self._l3.plan_intent_completion(prepared, output)
        context = self._cognition_frame_value(frame, 'suggestion_context')
        packet = self._suggestion_from_plan(frame['actor_id'], frame['producer_ts'], prepared.interpretation,
            plan, context['snapshot'], context['memory'])
        return packet.model_dump(mode='json', exclude_none=True)

    def _suggestion_from_plan(self, actor_id, producer_ts, interpretation, plan, original_snapshot, original_memory):
        packet = self._l3.suggestion_from_plan(plan, interpretation=interpretation,
            snapshot=original_snapshot, memory_bundle=original_memory)
        latest_goal_state = self._latest_goal_state_payload(actor_id)
        packet["actor_id"] = actor_id
        packet["producer_ts"] = producer_ts
        packet["causation_id"] = f"character_suggestion:{producer_ts}:{actor_id}"
        packet["correlation_id"] = f"character_suggestion:{producer_ts}:{actor_id}"
        packet["transition_kind"] = str(latest_goal_state.get("transition_kind", "") or "")
        packet["transition_reason_tags"] = list(latest_goal_state.get("transition_reason_tags", [])) if isinstance(latest_goal_state.get("transition_reason_tags", []), list) else []
        decision = self._l3.decision_from_plan(plan, interpretation=interpretation)
        return self._bind_suggestion_decision(packet, decision)

    def _bind_suggestion_decision(
        self,
        packet: dict[str, object] | CharacterSuggestionPacket,
        decision: CharacterIntentDecision,
        *,
        source_cognition_task_ref: str | None = None,
    ) -> CharacterSuggestionPacket:
        payload = packet.model_dump(mode="json") if isinstance(packet, CharacterSuggestionPacket) else dict(packet)
        payload.update({
            "candidate_id": decision.candidate_id,
            "candidate_digest": decision.candidate_digest,
            "candidate_revision_pins": dict(decision.candidate_revision_pins),
            "owner_route": decision.owner_route,
            "admission_status": decision.admission_status,
            "admission_contract_ref": decision.admission_contract_ref,
            "source_cognition_task_ref": source_cognition_task_ref,
        })
        if self._suggestion_ttl_seconds is not None:
            payload["expires_at_server_epoch_s"] = int(time()) + self._suggestion_ttl_seconds
        identity = json.dumps(
            [payload.get("actor_id"), payload.get("causation_id"), payload.get("correlation_id"),
             decision.candidate_id, decision.candidate_digest],
            ensure_ascii=False, separators=(",", ":"), allow_nan=False,
        )
        payload["suggestion_ref"] = "suggestion:" + hashlib.sha256(identity.encode("utf-8")).hexdigest()
        return CharacterSuggestionPacket.model_validate(payload)

    def _planner_suggestion_packet(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        interpretation: CharacterInterpretation,
        working_memory_state: dict[str, object] | None = None,
        turn_context=None,
        cognition_contract=None,
    ) -> Generator[CognitionRequest, dict[str, object], CharacterSuggestionPacket]:
        prepared, original_snapshot, original_memory = self._prepare_suggestion_request(
            actor_id, interpretation, working_memory_state,
            turn_context=turn_context, cognition_contract=cognition_contract)
        output = yield CognitionRequest("l3_planning", prepared.request_json,
            str(prepared.behavior_policy.get("candidate_id", "") or ""))
        plan = self._l3.finish_intent_plan(prepared, output)
        suggestion_packet = self._suggestion_from_plan(actor_id, producer_ts, interpretation, plan,
            original_snapshot, original_memory)
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_agent_suggestion_packet",
            producer_ts=producer_ts,
            payload=suggestion_packet.model_dump(exclude_none=True),
        )
        self._project_session_event(stored)
        self._set_observatory_context(actor_id, "decision_summary", suggestion_packet.why_this_now or (suggestion_packet.recommended_intents[0] if suggestion_packet.recommended_intents else ""))
        self._queue_observatory_stage_event(
            actor_id=actor_id,
            producer_ts=producer_ts,
            stage="suggestion_packet",
            summary=suggestion_packet.why_this_now,
            focus_target=self._snapshot_focus_target(self._get_snapshot_for_observatory(actor_id, producer_ts)),
            intent_label=suggestion_packet.recommended_intents[0] if suggestion_packet.recommended_intents else "",
            participants=self._participants_for_actor(actor_id, self._snapshot_focus_target(self._get_snapshot_for_observatory(actor_id, producer_ts))),
            detail={
                **suggestion_packet.model_dump(exclude_none=True),
                "target_actor_id": self._snapshot_focus_target(self._get_snapshot_for_observatory(actor_id, producer_ts)),
                "interpreted_summary": self._observatory_context(actor_id).get("interpretation_summary", ""),
                "perceived_summary": self._snapshot_focus_target(self._get_snapshot_for_observatory(actor_id, producer_ts)),
                "spoken_content": suggestion_packet.why_this_now,
                "alignment_label": "alignment",
            },
        )
        self._queue_observatory_snapshot(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=self._get_snapshot_for_observatory(actor_id, producer_ts),
        )
        return suggestion_packet

    def _build_continuity_floor_suggestion(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        interpretation: CharacterInterpretation,
        decision: CharacterIntentDecision,
    ) -> CharacterSuggestionPacket:
        latest_goal_state = self._latest_goal_state_payload(actor_id)
        recommended_intents = [decision.selected_intent] if decision.selected_intent != "" else ["stay_silent"]
        suggestion_packet = CharacterSuggestionPacket(
            actor_id=actor_id,
            control_mode="player_priority_assisted",
            producer_ts=producer_ts,
            causation_id=f"character_suggestion:{producer_ts}:{actor_id}",
            correlation_id=f"character_suggestion:{producer_ts}:{actor_id}",
            recommended_intents=recommended_intents,
            risk_notes=[interpretation.interpreted_summary],
            primary_goal=str(latest_goal_state.get("primary_goal", "") or decision.primary_goal),
            long_term_goal=str(latest_goal_state.get("long_term_goal", "") or decision.long_term_goal),
            mid_term_strategy=str(latest_goal_state.get("mid_term_strategy", "") or decision.mid_term_strategy or "hold_position"),
            supporting_goals=list(latest_goal_state.get("supporting_goals", [])) if isinstance(latest_goal_state.get("supporting_goals", []), list) else list(decision.supporting_goals),
            blockers=list(latest_goal_state.get("blockers", [])) if isinstance(latest_goal_state.get("blockers", []), list) else list(decision.blockers),
            goal_sources=list(latest_goal_state.get("goal_sources", [])) if isinstance(latest_goal_state.get("goal_sources", []), list) else list(decision.goal_sources),
            urgency=str(latest_goal_state.get("urgency", "low") or decision.urgency or "low"),
            transition_kind=str(latest_goal_state.get("transition_kind", "") or ""),
            transition_reason_tags=list(latest_goal_state.get("transition_reason_tags", [])) if isinstance(latest_goal_state.get("transition_reason_tags", []), list) else [],
            belief_cues=[],
            higher_order_cues=[],
            dynamic_pressure="continuity_floor",
            urge_vector="preserve_continuity",
            social_read="",
            why_this_now=decision.rationale,
            role_consistency_hint="model-unavailable continuity floor",
            reasoning_trace_summary=str(interpretation.reasoning_trace_summary or "continuity_floor"),
            planning_status="continuity_floor",
            fallback_mode="continuity_floor",
        )
        return self._bind_suggestion_decision(suggestion_packet, decision)

    def _continuity_floor_suggestion_packet(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        interpretation: CharacterInterpretation,
        decision: CharacterIntentDecision,
    ) -> CharacterSuggestionPacket:
        suggestion_packet = self._build_continuity_floor_suggestion(actor_id=actor_id,
            producer_ts=producer_ts, interpretation=interpretation, decision=decision)
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_agent_suggestion_packet",
            producer_ts=producer_ts,
            payload=suggestion_packet.model_dump(exclude_none=True),
        )
        self._project_session_event(stored)
        self._set_observatory_context(
            actor_id,
            "decision_summary",
            suggestion_packet.why_this_now or (suggestion_packet.recommended_intents[0] if suggestion_packet.recommended_intents else ""),
        )
        self._queue_observatory_stage_event(
            actor_id=actor_id,
            producer_ts=producer_ts,
            stage="suggestion_packet",
            summary=suggestion_packet.why_this_now,
            focus_target=self._snapshot_focus_target(self._get_snapshot_for_observatory(actor_id, producer_ts)),
            intent_label=suggestion_packet.recommended_intents[0] if suggestion_packet.recommended_intents else "",
            participants=self._participants_for_actor(actor_id, self._snapshot_focus_target(self._get_snapshot_for_observatory(actor_id, producer_ts))),
            detail={
                **suggestion_packet.model_dump(exclude_none=True),
                "target_actor_id": self._snapshot_focus_target(self._get_snapshot_for_observatory(actor_id, producer_ts)),
                "interpreted_summary": self._observatory_context(actor_id).get("interpretation_summary", ""),
                "perceived_summary": self._snapshot_focus_target(self._get_snapshot_for_observatory(actor_id, producer_ts)),
                "spoken_content": suggestion_packet.why_this_now,
                "alignment_label": "alignment",
            },
        )
        self._queue_observatory_snapshot(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=self._get_snapshot_for_observatory(actor_id, producer_ts),
        )
        return suggestion_packet

    def _append_recent_entry(self, entries: list[str], value: str) -> list[str]:
        if value == "":
            return entries
        updated = list(entries)
        updated.append(value)
        return updated[-self._RECENT_HISTORY_LIMIT :]

    def _build_default_background_modes(self) -> dict[str, CharacterBackgroundMode]:
        return {actor_id: "passive" for actor_id in self._supported_actor_ids}

    def _resolve_target_ref(self, target_actor_id: str, target_object_id: str, target_environment_id: str) -> str:
        return str(target_actor_id or target_object_id or target_environment_id or "")

    def _supervision_state_for(self, actor_id: str) -> CharacterSupervisionState:
        state = self._supervision_states.get(actor_id)
        if state is not None:
            return state
        default = self._default_supervision_state(actor_id)
        self._supervision_states[actor_id] = default
        return default

    def _default_supervision_state(self, actor_id):
        default = CharacterSupervisionState(
            actor_id=actor_id,
            current_level="weak",
            source="siming_weak_default",
            active_constraints=self._weak_supervision_constraints_for(actor_id, 0),
            entered_at_ts=0,
            expires_at_ts=0,
            last_refresh_ts=0,
            last_reason_summary="default weak supervision",
        )
        return default

    def _refresh_weak_supervision_state(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        reason_summary: str,
    ) -> CharacterSupervisionState:
        state = self._supervision_states.get(actor_id)
        if state is not None and state.current_level in {"medium", "strong"}:
            if state.expires_at_ts > 0 and producer_ts >= state.expires_at_ts:
                return self.clear_supervision_authorization(
                    actor_id=actor_id,
                    producer_ts=producer_ts,
                    reason="authorized supervision expired; weak supervision restored",
                )
            return state
        refreshed = CharacterSupervisionState(
            actor_id=actor_id,
            current_level="weak",
            source="siming_weak_default",
            active_constraints=self._weak_supervision_constraints_for(actor_id, producer_ts),
            entered_at_ts=state.entered_at_ts if state is not None else producer_ts,
            expires_at_ts=0,
            last_refresh_ts=producer_ts,
            last_reason_summary=reason_summary,
        )
        self._supervision_states[actor_id] = refreshed
        if self.supports_actor(actor_id):
            self._background_modes[actor_id] = refreshed.active_constraints.background_mode
        return refreshed

    def _refresh_weak_supervision_from_siming(self, *, actor_id: str, payload: dict[str, object],
                                               producer_ts: int) -> CharacterSupervisionState:
        state = self._plan_weak_supervision_from_siming(actor_id=actor_id, payload=payload, producer_ts=producer_ts)
        if state.current_level in {"medium", "strong"}:
            return state
        self._supervision_states[actor_id] = state
        if self.supports_actor(actor_id):
            self._background_modes[actor_id] = state.active_constraints.background_mode
        return state

    def _plan_weak_supervision_from_siming(
        self,
        *,
        actor_id: str,
        payload: dict[str, object],
        producer_ts: int,
    ) -> CharacterSupervisionState:
        current = self._supervision_states.get(actor_id)
        if current is not None and current.current_level in {"medium", "strong"}:
            return current
        constraints = self._weak_supervision_constraints_for(actor_id, producer_ts)
        pressure_hint = str(payload.get("pressure_hint", "") or "").strip()
        reason_scope = str(payload.get("reason_scope", "") or "").strip()
        if pressure_hint != "":
            constraints.pressure_theme = pressure_hint
            constraints.caution_bias = "high"
            constraints.constraint_tags = list(dict.fromkeys([*constraints.constraint_tags, "siming_pressure"]))
        if reason_scope != "":
            constraints.attention_theme = list(dict.fromkeys([*constraints.attention_theme, reason_scope]))
            constraints.constraint_tags = list(dict.fromkeys([*constraints.constraint_tags, "siming_reason_scope"]))
        constraints.supervision_reason_code = "siming_weak_supervision"
        constraints.supervision_reason_summary = "weak supervision refreshed from siming catalyst"
        state = CharacterSupervisionState(
            actor_id=actor_id,
            current_level="weak",
            source="siming_weak_default",
            active_constraints=constraints,
            entered_at_ts=current.entered_at_ts if current is not None else producer_ts,
            expires_at_ts=0,
            last_refresh_ts=producer_ts,
            last_reason_summary="weak supervision refreshed from siming catalyst",
        )
        return state

    def _weak_supervision_constraints_for(self, actor_id: str, producer_ts: int) -> CharacterSupervisionConstraints:
        snapshot = self.get_private_snapshot(actor_id)
        attention_theme: list[str] = []
        preferred_watch_targets: list[str] = []
        pressure_theme = ""
        caution_bias: str = "low"
        constraint_tags: list[str] = []
        if snapshot is not None:
            if snapshot.last_siming_catalyst:
                attention_theme.append("siming_catalyst")
            if snapshot.attention_targets:
                preferred_watch_targets.append(str(snapshot.attention_targets[0]))
            if snapshot.vigilance_level == "elevated":
                caution_bias = "medium"
                constraint_tags.append("elevated_vigilance")
            if snapshot.distraction_level == "elevated":
                pressure_theme = "uncertain_signal"
                constraint_tags.append("elevated_distraction")
        wake_signal = self._wake_up_signals.get(actor_id, {})
        if bool(wake_signal.get("wake_up_requested", False)):
            attention_theme.append("wake_up_signal")
            caution_bias = "medium" if caution_bias == "low" else caution_bias
            constraint_tags.append("wake_up_signal")
        mode = self.get_background_mode(actor_id)
        return CharacterSupervisionConstraints(
            allow_background_loop=mode != "off",
            background_mode=mode,
            min_tick_interval_ms=6000 if mode == "active" else 12000,
            max_tick_budget_tokens=400,
            max_consecutive_ticks=1,
            wake_up_threshold=0.9,
            attention_theme=attention_theme,
            preferred_watch_targets=preferred_watch_targets,
            pressure_theme=pressure_theme,
            caution_bias="high" if any(tag == "wake_up_signal" for tag in constraint_tags) else caution_bias,
            allow_proactive_initiation=mode == "active",
            allow_proactive_tendency_generation=mode == "active",
            constraint_summary="weak supervision maintains low-cost background cognition boundaries",
            constraint_tags=constraint_tags,
            supervision_reason_code="weak_supervision",
            supervision_reason_summary=f"weak supervision for {actor_id} at {producer_ts}",
        )

    def _constraints_model(
        self,
        value: dict[str, object] | CharacterSupervisionConstraints | None,
    ) -> CharacterSupervisionConstraints:
        if isinstance(value, CharacterSupervisionConstraints):
            return value
        if isinstance(value, dict):
            return CharacterSupervisionConstraints(**value)
        return CharacterSupervisionConstraints()

    def _authorization_model(
        self,
        value: dict[str, object] | CharacterSupervisionAuthorization,
    ) -> CharacterSupervisionAuthorization:
        if isinstance(value, CharacterSupervisionAuthorization):
            return value
        payload = dict(value)
        payload["constraints"] = self._constraints_model(payload.get("constraints", {}))
        return CharacterSupervisionAuthorization(**payload)

    def _background_tick_due(self, *, actor_id: str, producer_ts: int) -> bool:
        supervision_state = self._supervision_state_for(actor_id)
        interval = int(supervision_state.active_constraints.min_tick_interval_ms or 0)
        if interval <= 0:
            return True
        previous = self._last_background_tick_ms.get(actor_id)
        if previous is None:
            return True
        return producer_ts - previous >= interval

    def _background_reappraisal_payload(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        snapshot: CharacterPrivateWorldSnapshot,
        current_goal_state: dict[str, object],
        unresolved_tensions: list[dict[str, object]],
        supervision_state: dict[str, object],
    ) -> dict[str, object]:
        top_tension = unresolved_tensions[0] if unresolved_tensions else {}
        top_summary = str(top_tension.get("summary", "") or "")
        top_target_ref = str(top_tension.get("target_ref", "") or "")
        snapshot_mapping = snapshot.model_dump()
        perceived_summary = (
            top_summary
            or self._recent_constraint_summary(snapshot_mapping)
            or self._recent_world_change_summary(snapshot_mapping)
            or str(current_goal_state.get("primary_goal", "") or "")
            or "background_reappraisal"
        )
        return {
            "actor_id": actor_id,
            "event_type": "background_reappraisal",
            "producer_ts": producer_ts,
            "perceived_summary": perceived_summary,
            "source_candidate_event_id": f"background:{producer_ts}:{actor_id}",
            "target_actor_id": top_target_ref if top_target_ref.startswith("char_") else "",
            "target_object_id": top_target_ref if top_target_ref.startswith("obj_") else "",
            "target_environment_id": top_target_ref if top_target_ref.startswith("env_") else "",
            "background_mode": self.get_background_mode(actor_id),
            "supervision_level": str(supervision_state.get("current_level", "weak") or "weak"),
            "top_tension_id": str(top_tension.get("tension_id", "") or ""),
            "top_tension_category": str(top_tension.get("category", "") or ""),
        }

    def _recent_world_change_summary(self, snapshot: dict[str, object]) -> str:
        value = snapshot.get("recent_world_changes", [])
        if not isinstance(value, list) or not value:
            return ""
        return str(value[-1] or "")

    def _recent_constraint_summary(self, snapshot: dict[str, object]) -> str:
        value = snapshot.get("recent_constraint_results", [])
        if not isinstance(value, list) or not value:
            return ""
        return str(value[-1] or "")


    def _background_cognition_event_payload(self, background_payload, interpretation, decision,
                                             supervision_state, unresolved_tensions, agenda_state):
        return dict(background_payload=background_payload, interpretation_summary=interpretation.interpreted_summary,
            selected_intent=decision.selected_intent, goal_primary=decision.primary_goal,
            supervision_state=supervision_state, unresolved_tension_count=len(unresolved_tensions),
            background_agenda_state=agenda_state.model_dump())

    def _plan_background_completion(self, frame, decision_value):
        interpretation = CharacterInterpretation.model_validate(frame['interpretation'])
        decision = CharacterIntentDecision.model_validate(decision_value)
        context = self._cognition_frame_value(frame, 'context')
        agenda = self._build_background_agenda_state(actor_id=frame['actor_id'], producer_ts=frame['producer_ts'],
            interpretation=interpretation, decision=decision, supervision_state=context['supervision_state'],
            unresolved_tensions=context['unresolved_tensions'])
        payload = self._background_cognition_event_payload(context['background_payload'], interpretation, decision,
            context['supervision_state'], context['unresolved_tensions'], agenda)
        result = CharacterBackgroundCognitionResult(actor_id=frame['actor_id'], producer_ts=frame['producer_ts'], ran=True,
            reason='background_tick_completed', interpretation_summary=interpretation.interpreted_summary,
            selected_intent=decision.selected_intent, current_level=context['supervision_state']['current_level'])
        return dict(event_type='character_background_cognition_event', producer_ts=frame['producer_ts'], payload=payload), result.model_dump(mode='json'), agenda

    def _record_background_cognition_event(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        background_payload: dict[str, object],
        interpretation: CharacterInterpretation,
        decision: CharacterIntentDecision,
        supervision_state: dict[str, object],
        unresolved_tensions: list[dict[str, object]],
        agenda_state: CharacterBackgroundAgendaState,
    ) -> None:
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_background_cognition_event",
            producer_ts=producer_ts,
            payload=self._background_cognition_event_payload(background_payload, interpretation, decision,
                supervision_state, unresolved_tensions, agenda_state),
        )
        self._project_session_event(stored)

    def _build_background_agenda_state(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        interpretation: CharacterInterpretation,
        decision: CharacterIntentDecision,
        supervision_state: dict[str, object],
        unresolved_tensions: list[dict[str, object]],
    ) -> CharacterBackgroundAgendaState:
        watch_focus = str(interpretation.attention_target or "")
        latent_tendency = decision.selected_intent
        agenda_phase = str(supervision_state.get("active_constraints", {}).get("background_mode", "") or "passive")
        agenda_summary = decision.rationale or interpretation.interpreted_summary
        previous_state = self._background_agenda_states.get(actor_id)
        agenda_entries = self._background_agenda_entries(
            actor_id=actor_id,
            producer_ts=producer_ts,
            decision=decision,
            unresolved_tensions=unresolved_tensions,
            previous_state=previous_state,
        )
        dominant_agenda_id = agenda_entries[0].agenda_id if agenda_entries else ""
        return CharacterBackgroundAgendaState(
            actor_id=actor_id,
            latent_tendency=latent_tendency,
            watch_focus=watch_focus,
            agenda_summary=agenda_summary,
            agenda_phase=agenda_phase,
            supervision_level=str(supervision_state.get("current_level", "weak") or "weak"),
            dominant_agenda_id=dominant_agenda_id,
            agenda_entries=agenda_entries,
            updated_at=producer_ts,
        )

    def _background_agenda_entries(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        decision: CharacterIntentDecision,
        unresolved_tensions: list[dict[str, object]],
        previous_state: CharacterBackgroundAgendaState | None,
    ) -> list[CharacterBackgroundAgendaEntry]:
        previous_entries = {
            entry.agenda_id: entry
            for entry in (previous_state.agenda_entries if previous_state is not None else [])
        }
        entries: list[CharacterBackgroundAgendaEntry] = []

        dominant_goal_id = (
            decision.active_goal_frame.dominant_goal_id
            if decision.active_goal_frame is not None and decision.active_goal_frame.dominant_goal_id
            else f"agenda_goal:{decision.primary_goal or 'preserve_continuity'}"
        )
        dominant_goal_title = decision.primary_goal or "preserve_continuity"
        existing_goal_entry = previous_entries.get(dominant_goal_id)
        entries.append(
            CharacterBackgroundAgendaEntry(
                agenda_id=dominant_goal_id,
                agenda_kind="goal",
                title=dominant_goal_title,
                summary=decision.rationale,
                target_ref="",
                horizon="long" if decision.long_term_goal else "mid",
                status="active",
                priority=max(0.55, float(existing_goal_entry.priority) if existing_goal_entry is not None else 0.72),
                source="goal_state",
                last_reinforced_ts=producer_ts,
                last_progress_ts=producer_ts,
                blocked_count=len(decision.blockers),
            )
        )

        top_tension = unresolved_tensions[0] if unresolved_tensions else {}
        if top_tension:
            tension_id = str(top_tension.get("tension_id", "") or f"{actor_id}:tension")
            existing_tension_entry = previous_entries.get(tension_id)
            entries.append(
                CharacterBackgroundAgendaEntry(
                    agenda_id=tension_id,
                    agenda_kind="tension_watch",
                    title=str(top_tension.get("summary", "") or "watch unresolved tension"),
                    summary=str(top_tension.get("summary", "") or ""),
                    target_ref=str(top_tension.get("target_ref", "") or ""),
                    horizon="mid",
                    status=str(top_tension.get("status", "active") or "active"),
                    priority=max(0.45, float(existing_tension_entry.priority) if existing_tension_entry is not None else float(top_tension.get("priority", 0.64) or 0.64)),
                    source="unresolved_tension",
                    last_reinforced_ts=producer_ts,
                    last_progress_ts=producer_ts,
                    blocked_count=int(existing_tension_entry.blocked_count if existing_tension_entry is not None else 0),
                )
            )

        for agenda_id, entry in previous_entries.items():
            if agenda_id in {item.agenda_id for item in entries}:
                continue
            decayed_priority = max(0.15, round(float(entry.priority) * 0.9, 4))
            entries.append(
                entry.model_copy(
                    update={
                        "priority": decayed_priority,
                        "status": "dormant" if entry.status == "active" else entry.status,
                    }
                )
            )

        entries.sort(key=lambda item: float(item.priority), reverse=True)
        return entries[: self._RECENT_HISTORY_LIMIT]

    def _plan_unresolved_tension(
        self,
        *,
        actor_id: str,
        category: str,
        summary: str,
        target_ref: str,
        producer_ts: int,
        source_event_id: str,
        source_stage: str,
        priority: float,
    ) -> CharacterUnresolvedTension | None:
        if summary == "":
            return
        tension_id = f"{actor_id}:{category}:{target_ref or 'general'}"
        existing = {
            item.tension_id: item
            for item in self._unresolved_tension_store.recall_records(actor_id)
        }.get(tension_id)
        record = CharacterUnresolvedTension(
            tension_id=tension_id,
            category=category,
            summary=summary,
            target_ref=target_ref or (existing.target_ref if existing is not None else ""),
            priority=max(
                0.0,
                min(1.0, max(priority, float(existing.priority) if existing is not None else priority)),
            ),
            status="active",
            source_event_id=source_event_id or (existing.source_event_id if existing is not None else ""),
            source_stage=source_stage or (existing.source_stage if existing is not None else ""),
            last_reinforced_ts=producer_ts,
        )
        return record

    def _remember_unresolved_tension(
        self,
        *,
        actor_id: str,
        category: str,
        summary: str,
        target_ref: str,
        producer_ts: int,
        source_event_id: str,
        source_stage: str,
        priority: float,
    ) -> None:
        record = self._plan_unresolved_tension(actor_id=actor_id, category=category, summary=summary,
            target_ref=target_ref, producer_ts=producer_ts, source_event_id=source_event_id,
            source_stage=source_stage, priority=priority)
        if record is None:
            return
        self._unresolved_tension_store.upsert(actor_id, record)
        stored = self._append_session_event(
            actor_id=actor_id,
            event_type="character_unresolved_tension_event",
            producer_ts=producer_ts,
            payload=record.model_dump(),
        )
        self._project_session_event(stored)

    def _build_default_control_modes(self) -> dict[str, str]:
        return {
            actor_id: self._profile_registry.get(actor_id).runtime_defaults.default_control_mode
            for actor_id in self._supported_actor_ids
        }

    def _profile_payload(self, actor_id: str) -> dict[str, object]:
        return self._profile_registry.get(actor_id).model_dump()

    def _effective_profile_payload(self, actor_id: str) -> dict[str, object]:
        return resolve_effective_profile(self._profile_payload(actor_id))

    def _need_tension_event_payload(
        self,
        event: CharacterPerceivedEvent,
        snapshot: CharacterPrivateWorldSnapshot,
    ) -> dict[str, object]:
        payload = event.model_dump()
        payload["event_tags"] = self._derived_need_tension_event_tags(event, snapshot)
        return payload

    def _need_tension_delta_payload(self, need_delta) -> dict[str, object]:
        payload = need_delta.as_mapping()
        ranked_needs = self._ranked_need_pressures(payload)
        if ranked_needs:
            payload.setdefault("dominant_need", ranked_needs[0][0])
            if len(ranked_needs) > 1:
                payload.setdefault("secondary_need", ranked_needs[1][0])
            payload.setdefault("motivation_stack", [need_key for need_key, _ in ranked_needs])
        return payload

    def _derived_need_tension_event_tags(
        self,
        event: CharacterPerceivedEvent,
        snapshot: CharacterPrivateWorldSnapshot,
    ) -> list[str]:
        tags: list[str] = []
        if event.clarity_score < 0.85 or event.certainty_score < 0.85:
            tags.append("spatial_uncertainty")
        if snapshot.recent_constraint_results:
            tags.append("goal_blocked")
        if any(self._is_siming_pressure_marker(signal) for signal in snapshot.unresolved_signals):
            tags.append("supervision_pressure")
        if event.percept_channel in self._SOCIAL_ENGAGEMENT_CHANNELS and (
            event.source_actor_id or event.target_actor_id
        ):
            tags.append("social_engagement")
        return list(dict.fromkeys(tags))

    @staticmethod
    def _is_siming_pressure_marker(signal: object) -> bool:
        marker = str(signal)
        return marker == "siming_pressure" or marker.startswith("siming_pressure:")

    def _ranked_need_pressures(self, payload: dict[str, object]) -> list[tuple[str, float]]:
        need_pressures: list[tuple[str, float]] = []
        for need_key in (
            "physiological",
            "safety",
            "belonging",
            "esteem",
            "self_actualization",
        ):
            value = payload.get(f"{need_key}_pressure")
            if isinstance(value, bool) or not isinstance(value, int | float):
                continue
            if float(value) <= 0.0:
                continue
            need_pressures.append((need_key, float(value)))
        return sorted(need_pressures, key=lambda item: (-item[1], item[0]))

    def _rehydrate_runtime_state_from_timeline(self) -> None:
        # 名称保留给既有构造故障接缝；正常恢复只安装事务内 current。
        for actor_id in self._session_store.actor_ids():
            self._install_recovery_state(actor_id)
            self._finish_session_projections(actor_id, migration=self._session_migrated)
        if self._session_migrated:
            self._session_store.finish_recovery_migration()

    def _install_recovery_state(self, actor_id: str) -> None:
        state = self._session_store.read_runtime_state(actor_id)
        if state is None:
            return
        self._runtime_field_versions[actor_id] = dict(state.get('field_versions',{}))
        if 'private_snapshot' in state:
            snapshot = CharacterPrivateWorldSnapshot.model_validate(state['private_snapshot'])
            if snapshot.actor_id != actor_id:
                raise ValueError('cognition_private_snapshot_actor_mismatch')
            self._l1._snapshots[actor_id] = snapshot
        if 'last_cognition_tick' in state:
            tick = state['last_cognition_tick']
            if tick is None:
                self._last_cognition_tick_ms.pop(actor_id, None)
            else:
                self._last_cognition_tick_ms[actor_id] = tick
        if 'dynamic_state' in state:
            self._dynamic_state_store.write(actor_id, state['dynamic_state'])
        if 'need_tension_state' in state:
            self._need_tension_store.write(actor_id, state['need_tension_state'])
        # 替换单 actor 的已保存窗口，重复安装不会把 goal 再追加一次。
        self._goal_state_store._history_by_actor.pop(actor_id, None)
        self._goal_state_store._by_actor.pop(actor_id, None)
        self._goal_state_store._previous_by_actor.pop(actor_id, None)
        for goal in state.get('goal_history', []):
            self._goal_state_store.write(actor_id, goal)
        self._unresolved_tension_store.clear(actor_id)
        for tension in state.get('unresolved_tensions', []):
            self._unresolved_tension_store.upsert(actor_id, tension)
        supervision = state.get('supervision_state')
        if supervision:
            model = CharacterSupervisionState.model_validate(supervision)
            self._supervision_states[actor_id] = model
            if self.supports_actor(actor_id):
                self._background_modes[actor_id] = model.active_constraints.background_mode
        if state.get('background_agenda_state'):
            self._background_agenda_states[actor_id] = CharacterBackgroundAgendaState.model_validate(state['background_agenda_state'])
        if state.get('continuity_state'):
            self._continuity_state[actor_id] = RuntimeContinuityState.model_validate(state['continuity_state'])
        self._continuity_revisions[actor_id] = state.get('continuity_revision', 0)
        self._shared_module_states[actor_id] = deepcopy(state.get('shared_module_state', {}))
        if state.get('wake_up'):
            self._wake_up_signals[actor_id] = deepcopy(state['wake_up'])
        stage = self._session_store.read_current_cognition_stage(actor_id) if state.get('cognition_stage') else None
        if stage is not None:
            after = stage['plan']['after']
            if after.get('stage') in {'entry', 'l2', 'l3', 'suggestion', 'execution'} and after.get('source_kind') in {'ingest_siming_output', 'run_background_cognition_tick'}:
                if after.get('actor_id') != actor_id or 'entry_after' not in after:
                    raise ValueError('cognition_entry_after_actor_mismatch')
                self._install_cognition_entry_after(actor_id, stage['plan'])
                if after.get('policy_consumed') and after.get('policy_id'):
                    self._l3._consumed_behavior_policy_ids.add(after['policy_id'])
                self._l3._consumed_behavior_policy_ids.update(after.get('consumed_policy_ids', []))
                if after.get('background_result', {}).get('ran'):
                    self._last_background_tick_ms[actor_id] = after['producer_ts']
                if after.get('stage') == 'execution':
                    self._install_execution_request_state(actor_id, after['execution'])

    def _rehydrate_graph_continuity(self) -> None:
        self._memory_store.bind_session_reader(
            self._session_store.list_events, working_reader=self._working_memory_events,
            summary_reader=self._session_store.read_memory_summary,
        )
        bind_records = getattr(self._memory_store, "bind_record_reader", None)
        if callable(bind_records):
            bind_records(lambda actor_id: self._memory_history_events(
                actor_id, event_types=tuple(sorted(CharacterAgentMemoryStore.RECORD_EVENT_TYPES))))
        bind_archive = getattr(self._memory_store, "bind_working_archive_reader", None)
        if callable(bind_archive):
            bind_archive(self._memory_history_events)
        self._l1.get_actor_scene_knowledge_store().bind_persistence(self._session_store)
        self._session_migrated = self._session_store.initialize_recovery(
            import_legacy=self._import_legacy_graph_continuity,
            project_event=self._update_memory_scene_knowledge_unchecked,
        )
        if (self._continuity_store is not None
                and not getattr(self._continuity_store, '_require_complete_snapshot', False)
                and hasattr(self._continuity_store, 'bind_snapshot_reader')):
            self._continuity_store.bind_snapshot_reader(self._export_continuity_snapshot)

    def _memory_history_events(self, actor_id: str, *, event_types: tuple[str, ...] | None = None):
        # 固定原读取的历史前缀；类型化投影过滤事件，完整归档保持连续全量。
        through_index = self._session_store.event_count(actor_id)
        after_index = 0
        while after_index < through_index:
            page = self._session_store.read_events_page(
                actor_id, after_index=after_index, through_index=through_index,
                event_types=event_types, limit=128,
            )
            if not page:
                if event_types is None:
                    raise ValueError("character_session_event_index_mismatch")
                break
            next_index = after_index
            for event in page:
                index = event.get("event_index")
                if (type(index) is not int or not next_index < index <= through_index
                        or event.get("actor_id") != actor_id
                        or (event_types is None and index != next_index + 1)
                        or (event_types is not None and event.get("event_type") not in event_types)):
                    raise ValueError("character_session_event_index_mismatch")
                next_index = index
            yield from page
            after_index = next_index
            # 下一页查询前释放上页，避免两个大正文页同时存活。
            del page

    def _working_memory_events(self, actor_id: str, max_entries: int | None = None):
        through_index = self._session_store.event_count(actor_id)
        event_types = tuple(sorted(CharacterWorkingMemory.RELEVANT_EVENT_TYPES))
        if max_entries is not None:
            yield from self._session_store.read_recent_events_page(
                actor_id,
                through_index=through_index,
                event_types=event_types,
                limit=max_entries * len(event_types),
            )
            return
        after_index = 0
        while after_index < through_index:
            page = self._session_store.read_events_page(
                actor_id, after_index=after_index, through_index=through_index,
                event_types=event_types, limit=128,
            )
            if not page:
                break
            yield from page
            after_index = page[-1]["event_index"]

    def _append_session_event(self, actor_id: str, event_type: str, producer_ts: int,
                              payload: dict[str, object], expected_revision: int | None = None) -> dict[str, object]:
        # 失败投影须先完成，保证正常恢复的未应用后缀至多一条。
        self._finish_session_projections(actor_id)
        event = self._session_store.append_event(actor_id=actor_id, event_type=event_type,
            producer_ts=producer_ts, payload=payload, expected_revision=expected_revision)
        state = self._session_store.read_runtime_state(actor_id)
        if event_type == 'character_simulation_seed_event':
            self._install_recovery_state(actor_id)
        elif event_type == 'dynamic_state_event':
            self._dynamic_state_store.write(actor_id, state['dynamic_state'])
            self._runtime_field_versions.setdefault(actor_id, {})['dynamic_state'] = state['field_versions']['dynamic_state']
        elif event_type in {'character_supervision_authorization', 'character_supervision_cleared'}:
            model = CharacterSupervisionState.model_validate(state['supervision_state'])
            self._supervision_states[actor_id] = model
            if self.supports_actor(actor_id):
                self._background_modes[actor_id] = model.active_constraints.background_mode
            self._runtime_field_versions.setdefault(actor_id, {})['supervision_state'] = state['field_versions']['supervision_state']
        elif event_type == 'goal_state_event':
            self._goal_state_store.write(actor_id, state['goal_history'][-1])
        self._project_session_event(event)
        return event

    def _finish_session_projections(self, actor_id: str, *, migration: bool = False) -> None:
        cursors = [self._session_store.projection_cursor(actor_id, kind) for kind in ('memory','ask')]
        head = self._session_store.event_count(actor_id)
        cursor = min(cursors)
        if any(value < 0 or value > head for value in cursors):
            raise ValueError('character_session_projection_rebuild_required')
        if not migration and head - cursor > 1:
            # 只有原子阶段回执能证明这个多事件后缀；仍拒绝任意历史重建。
            for event in self._session_store.read_cognition_stage_suffix(actor_id, after_index=cursor, through_index=head):
                self._project_session_event(event)
            return
        while cursor < head:
            events = self._session_store.read_events_page(actor_id, after_index=cursor, through_index=head, limit=128 if migration else 1)
            if not events:
                raise ValueError('character_session_projection_gap')
            for event in events:
                self._project_session_event(event)
                cursor = int(event['event_index'])

    def _project_session_event(self, event: dict[str, object]) -> None:
        actor_id, index = str(event['actor_id']), int(event['event_index'])
        if self._session_store.projection_cursor(actor_id, 'memory') < index:
            self._memory_store.write_event(event)
            self._session_store.set_projection_cursor(actor_id, 'memory', index)
        self._update_memory_scene_knowledge(event)

    def _import_legacy_graph_continuity(self) -> dict[str, dict[str, object]]:
        if self._continuity_store is None:
            return {}
        for actor_id in sorted(self._supported_actor_ids | self._continuity_actor_ids):
            checkpoint = dict(self._continuity_store.read_snapshot(actor_id) or {})
            current = dict(self._continuity_store.read_current_state(actor_id) or {})
            timeline, extra = self._session_store.merge_legacy_continuity(actor_id, checkpoint, current)
            if timeline is not None:
                self._session_store.import_timeline(actor_id, timeline)
            if extra:
                self._legacy_runtime_extras[actor_id] = extra
        return self._legacy_runtime_extras

    def _persist_graph_continuity(self, *, actor_id: str, producer_ts: int,
                                  force_checkpoint: bool = False) -> None:
        with self._continuity_flush_locks.setdefault(actor_id, RLock()):
            self._persist_graph_continuity_locked(
                actor_id=actor_id,
                producer_ts=producer_ts,
                force_checkpoint=force_checkpoint,
            )

    def _persist_graph_continuity_locked(self, *, actor_id: str, producer_ts: int,
                                         force_checkpoint: bool = False) -> None:
        count = self._session_timeline_event_count(actor_id)
        if not count:
            return
        self._finish_session_projections(actor_id, migration=force_checkpoint)
        snapshot = {'continuity_state': self.get_runtime_continuity_state(actor_id),
                    'last_cognition_tick': self._last_cognition_tick_ms.get(actor_id),
                    'dynamic_state': self._dynamic_state_store.read_record(actor_id).storage_dump()}
        # 弱监管也可能由 Siming 更新而没有独立 authorization event。
        if actor_id in self._supervision_states:
            snapshot['supervision_state'] = self._supervision_states[actor_id].model_dump(mode='json')
        self._session_store.save_runtime_state(actor_id, expected_head=count, snapshot=snapshot,
            field_versions=self._runtime_field_versions.get(actor_id, {}))
        state = self._session_store.read_runtime_state(actor_id)
        if self._continuity_store is not None:
            if force_checkpoint or (
                isinstance(self._continuity_store, CharacterGraphContinuityStore)
                and getattr(self._session_store, "_connection", None) is None
            ):
                checkpoint = self._export_continuity_snapshot(actor_id)
                if checkpoint is not None:
                    checkpoint.update({
                        "schema_version": 2,
                        "session_timeline_checkpoint_index": count,
                        "graph_source_event_ref": str(state['event_id']),
                        "active_turns": self._active_turns_snapshot(actor_id),
                        "pending_execution": self._pending_execution_snapshot(actor_id),
                        "policy_state": {
                            "policy_revision": "policy:character-runtime:v1",
                            "execution_blocked": actor_id in self._recovery_blocked_actor_ids,
                            "behavior_policies": self._behavior_policy_store.continuity_snapshot(actor_id),
                        },
                        "last_committed_turn_id": self._last_committed_turn_id(actor_id),
                    })
                    checkpoint["snapshot_digest"] = self._continuity_snapshot_digest(checkpoint)
                    self._continuity_store.write_snapshot(
                        actor_id=actor_id, producer_ts=producer_ts,
                        source_event_ref=str(state['event_id']), snapshot=checkpoint,
                    )
            self._continuity_store.write_current_state(actor_id=actor_id, producer_ts=producer_ts,
                source_event_ref=str(state['event_id']), snapshot=state)

    def _export_continuity_snapshot(self, actor_id: str) -> dict[str, object] | None:
        state = self._session_store.read_runtime_state(actor_id)
        if state is None:
            return None
        return {
            'working_memory': self.get_working_memory_state(actor_id),
            'dynamic_state': state.get('dynamic_state', {}),
            'need_tension_state': state.get('need_tension_state', {}),
            'supervision_state': state.get('supervision_state', {}),
            'goal_state': state.get('goal_history', [{}])[-1],
            'goal_state_history': state.get('goal_history', []),
            'session_timeline': self.get_session_timeline(actor_id),
            'continuity_state': state.get('continuity_state', {}),
            'continuity_revisions': state.get('continuity_revision', 0),
            'continuity_receipts': self._session_store.list_receipts(actor_id, 'continuity'),
            'materialization_receipts': self._session_store.list_receipts(actor_id, 'materialization'),
            'pending_seed_candidates': {value['candidate_id']: value for value in self._session_store.list_candidates(actor_id)},
            'seed_projection': self.get_seed_projection(actor_id),
            'shared_module_state': deepcopy(state.get('shared_module_state', {})),
            'checkpoint_event_index': state['event_index'],
            CharacterGraphContinuityStore.SOURCE_EVENT_REF_FIELD: state['event_id'],
        }

    def _active_turns_snapshot(self, actor_id: str) -> dict[str, dict[str, object]]:
        contexts: dict[str, CharacterTurnContext] = {}
        for entry in self._session_timeline_after(actor_id, 0):
            payload = entry.get("payload")
            if not isinstance(payload, dict):
                continue
            if entry.get("event_type") == "character_turn_context_created":
                raw_context = payload.get("context")
                if not isinstance(raw_context, dict):
                    continue
                try:
                    context = CharacterTurnContext.model_validate(raw_context)
                except ValueError:
                    continue
                if context.actor_id == actor_id:
                    contexts[context.turn_id] = context
                continue
            if entry.get("event_type") == "character_turn_lifecycle_transition":
                turn_id = payload.get("turn_id")
                raw_transition = payload.get("transition")
                context = contexts.get(turn_id) if isinstance(turn_id, str) else None
                if context is None or not isinstance(raw_transition, dict):
                    raise ValueError("character_turn_transition_invalid")
                try:
                    context = context.transition(
                        str(raw_transition["to_lifecycle"]),
                        transition_ref=str(raw_transition["transition_ref"]),
                        idempotency_key=str(raw_transition["idempotency_key"]),
                        producer_ts=int(raw_transition["producer_ts"]),
                        payload=self._snapshot_json_data(raw_transition.get("payload", {})),
                    )
                except (KeyError, TypeError, ValueError) as exc:
                    raise ValueError("character_turn_transition_invalid") from exc
                contexts[context.turn_id] = context
                continue
            if entry.get("event_type") != "character_turn_stage_recorded":
                continue
            turn_id = payload.get("turn_id")
            raw_stage = payload.get("stage_event")
            context = contexts.get(turn_id) if isinstance(turn_id, str) else None
            if context is None or not isinstance(raw_stage, dict):
                continue
            try:
                stage_event = context.stage_events.get(str(raw_stage.get("stage", "")))
                if stage_event is not None:
                    continue
                from app.models.behavior_turn import CharacterTurnStageEvent

                parsed = CharacterTurnStageEvent.model_validate(raw_stage)
                context, rebuilt = context.stage_event(
                    parsed.stage,
                    stage_ref=parsed.stage_ref,
                    idempotency_key=parsed.idempotency_key,
                    producer_ts=parsed.producer_ts,
                    outcome=parsed.outcome,
                    payload=self._snapshot_json_data(parsed.model_dump(warnings=False))["payload"],
                )
                rebuilt_payload = self._snapshot_json_data(
                    rebuilt.model_dump(warnings=False)
                )
                if rebuilt_payload != raw_stage:
                    continue
                contexts[context.turn_id] = context
            except (ValueError, TypeError):
                continue
        restored = self._restored_active_turns.get(actor_id, {})
        for turn_id, raw_context in restored.items():
            if turn_id not in contexts:
                try:
                    contexts[turn_id] = CharacterTurnContext.model_validate(raw_context)
                except ValueError:
                    continue
        return {
            turn_id: self._snapshot_json_data(
                context.model_dump(warnings=False)
            )
            for turn_id, context in contexts.items()
            if context.lifecycle not in {"committed", "rejected", "abandoned", "failed"}
        }

    def _pending_execution_snapshot(self, actor_id: str) -> dict[str, dict[str, object]]:
        pending: dict[str, dict[str, object]] = {}
        for turn_id, raw_context in self._active_turns_snapshot(actor_id).items():
            context = CharacterTurnContext.model_validate(raw_context)
            execution = context.stage_events.get("execution")
            if context.lifecycle != "awaiting_settlement" or execution is None:
                continue
            raw_execution = self._snapshot_json_data(
                execution.model_dump(warnings=False)
            )
            payload = raw_execution["payload"]
            expected_revision = payload.get("expected_revision", context.snapshot_revision)
            if not isinstance(expected_revision, int) or isinstance(expected_revision, bool):
                expected_revision = context.snapshot_revision
            pending[turn_id] = {
                "turn_id": turn_id,
                "authority_request_ref": payload.get("authority_request_ref", ""),
                "expected_revision": expected_revision,
                "idempotency_key": execution.idempotency_key,
                "receipt_ref": None,
            }
        return pending

    def _active_execution_revision(self, actor_id: str) -> str | None:
        pending = self._pending_execution_snapshot(actor_id)
        if not pending:
            return None
        encoded = json.dumps(pending, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return "sha256:" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    def _last_committed_turn_id(self, actor_id: str) -> str | None:
        if actor_id in self._last_committed_turn_ids:
            return self._last_committed_turn_ids[actor_id]
        committed = [
            turn_id
            for turn_id, context in self._active_turns_snapshot(actor_id).items()
            if context.get("lifecycle") == "committed"
        ]
        return max(committed) if committed else None

    @staticmethod
    def _snapshot_json_data(value: object) -> object:
        if isinstance(value, Mapping):
            return {
                str(key): CharacterAgentRuntime._snapshot_json_data(nested)
                for key, nested in value.items()
            }
        if isinstance(value, (list, tuple)):
            return [CharacterAgentRuntime._snapshot_json_data(nested) for nested in value]
        if hasattr(value, "model_dump"):
            return CharacterAgentRuntime._snapshot_json_data(
                value.model_dump(warnings=False)
            )
        return value

    @staticmethod
    def _continuity_snapshot_digest(snapshot: dict[str, object]) -> str:
        canonical = {
            key: value for key, value in snapshot.items()
            if key not in {"snapshot_digest", CharacterGraphContinuityStore.SOURCE_EVENT_REF_FIELD}
        }
        return "sha256:" + hashlib.sha256(
            json.dumps(
                canonical,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                default=str,
            ).encode("utf-8")
        ).hexdigest()

    def _observatory_context(self, actor_id: str) -> dict[str, str]:
        return self._observatory_actor_context.setdefault(
            actor_id,
            {
                "interpretation_summary": "",
                "decision_summary": "",
                "execution_summary": "",
                "latest_outcome_summary": "",
                "latest_siming_summary": "",
            },
        )

    def _set_observatory_context(self, actor_id: str, key: str, value: str) -> None:
        self._observatory_context(actor_id)[key] = value

    def _queue_observatory_stage_event(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        stage: str,
        summary: str,
        focus_target: str,
        intent_label: str,
        participants: list[str],
        detail: dict[str, object],
    ) -> None:
        event = self._observatory_projection.project_stage_event(
            actor_id=actor_id,
            producer_ts=producer_ts,
            stage=stage,
            summary=summary,
            focus_target=focus_target,
            intent_label=intent_label,
            participants=participants,
            detail=detail,
        )
        self._pending_observatory_messages.append(
            {
                "message_type": "character_agent_debug_event",
                "payload": event.model_dump(exclude_none=True),
            }
        )

    def _queue_observatory_snapshot(
        self,
        *,
        actor_id: str,
        producer_ts: int,
        snapshot: CharacterPrivateWorldSnapshot,
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None = None,
    ) -> None:
        self._refresh_scheduling_round(producer_ts)
        context = self._observatory_context(actor_id)
        self._queue_scheduling_round_event_if_needed(actor_id=actor_id, snapshot=snapshot, producer_ts=producer_ts)
        scheduling_evidence = self._scheduling_evidence(actor_id)
        if scheduling_evidence["actor_selected"]:
            self._queue_observatory_stage_event(
                actor_id=actor_id,
                producer_ts=producer_ts,
                stage="scheduling_state",
                summary="actor selected for active runtime set",
                focus_target=self._snapshot_focus_target(snapshot),
                intent_label="degraded_population" if scheduling_evidence["degraded_population"] else "steady_population",
                participants=self._participants_for_actor(actor_id, self._snapshot_focus_target(snapshot)),
                detail=scheduling_evidence,
            )
        state = self._observatory_projection.project_snapshot(
            actor_id=actor_id,
            producer_ts=producer_ts,
            snapshot=snapshot,
            memory_bundle=memory_bundle,
            memory_summary=self._memory_store.debug_memory_summary(actor_id) if memory_bundle is None else None,
            interpretation_summary=context.get("interpretation_summary", ""),
            decision_summary=context.get("decision_summary", ""),
            execution_summary=context.get("execution_summary", ""),
            latest_outcome_summary=context.get("latest_outcome_summary", ""),
            latest_siming_summary=context.get("latest_siming_summary", ""),
            cadence_summary=self._observatory_cadence_summary(),
            continuity_summary=self._observatory_continuity_summary(actor_id),
            scheduling_summary=self._observatory_scheduling_summary(),
            dynamic_state_summary=self._observatory_dynamic_state_summary(actor_id),
            dynamic_state=self.get_dynamic_state_record(actor_id),
            goal_state=self._latest_goal_state_payload(actor_id),
        )
        self._pending_observatory_messages.append(
            {
                "message_type": "character_agent_debug_snapshot",
                "payload": state.model_dump(exclude_none=True),
            }
        )

    def _queue_scheduling_round_event_if_needed(
        self,
        *,
        actor_id: str,
        snapshot: CharacterPrivateWorldSnapshot,
        producer_ts: int,
    ) -> None:
        scheduling_state = self.get_runtime_scheduling_state()
        round_id = int(scheduling_state.get("round_id", 0) or 0)
        if round_id <= 0 or round_id == self._last_emitted_scheduling_round_id:
            return
        active_actor_ids = list(scheduling_state.get("active_actor_ids", []))
        if not active_actor_ids:
            return
        lead_actor_id = str(scheduling_state.get("lead_actor_id", "") or actor_id)
        self._queue_observatory_stage_event(
            actor_id=lead_actor_id,
            producer_ts=producer_ts,
            stage="scheduling_round_state",
            summary=str(scheduling_state.get("round_summary", "") or ""),
            focus_target=self._snapshot_focus_target(snapshot),
            intent_label="degraded_population" if bool(scheduling_state.get("degraded_population", False)) else "steady_population",
            participants=active_actor_ids,
            detail=scheduling_state,
        )
        self._last_emitted_scheduling_round_id = round_id

    def _snapshot_focus_target(self, snapshot: CharacterPrivateWorldSnapshot) -> str:
        if snapshot.current_attention_targets:
            return str(snapshot.current_attention_targets[0])
        if snapshot.attention_targets:
            return str(snapshot.attention_targets[0])
        return ""

    def _participants_for_actor(self, actor_id: str, target_ref: str) -> list[str]:
        participants = [actor_id]
        if target_ref != "":
            participants.append(target_ref)
        return participants

    def _get_snapshot_for_observatory(self, actor_id: str, producer_ts: int) -> CharacterPrivateWorldSnapshot:
        snapshot = self.get_private_snapshot(actor_id)
        if snapshot is not None:
            return snapshot
        return CharacterPrivateWorldSnapshot(
            actor_id=actor_id,
            room_id="room_demo",
            scene_id="scene_demo",
            zone_id="zone_focus",
            producer_ts=producer_ts,
            updated_at=producer_ts,
        )

    def _observatory_dynamic_state_summary(self, actor_id: str) -> str:
        dynamic_state = self.get_dynamic_state(actor_id)
        if not isinstance(dynamic_state, dict) or not dynamic_state:
            return ""
        ordered_keys = [
            "vigilance_level",
            "distraction_level",
            "stress_load",
            "social_pressure",
            "masking_pressure",
        ]
        parts: list[str] = []
        for key in ordered_keys:
            if key in dynamic_state:
                parts.append(f"{key}={dynamic_state[key]}")
        for key, value in dynamic_state.items():
            if key in ordered_keys:
                continue
            parts.append(f"{key}={value}")
        return "|".join(parts)

    def _observatory_cadence_summary(self) -> str:
        return (
            f"perception={self._cadence_policy.perception_interval_ms}"
            f"|cognition={self._cadence_policy.cognition_interval_ms}"
            f"|degraded={self._cadence_policy.degraded_mode}"
        )

    def _observatory_continuity_summary(self, actor_id: str) -> str:
        continuity = self._continuity_state_for(actor_id)
        return (
            f"contact={continuity.ongoing_contact_target}"
            f"|interrupted={continuity.interrupted_action}"
            f"|transition={continuity.last_transition_kind}"
        )

    def _observatory_scheduling_summary(self) -> str:
        scheduling_evidence = self._scheduling_evidence("")
        return (
            f"population={scheduling_evidence['actor_population']}"
            f"|limit={scheduling_evidence['active_limit']}"
            f"|degraded={scheduling_evidence['degraded_population']}"
            f"|active={','.join(scheduling_evidence['active_actor_ids'])}"
        )

    def _latest_goal_state_payload(self, actor_id: str) -> dict[str, object]:
        record = self.get_goal_state_record(actor_id)
        if record is not None:
            return record.model_dump()
        entry = self._session_store.last_event(actor_id, event_type="goal_state_event")
        if entry is not None:
            payload = entry.get("payload", {})
            if isinstance(payload, dict):
                return dict(payload)
        return {}

    def _plan_cognition_cadence(self, actor_id: str, producer_ts: int, *, wake_up: bool = False) -> dict:
        previous = self._last_cognition_tick_ms.get(actor_id)
        deferred = (self._cadence_policy.degraded_mode and previous is not None
            and producer_ts - previous < self._cadence_policy.cognition_interval_ms and not wake_up)
        return dict(deferred=deferred, last_tick=previous if deferred else producer_ts)

    def _should_defer_cognition(self, actor_id: str, producer_ts: int) -> bool:
        planned = self._plan_cognition_cadence(actor_id, producer_ts)
        if planned['last_tick'] is not None:
            self._last_cognition_tick_ms[actor_id] = planned['last_tick']
        return planned['deferred']

    def _should_defer_perception(self, actor_id: str, producer_ts: int) -> bool:
        if not self._cadence_policy.degraded_mode:
            self._last_perception_tick_ms[actor_id] = producer_ts
            return False
        previous_tick = self._last_perception_tick_ms.get(actor_id)
        if previous_tick is None:
            self._last_perception_tick_ms[actor_id] = producer_ts
            return False
        if producer_ts - previous_tick < self._cadence_policy.perception_interval_ms:
            return True
        self._last_perception_tick_ms[actor_id] = producer_ts
        return False

    def _should_defer_social_request(
        self,
        actor_id: str,
        request_type: str,
        target_actor_id: str,
        producer_ts: int,
    ) -> bool:
        return self._defer_social_request(self._last_social_request_tick_ms, actor_id, request_type, target_actor_id, producer_ts)

    def _defer_social_request(self, ticks, actor_id, request_type, target_actor_id, producer_ts):
        if not self._cadence_policy.degraded_mode:
            if request_type in {"approach", "follow_target", "seek_private_distance", "withdraw", "break_contact"} and target_actor_id != "":
                ticks[(actor_id, request_type, target_actor_id)] = producer_ts
            return False
        if request_type not in {"approach", "follow_target", "seek_private_distance", "withdraw", "break_contact"}:
            return False
        if target_actor_id == "":
            return False
        key = (actor_id, request_type, target_actor_id)
        previous_tick = ticks.get(key)
        if previous_tick is None:
            ticks[key] = producer_ts
            return False
        if producer_ts - previous_tick < self._cadence_policy.cognition_interval_ms:
            return True
        ticks[key] = producer_ts
        return False

    def _is_wake_up_input(self, payload: dict[str, object]) -> bool:
        salience_boost = payload.get("salience_boost")
        if not isinstance(salience_boost, int | float):
            return False
        return float(salience_boost) >= 0.9

    def _runtime_wake_up_candidates(self) -> list[RuntimeWakeUpCandidate]:
        candidates: list[RuntimeWakeUpCandidate] = []
        for actor_id in sorted(self._supported_actor_ids):
            continuity = self._continuity_state.get(actor_id)
            signal = self._wake_up_signals.get(actor_id, {})
            candidates.append(
                RuntimeWakeUpCandidate(
                    actor_id=actor_id,
                    wake_up_requested=bool(signal.get("wake_up_requested", False)),
                    continuity_priority=self._continuity_priority(continuity),
                    salience=float(signal.get("salience", 0.0) or 0.0),
                    last_active_ts=self._last_activity_ts(actor_id, continuity, signal),
                )
            )
        return candidates

    def _scheduling_evidence(self, actor_id: str) -> dict[str, object]:
        actor_population = len(self._supported_actor_ids)
        degraded_population = actor_population >= self._population_policy.degraded_population_threshold
        active_limit = (
            self._population_policy.wake_up_batch_size
            if degraded_population
            else self._population_policy.max_active_actors_per_tick
        )
        candidates = self._runtime_wake_up_candidates()
        active_actor_ids = select_schedulable_actor_ids(
            candidates=candidates,
            policy=self._population_policy,
            actor_population=actor_population,
        )
        candidate = next((item for item in candidates if item.actor_id == actor_id), None)
        selection_reason_tags = (
            self._scheduling_reason_tags(candidate=candidate, active_actor_ids=active_actor_ids)
            if candidate is not None
            else []
        )
        return {
            "round_id": self._scheduling_round_id,
            "round_started_at": self._scheduling_round_started_at,
            "actor_population": actor_population,
            "active_limit": active_limit,
            "degraded_population": degraded_population,
            "active_actor_ids": active_actor_ids,
            "actor_selected": actor_id in active_actor_ids if actor_id != "" else False,
            "wake_up_requested": candidate.wake_up_requested if candidate is not None else False,
            "continuity_priority": candidate.continuity_priority if candidate is not None else 0,
            "salience": candidate.salience if candidate is not None else 0.0,
            "last_active_ts": candidate.last_active_ts if candidate is not None else 0,
            "selection_reason_tags": selection_reason_tags,
        }

    def _refresh_scheduling_round(self, producer_ts: int) -> None:
        if producer_ts <= 0:
            return
        if producer_ts == self._last_scheduling_tick_ts:
            return
        self._scheduling_round_id += 1
        self._scheduling_round_started_at = producer_ts
        self._last_scheduling_tick_ts = producer_ts

    def _scheduling_reason_tags(
        self,
        *,
        candidate: RuntimeWakeUpCandidate | None,
        active_actor_ids: list[str],
    ) -> list[str]:
        if candidate is None or candidate.actor_id not in active_actor_ids:
            return []
        tags: list[str] = []
        if candidate.continuity_priority >= 3:
            tags.append("continuity_recovery")
        elif candidate.continuity_priority > 0:
            tags.append("continuity_priority")
        if candidate.wake_up_requested:
            tags.append("wake_up_signal")
        if candidate.salience > 0.0:
            tags.append("salience_priority")
        return tags

    def _round_reason_tags(
        self,
        *,
        active_actor_ids: list[str],
        active_actor_reason_map: dict[str, list[str]],
    ) -> list[str]:
        ordered: list[str] = []
        for actor_id in active_actor_ids:
            for tag in active_actor_reason_map[actor_id]:
                if tag not in ordered:
                    ordered.append(tag)
        return ordered

    def _round_summary(
        self,
        *,
        round_id: int,
        active_actor_ids: list[str],
        round_reason_tags: list[str],
    ) -> str:
        if not active_actor_ids:
            return f"round {round_id} selects nobody"
        actor_list = ", ".join(active_actor_ids)
        reason_list = ", ".join(round_reason_tags) if round_reason_tags else "baseline_priority"
        return f"round {round_id} selects {actor_list} because {reason_list}"

    def _continuity_priority(self, continuity: RuntimeContinuityState | None) -> int:
        if continuity is None:
            return 0
        if continuity.last_transition_kind == "recovering":
            return 3
        if continuity.last_transition_kind == "execution_requested":
            return 2
        if continuity.last_transition_kind in {"accepted", "applied"}:
            return 1
        return 0

    def _last_activity_ts(
        self,
        actor_id: str,
        continuity: RuntimeContinuityState | None,
        signal: dict[str, object],
    ) -> int:
        timestamps = [
            int(self._last_cognition_tick_ms.get(actor_id, 0) or 0),
            int(self._last_perception_tick_ms.get(actor_id, 0) or 0),
            int(signal.get("producer_ts", 0) or 0),
        ]
        if continuity is not None and continuity.interrupted_action != "" and continuity.ongoing_contact_target != "":
            timestamps.append(
                int(
                    self._last_social_request_tick_ms.get(
                        (actor_id, continuity.interrupted_action, continuity.ongoing_contact_target),
                        0,
                    )
                    or 0
                )
            )
        return max(timestamps)

    def _decision_goal_frame(self, decision: CharacterIntentDecision) -> CharacterActiveGoalFrame:
        return CharacterActiveGoalFrame(
            primary_goal=decision.primary_goal,
            long_term_goal=decision.long_term_goal,
            mid_term_strategy=decision.mid_term_strategy,
            immediate_goal=decision.immediate_goal,
            supporting_goals=list(decision.supporting_goals),
            blockers=list(decision.blockers),
            goal_sources=list(decision.goal_sources),
            urgency=decision.urgency,
        )
