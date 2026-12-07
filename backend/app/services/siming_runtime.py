import os
import hashlib
import logging
import time
from collections.abc import Callable
from uuid import uuid4
from dataclasses import asdict
from collections import OrderedDict
from app.services.siming_continuation import (SimingAcceptedPlan, SimingStageEffects, SimingCompletionValidation, SimingTurnFrame, SimingAdvance, PreparedSimingJob, SimingProviderRequest, SimingProviderCompletion, run_siming_provider, digest, json_bytes)
from app.services.siming_heavenly_runtime_support import PreparedHeavenlyDecision
from threading import RLock, get_ident

from app.models.authority_event import AuthorityEvent, AuthorityEventRouting, AuthorityEventSource
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import AtomicEventBatch, GameplayEvent, IdempotencyRecord
from app.models.feasibility_response import FeasibilityResponse
from app.models.constraint_probe import ConstraintStateResult as ProbeConstraintStateResult
from app.services.siming_proposal_tracker import SimingProposalTracker
from pydantic import ValidationError
from app.models.siming_event import (
    FairnessStateSnapshot,
    InterventionCandidate,
    SimingAuditRecord,
    SimingInput,
    SimingOutput,
    SimingTickResult,
)
from app.services.authority_event_bus import AuthorityRecoveryLedger
from app.models.siming_narrative import NarrativeCoreResult
from app.contracts.owner_fact_query import OwnerFactQuery
from app.models.siming_runtime_state import (
    ProjectionRunSnapshot,
    StateTreeSnapshot,
    StorylineStateSnapshot,
)
from app.services.siming_fact_core import SimingFactCore
from app.services.siming_knowledge_graph import SimingKnowledgeGraph
from app.services.siming_balance import SimingBalanceSystem
from app.services.siming_conflict_generator import SimingConflictGenerator
from app.services.story_opportunity_graph import StoryOpportunity, StoryOpportunityGraph
from app.services.narrative_balance_checker import NarrativeBalanceChecker
from app.services.conflict_generator import ConflictGenerator
from app.services.json_conflict_store import JsonConflictStore
from app.services.siming_fairness_audit import SimingFairnessAuditEngine
from app.services.siming_feature_registry import SimingFeatureRegistry
from app.services.siming_feasibility import SimingExecutionFeasibility
from app.services.siming_intervention_guardrails import (
    GuardrailResult,
    SimingInterventionGuardrails,
)
from app.services.siming_llm_provider import (
    DisabledSimingLlmCandidateProvider,
    SimingLlmCandidateProvider,
)
from app.services.siming_narrative_core import SimingNarrativeCore
from app.services.siming_observe import SimingObservePipeline
from app.services.siming_policy import SimingInterventionPolicy
from app.services.mental_catalyst_processor import MentalCatalystProcessor
from app.services.siming_health_monitor import SimingHealthMonitor
from app.services.target_registry import TargetRegistry, TargetType
from app.services.policy_gate import PolicyGate
from app.services.policy_gate_presets import register_core_schemas
from app.services.siming_projection import (
    GroupSimulationBridgePort,
    StorylineProjectionPort,
    StubGroupSimulationBridge,
    StubStorylineProjection,
)
from app.services.rule_based_storyline_projection import RuleBasedStorylineProjection
from app.services.siming_quality_monitor import (
    QualityMonitorResult,
    SimingQualityMonitor,
)
from app.services.siming_read_model import (
    SimingReadModelBuilder,
    perception_identity_from_bundle,
)
from app.services.siming_state_tree import InMemorySimingStateTree
from app.services.siming_global_situation import SimingGlobalSituationLayer
from app.services.siming_consistency import SimingConsistencyValidator, SimingConsistencyError
from app.services.siming_data_layer import SimingDataLayer
from app.models.state_tree_checkpoint import StateTreeCheckpoint
from app.services.siming_storyline import (
    InMemoryNarrativeObligationLedger,
    InMemoryStorylineState,
)
from app.services.siming_debug_projection import SimingDebugProjection
from app.world_runtime.intelligence_upgrade import CanonicalPerceptBundle
from app.services.siming_heavenly_runtime_support import SimingHeavenlyRuntimeSupport
from app.models.siming_resource_capability import StagingRequest
from app.services.siming_story_projection import SimingStoryProjection
from app.services.behavior_turn_recorder import BehaviorTurnRecorder
from app.models.behavior_turn import BehaviorTurnRecordRequest, BehaviorTurnStageRecord
from app.models.siming_heavenly_graph import GraphProvenance, GraphRevisionVector, HeavenlyGraphScope
from app.population_continuity.siming_contracts import (
    PopulationCadenceInput,
    PopulationOwnerReceipt,
    PopulationReadSet,
)
from app.population_continuity.decision_surface import (
    PopulationCapabilityCatalog,
    PopulationCapabilityDescriptor,
    PopulationDecisionPolicy,
)
from app.services.siming_population_capability import PopulationSimulationCapability, ReadSetBuilder, default_population_read_set_builder
from app.population_continuity.prepared_frame import discard_frame_for_changed_parser


logger = logging.getLogger(__name__)


def _behavior_correlation_key(correlation_id: str) -> bytes:
    encoded = str.encode(correlation_id, 'utf-8', 'surrogatepass')
    prefix = b'population-runtime:cadence:'
    # 两种标记保证压缩前缀、普通 ID 与包含 NUL 的 ID 不会互相碰撞。
    return b'\x00' + encoded[len(prefix):] if encoded.startswith(prefix) else b'\x01' + encoded


def _behavior_correlation_parts(key: bytes) -> tuple[tuple[bytes, bytes], int] | None:
    prefix, separator, number = key.rpartition(b':')
    suffix = b''
    if not number.isdigit():
        suffix = separator + number
        prefix, separator, number = prefix.rpartition(b':')
    if not separator or not number.isdigit() or (len(number) > 1 and number.startswith(b'0')):
        return None
    try:
        tick = int(number)
    except ValueError:
        # 超过解释器十进制转换上限的合法 ID 仍按原字节保存。
        return None
    return (prefix + separator, suffix), tick


class SimingRuntime:
    _POPULATION_GENERIC_SELECTOR = "selector:generic:population:v1"
    _POPULATION_FIXTURE_SELECTOR = "selector:cohort-bakery:v1"

    def __init__(
        self,
        *,
        feature_registry: SimingFeatureRegistry | None = None,
        llm_provider: SimingLlmCandidateProvider | None = None,
        policy: SimingInterventionPolicy | None = None,
        policy_gate: PolicyGate | None = None,
        target_registry: TargetRegistry | None = None,
        feasibility: SimingExecutionFeasibility | None = None,
        observe_pipeline: SimingObservePipeline | None = None,
        fact_core: SimingFactCore | None = None,
        state_tree: InMemorySimingStateTree | None = None,
        owner_fact_query: OwnerFactQuery | None = None,
        fairness_audit: SimingFairnessAuditEngine | None = None,
        narrative_core: SimingNarrativeCore | None = None,
        quality_monitor: SimingQualityMonitor | None = None,
        intervention_guardrails: SimingInterventionGuardrails | None = None,
        storyline_state: InMemoryStorylineState | None = None,
        obligation_ledger: InMemoryNarrativeObligationLedger | None = None,
        storyline_projection: StorylineProjectionPort | None = None,
        group_bridge: GroupSimulationBridgePort | None = None,
        world_runtime=None,
        read_model_builder: SimingReadModelBuilder | None = None,
        heavenly_support: SimingHeavenlyRuntimeSupport | None = None,
        behavior_turn_recorder: BehaviorTurnRecorder | None = None,
        behavior_turn_scope_resolver: object | None = None,
        population_capability: PopulationSimulationCapability | None = None,
        population_read_set_builder: ReadSetBuilder | None = None,
        population_model_observer=None,
        actor_pin_reader=None,
        source_pin_reader=None,
        actor_roster_resolver=None,
        knowledge_graph: SimingKnowledgeGraph | None = None,
        balance_system: SimingBalanceSystem | None = None,
        conflict_generator: SimingConflictGenerator | None = None,
        narrative_conflict_generator: ConflictGenerator | None = None,
        opportunity_graph: StoryOpportunityGraph | None = None,
        balance_checker: NarrativeBalanceChecker | None = None,
        event_store=None,
        conflict_store: JsonConflictStore | None = None,
        data_layer: SimingDataLayer | None = None,
        health_monitor: SimingHealthMonitor | None = None,
        snapshot_count: Callable[[], int] | None = None,
        grant_count: Callable[[], int] | None = None,
    ) -> None:
        self._policy_gate = policy_gate if policy_gate is not None else PolicyGate()
        register_core_schemas(self._policy_gate)
        self._catalyst_processor = MentalCatalystProcessor()
        self._target_registry = target_registry or TargetRegistry()
        self._feature_registry = feature_registry or SimingFeatureRegistry()
        from app.services.siming_influence_gate import InfluenceGate
        self._influence_gate = InfluenceGate(target_registry=target_registry, data_layer=data_layer)
        self.proposal_tracker = SimingProposalTracker()
        self._environment_constraint_states = OrderedDict()
        self._llm_provider = llm_provider or DisabledSimingLlmCandidateProvider()
        self._policy = policy or SimingInterventionPolicy(
            feature_registry=self._feature_registry
        )
        self._feasibility = feasibility or SimingExecutionFeasibility()
        self._observe_pipeline = observe_pipeline or SimingObservePipeline()
        self._fact_core = fact_core or SimingFactCore()
        self._knowledge_graph = knowledge_graph or SimingKnowledgeGraph()
        self._balance_system = balance_system if balance_system is not None else SimingBalanceSystem(self._knowledge_graph)
        self._conflict_generator = conflict_generator if conflict_generator is not None else SimingConflictGenerator(self._knowledge_graph)
        self._opportunity_graph = opportunity_graph if opportunity_graph is not None else StoryOpportunityGraph()
        self._balance_checker = balance_checker if balance_checker is not None else NarrativeBalanceChecker()
        self._narrative_conflict_generator = narrative_conflict_generator or ConflictGenerator()
        self._event_store = event_store
        self._owner_event_cursors = dict.fromkeys((
            "character.activated", "population.activation.committed", "batch.completed",
            "continuity.merged", "conflict.detected", "gameplay.social.norm_conflict_recorded@1",
            "gameplay.government.inspection_recorded", "gameplay.economy.wage_accrued",
            "gameplay.organization.commerce_commitment_accepted",
        ), 0)
        self.completed_population_batches = 0
        self.completed_population_members = 0
        self._conflict_store = conflict_store
        self._data_layer = data_layer
        self.health_monitor = health_monitor if health_monitor is not None else SimingHealthMonitor()
        self._snapshot_count = snapshot_count
        self._grant_count = grant_count
        self._storyline_history: list[dict[str, object]] = []
        self._recorded_storyline_snapshots: set[str] = set()
        self._state_tree = state_tree or InMemorySimingStateTree(owner_query=owner_fact_query)
        self._global_situation = SimingGlobalSituationLayer(owner_query=owner_fact_query)
        self._consistency_validator = SimingConsistencyValidator()
        self._fairness_audit = fairness_audit or SimingFairnessAuditEngine(
            self._feature_registry
        )
        self._narrative_core = narrative_core or SimingNarrativeCore(owner_query=owner_fact_query)
        self._quality_monitor = quality_monitor or SimingQualityMonitor(
            feature_registry=self._feature_registry
        )
        self._intervention_guardrails = (
            intervention_guardrails or SimingInterventionGuardrails()
        )
        self._storyline_state = storyline_state or InMemoryStorylineState()
        self._obligation_ledger = (
            obligation_ledger or InMemoryNarrativeObligationLedger()
        )
        self._storyline_projection = storyline_projection or RuleBasedStorylineProjection(owner_query=owner_fact_query)
        if storyline_projection is None:
            from app.services.http_storyline_projection_ranker import HttpStorylineProjectionRanker
            from app.services.llm_storyline_projection import LLMStorylineProjection
            from app.services.siming_llm_provider import HttpSimingLlmCandidateProvider, SimingLlmProviderRouter

            providers = (self._llm_provider.providers if isinstance(self._llm_provider, SimingLlmProviderRouter)
                         else [self._llm_provider])
            http_provider = next((provider for provider in providers
                                  if isinstance(provider, HttpSimingLlmCandidateProvider)), None)
            if http_provider is not None:
                self._storyline_projection = LLMStorylineProjection(
                    self._storyline_projection, HttpStorylineProjectionRanker(http_provider),
                )
        if group_bridge is not None:
            self._group_bridge = group_bridge
        elif world_runtime is not None:
            from app.services.population_simulation_bridge import PopulationGroupSimulationBridge
            self._group_bridge = PopulationGroupSimulationBridge(world_runtime)
        else:
            self._group_bridge = StubGroupSimulationBridge()
        self._read_model_builder = read_model_builder or SimingReadModelBuilder()
        self._heavenly_support = heavenly_support
        self._behavior_turn_recorder = behavior_turn_recorder
        self._behavior_turn_scope_resolver = behavior_turn_scope_resolver
        self._heavenly_story_projection = SimingStoryProjection()
        self._observatory_projection = SimingDebugProjection()
        self._pending_observatory_messages: list[dict[str, object]] = []
        self._restored_observatory_message_digests: set[str] = set()
        self._actor_pin_reader = actor_pin_reader
        self._source_pin_reader = source_pin_reader
        self._actor_roster_resolver = actor_roster_resolver
        self._siming_owner_thread = None
        self._siming_generation = uuid4().hex
        self._siming_pending = {}
        self._siming_receipts = OrderedDict()
        self._sync_tick_lock = RLock()
        self._recorded_behavior_turn_correlations: set[bytes | int] = set()
        self._behavior_correlation_prefixes: dict[tuple[bytes, bytes], int] = {}
        self._behavior_turn_lock = RLock()
        self._population_capability = population_capability
        self._population_read_set_builder = population_read_set_builder or default_population_read_set_builder
        self._population_model_observer = population_model_observer

    def get_rule(self, rule_key: str, world_ts: int) -> object:
        try:
            value = self._policy_gate.get_rule(rule_key=rule_key, at_world_ts=world_ts)
        except ValueError:
            logger.warning("rule_not_found key=%s world_ts=%s", rule_key, world_ts)
            raise
        logger.debug("rule_read key=%s world_ts=%s value=%r", rule_key, world_ts, value)
        return value

    def create_environment(self, env_id: str) -> None:
        self._target_registry.register(env_id, TargetType.environment)
        self._influence_gate.attach_target_registry(self._target_registry)

    def destroy_environment(self, env_id: str) -> None:
        self._target_registry.unregister(env_id)

    def attach_world_runtime(self, world_runtime) -> None:
        if world_runtime is None:
            raise ValueError("world_runtime_required")
        from app.services.population_simulation_bridge import PopulationGroupSimulationBridge
        self._group_bridge = PopulationGroupSimulationBridge(world_runtime)

    @property
    def heavenly_support(self) -> SimingHeavenlyRuntimeSupport | None:
        return self._heavenly_support

    @property
    def knowledge_graph(self) -> SimingKnowledgeGraph:
        return self._knowledge_graph

    @property
    def balance_system(self) -> SimingBalanceSystem:
        return self._balance_system

    @property
    def conflict_generator(self) -> SimingConflictGenerator:
        return self._conflict_generator

    def register_opportunity(
        self, opportunity_id: str, obligation_type: str, actor_refs: list[str],
        weight: float, preconditions: list[str] | None = None,
    ) -> None:
        snapshot = self._state_tree.latest_snapshot
        # 首 tick 时 state-tree snapshot 尚未生成，timestamp 从 0 开始计，属初始化语义。
        generated_at = snapshot.sim_tick_ts if snapshot is not None else 0
        opportunity = StoryOpportunity(opportunity_id=opportunity_id, obligation_type=obligation_type,
            actor_refs=actor_refs, preconditions=preconditions or [], weight=weight, generated_at=generated_at)
        self._opportunity_graph.add_opportunity(opportunity)
        logger.info("siming.opportunity_registered opportunity_id=%s type=%s weight=%.2f",
            opportunity_id, obligation_type, weight)

    def select_top_opportunities(
        self, k: int = 5, obligation_type: str | None = None,
    ) -> list[str]:
        opportunities = self._opportunity_graph.query_top_k(k, obligation_type)
        selected_ids = [opportunity.opportunity_id for opportunity in opportunities]
        for opportunity_id in selected_ids:
            self._opportunity_graph.mark_selected(opportunity_id)
        return selected_ids

    def check_narrative_balance(
        self, window_size: int = 10, *, additional_history: list[dict[str, object]] | None = None,
    ):
        history = self._storyline_history if additional_history is None else [*self._storyline_history, *additional_history]
        return self._check_narrative_balance(history, window_size)

    def _check_narrative_balance(self, history: list[dict[str, object]], window_size: int):
        issues = self._balance_checker.check(history, window_size)
        for issue in issues:
            logger.warning("siming.narrative_imbalance issue_type=%s severity=%.2f reason=%s",
                issue.issue_type, issue.severity, issue.reason)
        return issues

    def generate_conflict_if_needed(
        self, actor_ref: str, environment_summary: dict[str, object] | None = None,
        world_ts: int | None = None,
    ) -> dict | None:
        snapshot = self._state_tree.latest_snapshot
        if environment_summary is None:
            environment_summary = snapshot.environment.summary if snapshot is not None else {}
        if world_ts is None:
            # 首 tick 时 state-tree snapshot 尚未生成，timestamp 从 0 开始计，属初始化语义。
            world_ts = snapshot.world_ts if snapshot is not None else 0
        conflict = self._narrative_conflict_generator.generate_conflict(actor_ref, environment_summary, world_ts)
        if conflict is not None:
            logger.info("siming.conflict_generated actor=%s type=%s", actor_ref, conflict["conflict_type"])
            if self._conflict_store is not None:
                self._conflict_store.save(conflict)
        return conflict

    def subscribe_to_owner_events(self, event_types: list[str]) -> None:
        for event_type in event_types:
            self._owner_event_cursors.setdefault(event_type, 0)

    def consume_committed_owner_events(self) -> None:
        if not isinstance(self._event_store, GameplayEventStore):
            return
        high_water = self._event_store.get_last_global_sequence()
        for event_type, cursor in self._owner_event_cursors.items():
            if high_water <= cursor:
                continue
            for event in self._event_store.read_events(event_type=event_type, global_sequence_after=cursor):
                if event.global_sequence > high_water:
                    break
                if event.visibility_policy in {"project", "public"}:
                    self._handle_owner_event(event)
            self._owner_event_cursors[event_type] = high_water

    def _handle_owner_event(self, event: GameplayEvent) -> None:
        if event.event_type == "batch.completed":
            count = event.payload.get("completed_count")
            if type(count) is int and count >= 0:
                self.completed_population_batches += 1
                self.completed_population_members += count
            return
        kind, weight = {
            "character.activated": ("character_activated", 0.5),
            "population.activation.committed": ("character_activated", 0.5),
            "continuity.merged": ("continuity_merged", 0.3),
            "conflict.detected": ("conflict_detected", 0.5),
            "gameplay.social.norm_conflict_recorded@1": ("conflict_detected", 0.5),
        }.get(event.event_type, (event.event_type, 0.3))
        if event.event_type in {
            "gameplay.government.inspection_recorded", "gameplay.economy.wage_accrued",
            "gameplay.organization.commerce_commitment_accepted",
        }:
            if not event.command_id.startswith("merge:"):
                return
            self.completed_population_batches += 1
            self.completed_population_members += 1
            kind = "continuity_merged"
        actor_ref = event.payload.get("actor_ref") or event.payload.get("profile_ref") or event.payload.get("worker_ref")
        actors = [actor_ref] if isinstance(actor_ref, str) and actor_ref else []
        if event.event_type == "gameplay.social.norm_conflict_recorded@1":
            actors = [ref for ref in event.payload.get("subject_refs", [])
                      if isinstance(ref, str) and ref.startswith("character:")]
        if actors:
            self.register_opportunity(f"owner-event:{event.event_id}", kind, actors, weight)

    def tick(self, inputs: list[SimingInput]) -> SimingTickResult:
        # 兼容工具入口；与异步入口共用下面的显式阶段，串行 drain。
        with self._sync_tick_lock:
            started_at = time.perf_counter()
            if self._siming_owner_thread is not None:
                self._assert_siming_owner()
            if not inputs:
                self.consume_committed_owner_events()
            result = SimingTickResult()
            for siming_input in inputs:
                frame = self._new_frame(siming_input, synchronous=True, result=result)
                try:
                    self._start_tick(frame)
                    while frame.stage in {"candidate", "adaptive"}:
                        request = frame.request.model_dump_json().encode("utf-8")
                        provider = self._llm_provider if frame.stage == "candidate" else self._heavenly_support._llm_provider
                        completion = SimingProviderCompletion.model_validate_json(run_siming_provider(provider, request))
                        self._resume_tick(frame, completion)
                finally:
                    self._siming_pending.pop(frame.turn_id, None)
            self._handle_intervention_candidates(result)
            self.health_monitor.record_tick((time.perf_counter() - started_at) * 1000)
            self.health_monitor.record_event_consumed(len(inputs))
            return result

    def get_health_report(self) -> dict:
        metrics = self.health_monitor.get_metrics()
        event_count = getattr(self._event_store, "get_last_global_sequence", None)
        self.health_monitor.update_storage_metrics(
            event_store_size=event_count() if callable(event_count) else metrics.event_store_size,
            snapshot_count=self._snapshot_count() if self._snapshot_count is not None else metrics.snapshot_count,
            grant_count=self._grant_count() if self._grant_count is not None else metrics.grant_count,
        )
        return self.health_monitor.get_health_report()

    def _handle_intervention_candidates(self, result: SimingTickResult) -> None:
        for output in tuple(result.outputs):
            if output.output_type == "intervention_candidate":
                self._handle_intervention_candidate(output)

    def _handle_intervention_candidate(self, output: SimingOutput) -> None:
        payload = output.payload
        if payload.get("narrative_conflict_generated") is not True:
            return
        self.health_monitor.record_conflict_generated()
        suggested_event_type = payload.get("suggested_event_type")
        target_actor_id = payload.get("target_actor_id")
        if not suggested_event_type or not target_actor_id:
            logger.warning(
                "intervention_candidate.invalid_payload output_id=%s",
                output.causation_id,
            )
            return
        event = AuthorityEvent(
            event_id=f"{suggested_event_type}:{output.causation_id}",
            event_type=str(suggested_event_type),
            producer_ts=output.producer_ts,
            room_id=output.room_id,
            scene_id=output.scene_id,
            zone_id=output.zone_id,
            source=AuthorityEventSource(layer="L2", system="siming.narrative_balance"),
            routing=AuthorityEventRouting(
                audience_mode="targeted", routing_mode="event_type", target_ids=["esm"]
            ),
            priority=output.priority, ttl=output.ttl,
            durability=output.durability,
            causation_id=output.causation_id,
            correlation_id=output.correlation_id,
            payload={
                "target_actor_id": target_actor_id,
                "conflict_type": payload.get("conflict_type"),
                "auto_generated": True,
            },
        )
        if isinstance(self._event_store, GameplayEventStore):
            stream_id = f"environment:{event.room_id}"
            revision = self._event_store.get_stream_head(stream_id)
            append_result = self._event_store.append_batch(AtomicEventBatch(
                transaction_id=event.event_id, command_id=event.event_id,
                expected_stream_revisions={stream_id: revision},
                events=[GameplayEvent(
                    event_id=event.event_id, event_type=event.event_type,
                    schema_version=1, stream_id=stream_id,
                    stream_revision=revision + 1, global_sequence=revision + 1,
                    transaction_id=event.event_id, command_id=event.event_id,
                    causation_id=event.causation_id,
                    correlation_id=event.correlation_id,
                    visibility_policy="project", payload=event.payload,
                )],
                idempotency_record=IdempotencyRecord(
                    principal_ref="siming.narrative_balance",
                    idempotency_key=event.event_id,
                    payload_digest=event.event_id,
                ), result_digest=event.event_id,
            ))
            if append_result.idempotency_status != "new_commit":
                return
        elif self._event_store is not None:
            append = getattr(self._event_store, "append", None)
            if callable(append):
                append(event)
            else:
                append_batch = getattr(self._event_store, "append_batch", None)
                if callable(append_batch):
                    gameplay_event = GameplayEvent(
                        event_id=event.event_id, event_type=event.event_type,
                        schema_version=1, stream_id=f"environment:{event.room_id}",
                        stream_revision=0, global_sequence=0,
                        transaction_id=event.event_id, command_id=event.event_id,
                        causation_id=event.causation_id,
                        correlation_id=event.correlation_id,
                        visibility_policy="project", payload=event.payload,
                    )
                    append_result = append_batch(AtomicEventBatch(
                        transaction_id=event.event_id, command_id=event.event_id,
                        events=[gameplay_event],
                        idempotency_record=IdempotencyRecord(
                            principal_ref="siming.narrative_balance",
                            idempotency_key=event.event_id,
                            payload_digest=event.event_id,
                        ), result_digest=event.event_id,
                    ))
                    if getattr(append_result, "idempotency_status", None) != "new_commit":
                        return
                else:
                    return
        else:
            return
        self.health_monitor.record_conflict_applied()
        self.health_monitor.record_event_produced()
        logger.info(
            "intervention_candidate.applied event_type=%s actor=%s",
            event.event_type, target_actor_id,
        )

    def _handle_environment_protocol_event(self, event: AuthorityEvent, result: SimingTickResult) -> None:
        self.proposal_tracker.cleanup_old_proposals()
        reason = "invalid_environment_protocol_response"
        if (event.source.layer != "L1" or event.source.system != "esm"
                or "siming" not in event.routing.target_ids):
            result.audit_records.append(self._audit(event, status="no_action", reason=reason))
            return
        try:
            if event.event_type == "esm.constraint_state":
                state = ProbeConstraintStateResult.model_validate(event.payload)
                if (event.correlation_id != state.correlation_id or event.causation_id != state.causation_id
                        or event.producer_ts != state.producer_ts):
                    raise ValueError(reason)
                key = (event.room_id, event.scene_id, event.zone_id, state.probe_ref)
                self._environment_constraint_states[key] = state.model_copy(deep=True)
                while len(self._environment_constraint_states) > 128:
                    self._environment_constraint_states.popitem(last=False)
                return
            response = FeasibilityResponse.model_validate(event.payload)
            record = self.proposal_tracker.get(response.proposal_ref)
            if record is None:
                raise ValueError("unknown_environment_proposal")
            proposal = record.output
            if ((event.room_id, event.scene_id, event.zone_id, event.correlation_id, response.correlation_id) !=
                    (proposal.room_id, proposal.scene_id, proposal.zone_id, proposal.correlation_id, proposal.correlation_id)
                    or response.causation_id != response.proposal_ref or event.causation_id != response.proposal_ref
                    or response.producer_ts != event.producer_ts or response.producer_ts < proposal.producer_ts):
                raise ValueError(reason)
            age = self.proposal_tracker.now_ts() - record.submitted_at
            if proposal.ttl is not None and age >= proposal.ttl:
                self.proposal_tracker.abort_proposal(response.proposal_ref, "expired_ttl")
            if response.feasible and (response.constraints or not response.estimated_effect):
                self.proposal_tracker.abort_proposal(response.proposal_ref, "effect_not_valuable")
            original = self.proposal_tracker.accept_response(response, self.proposal_tracker.now_ts())
            if original is None:
                reason = "proposal_aborted_or_already_requested"
            else:
                payload = {**original.payload, "proposal_ref": response.proposal_ref,
                           "feasibility_ref": response.response_id}
                result.outputs.append(SimingOutput(
                    output_type="dispatch_intent", room_id=original.room_id, scene_id=original.scene_id,
                    zone_id=original.zone_id, causation_id=response.response_id, correlation_id=original.correlation_id,
                    producer_ts=max(original.producer_ts, response.producer_ts), selected_path="environment_change_path",
                    intervention_band="environment_request", priority=original.priority,
                    ttl=max(1, original.ttl - max(0, age)) if original.ttl is not None else None,
                    durability=original.durability, payload=payload,
                ))
                result.audit_records.append(self._audit(event, status="recorded", reason="environment_proposal_proceed"))
                return
        except (ValidationError, ValueError) as exc:
            reason = str(exc)
        result.audit_records.append(self._audit(event, status="no_action", reason=reason))

    def _start_tick(self, frame: SimingTurnFrame, effects=None) -> None:
        if effects is None:
            self.consume_committed_owner_events()
        siming_input, result = frame.siming_input, frame.result
        frame.stage = "completed"
        event = siming_input.source_event
        if siming_input.input_type in {"esm.feasibility_response", "esm.constraint_state"}:
            self._handle_environment_protocol_event(event, result)
            return
        if siming_input.input_type == "population_cadence_input" and self._population_capability is not None:
            try:
                parser = PopulationCadenceInput.from_authority_event
                discard_frame_for_changed_parser(event, parser)
                cadence = parser(event)
                read_set = self._population_read_set_builder(event, cadence)
                if self._population_model_observer is not None:
                    observed = self._population_model_observer(read_set)
                    result.model_execution_receipts.append(observed.receipt)
                    if observed.report is not None:
                        result.model_reports.append(observed.report)
                if cadence.selector_revision not in {
                    self._POPULATION_GENERIC_SELECTOR,
                    self._POPULATION_FIXTURE_SELECTOR,
                }:
                    result.audit_records.append(
                        self._audit(event, status="no_action", reason="population_requeue:unknown_selector")
                    )
                    return
                owner_receipt_payload = event.payload.get("population_owner_receipt")
                generic_payload = event.payload.get("population_decision")
                for field in ("population_owner_receipt", "population_decision"):
                    if field in event.payload and not isinstance(event.payload[field], dict):
                        raise ValueError(f"{field}_invalid")
                if isinstance(owner_receipt_payload, dict) and not read_set.projections:
                    result.audit_records.append(
                        self._audit(event, status="no_action", reason="population_requeue:owner_rejected")
                    )
                    return
                generic_runner = getattr(self._population_capability, "run_decision_cycle", None)
                default_runner = getattr(self._population_capability, "run_default_decision_cycle", None)
                receipt_runner = getattr(
                    self._population_capability,
                    "run_receipt_pinned_decision_cycle",
                    None,
                )
                is_fixture = cadence.selector_revision == self._POPULATION_FIXTURE_SELECTOR
                generic_mode = cadence.selector_revision == self._POPULATION_GENERIC_SELECTOR
                if generic_mode and isinstance(owner_receipt_payload, dict):
                    if not callable(receipt_runner):
                        result.audit_records.append(
                            self._audit(event, status="no_action", reason="population_requeue:runner_missing")
                        )
                        return
                    cycle = receipt_runner(
                        cadence,
                        read_set,
                        PopulationOwnerReceipt.model_validate(owner_receipt_payload),
                    )
                elif generic_mode and isinstance(generic_payload, dict):
                    policy_payload = generic_payload.get("policy", generic_payload.get("decision_policy"))
                    capability_payload = generic_payload.get("capabilities")
                    if not capability_payload:
                        result.audit_records.append(
                            self._audit(event, status="no_action", reason="population_requeue:capability_descriptor_missing")
                        )
                        return
                    if not callable(generic_runner):
                        result.audit_records.append(
                            self._audit(event, status="no_action", reason="population_requeue:runner_missing")
                        )
                        return
                    policy = PopulationDecisionPolicy.model_validate(policy_payload)
                    if not isinstance(capability_payload, (list, tuple)):
                        raise ValueError("capability_descriptor_invalid")
                    capabilities = tuple(
                        PopulationCapabilityDescriptor.model_validate(item)
                        for item in capability_payload
                    )
                    if not self._population_capabilities_admitted(cadence, capabilities):
                        result.audit_records.append(
                            self._audit(event, status="no_action", reason="population_requeue:capability_descriptor_invalid")
                        )
                        return
                    cycle = generic_runner(
                        cadence, read_set, policy, capabilities
                    )
                elif generic_mode and callable(default_runner):
                    cycle = default_runner(cadence, read_set)
                elif is_fixture:
                    runner = getattr(self._population_capability, "run_cohort_cycle", None)
                    if not callable(runner):
                        result.audit_records.append(
                            self._audit(event, status="no_action", reason="population_requeue:runner_missing")
                        )
                        return
                    cycle = runner(cadence, read_set)
                else:
                    result.audit_records.append(
                        self._audit(event, status="no_action", reason="population_requeue:runner_missing")
                    )
                    return
                result.audit_records.append(self._population_cycle_audit(event, cycle))
                result.audit_records.extend(audit for audit in cycle.audits if isinstance(audit, SimingAuditRecord))
                self._record_population_behavior_turn(
                    event, cadence, read_set, cycle, result
                )
            except (TypeError, ValueError) as exc:
                result.audit_records.append(self._audit(event, status="no_action", reason=f"population_requeue:{exc}"))
            return
        if siming_input.input_type == "siming_staging_ack":
            self._process_staging_ack(event, result, effects=effects)
            return
        fairness_output = self._fairness_snapshot(event)
        result.outputs.append(fairness_output)
        self._queue_snapshot(
            messages=None if effects is None else effects.observatory_messages,
            source_event=event,
            fairness_summary=self._fairness_summary_for(event),
            intervention_candidate="",
            intervention_decision="reviewing",
            selected_path="no_action",
            intervention_band="none",
            target_ref=self._target_ref_for(event),
            reason_summary="",
            downstream_status="reviewing",
            no_action_reason="",
        )
        self._queue_event(
            messages=None if effects is None else effects.observatory_messages,
            source_event=event,
            stage="fairness_snapshot",
            summary=self._fairness_summary_for(event),
            selected_path="no_action",
            intervention_band="none",
            target_ref=self._target_ref_for(event),
            reason_summary="",
            downstream_status="reviewing",
            no_action_reason="",
        )
        observed = self._observe_pipeline.observe([event])
        if not observed:
            return

        fact_result = self._fact_core.plan_evaluate(observed)
        if not fact_result.accepted:
            result.outputs.append(self._no_action(event))
            result.audit_records.append(
                self._audit(
                    event,
                    status="no_action",
                    reason=f"fact_veto:{fact_result.veto_reason}",
                )
            )
            return

        if event.event_type == "visual_fact_event":
            from app.services.siming_visual_protocol import SimingVisualFactProtocol
            try:
                visual = SimingVisualFactProtocol.project(event, self._state_tree.latest_snapshot)
            except ValueError as error:
                result.outputs.append(self._no_action(event, reason=str(error)))
                result.audit_records.append(self._audit(event, status="no_action", reason=str(error)))
                return
            event = event.model_copy(update={"payload": {**event.payload,
                "established_fact_id": visual["established_fact_id"],
                "visible_actor_ids": visual["visible_actor_ids"]}})
            observed = [item.model_copy(update={"payload": dict(event.payload), "authority_event": event})
                        for item in observed]
        if effects is None:
            for state in fact_result.states:
                self._fact_core.install_snapshot(state)
        elif fact_result.states:
            merged = {state.scene_id: state for state in effects.fact_core_states}
            merged.update({state.scene_id: state for state in fact_result.states})
            effects.fact_core_states = [merged[key] for key in sorted(merged)]
        frame.observed = observed
        if self._heavenly_support is not None:
            prepared, heavenly_frame, request = self._heavenly_support.prepare_request(
                siming_input.model_copy(update={"source_event": event}),
                planned_batches=None if effects is None else effects.batches)
            frame.heavenly_frame = heavenly_frame
            if request is not None:
                frame.stage, frame.request = "adaptive", request.model_copy(update={"event": frame.siming_input.source_event})
                frame.actor_ids = self._heavenly_support.prepared_actor_ids(heavenly_frame)
                return
            frame.prepared = prepared.model_dump(mode="json")
        self._after_heavenly(frame, effects)

    def _after_heavenly(self, frame: SimingTurnFrame, effects=None) -> None:
        event, result, observed = frame.observed[-1].authority_event, frame.result, frame.observed
        prepared = PreparedHeavenlyDecision.model_validate(frame.prepared) if frame.prepared is not None else None
        frame.stage = "completed"
        if (prepared is not None and prepared.mode == "active"
                and prepared.event_family in SimingHeavenlyRuntimeSupport.GRAPH_OWNED_EVENT_FAMILIES
                and prepared.degraded_reason):
            reason = prepared.degraded_reason
            result.outputs.append(self._no_action(event, reason=reason))
            result.audit_records.append(
                self._audit(event, status="no_action", reason=reason)
            )
            messages = None if effects is None else effects.observatory_messages
            self._queue_snapshot(
                messages=messages,
                source_event=event,
                fairness_summary=self._fairness_summary_for(event),
                intervention_candidate="",
                intervention_decision="no_action",
                selected_path="no_action",
                intervention_band="none",
                target_ref=self._target_ref_for(event),
                reason_summary=reason,
                downstream_status="heavenly_degraded",
                no_action_reason=reason,
            )
            self._queue_event(
                messages=messages,
                source_event=event,
                stage="no_action",
                summary="siming heavenly preparation unavailable",
                selected_path="no_action",
                intervention_band="none",
                target_ref=self._target_ref_for(event),
                reason_summary=reason,
                downstream_status="heavenly_degraded",
                no_action_reason=reason,
            )
            return
        if (
            prepared is not None
            and prepared.mode == "active"
            and prepared.owns_event_family
        ):
            self._project_graph_owned_context(event, prepared, result)
            outputs, audits = self._process_graph_owned_event(event, prepared, effects)
            result.outputs.extend(outputs)
            result.audit_records.extend(audits)
            if effects is None:
                self._record_behavior_turn(event, prepared, result)
            elif self._behavior_turn_recorder is not None:
                self._plan_behavior_audit(event, prepared, result, effects)
            return
        if prepared is not None and prepared.mode == "shadow":
            result.audit_records.append(
                self._audit(event, status="recorded", reason="shadow_recorded")
            )

        state_tree = self._state_tree.plan_from_observed(
            observed, sim_tick_ts=event.producer_ts + 1)
        state_tree.group_simulation = self._group_bridge.summarize(
            room_id=event.room_id
        )
        narrative_plan = self._narrative_core.plan_update(observed)
        narrative = narrative_plan.result
        situation = self._global_situation.assemble_snapshot(
            room_id=event.room_id, scene_id=event.scene_id, zone_id=event.zone_id,
            context_id=f"siming_mm:{event.room_id}:{event.scene_id}:{event.zone_id}",
            authority_events=[event.model_dump(mode="json")],
            producer_ts=event.producer_ts, install=False,
        )
        self._post_tick_validation(state_tree, situation, narrative.state, narrative_plan.after)
        if effects is None:
            self._state_tree.install_snapshot(state_tree)
            self._narrative_core.install_room_state(narrative_plan.after)
            self._global_situation.install_snapshot(situation)
            self._last_situation_snapshot = situation
            self._last_narrative_snapshot = narrative.state
            self._save_projection_checkpoint(state_tree, situation, narrative.state, narrative_plan.after)
        else:
            effects.narrative_state = narrative_plan.after
            effects.narrative_snapshot = narrative.state
            effects.global_situation = situation
        quality = self._quality_monitor.evaluate(
            state_tree=state_tree, narrative=narrative
        )
        fairness_snapshot = quality.snapshot
        storyline = (self._storyline_state.update_from_state_tree if effects is None else self._storyline_state.plan_from_state_tree)(state_tree)
        ledger = (self._obligation_ledger.update_from_storyline if effects is None else self._obligation_ledger.plan_from_storyline)(storyline)
        if effects is not None:
            effects.state_tree, effects.storyline, effects.obligation_ledger = state_tree, storyline, ledger
        projection = self._storyline_projection.project(
            state_tree=state_tree,
            fairness=fairness_snapshot,
            storyline=storyline,
            ledger=ledger,
        )
        projection = self._enrich_storyline_projection(
            storyline, state_tree, projection, cache_markers=effects is None
        )
        if effects is None:
            self._record_storyline_history(storyline)
        guardrail_results = [
            self._intervention_guardrails.evaluate_seed(
                seed, snapshot=fairness_snapshot
            )
            for seed in narrative.seeds
        ]
        result.checkpoints.append(
            self._read_model_builder.build_checkpoint(
                state_tree=state_tree,
                fairness=fairness_snapshot,
                storyline=storyline,
                checkpoint_type="pre_decision",
            )
        )
        narrative_summary = self._narrative_summary_for(narrative)
        quality_summary = self._quality_summary_for(quality)
        guardrail_summary = self._guardrail_summary_for(guardrail_results)
        guardrail_rejection_reason = self._guardrail_rejection_reason(
            guardrail_results
        )

        if self._is_light_drop(event):
            if guardrail_rejection_reason is not None:
                result.outputs.append(
                    self._no_action(event, reason=guardrail_rejection_reason)
                )
                result.audit_records.append(
                    self._audit(
                        event, status="no_action", reason=guardrail_rejection_reason
                    )
                )
                self._queue_snapshot(
            messages=None if effects is None else effects.observatory_messages,
                    source_event=event,
                    fairness_summary=self._fairness_summary_for(event),
                    intervention_candidate="",
                    intervention_decision="no_action",
                    selected_path="no_action",
                    intervention_band="none",
                    target_ref=self._target_ref_for(event),
                    reason_summary=guardrail_rejection_reason,
                    downstream_status="guardrail_rejected",
                    no_action_reason=guardrail_rejection_reason,
                )
                self._queue_event(
            messages=None if effects is None else effects.observatory_messages,
                    source_event=event,
                    stage="no_action",
                    summary="siming guardrails rejected narrative seed",
                    selected_path="no_action",
                    intervention_band="none",
                    target_ref=self._target_ref_for(event),
                    reason_summary=guardrail_rejection_reason,
                    downstream_status="guardrail_rejected",
                    no_action_reason=guardrail_rejection_reason,
                )
                self._finalize_tick_state(
                    result, effects=effects,
                    event=event, prepared=prepared,
                    state_tree=state_tree,
                    fairness_snapshot=fairness_snapshot,
                    storyline=storyline,
                    projection=projection,
                    narrative_summary=narrative_summary,
                    quality_summary=quality_summary,
                    guardrail_summary=guardrail_summary,
                )
                return
            policy_snapshot = self._policy_snapshot_for_event(
                event, fairness_snapshot
            )
            frame.state_tree = state_tree
            frame.fairness_snapshot = fairness_snapshot
            frame.storyline = storyline
            frame.projection = projection
            frame.narrative_summary = narrative_summary
            frame.quality_summary = quality_summary
            frame.guardrail_summary = guardrail_summary
            frame.policy_snapshot = policy_snapshot
            frame.stage = "candidate"
            frame.request = SimingProviderRequest(stage="candidate", event=frame.siming_input.source_event, snapshot=policy_snapshot)
            frame.actor_ids = sorted(set(policy_snapshot.eligible_actor_ids))
            if os.getenv("SIMING_LLM_ADVISORY_DISABLED", "").strip() == "1":
                self._finish_candidate(frame, [], [], effects)
            return

        if self._is_environment_attention_event(event):
            policy_snapshot = self._policy_snapshot_for_event(event, fairness_snapshot)
            output = self._environment_attention_dispatch(event, policy_snapshot)
            if not self._accept_rule_catalyst(event, output, policy_snapshot, result):
                self._finalize_tick_state(result, effects=effects, event=event, prepared=prepared,
                    state_tree=state_tree, fairness_snapshot=fairness_snapshot, storyline=storyline,
                    projection=projection, narrative_summary=narrative_summary,
                    quality_summary=quality_summary, guardrail_summary=guardrail_summary)
                return
            result.outputs.append(output)
            result.audit_records.append(
                self._audit(
                    event,
                    status="recorded",
                    reason="environment state attention requested",
                )
            )
            self._queue_event(
            messages=None if effects is None else effects.observatory_messages,
                source_event=event,
                stage="dispatch_finalized",
                summary="environment attention dispatch published",
                selected_path="character_input_path",
                intervention_band="fact_reveal",
                target_ref=self._target_ref_for(event),
                reason_summary="environment state attention requested",
                downstream_status="published",
                no_action_reason="",
            )
            self._queue_snapshot(
            messages=None if effects is None else effects.observatory_messages,
                source_event=event,
                fairness_summary=self._fairness_summary_for(event),
                intervention_candidate=self._candidate_summary_for(event),
                intervention_decision=self._decision_summary_for(
                    event,
                    selected_path="character_input_path",
                    intervention_band="fact_reveal",
                ),
                selected_path="character_input_path",
                intervention_band="fact_reveal",
                target_ref=self._target_ref_for(event),
                reason_summary="environment state attention requested",
                downstream_status="published",
                no_action_reason="",
            )
            self._finalize_tick_state(
                result, effects=effects,
                event=event, prepared=prepared,
                state_tree=state_tree,
                fairness_snapshot=fairness_snapshot,
                storyline=storyline,
                projection=projection,
                narrative_summary=narrative_summary,
                quality_summary=quality_summary,
                guardrail_summary=guardrail_summary,
            )
            return

        if (
            event.event_type == "conversation_resolution_event"
            and self._has_conversation_candidate(event)
        ):
            output = self._conversation_fact_reveal(event)
            policy_snapshot = self._policy_snapshot_for_event(event, fairness_snapshot)
            if not self._accept_rule_catalyst(event, output, policy_snapshot, result):
                self._finalize_tick_state(result, effects=effects, event=event, prepared=prepared,
                    state_tree=state_tree, fairness_snapshot=fairness_snapshot, storyline=storyline,
                    projection=projection, narrative_summary=narrative_summary,
                    quality_summary=quality_summary, guardrail_summary=guardrail_summary)
                return
            result.outputs.append(output)
            result.audit_records.append(
                self._audit(
                    event,
                    status="recorded",
                    reason="conversation candidate fact reveal requested",
                )
            )
            self._queue_event(
            messages=None if effects is None else effects.observatory_messages,
                source_event=event,
                stage="dispatch_finalized",
                summary="conversation fact reveal published",
                selected_path="character_input_path",
                intervention_band="fact_reveal",
                target_ref=self._target_ref_for(event),
                reason_summary="conversation candidate fact reveal requested",
                downstream_status="published",
                no_action_reason="",
            )
            self._queue_snapshot(
            messages=None if effects is None else effects.observatory_messages,
                source_event=event,
                fairness_summary=self._fairness_summary_for(event),
                intervention_candidate=self._candidate_summary_for(event),
                intervention_decision=self._decision_summary_for(
                    event,
                    selected_path="character_input_path",
                    intervention_band="fact_reveal",
                ),
                selected_path="character_input_path",
                intervention_band="fact_reveal",
                target_ref=self._target_ref_for(event),
                reason_summary="conversation candidate fact reveal requested",
                downstream_status="published",
                no_action_reason="",
            )
            self._finalize_tick_state(
                result, effects=effects,
                event=event, prepared=prepared,
                state_tree=state_tree,
                fairness_snapshot=fairness_snapshot,
                storyline=storyline,
                projection=projection,
                narrative_summary=narrative_summary,
                quality_summary=quality_summary,
                guardrail_summary=guardrail_summary,
            )
            return

        if event.event_type == "constraint_state_event":
            reason = str(
                event.payload.get(
                    "constraint_summary", "constraint rejected downstream"
                )
            )
            self._queue_snapshot(
            messages=None if effects is None else effects.observatory_messages,
                source_event=event,
                fairness_summary=self._fairness_summary_for(event),
                intervention_candidate="",
                intervention_decision="no_action",
                selected_path="no_action",
                intervention_band="none",
                target_ref=self._target_ref_for(event),
                reason_summary=reason,
                downstream_status="esm_rejected",
                no_action_reason=reason,
            )
            self._queue_event(
            messages=None if effects is None else effects.observatory_messages,
                source_event=event,
                stage="no_action",
                summary="siming declined after downstream rejection",
                selected_path="no_action",
                intervention_band="none",
                target_ref=self._target_ref_for(event),
                reason_summary=reason,
                downstream_status="esm_rejected",
                no_action_reason=reason,
            )
            result.audit_records.append(
                self._audit(event, status="esm_rejected", reason=reason)
            )
            self._finalize_tick_state(
                result, effects=effects,
                event=event, prepared=prepared,
                state_tree=state_tree,
                fairness_snapshot=fairness_snapshot,
                storyline=storyline,
                projection=projection,
                narrative_summary=narrative_summary,
                quality_summary=quality_summary,
                guardrail_summary=guardrail_summary,
            )
            return

        result.outputs.append(self._no_action(event))
        result.audit_records.append(
            self._audit(
                event, status="no_action", reason="no eligible intervention"
            )
        )
        self._finalize_tick_state(
            result, effects=effects,
            event=event, prepared=prepared,
            state_tree=state_tree,
            fairness_snapshot=fairness_snapshot,
            storyline=storyline,
            projection=projection,
            narrative_summary=narrative_summary,
            quality_summary=quality_summary,
            guardrail_summary=guardrail_summary,
        )
        self._queue_snapshot(
            messages=None if effects is None else effects.observatory_messages,
            source_event=event,
            fairness_summary=self._fairness_summary_for(event),
            intervention_candidate="",
            intervention_decision="no_action",
            selected_path="no_action",
            intervention_band="none",
            target_ref=self._target_ref_for(event),
            reason_summary="",
            downstream_status="audit_only",
            no_action_reason="no eligible intervention",
        )
        self._queue_event(
            messages=None if effects is None else effects.observatory_messages,
            source_event=event,
            stage="no_action",
            summary="siming declined to intervene",
            selected_path="no_action",
            intervention_band="none",
            target_ref=self._target_ref_for(event),
            reason_summary="",
            downstream_status="audit_only",
            no_action_reason="no eligible intervention",
        )

    def _finish_candidate(self, frame, llm_candidates, llm_audit, effects=None) -> None:
        event, result = frame.observed[-1].authority_event, frame.result
        prepared = PreparedHeavenlyDecision.model_validate(frame.prepared) if frame.prepared is not None else None
        state_tree, fairness_snapshot, storyline, projection = frame.state_tree, frame.fairness_snapshot, frame.storyline, frame.projection
        narrative_summary, quality_summary, guardrail_summary = frame.narrative_summary, frame.quality_summary, frame.guardrail_summary
        policy_snapshot = frame.policy_snapshot
        frame.stage = "completed"
        if llm_candidates:
            outputs, audits = self._outputs_for_candidates(
                event,
                llm_candidates,
                snapshot=policy_snapshot,
            )
            result.outputs.extend(outputs)
            result.audit_records.extend(audits)
            self._finalize_tick_state(
                result,
                effects=effects,
                event=event, prepared=prepared,
                state_tree=state_tree,
                fairness_snapshot=fairness_snapshot,
                storyline=storyline,
                projection=projection,
                narrative_summary=narrative_summary,
                quality_summary=quality_summary,
                guardrail_summary=guardrail_summary,
            )
            return
        if llm_audit or not policy_snapshot.eligible_actor_ids:
            result.outputs.append(self._no_action(event, reason="no_eligible_actor")
                                  if not policy_snapshot.eligible_actor_ids else self._no_action(event))
            result.audit_records.extend(llm_audit)
            self._finalize_tick_state(
                result,
                effects=effects,
                event=event, prepared=prepared,
                state_tree=state_tree,
                fairness_snapshot=fairness_snapshot,
                storyline=storyline,
                projection=projection,
                narrative_summary=narrative_summary,
                quality_summary=quality_summary,
                guardrail_summary=guardrail_summary,
            )
            return
        candidate_summary = self._candidate_summary_for(event)
        decision_summary = self._decision_summary_for(
            event,
            selected_path="visual_fact_path",
            intervention_band="fact_reveal",
        )
        result.outputs.extend(
            [
                self._intervention_candidate(event),
                self._intervention_decision(
                    event,
                    selected_path="visual_fact_path",
                    intervention_band="fact_reveal",
                ),
                self._visual_fact_dispatch(event, policy_snapshot),
            ]
        )
        self._queue_event(
            messages=None if effects is None else effects.observatory_messages,
            source_event=event,
            stage="intervention_candidate",
            summary=candidate_summary,
            selected_path="visual_fact_path",
            intervention_band="fact_reveal",
            target_ref=self._target_ref_for(event),
            reason_summary="visibility imbalance detected",
            downstream_status="candidate_created",
            no_action_reason="",
        )
        self._queue_snapshot(
            messages=None if effects is None else effects.observatory_messages,
            source_event=event,
            fairness_summary=self._fairness_summary_for(event),
            intervention_candidate=candidate_summary,
            intervention_decision=decision_summary,
            selected_path="visual_fact_path",
            intervention_band="fact_reveal",
            target_ref=self._target_ref_for(event),
            reason_summary="make the light drop legible to the cast",
            downstream_status="published",
            no_action_reason="",
        )
        self._queue_event(
            messages=None if effects is None else effects.observatory_messages,
            source_event=event,
            stage="intervention_decision",
            summary=decision_summary,
            selected_path="visual_fact_path",
            intervention_band="fact_reveal",
            target_ref=self._target_ref_for(event),
            reason_summary="make the light drop legible to the cast",
            downstream_status="published",
            no_action_reason="",
        )
        self._queue_event(
            messages=None if effects is None else effects.observatory_messages,
            source_event=event,
            stage="dispatch_finalized",
            summary="visual observability dispatch published",
            selected_path="visual_fact_path",
            intervention_band="fact_reveal",
            target_ref=self._target_ref_for(event),
            reason_summary="make the light drop legible to the cast",
            downstream_status="published",
            no_action_reason="",
        )
        result.audit_records.append(
            self._audit(
                event,
                status="recorded",
                reason="visual fact observability requested",
            )
        )
        self._finalize_tick_state(
            result,
            effects=effects,
            event=event, prepared=prepared,
            state_tree=state_tree,
            fairness_snapshot=fairness_snapshot,
            storyline=storyline,
            projection=projection,
            narrative_summary=narrative_summary,
            quality_summary=quality_summary,
            guardrail_summary=guardrail_summary,
        )
        return


    @staticmethod
    def _population_capabilities_admitted(
        cadence: PopulationCadenceInput,
        capabilities: tuple[PopulationCapabilityDescriptor, ...],
    ) -> bool:
        admitted = {
            item.capability_id: item
            for item in PopulationCapabilityCatalog.default(cadence.policy_revision)
        }
        return bool(capabilities) and all(
            descriptor.enabled
            and descriptor.policy_revision == cadence.policy_revision
            and descriptor.capability_id in admitted
            and descriptor == admitted[descriptor.capability_id]
            and descriptor.validate_owner_contract()
            for descriptor in capabilities
        )

    def _population_cycle_audit(self, event: AuthorityEvent, cycle) -> SimingAuditRecord:
        status = "recorded" if cycle.status == "accepted" else "no_action"
        if cycle.status == "requeue":
            status = "stale_candidate"
        report = cycle.report
        cognition = cycle.cognition_stats
        owner_committed = sum(1 for receipt in cycle.owner_receipts if receipt.committed and not receipt.zero_write)
        owner_rejected = len(cycle.owner_receipts) - owner_committed
        reason = (
            "population_cycle"
            f" status={cycle.status}"
            f" batch={report.batch_ref}"
            f" accepted={len(report.selected_cohort_refs)}"
            f" requeue={len(report.unprocessed_cohort_refs) + len(report.rejected_candidates)}"
            f" owners={len(cycle.owner_receipts)}"
            f" owner_committed={owner_committed}"
            f" owner_rejected={owner_rejected}"
            f" seeds={len(cycle.seed_candidates)}"
            f" receipts={len(cycle.continuity_receipts)}"
            f" append={cycle.production_append_count}"
            f" b0={cognition.b0_advanced}"
            f" quiet={cognition.quiet_actors}"
            f" active={cognition.active_actors}"
            f" deep_selected={cognition.deep_selected}"
            f" deep_deferred={cognition.deep_deferred}"
            f" llm_queued={cognition.llm_queued}"
            f" llm_completed={cognition.llm_completed}"
            f" llm_expired={cognition.llm_expired}"
            f" max_wait={cognition.max_wait_windows}"
            f" read_set={report.read_set_digest}"
            f" result={report.result_digest}"
            f" reason={cycle.reason or 'none'}"
        )
        if report.cohort_ref:
            reason += (
                f" cohort={report.cohort_ref}"
                f" window={event.payload.get('window') or event.payload.get('cadence_id') or 'unknown'}"
                f" classified={report.selected_count}"
                f" unprocessed={report.unprocessed_count}"
                f" owner_intents={report.owner_intent_count}"
                f" owner_committed={report.owner_committed_count}"
                f" continuity_committed={report.continuity_committed_count}"
                f" presentation={report.presentation_seed_count}"
                f" activation={report.activation_candidate_count}"
                f" continuity_requeue={report.continuity_requeue_count}"
            )
        return SimingAuditRecord(
            audit_id=f"audit_{event.event_id}_population_cycle",
            room_id=event.room_id,
            correlation_id=event.correlation_id,
            causation_id=event.event_id,
            source_event_id=event.event_id,
            status=status,
            reason=reason,
        )

    def record_authority_outcome(self, event: AuthorityEvent) -> None:
        if self._heavenly_support is not None:
            self._heavenly_support.record_authority_outcome(event)

    def reconcile_pending_dispatch(
        self,
        event: AuthorityEvent,
        *,
        authority_ledger: AuthorityRecoveryLedger | None,
    ) -> str:
        if self._heavenly_support is None:
            return "not_pending"
        return self._heavenly_support.reconcile_dispatch(
            event, authority_ledger=authority_ledger
        )

    def ensure_dispatches_unpublished(
        self, event: AuthorityEvent, outputs: list[SimingOutput]
    ) -> None:
        if self._heavenly_support is None:
            return
        for output in outputs:
            if (
                output.output_type == "dispatch_intent"
                and output.payload.get("siming_graph_owned") is True
            ):
                self._heavenly_support.ensure_dispatch_available(event)

    def record_dispatches_unconfirmed(
        self, event: AuthorityEvent, dispatch_events: list[AuthorityEvent]
    ) -> None:
        if self._heavenly_support is None:
            return
        for dispatch_event in dispatch_events:
            self._heavenly_support.record_dispatch_for_event(
                event, dispatch_event.event_id, unconfirmed=True
            )

    def record_published_dispatches(
        self, event: AuthorityEvent, dispatch_events: list[AuthorityEvent]
    ) -> None:
        if self._heavenly_support is None:
            return
        for dispatch_event in dispatch_events:
            if dispatch_event.payload.get("siming_graph_owned") is True:
                self._heavenly_support.record_dispatch_for_event(
                    event, dispatch_event.event_id
                )

    def _project_graph_owned_context(self, event, prepared, result) -> None:
        context = prepared.compiled_context
        if context is None:
            return
        projection = self._heavenly_story_projection.project(context)
        fairness = FairnessStateSnapshot(
            snapshot_id=f"graph-projection:{event.correlation_id}",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            known_fact_ids=[fact.entry_id for fact in context.world_facts],
        )
        result.read_model = projection.read_model
        result.checkpoints.extend(
            self._read_model_builder.build_checkpoint(
                state_tree=projection.state_tree,
                fairness=fairness,
                storyline=projection.storyline,
                checkpoint_type=checkpoint_type,
            )
            for checkpoint_type in ("pre_decision", "post_decision")
        )

    def ingest_canonical_percept_bundle(
        self, bundle: CanonicalPerceptBundle
    ) -> SimingTickResult:
        if bundle.consumer_kind != "siming":
            raise ValueError(
                "SimingRuntime only accepts siming CanonicalPerceptBundle payloads"
            )
        producer_ts = self._producer_ts_from_bundle(bundle)
        output_base = {
            "room_id": str(
                bundle.local_spatial_state.get("room_id", "") or "room_demo"
            ),
            "scene_id": str(
                bundle.local_spatial_state.get("scene_id", "") or "scene_demo"
            ),
            "zone_id": str(
                bundle.local_spatial_state.get("zone_id", "") or "zone_focus"
            ),
            "causation_id": bundle.bundle_id,
            "correlation_id": bundle.query_id,
        }
        perception_identity = perception_identity_from_bundle(bundle)
        result = SimingTickResult()
        result.outputs.append(
            SimingOutput(
                output_type="fairness_snapshot",
                producer_ts=producer_ts + 1,
                payload={
                    "source_bundle_id": bundle.bundle_id,
                    "known_fact_ids": list(bundle.structured_fact_refs),
                    "environment_state": dict(bundle.environment_state),
                    "perception_identity": perception_identity,
                },
                **output_base,
            )
        )
        result.read_model = self._read_model_builder.build_bundle_read_model(
            bundle, producer_ts=producer_ts + 2
        )
        self._queue_observatory_message(
            {
                "message_type": "siming_debug_event",
                "payload": {
                    "stage": "canonical_percept_bundle_consumed",
                    "summary": "Siming consumed L1 global situation bundle",
                    "bundle_id": bundle.bundle_id,
                    "perception_identity": perception_identity,
                    "producer_ts": producer_ts + 2,
                },
            }
        )
        return result

    def _process_graph_owned_event(
        self, event: AuthorityEvent, prepared, effects=None
    ) -> tuple[list[SimingOutput], list[SimingAuditRecord]]:
        if prepared.degraded_reason or not prepared.eligible_candidates:
            reason = prepared.degraded_reason or "proposal_rejected"
            return [self._no_action(event, reason=reason)], [
                self._audit(event, status="no_action", reason=reason)
            ]
        candidate_contract = prepared.eligible_candidates[0]
        proposal = candidate_contract.proposal
        candidate = InterventionCandidate(
            candidate_id=candidate_contract.node_ref,
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            proposed_band="opportunity",
            target_actor_id=proposal.target_actor_id,
            target_object_id=proposal.realization_request.target_object_id,
            target_environment_id=proposal.realization_request.target_environment_id,
            established_fact_ids=list(proposal.supporting_fact_refs),
            explanation=proposal.title,
            confidence=1.0,
            source="llm",
        )
        snapshot = FairnessStateSnapshot(
            snapshot_id=f"graph-policy:{event.correlation_id}",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            known_fact_ids=list(proposal.supporting_fact_refs),
            eligible_actor_ids=[proposal.target_actor_id]
            if proposal.target_actor_id
            else [],
            eligible_environment_ids=list(candidate_contract.staging_request.resource_match.capability.environment_ids)
                if candidate_contract.staging_request.resource_match.accepted
                and candidate_contract.staging_request.resource_match.capability is not None else [],
            eligible_object_ids=list(candidate_contract.staging_request.resource_match.capability.object_ids)
                if candidate_contract.staging_request.resource_match.accepted
                and candidate_contract.staging_request.resource_match.capability is not None else [],
        )
        policy_result = self._policy.evaluate(candidate, snapshot=snapshot)
        if not policy_result.accepted:
            reason = "policy_rejected:" + ",".join(policy_result.reasons)
            return [self._no_action(event, reason=reason)], [
                self._audit(event, status="policy_rejected", reason=reason)
            ]
        feasibility_result = self._feasibility.evaluate(candidate)
        if not feasibility_result.accepted:
            reason = "feasibility_rejected:" + ",".join(feasibility_result.reasons)
            return [self._no_action(event, reason=reason)], [
                self._audit(event, status="feasibility_rejected", reason=reason)
            ]
        if effects is None:
            request = self._heavenly_support.select_for_staging(prepared, candidate_contract.node_ref)
        else:
            prior = next((node for batch in reversed(effects.batches) for node in batch.nodes
                          if node.node_id == candidate_contract.node_ref and node.scope == prepared.scope), None)
            selection = self._heavenly_support.plan_select_for_staging(
                prepared, candidate_contract.node_ref, prior_node=prior)
            effects.batches.extend(selection.batches)
            request = selection.request
        return [
            self._candidate_output(event, candidate),
            self._decision_output(
                event,
                candidate,
                feasibility_result.selected_path,
                policy_result.reasons,
                feasibility_result.reasons,
            ),
            self._staging_request_output(event, candidate, request),
        ], [self._audit(event, status="recorded", reason="graph candidate staged")]

    def _process_staging_ack(
        self, event: AuthorityEvent, result: SimingTickResult, *, effects=None
    ) -> None:
        if self._heavenly_support is None:
            return
        if self._heavenly_support.has_dispatch(event):
            result.outputs.append(
                self._no_action(event, reason="dispatch_already_recorded")
            )
            result.audit_records.append(
                self._audit(
                    event,
                    status="duplicate_suppressed",
                    reason="dispatch_already_recorded",
                )
            )
            return
        options = {} if effects is None else {"planned_batches": effects.batches}
        request = self._heavenly_support.record_staging_ack(event, **options)
        staging_result = self._heavenly_support.complete_staging(event, **options)
        if request is None or staging_result is None:
            result.audit_records.append(
                self._audit(event, status="no_action", reason="staging_pending")
            )
            return
        if staging_result.status != "staged":
            result.outputs.append(self._no_action(event, reason=staging_result.reason))
            result.audit_records.append(
                self._audit(event, status="no_action", reason=staging_result.reason)
            )
            return
        candidate_contract = self._heavenly_support.find_candidate(event)
        if candidate_contract is None:
            result.outputs.append(
                self._no_action(event, reason="staging_candidate_missing")
            )
            result.audit_records.append(
                self._audit(
                    event, status="no_action", reason="staging_candidate_missing"
                )
            )
            return
        proposal = candidate_contract.proposal
        candidate = InterventionCandidate(
            candidate_id=candidate_contract.node_ref,
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            proposed_band="opportunity",
            target_actor_id=proposal.target_actor_id,
            target_object_id=proposal.realization_request.target_object_id,
            target_environment_id=proposal.realization_request.target_environment_id,
            established_fact_ids=list(proposal.supporting_fact_refs),
            explanation=proposal.title,
            confidence=1.0,
            source="llm",
        )
        feasibility_result = self._feasibility.evaluate(candidate)
        if not feasibility_result.accepted:
            result.outputs.append(
                self._no_action(
                    event,
                    reason="feasibility_rejected:"
                    + ",".join(feasibility_result.reasons),
                )
            )
            result.audit_records.append(
                self._audit(
                    event, status="feasibility_rejected", reason="staging_dispatch"
                )
            )
            return
        dispatch = self._dispatch_output(
            event, candidate, feasibility_result.selected_path
        )
        dispatch.payload["siming_graph_owned"] = True
        result.outputs.extend(
            [
                self._candidate_output(event, candidate),
                self._decision_output(
                    event,
                    candidate,
                    feasibility_result.selected_path,
                    ["staging_complete"],
                    feasibility_result.reasons,
                ),
                dispatch,
            ]
        )
        result.audit_records.append(
            self._audit(event, status="recorded", reason="graph staging complete")
        )

    def _staging_request_output(
        self,
        event: AuthorityEvent,
        candidate: InterventionCandidate,
        request: StagingRequest,
    ) -> SimingOutput:
        return SimingOutput(
            output_type="staging_request",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 4,
            selected_path="character_input_path",
            intervention_band=candidate.proposed_band,
            payload={
                "node_id": request.node_id,
                "obligation_id": request.obligation_id,
                "realization_signature": request.resource_match.realization_signature,
                "target_actor_id": candidate.target_actor_id,
            },
        )

    def _producer_ts_from_bundle(self, bundle: CanonicalPerceptBundle) -> int:
        try:
            return int(str(bundle.query_id).split(":")[-1])
        except ValueError:
            return 0

    # Minimal-intervention order.  A better-documented candidate of the same
    # confidence wins only if it asks for less forceful intervention.
    _BAND_PRECEDENCE = {
        "none": 0,
        "impulse": 1,
        "opportunity": 2,
        "fact_reveal": 3,
        "environment_request": 4,
    }

    def _select_candidate(
        self, evaluated: list[tuple[InterventionCandidate, object, object]]
    ) -> tuple[InterventionCandidate, object, object] | None:
        """Pick one candidate deterministically instead of first-past-the-post.

        Every candidate is evaluated before any is chosen, so the decision no
        longer depends on provider emission order.  Ranking is: higher
        confidence first, then the least forceful band, then ``candidate_id``
        so a retry over the same input set is stable.
        """
        if not evaluated:
            return None
        return min(
            evaluated,
            key=lambda item: (
                -float(getattr(item[0], "confidence", 0.0) or 0.0),
                self._BAND_PRECEDENCE.get(str(item[0].proposed_band), 99),
                item[0].candidate_id,
            ),
        )

    def _outputs_for_candidates(
        self,
        event: AuthorityEvent,
        candidates: list[InterventionCandidate],
        *,
        snapshot: FairnessStateSnapshot,
    ) -> tuple[list[SimingOutput], list[SimingAuditRecord]]:
        audits: list[SimingAuditRecord] = []

        executable: list[tuple[InterventionCandidate, object, object]] = []
        for candidate in candidates:
            policy_result = self._policy.evaluate(candidate, snapshot=snapshot)
            if not policy_result.accepted:
                audits.append(
                    self._audit(
                        event,
                        status="policy_rejected",
                        reason=";".join(policy_result.reasons),
                    )
                )
                continue

            feasibility_result = self._feasibility.evaluate(candidate)
            if not feasibility_result.accepted:
                audits.append(
                    self._audit(
                        event,
                        status="feasibility_rejected",
                        reason=";".join(feasibility_result.reasons),
                    )
                )
                continue

            executable.append((candidate, policy_result, feasibility_result))

        selected = self._select_candidate(executable)
        if selected is not None:
            candidate, policy_result, feasibility_result = selected
            outputs = [
                self._candidate_output(event, candidate),
                self._decision_output(
                    event,
                    candidate,
                    feasibility_result.selected_path,
                    policy_result.reasons,
                    feasibility_result.reasons,
                ),
                self._dispatch_output(
                    event, candidate, feasibility_result.selected_path
                ),
            ]
            audits.append(
                self._audit(
                    event, status="recorded", reason="LLM-assisted candidate accepted"
                )
            )
            return outputs, audits

        audits.append(
            self._audit(event, status="no_action", reason="no executable llm candidate")
        )
        return [self._no_action(event)], audits

    def drain_observatory_messages(self) -> list[dict[str, object]]:
        messages = self._pending_observatory_messages
        self._pending_observatory_messages = []
        return messages

    def restore_observatory_messages(self, messages: list[dict[str, object]]) -> None:
        """Restore durable observability output exactly once after a replay.

        The message payload is already privacy-filtered by the observatory projection;
        this method only requeues the frozen payload and fences duplicate recovery.
        """
        self._assert_siming_owner()
        for message in messages:
            message_digest = digest(message)
            if (message_digest in self._restored_observatory_message_digests
                    or any(digest(existing) == message_digest for existing in self._pending_observatory_messages)):
                continue
            self._restored_observatory_message_digests.add(message_digest)
            self._pending_observatory_messages.append(message)

    def _queue_observatory_message(self, message: dict[str, object]) -> None:
        message_digest = digest(message)
        if any(digest(existing) == message_digest for existing in self._pending_observatory_messages):
            return
        self._pending_observatory_messages.append(message)

    def _fairness_snapshot(self, event: AuthorityEvent) -> SimingOutput:
        return SimingOutput(
            output_type="fairness_snapshot",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 1,
            payload={"source_event_id": event.event_id},
        )

    def _candidate_output(
        self, event: AuthorityEvent, candidate: InterventionCandidate
    ) -> SimingOutput:
        return SimingOutput(
            output_type="intervention_candidate",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 2,
            payload={
                "candidate_id": candidate.candidate_id,
                "proposed_band": candidate.proposed_band,
                "target_actor_id": candidate.target_actor_id,
                "target_object_id": candidate.target_object_id,
                "target_environment_id": candidate.target_environment_id,
                "established_fact_ids": list(candidate.established_fact_ids),
                "explanation": candidate.explanation,
                "confidence": candidate.confidence,
                "reason_tags": list(candidate.reason_tags),
                "source": candidate.source,
            },
        )

    def _decision_output(
        self,
        event: AuthorityEvent,
        candidate: InterventionCandidate,
        selected_path: str,
        policy_reasons: list[str],
        feasibility_reasons: list[str],
    ) -> SimingOutput:
        return SimingOutput(
            output_type="intervention_decision",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 3,
            selected_path=selected_path,
            intervention_band=candidate.proposed_band,
            payload={
                "decision_id": f"decision_{candidate.candidate_id}",
                "candidate_id": candidate.candidate_id,
                "target_actor_id": candidate.target_actor_id,
                "accepted": True,
                "policy_reasons": list(policy_reasons),
                "feasibility_reasons": list(feasibility_reasons),
            },
        )

    def _accept_rule_catalyst(self, event, output, snapshot, result) -> bool:
        # 规则分支与模型候选共用策略和可执行性裁决，事实核心已在 tick 入口先行校验。
        target = output.payload["target_actor_id"]
        refs = list(snapshot.known_fact_ids)
        candidate = InterventionCandidate(
            candidate_id=f"rule:{event.event_id}", room_id=event.room_id,
            scene_id=event.scene_id, zone_id=event.zone_id, causation_id=event.event_id,
            correlation_id=event.correlation_id, proposed_band=output.intervention_band,
            target_actor_id=target, established_fact_ids=refs,
            target_environment_id=output.payload.get("target_environment_id"),
            target_object_id=output.payload.get("target_object_id"),
            reason_tags=list(event.payload.get("reason_tags", [])),
        )
        if target is None and output.selected_path == "character_input_path":
            result.outputs.append(self._no_action(event, reason="no_eligible_actor"))
            result.audit_records.append(self._audit(event, status="policy_rejected", reason="no_eligible_actor"))
            return False
        policy = self._policy.evaluate(candidate, snapshot=snapshot)
        feasibility = self._feasibility.evaluate(candidate) if policy.accepted else None
        if not policy.accepted or not feasibility.accepted:
            status = "policy_rejected" if not policy.accepted else "feasibility_rejected"
            reasons = policy.reasons if not policy.accepted else feasibility.reasons
            result.outputs.append(self._no_action(event, reason=";".join(reasons)))
            result.audit_records.append(self._audit(event, status=status, reason=";".join(reasons)))
            return False
        output.payload.update(evidence_refs=refs or [event.event_id], candidate_ref=candidate.candidate_id,
                              decision_ref=f"decision_{candidate.candidate_id}")
        return True

    def _dispatch_output(
        self,
        event: AuthorityEvent,
        candidate: InterventionCandidate,
        selected_path: str,
    ) -> SimingOutput:
        payload = {
            "presentation_hint": candidate.explanation or "surface established fact",
            "target_actor_id": candidate.target_actor_id,
            "target_object_id": candidate.target_object_id,
            "target_environment_id": candidate.target_environment_id,
        }
        payload.update(evidence_refs=list(candidate.established_fact_ids),
                       candidate_ref=candidate.candidate_id, decision_ref=f"decision_{candidate.candidate_id}")
        if candidate.proposed_band == "impulse":
            payload.update(impulse_axis="narrative", impulse_label=candidate.explanation,
                           situation_snapshot_id=f"fairness:{event.event_id}")
        pressure_hint = str(getattr(candidate, "pressure_hint", "") or "").strip()
        if pressure_hint != "":
            payload["pressure_hint"] = pressure_hint
        salience_boost = getattr(candidate, "salience_boost", None)
        if isinstance(salience_boost, int | float):
            payload["salience_boost"] = min(1.0, max(0.0, float(salience_boost)))
        reason_scope = str(getattr(candidate, "reason_scope", "") or "").strip()
        if reason_scope != "":
            payload["reason_scope"] = reason_scope
        if selected_path == "visual_fact_path":
            payload.update(self._visual_request_evidence(event))
            payload["established_fact_id"] = (
                candidate.established_fact_ids[0]
                if candidate.established_fact_ids
                else str(event.payload.get("established_fact_id", event.event_id))
            )
        return SimingOutput(
            output_type="dispatch_intent",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 4,
            selected_path=selected_path,
            intervention_band=candidate.proposed_band,
            payload=payload,
        )

    def _intervention_candidate(self, event: AuthorityEvent) -> SimingOutput:
        return SimingOutput(
            output_type="intervention_candidate",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 2,
            payload={"candidate_id": f"candidate_{event.event_id}"},
        )

    def _intervention_decision(
        self, event: AuthorityEvent, *, selected_path: str, intervention_band: str
    ) -> SimingOutput:
        return SimingOutput(
            output_type="intervention_decision",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 3,
            selected_path=selected_path,
            intervention_band=intervention_band,
            payload={"decision_id": f"decision_{event.event_id}"},
        )

    @staticmethod
    def _visual_request_evidence(event: AuthorityEvent) -> dict:
        source_key = ("source_visual_fact_event_id" if event.event_type == "visual_fact_event"
                      else "source_fact_event_id")
        return {source_key: event.payload.get("source_visual_fact_event_id") or event.event_id,
                "observability_goal": "make established fact observable",
                "presentation_budget": "subtle"}

    def _visual_fact_dispatch(self, event: AuthorityEvent, snapshot: FairnessStateSnapshot) -> SimingOutput:
        established_fact_id = str(
            event.payload.get("established_fact_id", event.event_id)
        )
        return SimingOutput(
            output_type="dispatch_intent",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 4,
            selected_path="visual_fact_path",
            intervention_band="fact_reveal",
            payload={
                "established_fact_id": established_fact_id,
                **self._visual_request_evidence(event),
                "presentation_hint": "increase observability for established light change",
                "target_actor_id": self._observer_actor(event, snapshot),
                "target_environment_id": event.payload.get("target_environment_id"),
            },
        )

    def _environment_attention_dispatch(self, event: AuthorityEvent, snapshot: FairnessStateSnapshot) -> SimingOutput:
        target_environment_id = event.payload.get("target_environment_id")
        target_object_id = event.payload.get("target_object_id")
        target_label = (
            target_environment_id
            or target_object_id
            or event.payload.get("entity_id")
            or "world state"
        )
        return SimingOutput(
            output_type="dispatch_intent",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 1,
            selected_path="character_input_path",
            intervention_band="fact_reveal",
            payload={
                "presentation_hint": f"notice change around {target_label}",
                "target_actor_id": self._observer_actor(event, snapshot),
                "target_environment_id": target_environment_id,
                "target_object_id": target_object_id,
            },
        )

    def _conversation_fact_reveal(self, event: AuthorityEvent) -> SimingOutput:
        target_actor_id = self._first_payload_entry(event, "candidate_actor_ids")
        target_object_id = self._first_payload_entry(event, "candidate_object_ids")
        target_environment_id = self._first_payload_entry(
            event, "candidate_environment_ids"
        )
        target_label = (
            target_actor_id
            or target_object_id
            or target_environment_id
            or event.source.actor_id
            or "candidate"
        )
        selected_path = (
            "character_input_path" if target_actor_id else "visual_fact_path"
        )
        payload = {
            "presentation_hint": f"watch {target_label}",
            "target_actor_id": target_actor_id,
            "target_object_id": target_object_id,
            "target_environment_id": target_environment_id,
        }
        if selected_path == "visual_fact_path":
            payload["established_fact_id"] = str(
                event.payload.get("candidate_ref")
                or event.payload.get("event_id")
                or event.event_id
            )
        return SimingOutput(
            output_type="dispatch_intent",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 1,
            selected_path=selected_path,
            intervention_band="fact_reveal",
            payload=payload,
        )

    def _no_action(
        self, event: AuthorityEvent, *, reason: str = "no eligible intervention"
    ) -> SimingOutput:
        return SimingOutput(
            output_type="no_action",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=event.event_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 1,
            selected_path="no_action",
            intervention_band="none",
            payload={"reason": reason},
        )

    def _audit(
        self, event: AuthorityEvent, *, status: str, reason: str
    ) -> SimingAuditRecord:
        return SimingAuditRecord(
            audit_id=f"audit_{event.event_id}_{status}",
            room_id=event.room_id,
            correlation_id=event.correlation_id,
            causation_id=event.event_id,
            source_event_id=event.event_id,
            status=status,
            reason=reason,
        )

    def _finalize_tick_state(
        self,
        result: SimingTickResult,
        *,
        effects: SimingStageEffects | None = None,
        event: AuthorityEvent,
        prepared: object | None,
        state_tree: StateTreeSnapshot,
        fairness_snapshot: FairnessStateSnapshot,
        storyline: StorylineStateSnapshot,
        projection: ProjectionRunSnapshot,
        narrative_summary: dict[str, object] | None = None,
        quality_summary: dict[str, object] | None = None,
        guardrail_summary: dict[str, object] | None = None,
    ) -> None:
        self._append_narrative_conflict_output(result, event, projection)
        checkpoint_types = ("post_decision", "post_dispatch")
        for checkpoint_type in checkpoint_types:
            result.checkpoints.append(
                self._read_model_builder.build_checkpoint(
                    state_tree=state_tree,
                    fairness=fairness_snapshot,
                    storyline=storyline,
                    checkpoint_type=checkpoint_type,
                )
            )
        checkpoint_summary = {
            "checkpoint_types": [
                checkpoint.checkpoint_type
                for checkpoint in result.checkpoints
                if checkpoint.correlation_id == state_tree.correlation_id
            ]
        }
        result.read_model = self._read_model_builder.build_read_model(
            state_tree=state_tree,
            fairness=fairness_snapshot,
            storyline=storyline,
            projection=projection,
            audit_records=result.audit_records,
            narrative_summary=narrative_summary,
            quality_summary=quality_summary,
            guardrail_summary=guardrail_summary,
            checkpoint_summary=checkpoint_summary,
        )
        if effects is None:
            self._record_behavior_turn(event, prepared, result)
        elif self._behavior_turn_recorder is not None:
            self._plan_behavior_audit(event, prepared, result, effects)

    def _append_narrative_conflict_output(
        self, result: SimingTickResult, event: AuthorityEvent,
        projection: ProjectionRunSnapshot,
    ) -> None:
        conflict = projection.summary.get("generated_conflict")
        approved_dispatch = next((
            output for output in result.outputs
            if output.output_type == "dispatch_intent"
            and output.selected_path == "character_input_path"
            and output.intervention_band in {"impulse", "opportunity", "fact_reveal"}
            and output.payload.get("target_actor_id")
        ), None)
        if conflict is None or approved_dispatch is None or any(
            output.payload.get("narrative_conflict_generated") is True
            for output in result.outputs
        ):
            return
        actor_ref = str(approved_dispatch.payload["target_actor_id"])
        event_types = {
            "hostile_unit_spawn": "environment.hostile_unit_spawned",
            "resource_shortage": "environment.resource_shortage",
            "political_pressure": "environment.political_pressure",
        }
        conflict_type = conflict["conflict_type"]
        result.outputs.append(SimingOutput(
            output_type="intervention_candidate",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            causation_id=f"{event.event_id}:narrative-conflict",
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts,
            payload={
                "target_actor_id": actor_ref,
                "reason": "narrative_balance_adjustment",
                "conflict_type": conflict_type,
                "suggested_event_type": event_types[conflict_type],
                "narrative_conflict_generated": True,
            },
        ))

    def _record_behavior_turn(self, event: AuthorityEvent, prepared: object | None, result: SimingTickResult) -> None:
        if self._behavior_turn_recorder is None:
            return
        with self._behavior_turn_lock:
            self._record_behavior_turn_locked(event, prepared, result)

    def _behavior_cache_key(self, key: bytes, *, remember: bool = False) -> bytes | int:
        parts = _behavior_correlation_parts(key)
        if parts is None:
            return key
        prefix, tick = parts
        index = self._behavior_correlation_prefixes.get(prefix)
        if index is None:
            if not remember or len(self._behavior_correlation_prefixes) >= 64:
                return key
            index = len(self._behavior_correlation_prefixes)
            self._behavior_correlation_prefixes[prefix] = index
        # 六位前缀索引与任意精度序号拼接，无哈希截断或数值范围损失。
        return (tick << 6) | index

    def _record_population_behavior_turn(
        self,
        event: AuthorityEvent,
        cadence: PopulationCadenceInput,
        read_set: PopulationReadSet,
        cycle: object,
        result: SimingTickResult,
    ) -> None:
        """记录 population 专用紧凑审计，不复制 roster projection。"""
        if self._behavior_turn_recorder is None:
            return
        with self._behavior_turn_lock:
            correlation_key = _behavior_correlation_key(event.correlation_id)
            if self._behavior_cache_key(correlation_key) in self._recorded_behavior_turn_correlations:
                return
            resolver = self._behavior_turn_scope_resolver
            scope = (
                resolver(event)
                if callable(resolver)
                else HeavenlyGraphScope(
                    world_id="world:demo",
                    session_id="session:demo",
                    story_branch_id="branch:main",
                )
            )
            report = cycle.report
            stats = cycle.cognition_stats
            audits = tuple(
                audit
                for audit in result.audit_records
                if audit.correlation_id == event.correlation_id
            )
            accepted = cycle.status == "accepted"
            compact_turn_ref = (
                f"siming:{event.correlation_id}:population-compact:v1"
            )
            request = BehaviorTurnRecordRequest.from_legacy_projection(
                legacy_reader_ref="legacy:siming-population-behavior-turn:v1",
                turn_id=compact_turn_ref,
                scope=scope,
                valid_at=event.producer_ts,
                recorded_at=event.producer_ts,
                policy_revision=cadence.policy_revision,
                source_revision_vector=GraphRevisionVector(
                    source_revision=cadence.cadence_source_revision
                ),
                scope_digest="scope:siming-population",
                provenance=GraphProvenance(
                    source_kind="authority_event",
                    source_ref=event.event_id,
                    causation_id=event.causation_id,
                    correlation_id=event.correlation_id,
                    producer_system="siming_runtime",
                ),
                transaction_id=f"siming-behavior-turn:{compact_turn_ref}",
                idempotency_key=f"siming-behavior-turn:{compact_turn_ref}",
                stages=(
                    BehaviorTurnStageRecord(
                        stage="context",
                        source_refs=(event.event_id,),
                        payload={
                            "cadence_id": cadence.cadence_id,
                            "window_start": cadence.window_start,
                            "window_end": cadence.window_end,
                            "projection_count": len(read_set.projections),
                            "read_set_digest": read_set.read_set_digest,
                        },
                    ),
                    BehaviorTurnStageRecord(
                        stage="interpretation",
                        source_refs=(read_set.read_set_digest,),
                        payload={
                            "b0_advanced": stats.b0_advanced,
                            "active_actors": stats.active_actors,
                            "deep_selected": stats.deep_selected,
                            "deep_deferred": stats.deep_deferred,
                        },
                    ),
                    BehaviorTurnStageRecord(
                        stage="goal",
                        source_refs=(event.event_id,),
                        payload={"event_family": event.event_type},
                    ),
                    BehaviorTurnStageRecord(
                        stage="intent",
                        source_refs=(report.result_digest,),
                        payload={"owner_intent_count": report.owner_intent_count},
                    ),
                    BehaviorTurnStageRecord(
                        stage="execution",
                        outcome="accepted" if accepted else "rejected",
                        source_refs=(report.result_digest,),
                        payload={
                            "owner_receipt_count": len(cycle.owner_receipts),
                            "continuity_receipt_count": len(cycle.continuity_receipts),
                            "append_count": cycle.production_append_count,
                        },
                    ),
                    BehaviorTurnStageRecord(
                        stage="settlement",
                        outcome="committed" if accepted else "rejected",
                        source_refs=(report.batch_ref,),
                        payload={"status": cycle.status, "reason": cycle.reason},
                    ),
                    BehaviorTurnStageRecord(
                        stage="evaluation",
                        source_refs=tuple(audit.audit_id for audit in audits),
                        payload={"audit_count": len(audits)},
                    ),
                    BehaviorTurnStageRecord(
                        stage="policy",
                        source_refs=(cadence.policy_revision,),
                        payload={
                            "policy_revision": cadence.policy_revision,
                            "selector_revision": cadence.selector_revision,
                            "ruleset_revision": cadence.ruleset_revision,
                        },
                    ),
                ),
            )
            if not self._behavior_turn_recorder.has_recorded_turn(request):
                self._behavior_turn_recorder.record(request)
            self._recorded_behavior_turn_correlations.add(self._behavior_cache_key(correlation_key, remember=True))

    def _record_behavior_turn_locked(self, event: AuthorityEvent, prepared: object | None, result: SimingTickResult) -> None:
        correlation_key = _behavior_correlation_key(event.correlation_id)
        if self._behavior_cache_key(correlation_key) in self._recorded_behavior_turn_correlations:
            return
        request = self.plan_behavior_turn(event, prepared, result)
        if not self._behavior_turn_recorder.has_recorded_turn(request):
            self._behavior_turn_recorder.record(request)
        self._recorded_behavior_turn_correlations.add(self._behavior_cache_key(correlation_key, remember=True))

    def _plan_behavior_audit(self, event, prepared, result, effects):
        request = self.plan_behavior_turn(event, prepared, result)
        if not self._behavior_turn_recorder.has_recorded_turn(request):
            effects.batches.append(self._behavior_turn_recorder.plan_record(request))

    def plan_behavior_turn(
        self, event: AuthorityEvent, prepared: object | None, result: SimingTickResult
    ) -> BehaviorTurnRecordRequest:
        resolver = self._behavior_turn_scope_resolver
        if callable(resolver):
            scope = resolver(event)
        else:
            scope = HeavenlyGraphScope(
                world_id="world:demo",
                session_id="session:demo",
                story_branch_id="branch:main",
            )
        output_payload = [output.model_dump(mode="json") for output in result.outputs if output.correlation_id == event.correlation_id]
        audit_payload = [audit.model_dump(mode="json") for audit in result.audit_records if audit.correlation_id == event.correlation_id]
        prepared_payload = prepared.model_dump(mode="json") if hasattr(prepared, "model_dump") else {}
        return BehaviorTurnRecordRequest.from_legacy_projection(
                legacy_reader_ref="legacy:siming-behavior-turn:v1",
                turn_id=f"siming:{event.correlation_id}",
                scope=scope,
                valid_at=event.producer_ts,
                recorded_at=event.producer_ts,
                policy_revision="policy:siming-runtime:v1",
                source_revision_vector=GraphRevisionVector(source_revision=event.producer_ts),
                scope_digest="scope:siming-authority",
                provenance=GraphProvenance(
                    source_kind="authority_event",
                    source_ref=event.event_id,
                    causation_id=event.causation_id,
                    correlation_id=event.correlation_id,
                    producer_system="siming_runtime",
                ),
                transaction_id=f"siming-behavior-turn:{event.correlation_id}",
                idempotency_key=f"siming-behavior-turn:{event.correlation_id}",
                stages=(
                    BehaviorTurnStageRecord(stage="context", source_refs=(event.event_id,), payload=event.payload),
                    BehaviorTurnStageRecord(stage="interpretation", source_refs=(event.event_id,), payload={"prepared_context": prepared_payload}),
                    BehaviorTurnStageRecord(stage="goal", source_refs=tuple(audit.audit_id for audit in result.audit_records), payload={"event_family": event.event_type}),
                    BehaviorTurnStageRecord(stage="intent", source_refs=tuple(output.output_type for output in result.outputs), payload={"candidate_count": len(output_payload)}),
                    BehaviorTurnStageRecord(stage="execution", source_refs=tuple(output.output_type for output in result.outputs), payload={"outputs": output_payload}),
                    BehaviorTurnStageRecord(stage="settlement", outcome="committed" if event.event_type.endswith("result_event") else "recorded", source_refs=(event.event_id,), payload={"event_type": event.event_type}),
                    BehaviorTurnStageRecord(stage="evaluation", source_refs=tuple(audit.audit_id for audit in result.audit_records), payload={"audits": audit_payload}),
                    BehaviorTurnStageRecord(stage="policy", source_refs=tuple(audit.audit_id for audit in result.audit_records), payload={"policy_revision": "policy:siming-runtime:v1"}),
                ),
        )

    def _narrative_summary_for(
        self, narrative: NarrativeCoreResult
    ) -> dict[str, object]:
        obligations = [
            {
                "obligation_type": obligation.obligation_type,
                "source_event_id": obligation.source_event_id,
                "target_refs": list(obligation.target_refs[:4]),
                "status": obligation.status,
            }
            for obligation in narrative.ledger.obligations[:5]
        ]
        intervention_seeds = [
            {
                "seed_type": seed.seed_type,
                "basis_obligation_refs": list(seed.basis_obligation_refs[:4]),
                "basis_fact_refs": list(seed.basis_fact_refs[:4]),
                "target_refs": list(seed.target_refs[:4]),
                "suggested_band": seed.suggested_band,
            }
            for seed in narrative.seeds[:5]
        ]
        return {
            "pressure_level": narrative.state.pressure_level,
            "open_obligation_count": len(narrative.ledger.obligations),
            "intervention_seed_count": len(narrative.seeds),
            "seed_types": [seed.seed_type for seed in narrative.seeds],
            "obligations": obligations,
            "intervention_seeds": intervention_seeds,
        }

    def _quality_summary_for(self, quality: QualityMonitorResult) -> dict[str, object]:
        return {
            "quality_signal_count": len(quality.signals),
            "quality_risk_tags": list(quality.risk_tags),
            "quality_dimensions": sorted(quality.snapshot.dimensions.keys()),
        }

    def _guardrail_summary_for(
        self, guardrail_results: list[GuardrailResult]
    ) -> dict[str, object]:
        return {
            "guardrail_statuses": [
                "accepted" if guardrail_result.accepted else "rejected"
                for guardrail_result in guardrail_results
            ],
            "guardrail_reasons": [
                reason
                for guardrail_result in guardrail_results
                for reason in guardrail_result.reasons
            ],
        }

    def _guardrail_rejection_reason(
        self, guardrail_results: list[GuardrailResult]
    ) -> str | None:
        reasons = [
            reason
            for guardrail_result in guardrail_results
            if not guardrail_result.accepted
            for reason in guardrail_result.reasons
        ]
        if not reasons:
            return None
        return "guardrail_rejected:" + ",".join(sorted(set(reasons)))

    def _policy_snapshot_for_event(
        self,
        event: AuthorityEvent,
        snapshot: FairnessStateSnapshot,
    ) -> FairnessStateSnapshot:
        # S8: explicit roster membership takes precedence over event target hints.
        actors = set(snapshot.eligible_actor_ids)
        if self._actor_roster_resolver is not None:
            roster = set(self._actor_roster_resolver(event))
            # An ambient fact's source is already an observer, not a reveal target.
            actors = actors & roster if actors else roster - {event.source.actor_id}
        actors.difference_update(snapshot.blocked_actor_ids)
        return snapshot.model_copy(update={"eligible_actor_ids": sorted(actors)})

    @staticmethod
    def _observer_actor(event: AuthorityEvent, snapshot: FairnessStateSnapshot) -> str | None:
        actors = snapshot.eligible_actor_ids
        requested = event.payload.get("target_actor_id")
        return requested if requested in actors else next(iter(actors), None)

    def _is_light_drop(self, event: AuthorityEvent) -> bool:
        return (
            event.event_type == "visual_fact_event"
            and event.payload.get("fact_type") == "light_level_drop"
        )

    def _is_environment_attention_event(self, event: AuthorityEvent) -> bool:
        if event.event_type != "esm_result_event":
            return False
        return event.payload.get("result_type") == "environment_state_result" and bool(
            event.payload.get("target_environment_id")
        )

    def _has_conversation_candidate(self, event: AuthorityEvent) -> bool:
        return any(
            self._first_payload_entry(event, field) is not None
            for field in (
                "candidate_actor_ids",
                "candidate_object_ids",
                "candidate_environment_ids",
            )
        )

    def _first_payload_entry(self, event: AuthorityEvent, field: str) -> str | None:
        value = event.payload.get(field)
        if not isinstance(value, list) or not value:
            return None
        first = value[0]
        if first is None:
            return None
        text = str(first)
        return text or None

    def _target_ref_for(self, event: AuthorityEvent) -> str:
        for key in (
            "target_actor_id",
            "target_object_id",
            "target_environment_id",
            "entity_id",
        ):
            value = str(event.payload.get(key, "") or "")
            if value != "":
                return value
        if event.source.actor_id:
            return event.source.actor_id
        return ""

    def _fairness_summary_for(self, event: AuthorityEvent) -> str:
        if event.event_type == "visual_fact_event":
            return "visibility imbalance detected around %s" % (
                self._target_ref_for(event) or "scene"
            )
        return "scene balance reviewed for %s" % (event.event_type or "event")

    def _candidate_summary_for(self, event: AuthorityEvent) -> str:
        return "candidate for %s" % (self._target_ref_for(event) or event.event_type)

    def _decision_summary_for(
        self, event: AuthorityEvent, *, selected_path: str, intervention_band: str
    ) -> str:
        return "%s via %s" % (intervention_band or "none", selected_path or "no_action")

    def _queue_snapshot(
        self,
        *,
        messages: list[dict] | None = None,
        source_event: AuthorityEvent,
        fairness_summary: str,
        intervention_candidate: str,
        intervention_decision: str,
        selected_path: str,
        intervention_band: str,
        target_ref: str,
        reason_summary: str,
        downstream_status: str,
        no_action_reason: str,
    ) -> None:
        snapshot = self._observatory_projection.project_snapshot(
            source_event=source_event,
            fairness_summary=fairness_summary,
            intervention_candidate=intervention_candidate,
            intervention_decision=intervention_decision,
            selected_path=selected_path,
            intervention_band=intervention_band,
            target_ref=target_ref,
            reason_summary=reason_summary,
            downstream_status=downstream_status,
            no_action_reason=no_action_reason,
        )
        message = {
            "message_type": "siming_debug_snapshot",
            "payload": snapshot.model_dump(exclude_none=True),
        }
        if messages is None:
            self._queue_observatory_message(message)
        else:
            messages.append(message)

    def _queue_event(
        self,
        *,
        messages: list[dict] | None = None,
        source_event: AuthorityEvent,
        stage: str,
        summary: str,
        selected_path: str,
        intervention_band: str,
        target_ref: str,
        reason_summary: str,
        downstream_status: str,
        no_action_reason: str,
    ) -> None:
        event = self._observatory_projection.project_event(
            source_event=source_event,
            stage=stage,
            summary=summary,
            selected_path=selected_path,
            intervention_band=intervention_band,
            target_ref=target_ref,
            reason_summary=reason_summary,
            downstream_status=downstream_status,
            no_action_reason=no_action_reason,
        )
        message = {
            "message_type": "siming_debug_event",
            "payload": event.model_dump(exclude_none=True),
        }
        if messages is None:
            self._queue_observatory_message(message)
        else:
            messages.append(message)

    @property
    def pending_count(self) -> int:
        return len(self._siming_pending)

    def _new_frame(self, siming_input: SimingInput, *, synchronous: bool = False,
                   result: SimingTickResult | None = None) -> SimingTurnFrame:
        inline_cadence = (synchronous and siming_input.input_type == "population_cadence_input"
                          and self._population_capability is not None)
        # 同步人口分支在当前 owner 调用内只读输入且不保留帧，避免重复复制全人口投影。
        # 模型阶段及异步入口仍冻结完整输入，不能借用跨等待边界的可变对象。
        frame = SimingTurnFrame(turn_id=uuid4().hex,
            siming_input=siming_input if inline_cadence else siming_input.model_copy(deep=True), synchronous=synchronous)
        if result is not None:
            frame.result = result
        # 无模型 owner 分支不占 provider 活跃帧，也不被四个等待中的模型阻塞。
        if siming_input.input_type in {"siming_staging_ack", "esm.feasibility_response", "esm.constraint_state"} or (
            siming_input.input_type == "population_cadence_input" and self._population_capability is not None
        ):
            return frame
        room_key = self._room_key(frame)
        if any(self._room_key(item) == room_key for item in self._siming_pending.values()):
            raise ValueError("siming_room_busy")
        if len(self._siming_pending) >= 4:
            raise ValueError("siming_pending_full")
        self._siming_pending[frame.turn_id] = frame
        return frame

    def _room_key(self, frame: SimingTurnFrame) -> str:
        event = frame.siming_input.source_event
        scope = SimingHeavenlyRuntimeSupport._scope_for(event).model_dump(mode="json")
        return digest({key: scope[key] for key in ("world_id", "session_id", "story_branch_id", "room_id")})

    def prepare_tick(self, siming_input: SimingInput, *, timeout_seconds: float = 30.0) -> SimingAdvance:
        self._assert_siming_owner()
        import math
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("siming_deadline_invalid")
        # 异步入口必须显式注入纯读权威 pin，不能借用旧同步工具的宽松配置。
        if siming_input.input_type != "population_cadence_input" and (self._source_pin_reader is None or self._actor_pin_reader is None):
            raise ValueError("siming_pin_reader_required")
        frame = self._new_frame(siming_input)
        frame.expires_at = time.time() + timeout_seconds
        try:
            self._start_tick(frame)
            return self._advance_frame(frame, time.monotonic() + timeout_seconds)
        except BaseException:
            self._siming_pending.pop(frame.turn_id, None)
            raise

    @staticmethod
    def _provider_identity(provider):
        return {"type": type(provider).__module__ + "." + type(provider).__qualname__,
                "route": getattr(provider, "route_id", ""), "model": getattr(provider, "_model", ""),
                "routes": [SimingRuntime._provider_identity(item) for item in getattr(provider, "providers", [])]}

    def _capture_siming_pin(self, frame):
        event = frame.siming_input.source_event
        provider = self._heavenly_support._llm_provider if frame.stage == "adaptive" else self._llm_provider
        pin = {
            "source": event.model_dump(mode="json"), "scope": SimingHeavenlyRuntimeSupport._scope_for(event).model_dump(mode="json"),
            "source_live": self._source_pin_reader(event.model_copy(deep=True)) if self._source_pin_reader else None,
            "roster": sorted(set(self._actor_roster_resolver(event))) if self._actor_roster_resolver else None,
            "actors": {actor: self._actor_pin_reader(actor) for actor in frame.actor_ids} if self._actor_pin_reader else {},
            "provider": self._provider_identity(provider), "schema": 1,
            "fact_core": digest([state.model_dump(mode="json") for state in self._fact_core.snapshots_for_room(event.room_id)]),
            "policy": {"dimensions": [asdict(item) for item in self._feature_registry.fairness_dimensions()],
                       "mappings": {key: asdict(value) for key, value in self._feature_registry._policy_mappings.items()}},
            # 注入的决策 policy 可以使用独立 registry，必须冻结实际 evaluate 读取的配置。
            "decision_policy": {
                "type": type(self._policy).__module__ + "." + type(self._policy).__qualname__,
                "unsafe_reason_tags": sorted(self._policy.UNSAFE_REASON_TAGS),
                "mappings": {key: asdict(value) for key, value in self._policy._feature_registry._policy_mappings.items()},
            },
            "narrative": [self._narrative_core._revision_by_room.get(event.room_id, 0), self._narrative_core._open_counts_by_room.get(event.room_id, 0)],
            "request": None if frame.request is None else frame.request.model_dump(mode="json"),
        }
        if frame.stage == "adaptive" and frame.heavenly_frame is not None:
            pin["heavenly"] = self._heavenly_support.capture_prepared_pin(frame.heavenly_frame)
        # 同步复制，注入 reader 返回的可变容器不得改变旧 pin。
        import json
        return json.loads(json_bytes(pin))

    def capture_plan_pin(self, plan: SimingAcceptedPlan) -> dict:
        self._assert_siming_owner()
        pin = self._capture_siming_pin(plan.after)
        prepared = plan.after.prepared
        if prepared is not None and prepared.get("compiled_context") is not None:
            pin["heavenly"] = self._heavenly_support.capture_prepared_pin({
                "event": plan.after.observed[-1].authority_event.model_dump(mode="json"),
                "context": prepared["compiled_context"],
            })
        return pin

    def _advance_frame(self, frame, deadline):
        if frame.stage == "completed":
            self._siming_pending.pop(frame.turn_id, None)
            return SimingAdvance(status="completed", result=frame.result)
        frame.pin = self._capture_siming_pin(frame)
        event = frame.siming_input.source_event
        scope_key = digest(SimingHeavenlyRuntimeSupport._scope_for(event).model_dump(mode="json"))
        attempt = frame.job.attempt + 1 if frame.job is not None and frame.job.stage == frame.stage else 1
        job = PreparedSimingJob(turn_id=frame.turn_id, source_event_id=event.event_id, stage=frame.stage, attempt=attempt,
            token=uuid4().hex, generation=self._siming_generation,
            request_json=frame.request.model_dump_json().encode("utf-8"), pin_digest=digest(frame.pin),
            idempotency_key=f"{scope_key}/{event.event_id}/{frame.stage}", deadline=deadline)
        frame.job = job
        return SimingAdvance(status="pending", job=job)

    def _resume_tick(self, frame, completion, effects=None):
        if frame.stage == "adaptive":
            if effects is None:
                prepared = self._heavenly_support.finish_prepare(frame.heavenly_frame, completion)
            else:
                preparation = self._heavenly_support.plan_finish_prepare(frame.heavenly_frame, completion)
                prepared = preparation.prepared
                effects.batches.extend(preparation.batches)
            frame.prepared = prepared.model_dump(mode="json")
            self._after_heavenly(frame, effects)
            return
        event = frame.siming_input.source_event
        audits = []
        if completion.error == "SimingLlmProviderTimeout":
            audits = [self._audit(event, status="llm_timeout", reason="LLM provider timed out")]
        elif completion.error in {"SimingLlmProviderInvalidOutput", "ValueError"}:
            audits = [self._audit(event, status="llm_invalid_output", reason=completion.message)]
        elif completion.error:
            from app.services.siming_llm_provider import SimingLlmProviderError
            raise SimingLlmProviderError(completion.message)
        self._finish_candidate(frame, completion.candidates, audits, effects)

    def plan_initial(self, siming_input: SimingInput) -> SimingAcceptedPlan:
        self._assert_siming_owner()
        if siming_input.input_type == "population_cadence_input":
            raise ValueError("siming_initial_plan_not_supported")
        frame = SimingTurnFrame(turn_id=uuid4().hex, siming_input=siming_input.model_copy(deep=True))
        effects = SimingStageEffects(fact_core_states=self._fact_core.snapshots_for_room(siming_input.source_event.room_id))
        if self._heavenly_support is not None:
            effects.batches.extend(self._heavenly_support.plan_authority_outcome(siming_input.source_event).batches)
        self._start_tick(frame, effects)
        return SimingAcceptedPlan(after=frame, effects=effects)

    def _post_tick_validation(self, state_tree, situation, narrative, room_state) -> None:
        findings = self._consistency_validator.validate(
            state_tree, situation, narrative, current_tick=state_tree.sim_tick_ts,
            narrative_state=room_state,
        )
        if findings:
            import logging
            logging.getLogger(__name__).error("siming_state_inconsistent:%s", findings)
            raise SimingConsistencyError(findings)

    def install_planned_state(self, effects: SimingStageEffects) -> None:
        self._assert_siming_owner()
        if effects.global_situation is not None:
            if effects.state_tree is None or effects.narrative_snapshot is None or effects.narrative_state is None:
                raise ValueError("siming_consistency_projection_missing")
            self._post_tick_validation(effects.state_tree, effects.global_situation,
                effects.narrative_snapshot, effects.narrative_state)
        for state in effects.fact_core_states:
            self._fact_core.install_snapshot(state)
        if effects.narrative_state is not None:
            self._narrative_core.install_room_state(effects.narrative_state)
        if effects.narrative_snapshot is not None:
            self._last_narrative_snapshot = effects.narrative_snapshot
        if effects.state_tree is not None:
            self._state_tree.install_snapshot(effects.state_tree)
        if effects.global_situation is not None:
            self._global_situation.install_snapshot(effects.global_situation)
            self._last_situation_snapshot = effects.global_situation
        if effects.storyline is not None:
            self._storyline_state.install_snapshot(effects.storyline)
            self._record_storyline_history(effects.storyline)
            self._cache_storyline_opportunities(effects.storyline)
        if effects.obligation_ledger is not None:
            self._obligation_ledger.install_snapshot(effects.obligation_ledger)
        if effects.global_situation is not None:
            self._save_projection_checkpoint(
                effects.state_tree, effects.global_situation,
                effects.narrative_snapshot, effects.narrative_state,
            )

    def _save_projection_checkpoint(self, tree, situation, narrative, room_state) -> None:
        if self._data_layer is not None and all((tree, situation, narrative, room_state)):
            self._data_layer.record_projection(tree, situation, narrative, room_state)

    def _install_checkpoint_projections(self, checkpoint: StateTreeCheckpoint) -> None:
        tree = StateTreeSnapshot.model_validate(checkpoint.scoped_state)
        from app.services.siming_global_situation import SimingGlobalSituationSnapshot
        from app.models.siming_narrative import NarrativeRoomState, NarrativeStateSnapshot

        situation = SimingGlobalSituationSnapshot.model_validate(checkpoint.public_situation)
        narrative = NarrativeStateSnapshot.model_validate(checkpoint.narrative_state["snapshot"])
        room_state = NarrativeRoomState.model_validate(checkpoint.narrative_state["room_state"])
        self._state_tree.install_snapshot(tree)
        self._global_situation.install_snapshot(situation)
        self._narrative_core.install_room_state(room_state)
        self._last_situation_snapshot = situation
        self._last_narrative_snapshot = narrative

    def restore_checkpoint(
        self, actor_ref: str, scene_id: str, checkpoint_id: str | None = None,
        incremental_events: list[AuthorityEvent] | None = None,
    ) -> StateTreeCheckpoint:
        if self._data_layer is None:
            raise ValueError("checkpoint_store not configured")
        # 数据层重建完整检查点，当前运行时负责安装投影。
        checkpoint = self._data_layer.catch_up_from_checkpoint(
            actor_ref, scene_id, checkpoint_id, incremental_events,
        )
        self._install_checkpoint_projections(checkpoint)
        return checkpoint

    def _replay_checkpoint_event(self, event: AuthorityEvent):
        from app.services.siming_event_consumer import SimingEventConsumer

        inputs = SimingEventConsumer().handle_event(event)
        if not inputs:
            return None
        self.tick(inputs)
        tree = self._state_tree.latest_snapshot
        situation = getattr(self, "_last_situation_snapshot", None)
        if tree is None or situation is None:
            return None
        from app.models.siming_narrative import NarrativeRoomState

        narrative_state = self._narrative_core._revision_by_room.get(event.room_id, 0)
        narrative_open_count = self._narrative_core._open_counts_by_room.get(event.room_id, 0)
        snapshot = getattr(self, "_last_narrative_snapshot", None)
        if snapshot is None:
            return None
        return tree, situation, snapshot, NarrativeRoomState(
            room_id=event.room_id, revision=narrative_state, open_count=narrative_open_count,
        )

    def _record_storyline_history(self, storyline: StorylineStateSnapshot) -> None:
        if storyline.snapshot_id in self._recorded_storyline_snapshots:
            return
        self._recorded_storyline_snapshots.add(storyline.snapshot_id)
        for marker in storyline.markers:
            if marker.status != "active":
                continue
            obligation_type = {
                "conflict": "rising_conflict",
                "opportunity": "open_opportunity",
            }.get(marker.marker_type, marker.marker_type)
            self._storyline_history.append({
                "snapshot_id": storyline.snapshot_id,
                "obligation_type": obligation_type,
                "phase": storyline.active_phase,
            })

    def _enrich_storyline_projection(self, storyline, state_tree, projection, *, cache_markers=True):
        active_markers = [marker for marker in storyline.markers if marker.status == "active"]
        if cache_markers:
            self._cache_storyline_opportunities(storyline)
        cached_ids = {item.opportunity_id for item in self._opportunity_graph.query_top_k(100)}
        opportunities = [
            {
                "opportunity_id": item.opportunity_id,
                "obligation_type": item.obligation_type,
                "actor_refs": list(item.actor_refs),
                "preconditions": list(item.preconditions),
                "weight": item.weight,
                "selected_count": item.selected_count,
            }
            for item in self._opportunity_graph.query_top_k()
        ]
        for marker in active_markers:
            if marker.marker_id in cached_ids:
                continue
            obligation_type = {
                "conflict": "rising_conflict",
                "opportunity": "open_opportunity",
            }.get(marker.marker_type, marker.marker_type)
            opportunities.append({
                "opportunity_id": marker.marker_id,
                "obligation_type": obligation_type,
                "actor_refs": list(marker.entity_refs),
                "preconditions": ["active_storyline_marker"],
                "weight": 1.0 if marker.marker_type == "conflict" else 0.8,
                "selected_count": 0,
            })
        issues = self.check_narrative_balance(
            additional_history=self._current_storyline_history(storyline))
        summary = dict(projection.summary)
        summary["story_opportunity_candidates"] = opportunities[:5]
        summary["balance_issues"] = [issue.model_dump(mode="json") for issue in issues]
        conflict_issue = next(
            (issue for issue in issues if issue.issue_type == "lacking_conflicts" and issue.severity > 0.5),
            None,
        )
        if conflict_issue is not None:
            generated = self.generate_conflict_if_needed(state_tree.character.node_id,
                state_tree.environment.summary, storyline.world_ts)
            if generated is not None:
                summary["generated_conflict"] = generated
        return projection.model_copy(update={"summary": summary})

    def _cache_storyline_opportunities(self, storyline: StorylineStateSnapshot) -> None:
        for marker in storyline.markers:
            if marker.status != "active":
                continue
            self._opportunity_graph.add_opportunity(StoryOpportunity(
                opportunity_id=marker.marker_id,
                obligation_type={
                    "conflict": "rising_conflict",
                    "opportunity": "open_opportunity",
                }.get(marker.marker_type, marker.marker_type),
                actor_refs=list(marker.entity_refs),
                preconditions=["active_storyline_marker"],
                weight=1.0 if marker.marker_type == "conflict" else 0.8,
                generated_at=storyline.world_ts,
            ))

    @staticmethod
    def _current_storyline_history(storyline: StorylineStateSnapshot) -> list[dict[str, object]]:
        return [
            {
                "obligation_type": {
                    "conflict": "rising_conflict",
                    "opportunity": "open_opportunity",
                }.get(marker.marker_type, marker.marker_type),
                "phase": storyline.active_phase,
            }
            for marker in storyline.markers
            if marker.status == "active"
        ]

    def plan_accepted(
        self, frozen_frame: bytes, completion: SimingProviderCompletion
    ) -> SimingAcceptedPlan:
        self._assert_siming_owner()
        frame = SimingTurnFrame.model_validate_json(frozen_frame)
        if frame.stage not in {"candidate", "adaptive"}:
            raise ValueError("siming_accepted_stage_not_supported")
        if frame.job is None or completion.request_digest != hashlib.sha256(frame.job.request_json).hexdigest():
            raise ValueError("siming_accepted_request_mismatch")
        effects = SimingStageEffects(fact_core_states=self._fact_core.snapshots_for_room(frame.siming_input.source_event.room_id))
        self._resume_tick(frame, completion, effects)
        return SimingAcceptedPlan(after=frame, effects=effects)

    def validate_completion(
        self, job: PreparedSimingJob, completion_json: bytes
    ) -> SimingCompletionValidation:
        """只读验证；durable 接受方落盘后才可计算和应用后续效果。"""
        self._assert_siming_owner()
        frame = self._siming_pending.get(job.turn_id)
        if frame is None or frame.job != job or job.generation != self._siming_generation:
            return SimingCompletionValidation(status="zero_write", reason="stale_token")
        completion = SimingProviderCompletion.model_validate_json(completion_json)
        reason = ""
        if completion.request_digest != hashlib.sha256(job.request_json).hexdigest():
            reason = "request_mismatch"
        elif time.monotonic() >= job.deadline:
            reason = "deadline"
        elif digest(self._capture_siming_pin(frame)) != job.pin_digest:
            reason = "stale_pin"
        elif frame.stage == "adaptive" and not completion.error and not self._heavenly_support.completion_within_prepared(frame.heavenly_frame, completion, frame.pin["heavenly"]):
            reason = "outside_frozen_read_set"
        if reason:
            return SimingCompletionValidation(status="zero_write", reason=reason)
        return SimingCompletionValidation(status="accepted", completion=completion)

    def commit_provider_result(self, job: PreparedSimingJob, completion_json: bytes) -> SimingAdvance:
        self._assert_siming_owner()
        payload_digest = hashlib.sha256(completion_json).hexdigest()
        key = (job.generation, job.token)
        receipt = self._siming_receipts.get(key)
        if receipt is not None:
            previous_digest, advance = receipt
            if previous_digest != payload_digest:
                return SimingAdvance(status="zero_write", reason="completion_conflict")
            # replayed job 已交付，协调器不得再次 submit。
            return advance.model_copy(update={"replayed": True}, deep=True)
        frame = self._siming_pending.get(job.turn_id)
        if frame is None or frame.job != job or job.generation != self._siming_generation:
            return SimingAdvance(status="zero_write", reason="stale_token")
        try:
            validation = self.validate_completion(job, completion_json)
            if validation.status == "zero_write":
                advance = SimingAdvance(status="zero_write", reason=validation.reason)
            else:
                self._resume_tick(frame, validation.completion)
                advance = self._advance_frame(frame, job.deadline)
            if advance.status != "pending":
                self._siming_pending.pop(job.turn_id, None)
            self._siming_receipts[key] = (payload_digest, advance.model_copy(deep=True))
            while len(self._siming_receipts) > 32:
                self._siming_receipts.popitem(last=False)
            return advance
        except BaseException:
            self._siming_pending.pop(job.turn_id, None)
            raise

    def cancel_turn(self, turn_id: str) -> bool:
        self._assert_siming_owner()
        return self._siming_pending.pop(turn_id, None) is not None

    def reset_turns(self) -> None:
        self._assert_siming_owner()
        self._siming_generation = uuid4().hex
        self._siming_pending.clear()
        self._siming_receipts.clear()

    def export_turn(self, turn_id: str) -> bytes:
        self._assert_siming_owner()
        return self._siming_pending[turn_id].model_dump_json().encode("utf-8")

    def register_planned_turn(self, frozen_json: bytes, *, expires_at: float,
                              timeout_seconds: float = 30.0) -> SimingAdvance:
        """注册已应用领域计划的下一请求；不重放初始业务或执行 provider。"""
        self._assert_siming_owner()
        import math
        frame = SimingTurnFrame.model_validate_json(frozen_json)
        if frame.synchronous or frame.stage not in {"candidate", "adaptive"} or frame.request is None:
            raise ValueError("siming_frame_not_pending")
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0 or not math.isfinite(expires_at):
            raise ValueError("siming_deadline_invalid")
        if self._source_pin_reader is None or self._actor_pin_reader is None:
            raise ValueError("siming_pin_reader_required")
        wall_now = time.time()
        remaining = min(timeout_seconds, expires_at - wall_now)
        if remaining <= 0:
            return SimingAdvance(status="zero_write", reason="deadline")
        if len(self._siming_pending) >= 4 or any(self._room_key(item) == self._room_key(frame) for item in self._siming_pending.values()):
            raise ValueError("siming_room_busy")
        frame.turn_id = uuid4().hex
        frame.expires_at = wall_now + remaining
        self._siming_pending[frame.turn_id] = frame
        try:
            return self._advance_frame(frame, time.monotonic() + remaining)
        except BaseException:
            self._siming_pending.pop(frame.turn_id, None)
            raise

    def restore_turn(self, frozen_json: bytes, *, timeout_seconds: float = 30.0) -> SimingAdvance:
        self._assert_siming_owner()
        import math
        frame = SimingTurnFrame.model_validate_json(frozen_json)
        if frame.synchronous or frame.stage not in {"candidate", "adaptive"} or frame.job is None:
            raise ValueError("siming_frame_not_pending")
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("siming_deadline_invalid")
        if self._source_pin_reader is None or self._actor_pin_reader is None:
            raise ValueError("siming_pin_reader_required")
        if frame.expires_at <= time.time():
            return SimingAdvance(status="zero_write", reason="deadline")
        if digest(self._capture_siming_pin(frame)) != frame.job.pin_digest:
            return SimingAdvance(status="zero_write", reason="stale_pin")
        if len(self._siming_pending) >= 4 or any(self._room_key(item) == self._room_key(frame) for item in self._siming_pending.values()):
            raise ValueError("siming_room_busy")
        frame.turn_id = uuid4().hex
        self._siming_pending[frame.turn_id] = frame
        try:
            return self._advance_frame(frame, time.monotonic() + min(timeout_seconds, frame.expires_at - time.time()))
        except BaseException:
            self._siming_pending.pop(frame.turn_id, None)
            raise

    def _assert_siming_owner(self) -> None:
        current = get_ident()
        if self._siming_owner_thread is None:
            self._siming_owner_thread = current
        elif self._siming_owner_thread != current:
            raise RuntimeError("siming_owner_thread_required")
