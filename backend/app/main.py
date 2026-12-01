import asyncio
import hashlib
import json
import logging
import os
from collections import OrderedDict
from collections.abc import Callable, Mapping
from contextlib import ExitStack, suppress
from app.services.cognition_output_route import CognitionOrigin, CognitionOutputRoutes, CognitionOutputSink
from contextvars import ContextVar
from secrets import compare_digest
from dataclasses import asdict, dataclass, replace
from types import SimpleNamespace
from queue import Empty, Queue
from pathlib import Path
from threading import RLock, Event as ThreadEvent, BoundedSemaphore
from time import time, monotonic
from uuid import uuid4


from anyio import CancelScope
from fastapi import FastAPI, Header, HTTPException, Request, WebSocket
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.websockets import WebSocketDisconnect

from app.config import Settings, settings
from app.character_agent.storage.session_store import CharacterAgentSessionStore
from app.character_agent.execution.object_execution import CharacterObjectExecution
from app.character_agent.execution.combat_target_catalog import CharacterCombatTargetCatalog
from app.character_agent.execution.communication_target_catalog import CharacterCommunicationTargetCatalog
from app.character_agent.execution.social_target_catalog import CharacterSocialTargetCatalog
from app.debug_narration import (
    build_debug_event,
    summarize_backend_route,
    summarize_character_input_from_candidate,
    summarize_character_input_from_character_perceived,
    summarize_character_candidate,
    summarize_character_input,
    summarize_character_input_from_fact,
    summarize_character_input_from_siming_output,
    summarize_character_input_from_world_result,
    summarize_character_interpretation,
    summarize_character_output,
    summarize_raw_fact_event,
    summarize_siming_output,
    summarize_world_result,
)
from app.debug_stream import debug_stream
from app.transport_projection import is_known_stream_mode, normalize_stream_mode, project_outbound_messages
from app.models.authority_event import AuthorityEvent, AuthorityEventRouting, AuthorityEventSource
from app.models.ai_output import DialogueAudio, DialogueResponse
from app.models.character_perceived import CharacterPerceivedEvent
from app.models.environment_request import EnvironmentRequest
from app.models.character_agent_runtime import CharacterGoalCommand
from app.models.character_agent_runtime import CharacterSuggestionPacket
from app.models.character_agent_runtime import CharacterSuggestionDecision
from app.character_agent.models.character_execution import CharacterExecutionContract, CharacterExecutionFeedback
from app.character_agent.models.action_capability import ActionCapabilityProjection
from app.character_agent.models.speech_lifecycle import SpeechPlaybackReceipt
from app.contracts.l1.action_request import ActionRequest
from app.models.player_input import DialogueAudioSubmit, DialogueSubmit, FocusTargetChange, InteractIntent, MoveIntent, PickupIntent, RetrieveIntent, StowIntent
from app.services.asr_service import ASRProviderError, ASRService, validate_audio
from contextvars import ContextVar

_speech_io_private_dialogue = ContextVar("speech_io_private_dialogue", default=False)
from app.models.raw_fact import RawFactEvent
from app.models.runtime_state import ConversationCandidateEvent
from app.models.self_body_perceived import SelfBodyPerceivedEvent
from app.models.siming_resource_capability import StagingAck
from app.models.transport import TransportBarrier
from app.models.visual_fact import VisualFactEvent
from app.models.world_result import WorldResultBase
from app.gameplay.dispatcher import GameplayOutboxDispatcher
from app.gameplay.event_store import DurableGameplayEventStore, GameplayEventStore
from app.gameplay.social_spatial_owner import SOCIAL_SPATIAL_PRINCIPAL, SocialSpatialOwner
from app.gameplay.canonical_combat_authority import (
    CanonicalCombatThreatAuthority,
    EncounterAdmissionRequest,
)
from app.gameplay.combat_durable_adapter import CombatSourceContext, DurableEmbodiedCombatAdapter
from app.gameplay.physics_contact_receipt import (
    PhysicsContactReceipt,
    PhysicsContactReceiptAuthority,
    PhysicsContactReceiptVerifier,
)
from app.gameplay.p5.stormnight_realtime_session import (
    StormnightPlayerIntent,
    StormnightRealtimeSessionService,
)
from app.gameplay.organization_government_runtime import GovernmentAuthority
from app.gameplay.government_drought_advisory_presentation import (
    GovernmentDroughtAdvisoryPresentationError,
    GovernmentDroughtAdvisoryPresentationService,
    GovernmentDroughtAdvisorySubscriptionRequest,
)
from app.gameplay.godot_mirror_delivery import (
    GameplayGodotProjectionRepository,
    GameplayGodotProjectionPublisher,
    GameplayMirrorAfterCommitDelivery,
    GameplayMirrorConnectionRegistry,
    GameplayMirrorOutboundQueue,
    GameplayMirrorDeltaEncoder,
    GameplayMirrorTransportSink,
    GameplayMirrorConnectionError,
    GameplayMirrorDeliveryError,
    GameplayMirrorOutboxRefreshConsumer,
    GameplayMirrorSubscriptionRegistry,
)
from app.gameplay.phase3_mirror_source import (
    Phase3MirrorActorConfiguration,
    install_phase3_mirror_sources,
)
from app.gameplay.runtime_state import StateGroupRegistry
from app.gameplay.adventure_basic_mirror_runtime import (
    AdventureBasicMirrorRuntime,
    AdventureBasicMirrorRuntimeError,
)
from app.gameplay.inventory_runtime import ContainerSpec, InventoryAuthorityService, InventoryDefinitionRegistry, ItemDefinition
from app.gameplay.p5.social_knowledge import SocialFactAuthority
from app.gameplay.organization_government_runtime import OrganizationAuthority
from app.services.candidate_percept_service import compile_candidate_percepts
from app.services.character_service import CharacterService
from app.character_agent.expression.utterance_safety import (
    UtteranceRejected,
    ensure_safe_utterance,
)
from app.services.character_perceived_input_service import CharacterPerceivedInputService
from app.services.character_expression_delivery import CharacterExpressionDelivery
from app.services.character_agent_runtime import CharacterAgentRuntime
from app.character_agent.storage.graph_memory_store import CharacterGraphMemoryStore
from app.character_agent.storage.memory_store import CharacterAgentMemoryStore
from app.character_agent.storage.memory_store_router import CharacterMemoryStoreRouter
from app.models.siming_heavenly_graph import HeavenlyGraphScope
from app.services.sqlite_heavenly_graph import SQLiteHeavenlyGraphAdapter
from app.services.behavior_turn_recorder import BehaviorTurnRecorder
from app.services.authority_graph_projector import HeavenlyAuthorityEventProjector
from app.character_agent.storage.graph_continuity_store import CharacterGraphContinuityStore
from app.services.character_runtime_state_service import CharacterRuntimeStateService
from app.services.authority_event_bus import InMemoryAuthorityEventBus, _prepared_delivery_scope, _prepared_delivery_snapshot
from app.services.conversation_relation_service import ConversationRelationService
from app.services.esm_service import ESMService
from app.services.embodied_controller_auth_service import EmbodiedControllerAuthService, EmbodiedControllerEnrollment
from app.world_runtime.embodied_spatial_source import EmbodiedSpatialSample, EmbodiedSpatialSource
from app.services.embodied_execution_ingress import (
    EmbodiedExecutionIngress,
    EmbodiedRealizationRouteGate,
    TurnExecutionCorrelation,
)
from app.services.embodied_authority_settlement_service import EmbodiedAuthoritySettlementService
from app.models.embodied_interaction import ActionAttempt
from app.services.embodied_carry_place_authority_service import EmbodiedCarryPlaceAuthorityService
from app.services.embodied_custody_inventory_authority_service import EmbodiedCustodyInventoryAuthorityService
from app.services.default_scene_archive_door_embodied_service import DefaultSceneArchiveDoorEmbodiedService
from app.services.default_scene_pickup_policy import DefaultScenePickupPolicyService
from app.services.embodied_evidence_ledger import EmbodiedEvidenceLedger
from app.services.embodied_handoff_authority_service import EmbodiedHandoffAuthorityService
from app.services.embodied_interaction_session_service import EmbodiedInteractionSessionService
from app.services.embodied_harness_task import EmbodiedHarnessTaskCoordinator
from app.services.harness_execution_trace import HarnessExecutionTraceService
from app.services.harness_capability_store import HarnessCapabilityStore
from app.services.event_trace_service import EventTraceService
from app.services.fact_handlers.visual_fact_handler import (
    VisualFactHandlerContext,
    handle_visual_fact_event,
)
from app.services.fact_router import build_raw_fact_authority_ack, route_raw_fact_event
from app.services.focus_state_service import FocusStateService
from app.services.frontend_authority_event_projection import (
    FRONTEND_AUTHORITY_EVENT_TYPES,
    FrontendAuthorityEventProjector,
)
from app.services.interaction_orchestration_service import InteractionOrchestrationService, StructuredInteractionRequest
from app.services.per_character_percept_filter import filter_candidate_for_actor
from app.services.phase0_authority_event_adapter import Phase0AuthorityEventAdapter
from app.services.session_input_router import SessionInputRouter
from app.population_continuity.activation import ProfileActivationAuthority
from app.population_continuity.activation_presence import PopulationActivationPresenceService
from app.population_continuity.presence_runtime import PopulationPresenceAuthority
from app.population_continuity.activation_sources import ActivationSourceReader
from app.population_continuity.activation_policy import ActivationPolicy
from app.world_runtime.population_driver import PopulationCadenceDriver
from app.services.runtime_execution import RuntimeExecution, RuntimeQueueFull, RuntimeStopped
from app.services.world_admin_auth_service import WorldAdminCredentialVerifier
from app.gameplay.status_tags import StatusTagRegistry, StatusTagAuthorityService
from app.gameplay.status_temporal_consumer import StatusTemporalConsumer
from app.gameplay.ecology_temporal_consumer import EcologyTemporalConsumer
from app.gameplay.economy_temporal_consumer import EconomyTemporalConsumer
from app.gameplay.economy_random_registry import EconomyRandomPolicyRegistry
from app.population_continuity.economy_random_caller import PopulationEconomyRandomCaller
from app.services.economy_random_command_service import EconomyRandomCommand, EconomyRandomCommandService
from app.services.equipment_command_service import EquipmentCommand, EquipmentCommandService, EquipmentContentSource, EquipmentWorldScope
from app.services.equipment_prediction_service import EquipmentPredictionService
from app.gameplay.prediction_authority import PredictionAuthority
from app.services.resource_conversion_service import (
    ConversionWorldScope,
    ResourceConversionCommand,
    ResourceConversionService,
    load_conversion_rules,
)
from app.gameplay.resource_body_runtime import ResourceBodyRuntimeProjector
from app.gameplay.p5.social_delivery_caller import GovernmentPublicMillingSocialDeliveryCaller
from app.world_runtime.storage_lease import RuntimeStorageLease
from app.services.dialogue_continuation import DialogueCoordinator, DialogueProviderSlots, PreparedDialogueJob
from app.character_agent.runtime.cognition_continuation import CognitionAdvance, CognitionLayaWorkReceipt
from app.services.gameplay_mirror_session_access_service import (
    GameplayMirrorActorRequest,
    GameplayMirrorSessionAccessError,
    GameplayMirrorSessionAccessService,
    GameplayMirrorSubscriptionRequest,
)
from app.services.websocket_session_auth_service import (
    WebSocketConnectionContext,
    WebSocketSessionAuthService,
    WebSocketSessionEnrollment,
)
from app.services.trusted_local_gameplay_mirror_launcher import (
    TrustedLocalGameplayMirrorEnrollmentIssuer,
    TrustedLocalGameplayMirrorLaunchProfile,
)
from app.services.trusted_local_embodied_controller_launcher import (
    TrustedLocalEmbodiedControllerEnrollmentIssuer,
    TrustedLocalEmbodiedControllerLaunchProfile,
)
from app.services.siming_audit_writer import SimingAuditWriter, SqliteSimingAuditWriter
from app.services.sqlite_wal_checkpoint import (
    SqliteWalCheckpointWorker,
    start_sqlite_wal_checkpoint_worker,
)
from app.world_runtime.projection import project_world_result_delta
from app.world_runtime.l1_fact_projection import FactProjectionLayer
from app.world_runtime.l1_occupancy import SpatialOccupancyService
from app.world_runtime.l1_runtime_perception_bridge import (
    L1ActorProjectionInput,
    L1RuntimePerceptionBridge,
    MixedPerceptionCaptureError,
)
from app.services.siming_character_dispatch_adapter import SimingCharacterDispatchAdapter, SimingCharacterDispatchResult
from app.services.siming_event_consumer import SimingEventConsumer
from app.services.siming_event_pipeline import SimingEventPipeline
from app.population_continuity.prepared_frame import native_method
from app.services.siming_event_producer import SimingEventProducer
from app.services.siming_llm_provider import build_siming_llm_provider
from app.services.siming_actor_memory_gateway import ActorMemoryReadGateway
from app.services.siming_adaptive_bridge import SimingAdaptiveBridge
from app.services.siming_context_compiler import SimingContextCompiler
from app.services.siming_heavenly_memory import SimingHeavenlyMemoryService
from app.services.siming_heavenly_runtime_support import SimingHeavenlyRuntimeSupport
from app.services.siming_resource_capability_registry import ResourceCapabilityRegistry
from app.services.siming_story_graph_runtime import SimingStoryGraphRuntime
from app.services.siming_story_node_staging import SimingStoryNodeStaging
from app.services.siming_story_obligation_runtime import SimingStoryObligationRuntime
from app.services.siming_debug_projection import SimingDebugProjection
from app.services.siming_runtime import SimingRuntime
from app.services.siming_population_capability import PopulationSimulationCapability
from app.character_agent.services.character_continuity import CharacterRuntimeContinuityPort
from app.population_continuity.batch import ContinuityMergeAuthority
from app.population_continuity.models import ActivationReceipt, BatchIntentCandidate, WorldModeProfile
from app.population_continuity.owner_adapters import (
    OrganizationOperatingWindowDueOwnerExecutor,
    OrganizationProductionWorkContributionOwnerExecutor,
    ScheduleGatedSupplyOwnerExecutor,
)
from app.population_continuity.inventory_owner_adapter import InventoryOutputCustodyOwnerExecutor
from app.population_continuity.social_owner_adapter import SocialPopulationSignalOwnerExecutor
from app.gameplay.production_package_registry import (
    build_production_inventory_definition_registry,
    build_production_package_registry,
    build_production_social_policy_registry,
)
from app.population_continuity.siming_contracts import (
    PopulationCadenceInput,
    PopulationOwnerReceipt,
    PopulationProjection,
)
from app.population_continuity.publication import publish_authorized_population_cadence as _publish_authorized_population_cadence
from app.population_continuity.world import WorldContinuityRuntime
from app.population_continuity.runtime_publication import RuntimeCadencePublisher
from app.population_continuity.roster import PopulationRoster, load_population_roster
from app.population_continuity.social_input import FrozenSocialPlanningInput
from app.population_continuity.source_inputs import HouseholdScheduleInput, OrganizationScheduleInput
from app.population_continuity.presentation import PopulationMirrorSource
from app.world_runtime.simulation_clock import population_clock_profile
from app.character_agent.profile.registry import CharacterProfileRegistry
from app.services.character_agent_debug_projection import CharacterAgentDebugProjection
from app.services.script_beat_projection import ScriptBeatProjection
from app.services.world_outcome_debug_projection import WorldOutcomeDebugProjection
from app.ws_protocol import RuntimeEnqueueRequest, Envelope, GameplayMirrorCapabilityOffer, GameplayMirrorCapabilityProfile, GameplayMirrorPredictionResolution, GameplayMirrorReceipt, WebSocketSessionRenewalRequest
from app.character_agent.execution.l4_adapter import CharacterAgentL4Adapter
from app.character_agent.execution.l4_executor import CharacterAgentL4Executor

app = FastAPI(title="Paralls Phase0 Backend")
BACKEND_BUILD = "paralls-phase0-backend-worktree-2026-06-02"
WORKTREE_ROOT = str(Path(__file__).resolve().parents[2])
STATIC_DIR = Path(__file__).resolve().parent / "static"
_pending_siming_character_dispatch_messages: dict[str, list[dict[str, object]]] = {}
_raw_fact_followup_lock = RLock()
_STAGING_ACK_DEDUP_LIMIT = 4096
_staging_ack_keys: OrderedDict[tuple[str, str], None] = OrderedDict()
_staging_ack_lock = RLock()
_PLAYER_SHELL_ACTOR_IDS = {"char_c"}
_SPEECH_REQUEST_TYPES = {"speak_public", "speak_private", "share_info", "withhold"}
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})
websocket_transport_closers: dict[str, Callable[[str], None]] = {}
# 此表仅由逻辑 owner 访问；value 不暴露 loop registry/queue。
_mirror_transport_routes: dict[str, tuple[str, GameplayMirrorTransportSink]] = {}
_mirror_transport_generation = 0
_mirror_transport_accepting = True
_population_runtime_driver: PopulationCadenceDriver | None = None
_population_mirror_source: PopulationMirrorSource | None = None
runtime_execution: RuntimeExecution | None = None
world_admin_credential_verifier = WorldAdminCredentialVerifier(tuple(settings.world_admin_credentials))
status_tag_registry: StatusTagRegistry | None = None
status_tag_service: StatusTagAuthorityService | None = None
status_temporal_consumer: StatusTemporalConsumer | None = None
ecology_temporal_consumer: EcologyTemporalConsumer | None = None
economy_temporal_consumer: EconomyTemporalConsumer | None = None
attention_temporal_consumer = None
economy_random_caller: PopulationEconomyRandomCaller | None = None
social_delivery_caller: GovernmentPublicMillingSocialDeliveryCaller | None = None
resource_recovery_caller = None
resource_recovery_failures: list[tuple[str, str]] = []
equipment_prediction_service: EquipmentPredictionService | None = None
# A formal capability issuer is intentionally not inferred from controller
# transport grants.  Until one is injected by an authenticated source, the
# conversion ingress remains fail-closed.
resource_conversion_capability_resolver = None
# Explicit registration seam.  None keeps canonical social actions fail-closed;
# tests and a future authenticated composition layer may inject the owner.
social_spatial_owner: SocialSpatialOwner | None = None
combat_threat_authority: CanonicalCombatThreatAuthority | None = None
physics_contact_receipt_authority: PhysicsContactReceiptAuthority | None = None
durable_embodied_combat_adapter: DurableEmbodiedCombatAdapter | None = None


def _character_memory_known_time(world_ref: str) -> int | None:
    driver = _population_runtime_driver
    if (driver is None or driver.world_runtime.mode.world_ref != world_ref
            or driver.migration_pending):
        return None
    return driver.current_tick


def _session_world_clock_tick() -> int | None:
    driver = _population_runtime_driver
    if driver is None or driver.migration_pending:
        return None
    return driver.current_tick


def _social_delivery_replay_binding():
    """Return recipients proven by committed notice binding or delivery facts."""
    authority = social_delivery_caller.authority if social_delivery_caller else None
    driver = _population_runtime_driver
    if authority is None or driver is None:
        return None, None, None
    from app.world_runtime.replay_participants import _social_delivery_scope_recipients
    recipients = _social_delivery_scope_recipients(gameplay_event_store)
    if not recipients:
        return authority, None, driver.current_tick
    return authority, recipients[0] if len(recipients) == 1 else recipients, driver.current_tick
_runtime_execution_credit = None
_runtime_storage_lease: RuntimeStorageLease | None = None
_sqlite_wal_checkpoint_worker: SqliteWalCheckpointWorker | None = None
_failed_runtime_resources: list[object] = []
_dialogue_coordinator: DialogueCoordinator | None = None
_dialogue_provider_slots = None
_population_runtime_task: asyncio.Task[None] | None = None
_population_runtime_stop_event: asyncio.Event | None = None
_population_runtime_failure: BaseException | None = None
_population_runtime_sleep: Callable[[float], object] = asyncio.sleep
_population_runtime_clock: Callable[[int, int], int] = lambda current, window: current + window


_character_cognition_driver = None
_scheduled_cognition_source = None
_cognition_output_routes = CognitionOutputRoutes()
_cognition_origin = ContextVar("cognition_origin", default=None)
_character_cognition_task = None
_character_cognition_failure = None


_siming_cognition_driver = None
_siming_cognition_task = None
_siming_cognition_failure = None


def _build_siming_cognition(pipeline):
    """持久生产入口只在 owner 保存原事件，模型交由原四槽 driver。"""
    global _siming_cognition_driver
    connection = character_agent_runtime._session_store._connection
    if runtime_execution is None or connection is None or not any(
            name == 'main' and filename for _, name, filename in connection.execute('PRAGMA database_list')):
        return
    from app.services.siming_admission import SimingAdmissionService
    from app.services.siming_coordinator import SimingCoordinator
    from app.services.siming_driver import SimingDriver
    from app.services.siming_heavenly_memory import SimingHeavenlyMemoryService
    rt = pipeline._runtime
    def source_pin(event):
        scope = SimingHeavenlyRuntimeSupport._scope_for(event)
        target = (event.payload.get('target_ref') or event.payload.get('target_object_id')
            or event.payload.get('entity_id'))
        object_pin = None
        if isinstance(target, str) and target:
            coordinates = dict(room_id=event.room_id, scene_id=event.scene_id,
                zone_id=event.zone_id, target_object_id=target)
            object_pin = dict(state=esm_service.interaction_state_for(**coordinates),
                owner=esm_service.interaction_owner_for(**coordinates))
        return dict(scope=scope.model_dump(mode='json'),
            branch_revision=heavenly_graph.scope_revision_vector(scope).branch_revision,
            packages=asdict(production_package_registry.active_patch_set),
            environment=esm_service.get_environment_field(event.room_id, event.zone_id).model_dump(mode='json'),
            object=object_pin)
    def invalidation(event):
        scope = SimingHeavenlyRuntimeSupport._scope_for(event)
        if heavenly_graph._branch_status.get(heavenly_graph._scope_key(scope)) in {'discarded', 'admitted'}:
            return 'branch_reset'
        return None
    rt._source_pin_reader = source_pin
    rt._actor_pin_reader = lambda actor: (character_agent_runtime._capture_cognition_pin(actor)
        if character_agent_runtime.supports_actor(actor) else {'supported': False})
    coordinator = SimingCoordinator(runtime=rt, graph=heavenly_graph,
        admissions=SimingAdmissionService(SimingHeavenlyMemoryService(heavenly_graph)),
        invalidation_reader=invalidation, output_pipeline=pipeline)
    async def owner_call(command):
        return await _dialogue_owner_call(runtime_execution, command)
    _siming_cognition_driver = SimingDriver(coordinator=coordinator, owner_call=owner_call,
        slots=_dialogue_provider_slots)


def _handle_siming_authority_event(event):
    driver = _siming_cognition_driver
    if driver is None or event.event_type == 'population_cadence_event':
        return siming_event_pipeline.handle_event(event)
    now = time()
    receipt = driver.coordinator.admit_event(event, now=now, expires_at=now+30.,
        policy_version='production-siming-v1')
    origin = _cognition_origin.get()
    if (not receipt.replayed and origin is not None and origin.binding_pin
            and _get_dialogue_coordinator()._connection_current(origin.connection_ref, origin.binding_pin)):
        _cognition_output_routes.remember(event.event_id, origin, receipt.entry.expires_at)
    return receipt


_NATIVE_SIMING_AUTHORITY_HANDLER = _handle_siming_authority_event
_NATIVE_SIMING_AUTHORITY_HANDLER_CODE = _handle_siming_authority_event.__code__
_NATIVE_PREPARED_PIPELINE_HANDLER = SimingEventPipeline._handle_prepared_population


def _handle_prepared_siming_population(event, frame):
    pipeline = siming_event_pipeline
    if (_NATIVE_SIMING_AUTHORITY_HANDLER.__code__ is _NATIVE_SIMING_AUTHORITY_HANDLER_CODE
            and type(pipeline) is SimingEventPipeline
            and native_method(pipeline, "_handle_prepared_population", _NATIVE_PREPARED_PIPELINE_HANDLER)):
        snapshot = _prepared_delivery_snapshot(event, _handle_prepared_siming_population,
            _NATIVE_PREPARED_SIMING_HANDLER_CODE)
        if snapshot is not None:
            with _prepared_delivery_scope(event, snapshot, pipeline._handle_prepared_population):
                return pipeline._handle_prepared_population(event, frame)
        return pipeline._handle_prepared_population(event, frame)
    return _NATIVE_SIMING_AUTHORITY_HANDLER(event)


_NATIVE_PREPARED_SIMING_HANDLER_CODE = _handle_prepared_siming_population.__code__


async def _run_siming_cognition():
    global _siming_cognition_failure
    driver = _siming_cognition_driver
    try:
        while True:
            await driver.poll()
            await asyncio.sleep(.02)
    except asyncio.CancelledError:
        raise
    except Exception as error:
        _siming_cognition_failure = error
        raise
    finally:
        await driver.close()


async def _shutdown_siming_cognition():
    global _siming_cognition_task
    task = _siming_cognition_task
    if task is not None:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        finally:
            _siming_cognition_task = None


def _build_conflict_cognition(world):
    """真实 owner 装配同世界来源、持久子入站与原 activation，不注入 project 感知。"""
    global _character_cognition_driver, _scheduled_cognition_source, attention_temporal_consumer
    from app.character_agent.services.cognition_admission import (
        CharacterCognitionAdmissionService, GoalAdmissionDenial, GoalDelegationReceipt,
    )
    from app.character_agent.services.cognition_coordinator import CharacterCognitionCoordinator
    from app.character_agent.services.cognition_driver import CharacterCognitionDriver
    from app.character_agent.services.attention_ledger import AttentionLedgerOwner
    from app.character_agent.services.attention_temporal_consumer import AttentionTemporalConsumer
    from app.character_agent.models.attention import AttentionResourcePolicy
    from app.population_continuity.conflict_activation import PopulationConflictSource, prepare_conflict_activation
    from app.population_continuity.conflict_cadence import PopulationConflictPump
    if runtime_execution is None:
        return None
    rt = character_agent_runtime
    # 内存smoke保留原路径，不能把临时SQLite声称为持久子入站。
    connection = rt._session_store._connection
    if connection is None or not any(name == 'main' and filename for _, name, filename in connection.execute('PRAGMA database_list')):
        return None
    rt.set_background_cognition_enabled(True)
    from app.character_agent.services.scheduled_cognition import ScheduledCognitionSource
    scheduled = ScheduledCognitionSource(runtime=rt, policy=activation_policy)
    _scheduled_cognition_source = scheduled
    def delivery_pins(event, delivery):
        parent = _siming_cognition_driver.coordinator
        active = production_package_registry.active_patch_set
        return {'siming_delivery': parent.character_delivery_proof(event, delivery.model_dump(mode='json')),
            'package_registry_revision': active.registry_revision,
            'active_patch_set_revision': active.active_patch_set_revision,
            'activation_policy_revision': activation_policy.policy_revision}
    def goal_proposal_pins(event, frame, contract):
        envelope = contract['capability_envelope']
        policy = contract['cognition_policy']
        return {'source_kind': 'goal_proposal_trigger',
            'trigger_source_ref': event['event_id'],
            'frame_digest': frame['frame_digest'], 'turn_id': frame['turn_id'],
            'envelope_digest': envelope['envelope_digest'],
            'policy_digest': policy['policy_digest'],
            'capability_revision': envelope['capability_revision'],
            'policy_revision': policy['revision_pins']['policy_revision'],
            'activation_policy_revision': activation_policy.policy_revision}
    def validate(entry):
        if entry.source_kind == 'run_background_cognition_tick':
            return scheduled.validate(entry) if 'scheduled_session' in entry.source_pins else pump.validate_admission(entry)
        if entry.source_kind == 'goal_proposal_trigger':
            source = rt._session_store.read_event(entry.actor_id, event_id=entry.source_event['event_id'])
            payload = source.get('payload') if isinstance(source, dict) else None
            trigger = payload.get('goal_proposal_trigger') if isinstance(payload, dict) else None
            if (source != entry.source_event or source.get('event_type') != 'character_goal_proposal_trigger'
                    or source.get('actor_id') != entry.actor_id or not isinstance(trigger, dict)
                    or trigger.get('eligible') is not True
                    or trigger.get('trigger_source_ref') != source.get('event_id')
                    or entry.payload.get('trigger_source_ref') != source.get('event_id')
                    or entry.payload.get('source_contract') != {key: trigger.get(key)
                        for key in ('trigger_kind', 'frame_digest', 'goal_revision')}
                    or entry.source_pins.get('frame_digest') != trigger.get('frame_digest')
                    or entry.source_pins.get('trigger_source_ref') != source.get('event_id')):
                raise ValueError('goal_proposal_source_stale')
            return
        from app.models.siming_character_bridge import SimingCharacterCompatibilityInput
        event = AuthorityEvent.model_validate(entry.source_event)
        pins = delivery_pins(event, SimingCharacterCompatibilityInput.model_validate(entry.payload))
        if (pins != entry.source_pins or pins['siming_delivery']['effect_key'] != entry.parent_effect_key
                or pins['siming_delivery']['expires_at'] != entry.expires_at
                or _siming_cognition_driver.coordinator._invalidation(event) is not None):
            raise ValueError('siming_character_source_stale')
    admissions = CharacterCognitionAdmissionService(store=rt._session_store, assert_owner=rt._assert_cognition_owner,
        validate_source=validate, activation_is_current=rt.activation_is_current, delivery_pin_reader=delivery_pins)
    def validate_attention_work_receipt(actor_id, job_id, receipt_ref):
        if receipt_ref == f"laya-work:{job_id}":
            receipt = rt._session_store.read_receipt(actor_id, kind="cognition_laya_work", key=job_id)
            if receipt is None:
                return False
            work = CognitionLayaWorkReceipt.model_validate(receipt)
            return work.actor_id == actor_id and work.job_id == job_id
        if receipt_ref == f'{job_id}/effects':
            receipt = rt._session_store.read_receipt(actor_id, kind='cognition_stage', key=receipt_ref)
            plan = receipt.get('plan') if isinstance(receipt, dict) else None
            return (
                isinstance(plan, dict) and plan.get('actor_id') == actor_id
                and plan.get('key') == receipt_ref
                and plan.get('after', {}).get('cognition_proposal', {}).get('proposal_id') == job_id
            )
        key, separator, revision = receipt_ref.rpartition('/progress:')
        if not separator or not key or not revision.isdecimal():
            return False
        progress = rt._session_store.read_receipt(
            actor_id, kind='cognition_progress', key=receipt_ref,
        )
        workflow = progress.get('frame', {}).get('deep_workflow') if isinstance(progress, dict) else None
        job = workflow.get('job') if isinstance(workflow, dict) else None
        return (
            isinstance(progress, dict)
            and progress.get('child_key') == key
            and progress.get('revision') == int(revision)
            and progress.get('actor_id') == actor_id
            and isinstance(job, dict)
            and job.get('job_id') == job_id
            and job.get('actor_id') == actor_id
        )

    attention_enabled = (
        settings.character_attention_durable_l2_enabled
        or settings.character_attention_durable_laya_enabled
    )
    attention_temporal_consumer = (
        AttentionTemporalConsumer(store=gameplay_event_store, world_ref=world.mode.world_ref)
        if attention_enabled else None
    )
    attention_owner = AttentionLedgerOwner(
        store=rt._session_store,
        resource_policy=AttentionResourcePolicy(
            policy_revision=settings.character_attention_policy_revision,
            capacity=settings.character_attention_capacity_units,
            max_concurrent_tasks=settings.character_attention_max_concurrent_tasks,
            recovery_units_per_minute=settings.character_attention_recovery_units_per_minute,
        ),
        recovery_tick_validator=(
            attention_temporal_consumer.validate_recovery_tick
            if attention_temporal_consumer is not None else None
        ),
        work_receipt_validator=validate_attention_work_receipt,
    )
    if settings.character_attention_durable_l2_enabled:
        rt.set_perceived_l2_attention(attention_owner, profile_revision=settings.character_attention_profile_revision)
    if settings.character_attention_durable_laya_enabled:
        rt.set_perceived_laya_attention(attention_owner, profile_revision=settings.character_attention_profile_revision)
    scheduled.admissions = admissions
    source = PopulationConflictSource(store=gameplay_event_store, world_ref=world.mode.world_ref,
        roster=world.roster, package_registry=production_package_registry, profiles=rt._profile_registry,
        policy=activation_policy, admissions=admissions)
    pump = PopulationConflictPump(source=source, store=gameplay_event_store, world=world,
        admissions=admissions, ttl_seconds=30.)
    async def owner_call(command):
        return await _dialogue_owner_call(runtime_execution, command)
    def begin(entry):
        from app.character_agent.runtime.cognition_continuation import CognitionInputAdmission

        if isinstance(entry, CognitionInputAdmission):
            frozen = entry.model_dump(mode='json')
            saved = rt._session_store.read_receipt(
                entry.actor_id, kind='cognition_turn_admission', key=entry.source_ref,
            )
            if saved != frozen:
                raise ValueError('cognition_input_admission_conflict')
            if rt._session_store.read_receipt(
                    entry.actor_id, kind='cognition_turn_terminal', key=entry.source_ref) is not None:
                return None
            decision = activation_policy.evaluate_admitted_cognition_input(
                actor_id=entry.actor_id,
                budget=int(rt.get_runtime_population_policy()['max_active_actors_per_tick']),
                supported_actor=rt.supports_actor(entry.actor_id),
            )
            return rt.begin_actor_activation(
                entry.actor_id, decision, producer_ts=entry.producer_ts,
            )[0]

        validate(entry)
        if entry.source_kind == 'run_background_cognition_tick' and 'scheduled_session' in entry.source_pins:
            decision = activation_policy.evaluate_scheduled_background(actor_id=entry.actor_id,
                eligible=(rt.get_background_cognition_enabled() and rt.get_background_mode(entry.actor_id) in {'active', 'quiet'}
                    and entry.actor_id in rt.get_schedulable_actor_ids()),
                budget=int(rt.get_runtime_population_policy()['max_active_actors_per_tick']), supported_actor=rt.supports_actor(entry.actor_id))
        elif entry.source_kind == 'run_background_cognition_tick':
            wake = prepare_conflict_activation(store=gameplay_event_store, package_registry=production_package_registry,
                profiles=rt._profile_registry, policy=activation_policy, source_event_id=entry.source_event['event_id'],
                actor_id=entry.actor_id, budget=4)
            decision = wake.decision
        elif entry.source_kind == 'goal_proposal_trigger':
            decision = activation_policy.evaluate(
                actor_id=entry.actor_id, distance_m=0.0, focused=True,
                interaction_type='consequential', pending_seed=False,
                budget=int(rt.get_runtime_population_policy()['max_active_actors_per_tick']),
                supported_actor=rt.supports_actor(entry.actor_id), stale_revision=False)
        else:
            from app.models.siming_character_bridge import SimingCharacterCompatibilityInput
            decision = activation_policy.evaluate_siming_delivery(actor_id=entry.actor_id,
                delivery=SimingCharacterCompatibilityInput.model_validate(entry.payload),
                budget=int(rt.get_runtime_population_policy()['max_active_actors_per_tick']),
                supported_actor=rt.supports_actor(entry.actor_id), stale_revision=False)
        activation_kind = (
            'background' if entry.source_kind == 'run_background_cognition_tick'
            else 'siming' if entry.source_kind == 'ingest_siming_output'
            else 'foreground'
        )
        return rt.begin_actor_activation(entry.actor_id, decision, producer_ts=entry.producer_ts,
            deadline_monotonic=monotonic()+max(0., entry.expires_at-time()),
            activation_kind=activation_kind)[0]
    def completed(entry, progress):
        if entry.source_kind == 'run_background_cognition_tick':
            if progress.frame.get('commands') != []:
                raise ValueError('background_cognition_output_invalid')
            return
        if entry.source_kind == 'goal_proposal_trigger':
            return
        original_entry = admissions.read_progress(entry.child_key, revision=1)
        plan = original_entry.plan
        if plan and plan['events']:
            event = rt._session_store.read_event(entry.actor_id, event_index=plan['expected_revision']+len(plan['events']))
            _schedule_background_cognition(entry.actor_id, entry.producer_ts, source_event=event)
        _complete_siming_character_transport(entry, progress)
    _character_cognition_driver = CharacterCognitionDriver(
        coordinator=CharacterCognitionCoordinator(
            runtime=rt, admissions=admissions, attention_owner=attention_owner,
            ordinary_attention_profile_revision=(
                settings.character_attention_profile_revision
                if settings.character_attention_durable_l2_enabled else None
            ),
        ),
        owner_call=owner_call, slots=_dialogue_provider_slots, begin_activation=begin, on_completed=completed)

    def configured_deep_job(*, actor_id, source_event, trigger, context, now):
        from app.character_agent.gateway.model_gateway import CharacterModelGateway
        from app.character_agent.models.deep_cognition import (
            DeepCognitionBudget,
            DeepCognitionJob,
            DeepModelConfiguration,
            _digest,
        )

        ordinary_model_ref = settings.character_deep_ordinary_model_ref
        ordinary_effort = settings.character_deep_ordinary_reasoning_effort
        deep_model_ref = settings.character_deep_model_ref
        deep_effort = settings.character_deep_reasoning_effort
        if not all((ordinary_model_ref, ordinary_effort, deep_model_ref, deep_effort)):
            return None
        provider_kind = rt._l3._gateway._router.resolve_route(
            route_override='online_default',
        )['provider_kind']
        try:
            ordinary_model = DeepModelConfiguration(
                role='ordinary', provider_kind=provider_kind,
                model_ref=ordinary_model_ref, reasoning_effort=ordinary_effort,
            )
            deep_model = DeepModelConfiguration(
                role='deep', provider_kind=provider_kind,
                model_ref=deep_model_ref, reasoning_effort=deep_effort,
            )
        except ValueError:
            return None

        refs = tuple(dict.fromkeys(context['evidence_refs']))
        evidence_by_ref = {}
        for ref in refs:
            event = rt._session_store.read_event(actor_id, event_id=ref)
            if event is not None:
                evidence_by_ref[ref] = event['payload']
        if trigger.get('source_scope') == 'actor_private_settlement':
            missing_refs = set(refs) - evidence_by_ref.keys()
            for event in rt._session_store.list_events(actor_id):
                if event['event_type'] != 'character_agent_settlement_result':
                    continue
                result_ref = event['payload'].get('result_id')
                if result_ref in missing_refs:
                    evidence_by_ref[result_ref] = event['payload']
                    missing_refs.remove(result_ref)
                    if not missing_refs:
                        break
        frozen_context = {
            'actor_id': actor_id,
            'evidence_refs': list(refs),
            'evidence_by_ref': evidence_by_ref,
            'action_capability_projection': None,
            'context': context,
        }
        action_snapshot = rt.read_action_capability_snapshot(actor_id)
        if action_snapshot is not None:
            projection, tick, generation = action_snapshot
            frozen_context.update(
                action_capability_projection=projection.model_dump(mode='json'),
                action_capability_tick=tick,
                action_cancel_generation=generation,
            )
        base_read_set = dict(rt._capture_cognition_pin(actor_id))
        job_id = f"deep-goal:{actor_id}:{source_event['event_id']}"
        expires_at = context['expires_at']
        target_question = (
            f"Compare the evidence for {trigger['trigger_kind']} and reassess the current goal, "
            "strategy, affect, beliefs, relationships, and available action proposals."
        )
        job = DeepCognitionJob(
            job_id=job_id,
            actor_id=actor_id,
            source_refs=refs,
            target_question=target_question,
            frozen_context_json=CharacterModelGateway.freeze_prepared_request(
                frozen_context,
            ).decode('utf-8'),
            base_read_set=base_read_set,
            read_set_digest=_digest(base_read_set),
            allowed_tools=('read_frozen_evidence', 'read_frozen_goal_history'),
            budget=DeepCognitionBudget(
                max_model_calls=settings.character_deep_max_model_calls,
                max_tool_calls=settings.character_deep_max_tool_calls,
                max_output_tokens=settings.character_deep_max_output_tokens,
            ),
            ordinary_model=ordinary_model,
            deep_model=deep_model,
            created_at=now,
            expires_at=expires_at,
        )
        reservation = attention_owner.admit(
            actor_id=actor_id,
            job_id=job.job_id,
            source_ref=source_event['event_id'],
            task_class='deep_reasoning',
            profile_revision=settings.character_attention_profile_revision,
            policy_revision=settings.character_attention_policy_revision,
            priority='normal',
            effort=deep_effort,
            now=now,
            expires_at=expires_at,
        )
        return job.model_copy(update={
            'attention_reservation_ref': reservation['receipt_id'],
        })

    def admit_goal_proposal(*, actor_id, producer_ts, source_event, trigger, frame, cognition_contract):
        from app.character_agent.models.mind_frame import CharacterMindFrame

        frame = CharacterMindFrame.model_validate(frame).model_dump(mode='json')
        validate_source = rt._session_store.read_event(actor_id, event_id=source_event['event_id'])
        if (validate_source != source_event
                or source_event['payload'].get('goal_proposal_trigger') != trigger
                or frame.get('frame_digest') != trigger.get('frame_digest')):
            raise ValueError('goal_proposal_source_stale')
        from app.character_agent.models.goal_runtime import CharacterActiveGoalFrame, CharacterGoalStateRecord

        def _goal_projection(value):
            if not value:
                return None
            record = CharacterGoalStateRecord.model_validate(value)
            return CharacterActiveGoalFrame.model_validate(
                record.model_dump(mode='json', exclude={'actor_id', 'transition_kind', 'transition_reason_tags'})
            ).model_dump(mode='json')

        admitted_at = time()
        context = {
            'request_id': 'goal-proposal:' + source_event['event_id'],
            'actor_id': actor_id, 'trigger_kind': trigger['trigger_kind'],
            'trigger_source_ref': source_event['event_id'], 'frame': frame,
            'current_goal_state': _goal_projection(rt.get_goal_state(actor_id)),
            'goal_state_history': [_goal_projection(item) for item in rt.get_goal_state_history(actor_id)],
            'interpretation_summary': str(trigger.get('interpretation_summary', '') or ''),
            'evidence_refs': list(dict.fromkeys([source_event['event_id'], *trigger.get('evidence_refs', [])])),
            'capability_envelope': cognition_contract['capability_envelope'],
            'cognition_policy': cognition_contract['cognition_policy'],
            'goal_revision': trigger['goal_revision'],
            'expires_at': admitted_at + settings.character_slow_goal_ttl_seconds,
        }
        pins = goal_proposal_pins(source_event, frame, cognition_contract)
        payload = {'trigger_kind': trigger['trigger_kind'],
            'trigger_source_ref': source_event['event_id'],
            'evidence_refs': list(dict.fromkeys([source_event['event_id'], *context['evidence_refs']])),
            'source_contract': {key: trigger[key] for key in ('trigger_kind', 'frame_digest', 'goal_revision')},
            'context': context}
        source_id = source_event['event_id']
        delivery_id = 'goal-proposal:' + source_id
        key = admissions.key_for(source_event_id=source_id, actor_id=actor_id, delivery_id=delivery_id)
        store = rt._session_store
        denial_kind = 'cognition_goal_admission_denied'
        delegation_kind = 'cognition_goal_delegation'
        delegation_key = admissions.goal_delegation_key(
            goal_revision=trigger['goal_revision'], evidence_refs=context['evidence_refs'],
            source_event_id=source_id,
        )
        with store.transaction():
            if admissions.read(key) is not None or store.read_receipt(actor_id, kind=denial_kind, key=key) is not None:
                return
            if delegation_key is not None and store.read_receipt(actor_id, kind=delegation_kind, key=delegation_key) is not None:
                return
            try:
                job = configured_deep_job(
                    actor_id=actor_id, source_event=source_event, trigger=trigger,
                    context=context, now=admitted_at,
                )
            except ValueError as error:
                reason = str(error)
                if reason not in {'attention_concurrent_task_limit', 'attention_energy_insufficient'}:
                    raise
                denial = GoalAdmissionDenial(source_event_id=source_id, reason=reason)
                store.save_receipt(actor_id, kind=denial_kind, key=key, receipt=denial.model_dump(mode='json'))
                return
            if job is not None:
                payload['deep_cognition_job'] = job.model_dump(mode='json')
            admissions.admit(source_event=source_event, actor_id=actor_id,
                delivery_id=delivery_id, source_kind='goal_proposal_trigger',
                payload=payload, source_pins=pins, now=admitted_at,
                expires_at=context['expires_at'], producer_ts=producer_ts, parent_effect_key='')
            if delegation_key is not None:
                delegation = GoalDelegationReceipt(admission_key=key)
                store.save_receipt(actor_id, kind=delegation_kind, key=delegation_key,
                    receipt=delegation.model_dump(mode='json'))
    def goal_already_delegated(actor_id, trigger):
        key = admissions.goal_delegation_key(
            goal_revision=trigger['goal_revision'], evidence_refs=trigger['evidence_refs'],
            source_event_id=trigger['trigger_source_ref'],
        )
        return key is not None and rt._session_store.read_receipt(
            actor_id, kind='cognition_goal_delegation', key=key,
        ) is not None

    rt.set_slow_goal_trigger_handler(admit_goal_proposal, already_delegated=goal_already_delegated)
    if _siming_cognition_driver is not None:
        _siming_cognition_driver.coordinator.character_admissions = admissions
    return pump


def _cognition_origin_current(origin, actor_id):
    if origin is None or not origin.binding_pin:
        return False
    coordinator = _get_dialogue_coordinator()
    if not coordinator._connection_current(origin.connection_ref, origin.binding_pin):
        return False
    binding = coordinator.auth.resolve_binding(origin.binding_pin[0])
    return binding is not None and 'character:'+actor_id in binding.allowed_actor_refs


def _complete_siming_character_transport(entry, progress):
    from app.services.siming_continuation import digest
    store = character_agent_runtime._session_store
    identity = {'child_key': entry.child_key, 'progress_digest': progress.progress_digest,
        'payload_digest': digest({'commands': progress.frame.get('commands', []), 'suggestion': progress.frame.get('suggestion')})}
    prior = store.read_receipt(entry.actor_id, kind='cognition_output', key=entry.child_key)
    if prior is not None:
        if any(prior.get(key) != value for key, value in identity.items()):
            raise ValueError('cognition_output_receipt_conflict')
        return
    origin = _cognition_output_routes.resolve(entry.source_event['causation_id'])
    sink = _cognition_output_routes.connections.get(origin.connection_ref) if origin is not None else None
    if sink is None or not _cognition_origin_current(origin, entry.actor_id):
        store.save_receipt(entry.actor_id, kind='cognition_output', key=entry.child_key,
            receipt={**identity, 'status': 'not_routed', 'reason': 'no_origin_connection' if origin is None else 'origin_connection_unauthorized'})
        return
    commands = [CharacterGoalCommand.model_validate(value) for value in progress.frame.get('commands', [])]
    suggestion = progress.frame.get('suggestion')
    messages = [*_as_character_agent_execution_envelopes(commands),
        *_as_character_agent_suggestion_envelopes([CharacterSuggestionPacket.model_validate(suggestion)] if suggestion else [])]
    # 发送尝试先留原回执；进程中断不得把未知文本传输重复当成新投递。
    store.save_receipt(entry.actor_id, kind='cognition_output', key=entry.child_key,
        receipt={**identity, 'status': 'handoff_started', 'reason': 'transport_outcome_pending'})
    if not messages:
        store.save_receipt(entry.actor_id, kind='cognition_transport', key=entry.child_key,
            receipt={'status': 'not_sent', 'reason': 'execution_contract_missing', 'sent_frames': 0})
        return
    posted = sink.post({'child_key': entry.child_key, 'actor_id': entry.actor_id, 'binding_pin': list(origin.binding_pin),
        'connection_ref': origin.connection_ref, 'messages': messages})
    if not posted:
        store.save_receipt(entry.actor_id, kind='cognition_transport', key=entry.child_key,
            receipt={'status': 'not_sent', 'reason': 'origin_queue_unavailable', 'sent_frames': 0})


async def _run_character_cognition():
    global _character_cognition_failure
    driver = _character_cognition_driver
    try:
        while True:
            await driver.poll()
            await asyncio.sleep(.02)
    except asyncio.CancelledError:
        raise
    except Exception as error:
        _character_cognition_failure = error
        raise
    finally:
        await driver.close()


async def _shutdown_character_cognition():
    global _character_cognition_task
    task = _character_cognition_task
    if task is not None:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        finally:
            _character_cognition_task = None


async def _run_population_runtime(driver: PopulationCadenceDriver, stop_event: asyncio.Event) -> None:
    global _population_runtime_failure
    try:
        clock_override = _population_runtime_clock if driver.wall_period_seconds is None else None
        await driver.run_forever(stop_event, _population_runtime_sleep, clock_override, execution=runtime_execution)  # type: ignore[arg-type]
    except asyncio.CancelledError:
        raise
    except BaseException as exc:
        _population_runtime_failure = exc
        raise


def _build_population_driver() -> PopulationCadenceDriver | None:
    global ecology_temporal_consumer
    global economy_temporal_consumer
    global economy_random_caller
    global _population_mirror_source
    global social_delivery_caller
    global resource_recovery_caller
    if "authority_event_bus" not in globals() or "gameplay_event_store" not in globals():
        return None
    mode = _bakery_population_mode()
    world_runtime = WorldContinuityRuntime(store=gameplay_event_store, mode=mode, roster=population_roster)
    world_stream_ref = f"world:{mode.world_ref}"
    clock_profile = population_clock_profile(settings.population_runtime_profile)
    window_size = int(clock_profile["window_ticks"])
    if gameplay_event_store.get_stream_head(world_stream_ref) <= 0:
        return None
    publisher = RuntimeCadencePublisher(
        world_runtime=world_runtime, event_bus=authority_event_bus,
        room_id="room:bakery", scene_id="scene:bakery", zone_id="zone:bakery",
        conflict_pump=_build_conflict_cognition(world_runtime),
    )
    mirror = PopulationMirrorSource(world=world_runtime, publisher=gameplay_godot_projection_publisher,
                                   registry=gameplay_mirror_subscription_registry,
                                   delivery=gameplay_mirror_after_commit_delivery)
    _population_mirror_source = mirror
    def publish(cadence, time_pins=None):
        event = (publisher.publish_pinned(cadence, time_pins) if time_pins is not None
                 else publisher(cadence))
        if event is not None:
            siming_event_pipeline.drain_observatory_messages()
            try:
                mirror.refresh_confirmed()
            except Exception as error:
                # 确认已落盘；显示故障只记录最近诊断，不重放authority窗口。
                mirror.last_error = type(error).__name__
        return event
    def publish_pinned(cadence, time_pins):
        return publish(cadence, time_pins)
    publish.publish_pinned = publish_pinned
    publish.revoke_cadence = publisher.revoke_cadence
    publish.confirmed_tick = publisher.confirmed_tick
    # Consumers must read the durable publisher's latest confirmed pins after
    # each cadence commit, including after a close/reopen recovery.
    publish.confirmed_time_pins = lambda: publisher.confirmed_time_pins
    driver = PopulationCadenceDriver(
        world_runtime=world_runtime,
        publish_window=publish,
        window_size=window_size,
        catch_up_limit=mode.catch_up_limit,
        initial_tick=publisher.confirmed_tick,
        wall_period_seconds=(None if settings.population_runtime_profile == "production" else
                             float(clock_profile["wall_period_seconds"]) / int(clock_profile["speed"])),
    )
    # Production consumers must prove admission from the durable cadence pins.
    driver.require_temporal_authorization = True
    # The existing Population driver is the sole source of confirmed temporal
    # pins.  Random business is explicit-demand only; this wiring schedules no
    # lottery, loot, or event choice by itself.
    economy_random_caller = PopulationEconomyRandomCaller(
        store=gameplay_event_store,
        registry=EconomyRandomPolicyRegistry.from_directory(
            Path(__file__).resolve().parents[2] / "assets" / "gameplay" / "economy_random"
        ),
        population_driver=driver,
    )
    from app.world_runtime.temporal_migration import recover_migrations, restore_clock
    restore_clock(driver)
    recover_migrations(driver, status_temporal_consumer)
    status_temporal_consumer.admit_driver(driver)
    ecology_temporal_consumer = EcologyTemporalConsumer(store=gameplay_event_store)
    economy_temporal_consumer = EconomyTemporalConsumer(store=gameplay_event_store)
    social_delivery_caller = GovernmentPublicMillingSocialDeliveryCaller(store=gameplay_event_store)
    from app.gameplay.resource_recovery import (
        PopulationResourceRecoveryCaller,
        ResourceRecoveryAuthorityService,
    )
    resource_recovery_caller = PopulationResourceRecoveryCaller(
        authority=ResourceRecoveryAuthorityService(store=gameplay_event_store),
    )
    def advance_confirmed(driver):
        resource_recovery_failures.clear()
        status_temporal_consumer.advance(driver)
        ecology_temporal_consumer.advance(driver)
        economy_temporal_consumer.advance(driver)
        attention = character_agent_runtime._perceived_l2_attention
        if attention is None:
            attention = character_agent_runtime._perceived_laya_attention
        if attention_temporal_consumer is not None and attention is not None:
            attention_temporal_consumer.advance(
                driver,
                owner=attention[0],
                actor_ids=driver.world_runtime.roster.actor_ids,
            )
        # Recovery consumes only the boundary just committed by Population.
        # A missing complete period is normal; conflicts remain diagnosable and
        # are retried at the next confirmed boundary by the same owner.
        for stream_id, revision in gameplay_event_store.get_stream_heads().items():
            prefix = "gameplay:resources:"
            if not stream_id.startswith(prefix) or revision <= 0:
                continue
            actor_ref = stream_id[len(prefix):]
            try:
                # A confirmed boundary may be delivered more than once by the
                # cadence driver. Once this actor already has a recovery event
                # for that boundary, the caller has no new work to submit.
                # Keep the owner strict about changed duplicate requests while
                # making repeated delivery a stable no-op at the caller edge.
                if any(
                    event.event_type == "gameplay.resource.recovered"
                    and event.payload.get("confirmed_world_tick") == driver.current_tick
                    for event in gameplay_event_store.read_stream(stream_id)
                ):
                    continue
                resource_recovery_caller.recover(
                    actor_ref=actor_ref,
                    world_ref=driver.world_runtime.mode.world_ref,
                    timeline_ref=driver.clock.timeline.timeline_id,
                    confirmed_world_tick=driver.current_tick,
                    idempotency_key=f"resource-recovery:{actor_ref}:{driver.current_tick}",
                    expected_revision=revision,
                    read_stream_revisions={stream_id: revision},
                )
            except ValueError as exc:
                if str(exc) != "resource_recovery_no_complete_period":
                    resource_recovery_failures.append((actor_ref, str(exc)))
    driver.on_confirmed_time = advance_confirmed
    return driver


def _assemble_equipment_runtime() -> EquipmentCommandService:
    """Compose the production Equipment caller over the shared store.

    Content is authored and versioned; composition registers definitions only.
    It never creates a player item or a second store.
    """
    from app.gameplay.ability_runtime import AbilityDefinitionRegistry
    from app.gameplay.equipment_runtime import EquipmentDefinitionRegistry, EquipmentSlotDefinition
    from app.gameplay.modifier_runtime import ModifierDefinitionRegistry
    from app.gameplay.resource_modifier_admission import CONTENT_PATH, ResourceModifierMappingRegistry, register_mana_focus_content
    from hashlib import sha256
    import yaml

    global equipment_command_service, equipment_prediction_service, equipment_definition_registry
    global ability_definition_registry, modifier_definition_registry, resource_modifier_mapping_registry
    equipment_definition_registry = EquipmentDefinitionRegistry()
    ability_definition_registry = AbilityDefinitionRegistry()
    modifier_definition_registry = ModifierDefinitionRegistry()
    resource_modifier_mapping_registry = ResourceModifierMappingRegistry()
    raw_content = CONTENT_PATH.read_bytes()
    content_registration = register_mana_focus_content(
        inventory=inventory_definition_registry,
        equipment=equipment_definition_registry,
        modifiers=modifier_definition_registry,
        mappings=resource_modifier_mapping_registry,
        raw=raw_content,
    )

    def content_source() -> EquipmentContentSource:
        raw = CONTENT_PATH.read_bytes()
        document = yaml.safe_load(raw.decode("utf-8"))
        return EquipmentContentSource(document["revision"], "sha256:" + sha256(raw).hexdigest())

    def scope() -> EquipmentWorldScope | None:
        driver = globals().get("_population_runtime_driver")
        if driver is None:
            return None
        mode = getattr(getattr(driver, "world_runtime", None), "mode", None)
        timeline = getattr(getattr(getattr(driver, "clock", None), "timeline", None), "timeline_id", None)
        world = getattr(mode, "world_ref", None)
        return EquipmentWorldScope(world, timeline) if isinstance(world, str) and isinstance(timeline, str) else None

    equipment_command_service = EquipmentCommandService(
        store=gameplay_event_store,
        controller_auth=embodied_controller_auth_service,
        scope_resolver=scope,
        inventory_registry=inventory_definition_registry,
        equipment_registry=equipment_definition_registry,
        ability_registry=ability_definition_registry,
        modifier_registry=modifier_definition_registry,
        slots=(EquipmentSlotDefinition(content_registration["slot_key"]),),
        resource_modifier_mappings=resource_modifier_mapping_registry,
        content_source=content_source,
        admitted_content=EquipmentContentSource(content_registration["revision"],
                                                 "sha256:" + sha256(raw_content).hexdigest()),
    )
    # Operational expiry survives restart using the existing wall clock. World
    # ticks remain in the owner read set and never determine this TTL.
    now = lambda: int(time())
    equipment_prediction_service = EquipmentPredictionService(
        equipment=equipment_command_service,
        prediction=PredictionAuthority(store=gameplay_event_store),
        now=now,
    )
    return equipment_command_service


def submit_temporal_profile_migration(**request):
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise RuntimeStopped("runtime_stopped")

    def activate():
        from app.world_runtime.temporal_migration import submit_migration
        if _population_runtime_driver is None or status_temporal_consumer is None:
            raise ValueError("temporal_migration_runtime_unavailable")
        return submit_migration(_population_runtime_driver, status_temporal_consumer, **request)

    return execution.submit(activate)


def submit_settlement_batch(*, batch_ref, budget, advancement_owner_ref, plan=None, window=None):
    """Trusted internal advancement caller; no external domain write ingress."""
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise RuntimeStopped("runtime_stopped")

    def settle():
        from app.world_runtime.batch_settlement import FrozenSettlementWindow
        driver = _population_runtime_driver
        if driver is None or advancement_owner_ref != driver.clock.timeline.advancement_owner_ref:
            raise ValueError("batch_window_advancement_owner_mismatch")
        coordinator = _settlement_batch_coordinator
        saved = gameplay_event_store.get_projection_checkpoint(f"batch-input:{batch_ref}")
        if plan is None:
            if window is not None:
                raise ValueError("batch_window_without_plan")
            admitted = coordinator.load(batch_ref)
        else:
            if plan.batch_ref != batch_ref or window is None:
                raise ValueError("batch_window_input_missing")
            # Existing requests use their original pins after activation/restart.
            frozen = coordinator.load(batch_ref).frozen_window if saved else FrozenSettlementWindow(
                window, driver.clock.timeline, driver.clock.temporal_profile, driver.mapping)
            if plan.frozen_window is not None and plan.frozen_window != replace(frozen, window=window):
                raise ValueError("batch_input_identity_reused" if saved else "batch_window_pins_mismatch")
            admitted = replace(plan, frozen_window=replace(frozen, window=window))
            if saved is None:
                activations = gameplay_event_store.read_stream(f"temporal-activation:{window.timeline_id}")
                activation_tick = max((event.payload["request"]["boundary_tick"] for event in activations
                                       if event.event_type == "world_runtime.time_migration.committed"), default=0)
                if (driver.migration_pending or driver.world_runtime.is_paused()
                        or window.from_time.canonical_time_value < activation_tick
                        or window.to_time.canonical_time_value != driver.current_tick
                        or window.to_time.canonical_time_value - window.from_time.canonical_time_value != driver.window_size):
                    raise ValueError("batch_window_activation_boundary_mismatch")
                admitted.frozen_window.validate(admitted)
        return coordinator.execute(admitted, budget=budget)

    return execution.submit(settle)


def submit_replay_checkpoint(*, checkpoint_ref, batch_refs, advancement_owner_ref):
    """Trusted internal reconstruction boundary; no transport read permission."""
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise RuntimeStopped("runtime_stopped")

    def capture():
        from app.world_runtime.replay_checkpoint import capture_scoped_checkpoint
        from app.world_runtime.replay_participants import capture_participants
        driver = _population_runtime_driver
        if driver is None or advancement_owner_ref != driver.clock.timeline.advancement_owner_ref:
            raise ValueError("replay_advancement_owner_mismatch")
        delivery_authority, delivery_recipient, delivery_now = _social_delivery_replay_binding()
        return capture_scoped_checkpoint(store=gameplay_event_store, checkpoint_ref=checkpoint_ref,
            batch_refs=batch_refs, participants=lambda: capture_participants(gameplay_event_store,
                _settlement_batch_coordinator, driver, status_temporal_consumer, batch_refs,
                inventory_authority=globals().get("inventory_authority_service"),
                presence_authority=globals().get("population_presence_authority"),
                social_authority=globals().get("social_fact_authority_service"),
                social_recipient_ref="character:siming", social_now="2026-08-30T00:00:00Z",
                social_delivery_authority=delivery_authority,
                social_delivery_recipient_ref=delivery_recipient, social_delivery_now=delivery_now))

    return execution.submit(capture)


def submit_replay_tail(*, checkpoint_ref, advancement_owner_ref, tail=None, expected_result_digest=None):
    """Capture or rebuild a bounded tail without resubmitting domain commands."""
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise RuntimeStopped("runtime_stopped")

    def replay():
        from app.world_runtime.replay_checkpoint import capture_scoped_tail, replay_scoped_tail
        from app.world_runtime.replay_participants import capture_participants
        driver = _population_runtime_driver
        if driver is None or advancement_owner_ref != driver.clock.timeline.advancement_owner_ref:
            raise ValueError("replay_advancement_owner_mismatch")
        delivery_authority, delivery_recipient, delivery_now = _social_delivery_replay_binding()
        if tail is not None:
            return replay_scoped_tail(store=gameplay_event_store, checkpoint_ref=checkpoint_ref,
                tail=tail, expected_result_digest=expected_result_digest,
                inventory_authority=globals().get("inventory_authority_service"),
                presence_authority=globals().get("population_presence_authority"),
                social_authority=globals().get("social_fact_authority_service"),
                social_delivery_authority=delivery_authority)
        checkpoint = gameplay_event_store.get_projection_checkpoint(checkpoint_ref)
        if checkpoint is None:
            raise ValueError("replay_checkpoint_missing")
        refs = checkpoint.state["batch_refs"]
        return capture_scoped_tail(store=gameplay_event_store, checkpoint_ref=checkpoint_ref,
            participants=lambda: capture_participants(gameplay_event_store,
                _settlement_batch_coordinator, driver, status_temporal_consumer, refs,
                inventory_authority=globals().get("inventory_authority_service"),
                presence_authority=globals().get("population_presence_authority"),
                social_authority=globals().get("social_fact_authority_service"),
                social_recipient_ref="character:siming", social_now="2026-08-30T00:00:00Z",
                social_delivery_authority=delivery_authority,
                social_delivery_recipient_ref=delivery_recipient, social_delivery_now=delivery_now))

    return execution.submit(replay)


def submit_social_delivery(*, notice_event_id, operational_now=None,
                           command_id, idempotency_key, causation_id, correlation_id):
    """Admitted Government notice -> Social delivery application ingress.

    Recipient selection is performed by the caller from the source contract;
    transport callers cannot provide an arbitrary recipient scope.
    """
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise RuntimeStopped("runtime_stopped")

    def deliver():
        if social_delivery_caller is None or _population_runtime_driver is None:
            raise ValueError("social_delivery_runtime_unavailable")
        pins = _population_runtime_driver.publish_window.confirmed_time_pins() if hasattr(
            _population_runtime_driver.publish_window, "confirmed_time_pins") else None
        if not isinstance(pins, dict):
            raise ValueError("social_delivery_temporal_pins_missing")
        # The application ingress must use the same confirmed boundary that
        # owns the current driver instance. A stale serialized pin set cannot
        # be reinterpreted as a new Social request.
        driver = _population_runtime_driver
        if (type(pins.get("sampled_at")) is not int
                or type(pins.get("confirmation_boundary")) is not int
                or pins.get("sampled_at") != driver.current_tick
                or pins.get("confirmation_boundary") != driver.current_tick
                or pins.get("timeline_id") != driver.clock.timeline.timeline_id):
            raise ValueError("social_delivery_temporal_pins_stale")
        return social_delivery_caller.deliver_bound_receiver_notice(
            notice_event_id=notice_event_id, operational_now=operational_now,
            temporal_pins=pins, command_id=command_id,
            idempotency_key=idempotency_key, causation_id=causation_id,
            correlation_id=correlation_id,
        )

    return execution.submit(deliver)


def submit_social_delivery_expiry(*, notice_event_id, operational_now=None,
                                  command_id, idempotency_key, causation_id,
                                  correlation_id):
    """Expire a Government-bound Social delivery through the live cadence grant."""
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise RuntimeStopped("runtime_stopped")

    def expire():
        if social_delivery_caller is None or _population_runtime_driver is None:
            raise ValueError("social_delivery_runtime_unavailable")
        pins = _population_runtime_driver.publish_window.confirmed_time_pins() if hasattr(
            _population_runtime_driver.publish_window, "confirmed_time_pins") else None
        if not isinstance(pins, dict):
            raise ValueError("social_delivery_temporal_pins_missing")
        driver = _population_runtime_driver
        if (type(pins.get("sampled_at")) is not int
                or type(pins.get("confirmation_boundary")) is not int
                or pins.get("sampled_at") != driver.current_tick
                or pins.get("confirmation_boundary") != driver.current_tick
                or pins.get("timeline_id") != driver.clock.timeline.timeline_id):
            raise ValueError("social_delivery_temporal_pins_stale")
        return social_delivery_caller.expire_bound_receiver_notice(
            notice_event_id=notice_event_id, operational_now=operational_now,
            temporal_pins=pins, command_id=command_id,
            idempotency_key=idempotency_key, causation_id=causation_id,
            correlation_id=correlation_id,
        )

    return execution.submit(expire)


def submit_population_activation_presence(*, proposal, presence_idempotency_key,
                                           presence_expected_revision):
    """Production Population activation -> Presence application ingress.

    The caller must provide a proposal from the admitted Population source. The
    bound service validates the existing grant and uses the application's
    activation and Presence authorities on the same Durable store.
    """
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise RuntimeStopped("runtime_stopped")

    def commit_and_spawn():
        service = globals().get("population_activation_presence_service")
        if service is None:
            raise ValueError("population_activation_presence_runtime_unavailable")
        return service.commit_and_spawn(
            proposal,
            presence_idempotency_key=presence_idempotency_key,
            presence_expected_revision=presence_expected_revision,
            resource_timeline_ref=(_population_runtime_driver.clock.timeline.timeline_id
                                   if _population_runtime_driver is not None else None),
            resource_world_tick=(_population_runtime_driver.current_tick
                                 if _population_runtime_driver is not None else None),
        )

    return execution.submit(commit_and_spawn)


def submit_population_economy_random(
    *, policy_ref, operation_ref, effect_ref, target_ref, actor_ref, world_ref,
    timeline_ref, draw_index, world_tick, idempotency_key, command_id, pins=None,
):
    """Submit an explicit random-business demand through confirmed Population time."""
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise RuntimeStopped("runtime_stopped")

    def settle():
        caller = economy_random_caller
        driver = _population_runtime_driver
        if caller is None or driver is None:
            raise ValueError("economy_random_runtime_unavailable")
        publisher = driver.publish_window
        getter = getattr(publisher, "confirmed_time_pins", None)
        confirmed = getter() if callable(getter) else getter
        if not isinstance(confirmed, dict):
            raise ValueError("economy_random_temporal_pins_missing")
        if (type(world_tick) is not int or world_tick < 0
                or type(confirmed.get("sampled_at")) is not int
                or type(confirmed.get("confirmation_boundary")) is not int
                or confirmed.get("sampled_at") != driver.current_tick
                or confirmed.get("confirmation_boundary") != driver.current_tick
                or world_tick != driver.current_tick
                or confirmed.get("timeline_id") != driver.clock.timeline.timeline_id
                or timeline_ref != driver.clock.timeline.timeline_id):
            raise ValueError("economy_random_temporal_pins_stale")
        if pins is not None and pins != confirmed:
            raise ValueError("economy_random_temporal_pins_stale")
        return caller.submit(
            policy_ref=policy_ref, operation_ref=operation_ref, effect_ref=effect_ref,
            target_ref=target_ref, actor_ref=actor_ref, world_ref=world_ref,
            timeline_ref=timeline_ref, draw_index=draw_index, world_tick=world_tick,
            idempotency_key=idempotency_key, command_id=command_id, pins=confirmed,
        )

    return execution.submit(settle)


def submit_status_tag_command(command, *, expires_after_steps=None):
    """Internal admitted owner ingress; external transports do not gain authority."""
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise RuntimeStopped("runtime_stopped")

    def apply():
        consumer = status_temporal_consumer
        if consumer is None or command.actor_ref not in consumer.bindings:
            raise ValueError("status_actor_not_configured")
        consumer._check_open()
        temporal = None
        if expires_after_steps is not None or command.expiry is not None:
            if _population_runtime_driver is None:
                raise ValueError("status_time_binding_missing")
            temporal = consumer.context(_population_runtime_driver, command.actor_ref)
        return status_tag_service.apply(command, temporal=temporal, expires_after_steps=expires_after_steps)

    return execution.submit(apply)


def start_population_runtime() -> asyncio.Task[None] | None:
    """同步测试入口；生产路径先在 owner 内完成装配。"""
    global _population_runtime_driver, _population_runtime_task, _population_runtime_stop_event
    global _population_runtime_failure
    if _population_runtime_task is not None and not _population_runtime_task.done():
        return _population_runtime_task
    if runtime_execution is None:
        _population_runtime_driver = _build_population_driver()
    elif runtime_execution.snapshot()["state"] != "running":
        raise RuntimeStopped("runtime_not_running")
    if _population_runtime_driver is None:
        return None
    _population_runtime_failure = None
    _population_runtime_stop_event = asyncio.Event()
    _population_runtime_task = asyncio.create_task(
        _run_population_runtime(_population_runtime_driver, _population_runtime_stop_event),
        name="population-cadence-runtime",
    )
    return _population_runtime_task


def get_population_runtime_failure() -> BaseException | None:
    checkpoint_failure = (
        _sqlite_wal_checkpoint_worker.failure()
        if _sqlite_wal_checkpoint_worker is not None
        else None
    )
    return (
        _population_runtime_failure
        or _character_cognition_failure
        or _siming_cognition_failure
        or checkpoint_failure
    )


def stop_population_runtime() -> None:
    """通知并取消当前运行时的单例群体节拍驱动器。"""
    global _population_runtime_driver, _population_runtime_task, _population_runtime_stop_event
    if _population_runtime_stop_event is not None:
        _population_runtime_stop_event.set()
    if _population_runtime_task is not None and not _population_runtime_task.done():
        _population_runtime_task.cancel()
    _population_runtime_driver = None
    _population_runtime_task = None
    _population_runtime_stop_event = None


async def _shutdown_population_runtime() -> None:
    """停止群体节拍任务，并等待其完成取消。"""
    task = _population_runtime_task
    stop_population_runtime()
    if task is not None:
        try:
            await task
        except asyncio.CancelledError:
            pass
        except Exception:
            # 失败已记录供 health 查询，资源关闭不能被失败任务阻断。
            pass


def _release_interrupted_character_activations() -> None:
    """独占存档启动后正式释放旧进程凭据，不改 Core 时间线或原认知入站。"""
    if _runtime_storage_lease is None or not _runtime_storage_lease.is_held:
        raise RuntimeError("runtime_storage_lease_required")
    core = character_agent_runtime
    if core.pending_actor_activations() or core.pending_cognition_jobs():
        raise RuntimeError("activation_recovery_not_idle")
    authority = core._activation_authority
    if authority is None:
        raise RuntimeError("activation_authority_unavailable")
    for actor_id in authority.registry.actor_ids():
        lock = core.get_character_activation_lock(actor_id)
        if lock is None:
            continue
        receipt = authority.release_lock(lock_ref=lock.lock_ref,
            expected_revision=authority.store.get_stream_head(f"population:{lock.world_ref}"))
        if not receipt.committed:
            raise RuntimeError(f"activation_recovery_failed:{receipt.stop_reason}")


@app.on_event("startup")
async def _start_population_runtime_on_startup() -> None:
    global runtime_execution, _population_runtime_driver, _population_runtime_failure, gameplay_mirror_connection_registry
    global _character_cognition_task, _character_cognition_failure
    global _siming_cognition_task, _siming_cognition_failure
    global _mirror_transport_generation, _mirror_transport_accepting
    if runtime_execution is not None:
        if runtime_execution.snapshot()["state"] != "running":
            raise RuntimeStopped("previous_runtime_not_stopped")
        if _population_runtime_task is not None:
            return
    try:
        if runtime_execution is None:
            _mirror_transport_generation += 1
            _mirror_transport_accepting = True
            gameplay_mirror_connection_registry = GameplayMirrorConnectionRegistry()
            runtime_execution = RuntimeExecution(on_stop=lambda: close_runtime_resources(),
                                                 execution_credit=_runtime_execution_credit)

            def initialize() -> None:
                global _runtime_storage_lease
                if Path(settings.heavenly_graph_path).name != ":memory:":
                    _runtime_storage_lease = RuntimeStorageLease(settings.heavenly_graph_path)
                _reset_runtime_state(restore_gameplay=True)
                if _runtime_storage_lease is not None:
                    _release_interrupted_character_activations()

            await asyncio.wrap_future(runtime_execution.submit(initialize))
        _population_runtime_driver = await asyncio.wrap_future(runtime_execution.submit(_build_population_driver))
        start_population_runtime()
        if _siming_cognition_driver is not None and _siming_cognition_task is None:
            _siming_cognition_failure = None
            _siming_cognition_task = asyncio.create_task(_run_siming_cognition(), name="siming-cognition")
        if _character_cognition_driver is not None and _character_cognition_task is None:
            _character_cognition_failure = None
            _character_cognition_task = asyncio.create_task(_run_character_cognition(), name="character-cognition")
    except BaseException as exc:
        _population_runtime_failure = exc
        try:
            # ASGI 启动失败不会保证再调用 shutdown，必须主动由原 owner 排空关闭。
            await asyncio.shield(_stop_population_runtime_on_shutdown())
        except BaseException:
            # 保留原启动异常；关闭失败或超时仍由原实例阻止再次启动。
            pass
        raise


@app.on_event("shutdown")
async def _stop_population_runtime_on_shutdown() -> None:
    global runtime_execution, _mirror_transport_generation, _mirror_transport_accepting
    _mirror_transport_accepting = False
    _mirror_transport_generation += 1
    for closer in tuple(websocket_transport_closers.values()):
        closer("runtime_shutdown")
    await asyncio.sleep(0)
    try:
        await _shutdown_population_runtime()
        try:
            await _shutdown_character_cognition()
        finally:
            await _shutdown_siming_cognition()
    finally:
        execution = runtime_execution
        if execution is not None:
            # join 不占用 ASGI loop，超时仍保留实例，禁止产生第二个 writer。
            stopped = await asyncio.to_thread(execution.stop, timeout_seconds=10.0)
            if stopped:
                await asyncio.wrap_future(execution.closed)
                runtime_execution = None


class TrustedLocalGameplayMirrorEnrollmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    launch_profile_ref: str


class TrustedLocalEmbodiedControllerEnrollmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    launch_profile_ref: str


class TrustedLocalGameplayMirrorLiveProbeCommitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TrustedLocalGameplayMirrorLiveProbeControlledCloseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_ref: str


def actor_private_scope(actor_id: str) -> HeavenlyGraphScope:
    return HeavenlyGraphScope(
        world_id="world:demo",
        session_id="session:demo",
        story_branch_id="branch:main",
        graph_namespace="actor_private",
        owner_actor_id=actor_id,
    )


def siming_scope_for_event(event: AuthorityEvent) -> HeavenlyGraphScope:
    payload = event.payload if isinstance(event.payload, dict) else {}
    return HeavenlyGraphScope(
        world_id=str(payload.get("world_id", "world:demo") or "world:demo"),
        session_id=str(payload.get("session_id", "session:demo") or "session:demo"),
        story_branch_id=str(payload.get("story_branch_id", "branch:main") or "branch:main"),
        room_id=event.room_id,
        scene_id=event.scene_id,
    )


class FrontendSimingCharacterDispatchAdapter(SimingCharacterDispatchAdapter):
    def dispatch(self, event: AuthorityEvent) -> SimingCharacterDispatchResult:
        result = super().dispatch(event)
        _queue_siming_character_dispatch_messages(event.event_id, result)
        return result


@dataclass
class RuntimeState:
    population_roster: PopulationRoster
    heavenly_graph: SQLiteHeavenlyGraphAdapter
    character_graph_memory: CharacterGraphMemoryStore
    character_agent_runtime: CharacterAgentRuntime
    siming_runtime: SimingRuntime

    def close(self) -> None:
        try:
            self.character_agent_runtime.close()
        finally:
            self.heavenly_graph.close()


def _close_constructed_runtime_resource(resource) -> None:
    try:
        resource.close()
    except BaseException:
        # 局部构造尚未绑定全局；失败资源必须保留给 owner 终结器重试。
        _failed_runtime_resources.append(resource)
        raise


def _close_failed_runtime_resources() -> None:
    for resource in tuple(_failed_runtime_resources):
        resource.close()
        _failed_runtime_resources.remove(resource)


def _close_sqlite_wal_checkpoint_worker() -> None:
    global _sqlite_wal_checkpoint_worker
    worker = _sqlite_wal_checkpoint_worker
    if worker is None:
        return
    try:
        worker.close()
    finally:
        if not worker.is_alive():
            _sqlite_wal_checkpoint_worker = None


def build_runtime_state(runtime_settings: Settings) -> RuntimeState:
    with ExitStack() as cleanup:
        state = _assemble_runtime_state(runtime_settings, cleanup)
        cleanup.pop_all()
        return state


def _assemble_runtime_state(runtime_settings: Settings, cleanup: ExitStack) -> RuntimeState:
    roster = load_population_roster(runtime_settings.population_roster_path)
    graph_path = Path(runtime_settings.heavenly_graph_path)
    graph_path.parent.mkdir(parents=True, exist_ok=True)
    heavenly_graph = SQLiteHeavenlyGraphAdapter(graph_path)
    cleanup.callback(_close_constructed_runtime_resource, heavenly_graph)
    require_graph_continuity = os.environ.get("CHARACTER_GRAPH_REQUIRE_CONTINUITY", "").strip() == "1"
    character_agent_storage_root = (
        None
        if graph_path.name == ":memory:" or require_graph_continuity
        else graph_path.parent / f"{graph_path.name}.character-agent"
    )
    continuity_store = CharacterGraphContinuityStore(
        heavenly_graph,
        scope_resolver=actor_private_scope,
        require_complete_snapshot=True,
    )
    state_group_registry = StateGroupRegistry()
    for raw_configuration in runtime_settings.gameplay_mirror_phase3_actor_configs:
        configuration = Phase3MirrorActorConfiguration.model_validate(raw_configuration)
        for definition in configuration.state_group_definitions:
            try:
                state_group_registry.register(definition)
            except ValueError as exc:
                if str(exc) != "state_group_definition_duplicate":
                    raise
    graph_memory = CharacterGraphMemoryStore(
        heavenly_graph,
        scope_resolver=actor_private_scope,
        continuity_reader=continuity_store.read_snapshot,
        require_continuity_snapshot=require_graph_continuity,
    )
    memory_router = CharacterMemoryStoreRouter(
        light_store=CharacterAgentMemoryStore(),
        graph_store=graph_memory,
        heavy_actor_ids=frozenset(runtime_settings.character_graph_memory_heavy_actor_ids),
    )
    # 构造 runtime 自身也可能失败；连接在传入构造器前就登记到失败清理栈。
    session_store = CharacterAgentSessionStore(storage_root=character_agent_storage_root,
        database_path=graph_path if graph_path.name != ':memory:' else None)
    cleanup.callback(_close_constructed_runtime_resource, session_store)
    from app.character_agent.skills.catalog import create_runtime_skill_registry
    from app.character_agent.skills.learning_authority import RegisteredLearningAuthority
    learning_store = globals().get("gameplay_event_store")
    learning_reader = (RegisteredLearningAuthority(store=learning_store,
        registry=create_runtime_skill_registry(), rules=())
        if isinstance(learning_store, GameplayEventStore) else None)
    character_agent_runtime = CharacterAgentRuntime(
        continuity_actor_ids=frozenset(roster.actor_ids),
        storage_root=character_agent_storage_root,
        session_store=session_store,
        learning_authority=learning_reader,
        learning_world_ref=_bakery_population_mode().world_ref if learning_reader is not None else None,
        memory_store=memory_router,
        memory_known_time_provider=_character_memory_known_time,
        continuity_store=continuity_store,
        state_group_registry=state_group_registry,
        behavior_turn_recorder=BehaviorTurnRecorder(heavenly_graph),
        behavior_turn_scope_resolver=actor_private_scope,
        suggestion_ttl_seconds=runtime_settings.character_suggestion_ttl_seconds,
    )
    llm_provider = build_siming_llm_provider(runtime_settings)
    population_owner = None
    population_owner_executors = {}
    owner_store = globals().get("gameplay_event_store")
    if isinstance(owner_store, GameplayEventStore):
        package_registry = globals().get("production_package_registry")
        inventory_registry = globals().get("inventory_definition_registry")
        social_policy_registry = globals().get("production_social_policy_registry")
        active_bindings = (
            package_registry.active_patch_set.capability_bindings
            if package_registry is not None and package_registry.active_patch_set is not None
            else ()
        )
        inventory_bindings = tuple(
            binding
            for binding in active_bindings
            if binding.family_ref == "production_output_custody@1"
        )
        social_bindings = tuple(
            binding
            for binding in active_bindings
            if binding.family_ref == "population_signal_materialization@1"
        )
        profile_dir = Path(__file__).resolve().parents[2] / "assets" / "characters" / "profiles"
        owner_registry = CharacterProfileRegistry.from_directory(profile_dir)
        owner_mode = _bakery_population_mode()
        population_owner = ScheduleGatedSupplyOwnerExecutor(
            merger=ContinuityMergeAuthority(store=owner_store, registry=owner_registry, mode=owner_mode),
            context_builder=ScheduleGatedSupplyOwnerExecutor.context_from_intent_payload,
        )
        population_owner_executors = {
            "population:organization-window-due:v1": OrganizationOperatingWindowDueOwnerExecutor(
                authority=OrganizationAuthority(store=owner_store, package_registry=package_registry)
            ),
            "population:organization-production-work-contribution:v1": OrganizationProductionWorkContributionOwnerExecutor(
                authority=OrganizationAuthority(
                    store=owner_store,
                    package_registry=package_registry,
                )
            ),
        }
        if (
            inventory_registry is not None
            and len(inventory_bindings) == 2
            and {
                (
                    binding.binding_ref,
                    binding.package_revision,
                    binding.descriptor_ref,
                    binding.descriptor_revision,
                )
                for binding in inventory_bindings
            }
            == {
                (
                    "binding:production-output-custody-bread@1",
                    "package:production-output-custody:bread@1",
                    "descriptor:inventory-production-output-custody@1",
                    "descriptor:inventory-production-output-custody@1",
                ),
                (
                    "binding:production-output-custody-flour@1",
                    "package:production-output-custody:flour@1",
                    "descriptor:inventory-production-output-custody@1",
                    "descriptor:inventory-production-output-custody@1",
                ),
            }
        ):
            population_owner_executors[
                "population:inventory-output-custody:v1"
            ] = InventoryOutputCustodyOwnerExecutor(
                authority=InventoryAuthorityService(
                    store=owner_store,
                    registry=inventory_registry,
                    package_registry=package_registry,
                )
            )
        if (
            social_policy_registry is not None
            and len(social_bindings) == 1
            and {
                (
                    binding.binding_ref,
                    binding.package_revision,
                    binding.descriptor_ref,
                    binding.descriptor_revision,
                )
                for binding in social_bindings
            }
            == {
                (
                    "binding:population-materialization@1",
                    "package:population-materialization:v1",
                    "descriptor:population-signal-materialization@1",
                    "descriptor:population-signal-materialization@1",
                )
            }
        ):
            population_owner_executors[
                "population:social-population-signal:v1"
            ] = SocialPopulationSignalOwnerExecutor(
                authority=SocialFactAuthority(
                    registry=social_policy_registry,
                    store=owner_store,
                    package_registry=package_registry,
                )
            )

    def actor_autonomy(proposal) -> bool:
        actor_id = proposal.target_actor_id
        if not character_agent_runtime.supports_actor(actor_id):
            return False
        supervision = character_agent_runtime.get_supervision_state_record(actor_id)
        if (
            supervision.current_level in {"medium", "strong"}
            and not supervision.active_constraints.allow_proactive_initiation
        ):
            return False
        return character_agent_runtime.is_command_allowed_for_mode(
            character_agent_runtime.get_control_mode(actor_id), "speak"
        )

    support = None
    if runtime_settings.siming_heavenly_mode != "off":
        memory = SimingHeavenlyMemoryService(heavenly_graph)
        story = SimingStoryGraphRuntime(heavenly_graph, memory)
        obligations = SimingStoryObligationRuntime(heavenly_graph, memory)
        resources = ResourceCapabilityRegistry()
        actor_memory = ActorMemoryReadGateway(character_agent_runtime)
        support = SimingHeavenlyRuntimeSupport(
            mode=runtime_settings.siming_heavenly_mode,
            memory=memory,
            compiler=SimingContextCompiler(heavenly_graph),
            actor_memory=actor_memory,
            story=story,
            obligations=obligations,
            resources=resources,
            staging=SimingStoryNodeStaging(story, memory, obligations),
            bridges=lambda context: SimingAdaptiveBridge(
                graph=heavenly_graph,
                compiled_context=context,
                story_runtime=story,
                obligations=obligations,
                resources=resources,
                actor_memory_gateway=actor_memory,
                actor_autonomy=actor_autonomy,
            ),
            llm_provider=llm_provider,
        )
    return RuntimeState(
        population_roster=roster,
        heavenly_graph=heavenly_graph,
        character_graph_memory=graph_memory,
        character_agent_runtime=character_agent_runtime,
        siming_runtime=SimingRuntime(
            llm_provider=llm_provider,
            heavenly_support=support,
            population_capability=PopulationSimulationCapability(
                owner_executor=population_owner,
                owner_executors=population_owner_executors,
                continuity_port=CharacterRuntimeContinuityPort(character_agent_runtime),
            ),
            behavior_turn_recorder=BehaviorTurnRecorder(heavenly_graph),
            behavior_turn_scope_resolver=siming_scope_for_event,
        ),
    )


def _close_character_continuations(*, reason: str) -> None:
    if _dialogue_coordinator is not None:
        _dialogue_coordinator.close(reason=reason)
        return
    previous = globals().get("character_agent_runtime")
    if previous is None:
        return
    first_error = None
    for cleanup in (previous.reset_cognition_jobs, previous.reset_actor_activations):
        try:
            cleanup()
        except Exception as error:
            first_error = first_error or error
    if first_error is not None:
        raise first_error


def reset_runtime_state(*, restore_gameplay: bool = False) -> None:
    """仅供无生产 owner 的同步测试及离线工具重建状态。"""
    global _population_runtime_failure
    if runtime_execution is not None:
        raise RuntimeError("reset_requires_runtime_owner")
    stop_population_runtime()
    _reset_runtime_state(restore_gameplay=restore_gameplay)
    _population_runtime_failure = None


def _mirror_send_lease(context: WebSocketConnectionContext, sink: GameplayMirrorTransportSink) -> int | None:
    """owner 复核原 token 的实时授权；返回的整数是 loop 唯一需要的 lease 快照。"""
    binding = context.binding
    if binding is None:
        return None
    route = _mirror_transport_routes.get(binding.session_ref)
    if route != (context.connection_ref, sink):
        return None
    now = int(time())
    current = websocket_session_auth_service.resolve_binding(binding.session_ref)
    if current == binding and current.binding_state == "bound_active" and now < current.lease_expires_at:
        return current.lease_expires_at
    reason = ("websocket_session_lease_expired" if now >= binding.lease_expires_at
              else "websocket_session_renewal_required")
    # auth 已移除时 revoke 返回 False，原 token 的 disposable scope 仍必须清理。
    if not _revoke_websocket_session_for_transport(session_ref=binding.session_ref,
            connection_ref=context.connection_ref, reason_code=reason, now=now):
        sink.close(reason)
        _drop_mirror_transport_session(context, binding.session_ref)
    return None


def _post_mirror_snapshot(session_ref: str, projection: dict[str, object]) -> None:
    if runtime_execution is None:
        gameplay_mirror_connection_registry.deliver(session_ref, projection)
    else:
        _mirror_sink_for(session_ref).post_snapshot(projection)


def _post_mirror_advisory(session_ref: str, projection: dict[str, object]) -> None:
    if runtime_execution is None:
        gameplay_mirror_connection_registry.deliver_government_drought_advisory(session_ref, projection)
    else:
        _mirror_sink_for(session_ref).post_advisory(projection)


def _mirror_sink_for(session_ref: str) -> GameplayMirrorTransportSink:
    route = _mirror_transport_routes.get(session_ref)
    if route is None:
        raise GameplayMirrorConnectionError("mirror_connection_unavailable")
    return route[1]


def _install_mirror_route(session_ref: str, connection_ref: str, sink: GameplayMirrorTransportSink) -> None:
    previous = _mirror_transport_routes.get(session_ref)
    if previous is not None:
        previous[1].close("session_replaced")
    _mirror_transport_routes[session_ref] = (connection_ref, sink)


def _reset_runtime_state(*, restore_gameplay: bool = False) -> None:
    _close_status_runtime()
    global _dialogue_provider_slots
    if _dialogue_provider_slots is None:
        _dialogue_provider_slots = DialogueProviderSlots()
    global _character_cognition_driver, _character_cognition_failure, _scheduled_cognition_source
    global _siming_cognition_driver, _siming_cognition_failure
    _siming_cognition_driver = None
    _siming_cognition_failure = None
    _character_cognition_driver = None
    _scheduled_cognition_source = None
    _character_cognition_failure = None
    _transient_cognition_turns.clear()
    with _staging_ack_lock:
        _staging_ack_keys.clear()
    for connection_ref in tuple(_cognition_output_routes.connections):
        _cognition_output_routes.disconnect(connection_ref)
    _cognition_output_routes.sources.clear()
    global _dialogue_coordinator, _mirror_transport_accepting, _mirror_transport_generation, _population_mirror_source
    _population_mirror_source = None
    if runtime_execution is None:
        _mirror_transport_accepting = True
        _mirror_transport_generation += 1
    for session_ref, (connection_ref, sink) in tuple(_mirror_transport_routes.items()):
        sink.close("runtime_reset")
        _drop_mirror_transport_session(WebSocketConnectionContext(remote_host="", observed_at=int(time()),
            connection_ref=connection_ref), session_ref)
    _close_character_continuations(reason="reset")
    _dialogue_coordinator = None
    global population_roster
    global runtime
    global character_service
    global character_perceived_input_service
    global character_expression_delivery
    global character_agent_runtime
    global esm_service
    global event_trace
    global focus_state
    global conversation_relation_service
    global character_runtime_state_service
    global authority_event_adapter
    global authority_event_bus
    global siming_audit_writer
    global siming_event_pipeline
    global frontend_authority_event_projector
    global character_agent_l4_executor
    global character_agent_l4_adapter
    global character_agent_debug_projection
    global siming_debug_projection
    global world_outcome_debug_projection
    global script_beat_projection
    global l1_occupancy_service
    global l1_projection_layer
    global l1_perception_bridge
    global interaction_orchestration_service
    global embodied_controller_auth_service
    global embodied_spatial_source
    global character_object_execution
    global embodied_controller_trusted_local_enrollment_issuer
    global embodied_controller_launcher_bootstrap_secret
    global websocket_session_auth_service
    global gameplay_mirror_trusted_local_enrollment_issuer
    global gameplay_mirror_launcher_bootstrap_secret
    global gameplay_godot_projection_repository
    global gameplay_mirror_subscription_registry
    global gameplay_mirror_session_access_service
    global gameplay_mirror_connection_registry
    global gameplay_mirror_outbox_refresh_consumer
    global gameplay_mirror_after_commit_delivery
    global government_drought_advisory_presentation_service
    global gameplay_godot_projection_publisher
    global embodied_execution_ingress
    global embodied_realization_route_gate
    global gameplay_event_store
    global population_activation_authority
    global population_presence_authority
    global population_activation_presence_service
    global stormnight_realtime_session_service
    global gameplay_outbox_dispatcher
    global adventure_basic_mirror_runtime
    global embodied_evidence_ledger
    global embodied_interaction_session_service
    global embodied_harness_task_coordinator
    global harness_execution_trace
    global harness_capability_store
    global embodied_handoff_authority_service
    global embodied_carry_place_authority_service
    global default_scene_pickup_policy_service
    global inventory_definition_registry
    global production_package_registry
    global production_social_policy_registry
    global social_fact_authority_service
    global inventory_authority_service
    global embodied_custody_inventory_authority_service
    global default_scene_archive_door_embodied_service
    global heavenly_graph
    global _pending_siming_character_dispatch_messages
    global websocket_transport_closers
    global activation_policy
    global _sqlite_wal_checkpoint_worker
    global unified_character_action_settlement_service
    global social_spatial_owner
    global combat_threat_authority
    global physics_contact_receipt_authority
    global durable_embodied_combat_adapter

    checkpoint_close_failure = None
    try:
        _close_sqlite_wal_checkpoint_worker()
    except BaseException as exc:
        checkpoint_close_failure = exc
    _close_failed_runtime_resources()
    previous_character = globals().get("character_agent_runtime")
    if isinstance(previous_character, CharacterAgentRuntime):
        previous_character.close()
    previous_graph = globals().get("heavenly_graph")
    if isinstance(previous_graph, SQLiteHeavenlyGraphAdapter):
        previous_graph.close()
    previous_audit = globals().get("siming_audit_writer")
    if isinstance(previous_audit, SqliteSimingAuditWriter):
        previous_audit.close()
    previous_gameplay = globals().get('gameplay_event_store')
    if isinstance(previous_gameplay, DurableGameplayEventStore):
        previous_gameplay.close()
    previous_trace = globals().get("harness_execution_trace")
    if isinstance(previous_trace, HarnessExecutionTraceService):
        previous_trace.close()
    previous_capabilities = globals().get("harness_capability_store")
    if isinstance(previous_capabilities, HarnessCapabilityStore):
        previous_capabilities.close()
    if checkpoint_close_failure is not None:
        raise checkpoint_close_failure
    graph_path = Path(settings.heavenly_graph_path)
    gameplay_event_store = (
        DurableGameplayEventStore(graph_path.with_name(f"{graph_path.name}.gameplay.json"))
        if restore_gameplay and graph_path.name != ":memory:"
        else GameplayEventStore()
    )
    _assemble_settlement_batch_runtime()
    _assemble_status_runtime()
    production_package_registry = build_production_package_registry(Path(WORKTREE_ROOT))
    production_social_policy_registry = build_production_social_policy_registry()
    # Application replay binds the existing P5 owner to the same Durable store.
    # This is a read-only participant binding and does not add a production caller.
    social_fact_authority_service = SocialFactAuthority(
        registry=production_social_policy_registry,
        store=gameplay_event_store,
        package_registry=production_package_registry,
    )
    inventory_definition_registry = build_production_inventory_definition_registry()
    stormnight_realtime_session_service = StormnightRealtimeSessionService(store=gameplay_event_store)
    runtime_state = build_runtime_state(settings)
    population_roster = runtime_state.population_roster
    heavenly_graph = runtime_state.heavenly_graph
    runtime = SessionInputRouter()
    if runtime_execution is None:
        websocket_transport_closers = {}
    character_agent_runtime = runtime_state.character_agent_runtime
    population_activation_authority = ProfileActivationAuthority(
        registry=character_agent_runtime._profile_registry,
        store=gameplay_event_store,
        grants=tuple(settings.population_activation_grants),
    )
    character_agent_runtime.set_activation_authority(population_activation_authority, world_ref=_bakery_population_mode().world_ref)
    population_presence_authority = PopulationPresenceAuthority(
        store=gameplay_event_store,
        activation_sources=ActivationSourceReader(
            authority=population_activation_authority,
            producer_ref=settings.population_activation_producer_ref,
        ),
    )
    from app.gameplay.resource_materialization import (
        CharacterResourceMaterializationCaller,
        ResourceMaterializationAuthorityService,
    )
    resource_materialization_authority = ResourceMaterializationAuthorityService(
        store=gameplay_event_store, registry=character_agent_runtime._profile_registry,
    )
    resource_materialization_caller = CharacterResourceMaterializationCaller(
        authority=resource_materialization_authority,
    )
    population_activation_presence_service = PopulationActivationPresenceService(
        store=gameplay_event_store,
        activation_authority=population_activation_authority,
        presence_authority=population_presence_authority,
        producer_ref=settings.population_activation_producer_ref,
        resource_materialization_caller=resource_materialization_caller,
    )
    activation_policy = ActivationPolicy()

    def dialogue_context_provider(actor_id: str) -> dict[str, object]:
        if not character_agent_runtime.supports_actor(actor_id):
            return {}
        snapshot = character_agent_runtime.get_private_snapshot(actor_id)
        speech_affect = character_agent_runtime.get_committed_affect(actor_id)
        return {
            "profile": character_agent_runtime._profile_payload(actor_id),
            "effective_profile": character_agent_runtime._effective_profile_payload(actor_id),
            "snapshot": snapshot.model_dump() if snapshot is not None else {},
            "memory": character_agent_runtime.get_memory_record_bundle(actor_id).model_dump(),
            "need_tension_state": character_agent_runtime.get_need_tension_state(actor_id),
            **({"speech_affect": speech_affect} if speech_affect else {}),
        }

    character_service = CharacterService(dialogue_context_provider=dialogue_context_provider)
    if "character_perceived_input_service" not in globals():
        character_perceived_input_service = CharacterPerceivedInputService()
    else:
        character_perceived_input_service.clear()
    esm_service = ESMService(store=gameplay_event_store, learning_disclosure_scopes={
        (scope.room_id, scope.scene_id, scope.zone_id): character_agent_runtime._learning_world_ref
        for scope in settings.embodied_spatial_scopes
        if character_agent_runtime._learning_world_ref is not None
    })
    harness_ledger_parent = (
        None
        if Path(settings.heavenly_graph_path).name == ":memory:"
        else Path(settings.heavenly_graph_path).resolve().parent
    )
    harness_ledger_stem = Path(settings.heavenly_graph_path).resolve().stem
    harness_execution_trace = HarnessExecutionTraceService(
        ledger_path=(harness_ledger_parent / f"{harness_ledger_stem}.harness-task-ledger.sqlite3") if harness_ledger_parent else None
    )
    interaction_orchestration_service = InteractionOrchestrationService(
        esm_service=esm_service,
        harness_trace=harness_execution_trace,
    )
    embodied_controller_auth_service = EmbodiedControllerAuthService()
    embodied_spatial_source = EmbodiedSpatialSource(
        store=gameplay_event_store, auth=embodied_controller_auth_service,
        scopes=settings.embodied_spatial_scopes,
    )
    communication_targets = CharacterCommunicationTargetCatalog(
        store=gameplay_event_store, source=embodied_spatial_source,
        scopes=settings.embodied_spatial_scopes,
        timeline=lambda: (_population_runtime_driver.clock.timeline
                          if _population_runtime_driver is not None else None),
        social_memories=lambda actor: character_agent_runtime.get_memory_record_bundle(actor).social_memories,
        private_talk_threshold=lambda actor: character_agent_runtime._profile_registry.get(
            actor).conversation_personality_layer.trust_threshold_for_private_talk,
    )
    character_expression_delivery = CharacterExpressionDelivery(
        runtime=character_agent_runtime, catalog=communication_targets,
    )
    character_object_execution = CharacterObjectExecution(
        runtime=character_agent_runtime, owner=esm_service, source=embodied_spatial_source,
        scopes=settings.embodied_spatial_scopes,
        learning_world_ref=character_agent_runtime._learning_world_ref,
        combat_targets=CharacterCombatTargetCatalog(
            store=gameplay_event_store, presence=population_presence_authority,
            timeline=lambda: (_population_runtime_driver.clock.timeline
                              if _population_runtime_driver is not None else None)),
        social_targets=CharacterSocialTargetCatalog(
            store=gameplay_event_store, source=embodied_spatial_source,
            scopes=settings.embodied_spatial_scopes,
            timeline=lambda: (_population_runtime_driver.clock.timeline
                              if _population_runtime_driver is not None else None)),
        communication_targets=communication_targets,
    )
    character_agent_runtime.set_target_catalog_resolver(character_object_execution.project_character_targets)
    unified_character_action_settlement_service = EmbodiedAuthoritySettlementService(store=gameplay_event_store)
    # The character execution contract has already been source-verified before
    # reaching this owner.  Compose the durable owner on the same gameplay
    # store so the normal backend path emits receipts and can recover them.
    social_spatial_owner = SocialSpatialOwner(store=gameplay_event_store)
    combat_threat_authority = CanonicalCombatThreatAuthority(
        store=gameplay_event_store, authorized_callers=("backend:street-combat",))
    physics_contact_receipt_authority = PhysicsContactReceiptAuthority(
        store=gameplay_event_store,
        verifier=PhysicsContactReceiptVerifier(settings.physics_contact_authority_secrets),
    )
    durable_embodied_combat_adapter = DurableEmbodiedCombatAdapter(
        authority=unified_character_action_settlement_service, store=gameplay_event_store,
    )
    embodied_evidence_ledger = EmbodiedEvidenceLedger()
    default_scene_archive_door_embodied_service = DefaultSceneArchiveDoorEmbodiedService(
        esm_service=esm_service,
        auth_service=embodied_controller_auth_service,
        evidence_ledger=embodied_evidence_ledger,
    )
    embodied_controller_launcher_bootstrap_secret = settings.embodied_controller_launcher_bootstrap_secret
    embodied_controller_trusted_local_enrollment_issuer = None
    if embodied_controller_launcher_bootstrap_secret and settings.embodied_controller_trusted_local_launch_profiles:
        embodied_controller_trusted_local_enrollment_issuer = TrustedLocalEmbodiedControllerEnrollmentIssuer(
            auth_service=embodied_controller_auth_service,
            launch_profiles=tuple(
                TrustedLocalEmbodiedControllerLaunchProfile(
                    profile_ref=profile.profile_ref,
                    actor_id=profile.actor_id,
                    controller_instance_id=profile.controller_instance_id,
                    credential_ttl_seconds=profile.credential_ttl_seconds,
                )
                for profile in settings.embodied_controller_trusted_local_launch_profiles
            ),
        )
    websocket_session_auth_service = WebSocketSessionAuthService()
    gameplay_mirror_launcher_bootstrap_secret = settings.gameplay_mirror_launcher_bootstrap_secret
    gameplay_mirror_trusted_local_enrollment_issuer = None
    if gameplay_mirror_launcher_bootstrap_secret and settings.gameplay_mirror_trusted_local_launch_profiles:
        gameplay_mirror_trusted_local_enrollment_issuer = TrustedLocalGameplayMirrorEnrollmentIssuer(
            auth_service=websocket_session_auth_service,
            launch_profiles=tuple(
                TrustedLocalGameplayMirrorLaunchProfile(
                    profile_ref=profile.profile_ref,
                    principal_ref=profile.principal_ref,
                    allowed_actor_refs=profile.allowed_actor_refs,
                    credential_ttl_seconds=profile.credential_ttl_seconds,
                    allowed_government_drought_advisory_jurisdiction_refs=(
                        profile.allowed_government_drought_advisory_jurisdiction_refs
                    ),
                )
                for profile in settings.gameplay_mirror_trusted_local_launch_profiles
            ),
        )
    gameplay_godot_projection_repository = GameplayGodotProjectionRepository()
    gameplay_mirror_subscription_registry = GameplayMirrorSubscriptionRegistry(
        projection_source=gameplay_godot_projection_repository.view_for,
    )
    gameplay_godot_projection_publisher = GameplayGodotProjectionPublisher(
        repository=gameplay_godot_projection_repository,
    )
    gameplay_mirror_session_access_service = GameplayMirrorSessionAccessService(
        registry=gameplay_mirror_subscription_registry,
        binding_resolver=websocket_session_auth_service.resolve_binding,
        projection_publisher=gameplay_godot_projection_publisher,
    )
    if runtime_execution is None:
        gameplay_mirror_connection_registry = GameplayMirrorConnectionRegistry()
    gameplay_mirror_after_commit_delivery = GameplayMirrorAfterCommitDelivery(
        registry=gameplay_mirror_subscription_registry,
        deliver=_post_mirror_snapshot,
        on_delivery_failure=lambda session_ref: _revoke_mirror_delivery_session(session_ref),
    )
    gameplay_mirror_outbox_refresh_consumer = GameplayMirrorOutboxRefreshConsumer(delivery=gameplay_mirror_after_commit_delivery)
    embodied_execution_ingress = EmbodiedExecutionIngress(auth_service=embodied_controller_auth_service)
    embodied_realization_route_gate = EmbodiedRealizationRouteGate()
    l1_occupancy_service = SpatialOccupancyService()
    l1_projection_layer = FactProjectionLayer()
    l1_perception_bridge = L1RuntimePerceptionBridge()
    event_trace = EventTraceService()
    focus_state = FocusStateService()
    conversation_relation_service = ConversationRelationService()
    character_runtime_state_service = CharacterRuntimeStateService()
    authority_event_adapter = Phase0AuthorityEventAdapter()
    # 总线只保留近期恢复窗口；长期历史由 Gameplay 日志恢复。
    authority_event_bus = InMemoryAuthorityEventBus(
        history_limits={"population_cadence_event": 2},
        default_history_limit=32,
    )
    government_drought_advisory_presentation_service = GovernmentDroughtAdvisoryPresentationService(
        government=GovernmentAuthority(store=gameplay_event_store),
        deliver=_post_mirror_advisory,
    )
    install_phase3_mirror_sources(
        configurations=tuple(
            Phase3MirrorActorConfiguration.model_validate(item)
            for item in settings.gameplay_mirror_phase3_actor_configs
        ),
        store=gameplay_event_store,
        publisher=gameplay_godot_projection_publisher,
    )
    def refresh_then_fanout(transaction) -> None:
        refresh = gameplay_godot_projection_publisher.after_transaction_dispatched(transaction)
        if any(gameplay_godot_projection_publisher.has_actor_source(actor_ref=actor_ref)
               or gameplay_mirror_subscription_registry.subscribed_session_refs(actor_ref=actor_ref)
               for actor_ref in refresh.unavailable_actor_refs):
            raise GameplayMirrorDeliveryError("mirror_projection_unavailable")
        gameplay_mirror_outbox_refresh_consumer.after_transaction_dispatched(transaction)
        government_drought_advisory_presentation_service.after_transaction_dispatched(transaction)

    adventure_basic_mirror_runtime = None
    if settings.adventure_basic_mirror_live_scenario:
        adventure_basic_mirror_runtime = AdventureBasicMirrorRuntime.create(
            scenario_id=settings.adventure_basic_mirror_live_scenario,
            publisher=gameplay_godot_projection_publisher,
            authority_bus=authority_event_bus,
            after_transaction_dispatched=refresh_then_fanout,
        )

    gameplay_outbox_dispatcher = GameplayOutboxDispatcher(
        store=gameplay_event_store,
        bus=authority_event_bus,
        after_transaction_dispatched=refresh_then_fanout,
    )
    embodied_interaction_session_service = EmbodiedInteractionSessionService(
        store=gameplay_event_store,
        dispatcher=gameplay_outbox_dispatcher,
        evidence_ledger=embodied_evidence_ledger,
        world_tick_provider=_session_world_clock_tick,
    )
    harness_capability_store = (
        None
        if harness_ledger_parent is None
        else HarnessCapabilityStore(harness_ledger_parent / f"{harness_ledger_stem}.harness-capabilities.sqlite3")
    )
    embodied_harness_task_coordinator = EmbodiedHarnessTaskCoordinator(
        session_service=embodied_interaction_session_service,
        evidence_ledger=embodied_evidence_ledger,
        trace=harness_execution_trace,
        capability_store=harness_capability_store,
    )
    embodied_handoff_authority_service = EmbodiedHandoffAuthorityService(
        store=gameplay_event_store,
        dispatcher=gameplay_outbox_dispatcher,
        evidence_ledger=embodied_evidence_ledger,
    )
    embodied_handoff_authority_service.seed_asset_possession(
        asset_ref="item:letter_01",
        custody_holder_ref="character:siming",
        owner_ref="character:siming",
    )
    embodied_carry_place_authority_service = EmbodiedCarryPlaceAuthorityService(
        store=gameplay_event_store,
        dispatcher=gameplay_outbox_dispatcher,
        evidence_ledger=embodied_evidence_ledger,
    )
    embodied_carry_place_authority_service.seed_asset_possession(
        asset_ref="item:crate_01",
        custody_holder_ref="world:anchor:table_01",
        owner_ref="character:siming",
    )
    embodied_carry_place_authority_service.seed_drop_target(
        target_ref="world:anchor:floor_slot_01",
        occupied_by_ref="",
        scene_revision=11,
    )
    default_scene_pickup_policy_service = DefaultScenePickupPolicyService.demo_defaults()
    inventory_authority_service = InventoryAuthorityService(
        store=gameplay_event_store,
        registry=inventory_definition_registry,
        package_registry=production_package_registry,
    )
    _assemble_equipment_runtime()
    created_inventory_containers: set[tuple[str, str]] = set()
    for pickup_policy in default_scene_pickup_policy_service.policies():
        embodied_carry_place_authority_service.seed_asset_possession(
            asset_ref=pickup_policy.asset_ref,
            custody_holder_ref=pickup_policy.source_holder_ref,
            owner_ref="world:archive",
        )
        for actor_id in pickup_policy.allowed_actor_ids:
            actor_ref = f"character:{actor_id}"
            container_id = DefaultScenePickupPolicyService.inventory_destination_for(
                pickup_policy,
                actor_id,
            )
            if not container_id:
                raise ValueError("default_scene_inventory_destination_missing")
            # 持久恢复后的容器由 Owner 事件保留，启动种子不能重复创建或清空其内容。
            exists = inventory_authority_service.has_container(actor_ref=actor_ref, container_id=container_id)
            if (actor_ref, container_id) not in created_inventory_containers and not exists:
                inventory_authority_service.create_container(
                    command_id=f"bootstrap:inventory:{actor_id}:{container_id}",
                    actor_ref=actor_ref,
                    spec=ContainerSpec(
                        container_id=container_id,
                        capacity_weight=12,
                        capacity_volume=12,
                        capacity_slots=8,
                    ),
                    idempotency_key=f"bootstrap:inventory:{actor_id}:{container_id}",
                    causation_id="runtime_reset",
                    correlation_id="runtime_reset",
                )
                created_inventory_containers.add((actor_ref, container_id))
            embodied_carry_place_authority_service.seed_drop_target(
                target_ref=f"character:{actor_id}:hand",
                occupied_by_ref="",
                scene_revision=11,
            )
    embodied_custody_inventory_authority_service = EmbodiedCustodyInventoryAuthorityService(
        store=gameplay_event_store,
        inventory_registry=inventory_definition_registry,
        custody_service=embodied_carry_place_authority_service,
    )
    embodied_carry_place_authority_service.seed_drop_target(
        target_ref="world:anchor:occupied_slot_01",
        occupied_by_ref="item:barrel_01",
        scene_revision=11,
    )
    siming_audit_writer = (
        SqliteSimingAuditWriter(graph_path.with_name(f"{graph_path.name}.siming-audit.sqlite3"))
        if graph_path.name != ":memory:" else SimingAuditWriter()
    )
    _pending_siming_character_dispatch_messages = {}
    siming_event_pipeline = SimingEventPipeline(
        bus=authority_event_bus,
        consumer=SimingEventConsumer(),
        runtime=runtime_state.siming_runtime,
        producer=SimingEventProducer(authority_event_bus),
        audit_writer=siming_audit_writer,
        character_dispatch_adapter=FrontendSimingCharacterDispatchAdapter(runtime=character_agent_runtime),
    )
    _build_siming_cognition(siming_event_pipeline)
    for event_type in SimingEventConsumer.ALLOWED_EVENT_TYPES:
        if (event_type == "population_cadence_event" and type(authority_event_bus) is InMemoryAuthorityEventBus
                and _handle_siming_authority_event is _NATIVE_SIMING_AUTHORITY_HANDLER):
            authority_event_bus._subscribe_prepared_population(
                _handle_siming_authority_event, _handle_prepared_siming_population)
        else:
            authority_event_bus.subscribe(event_type, _handle_siming_authority_event)
    authority_event_bus.subscribe("siming.staging_request", _ack_siming_staging_request)
    frontend_authority_event_projector = FrontendAuthorityEventProjector()
    authority_graph_projector = HeavenlyAuthorityEventProjector(
        heavenly_graph,
        scope_resolver=siming_scope_for_event,
    )
    # TODO: Q2 (05-Owner重构影响评估.md 第三章)
    #   决策：A（短期）+ C（长期路线图）
    #   短期（Phase 0-1）：
    #     - 改 "*" 通配为按 FactType 枚举订阅
    #     - authority_graph_projector.py:22-32 前缀表改为 FactType 声明
    #     - revision 改读真 Owner revision（不再混推 max(payload, producer_ts)）
    #   长期（Phase 2+）：
    #     - 迁移到混合架构：图只存边（关系），事实走 OwnerFactQuery
    #     - 图专注"谁在哪""谁影响谁"，不存事实副本（单一真相）
    #     - 需先完成：OwnerFactQuery 接口落地 + 图 schema 重设计
    authority_event_bus.subscribe(
        "*", authority_graph_projector.project,
        excluded_event_types=frozenset({"population_cadence_event"}),
    )
    character_agent_l4_executor = CharacterAgentL4Executor()
    character_agent_l4_adapter = CharacterAgentL4Adapter(executor=character_agent_l4_executor)
    character_agent_debug_projection = CharacterAgentDebugProjection()
    siming_debug_projection = SimingDebugProjection()
    world_outcome_debug_projection = WorldOutcomeDebugProjection()
    script_beat_projection = ScriptBeatProjection()
    for event_type in FRONTEND_AUTHORITY_EVENT_TYPES:
        authority_event_bus.subscribe(event_type, frontend_authority_event_projector.handle_event)
    # Protocol 09: Siming → ESM (08-司命与ESM协作协议.md)
    authority_event_bus.subscribe("siming.environment_request", _handle_siming_environment_request)
    debug_stream.clear()
    _publish_population_cadence_at_game_start()
    # Startup composition is already committed; drain its presentation outbox
    # before handing the fresh runtime to callers so later dispatch tests see
    # only newly committed player-facing events.
    gameplay_outbox_dispatcher.dispatch_pending()
    if isinstance(gameplay_event_store, DurableGameplayEventStore):
        checkpoint_bindings = [
            (graph_path, heavenly_graph._connection),
            (gameplay_event_store._snapshot_path, gameplay_event_store._database_connection()),
        ]
        session_connection = character_agent_runtime._session_store._connection
        if session_connection is not None:
            checkpoint_bindings.append((graph_path, session_connection))
        if isinstance(siming_audit_writer, SqliteSimingAuditWriter):
            checkpoint_bindings.append(
                (graph_path.with_name(f"{graph_path.name}.siming-audit.sqlite3"), siming_audit_writer._connection)
            )
        _sqlite_wal_checkpoint_worker = start_sqlite_wal_checkpoint_worker(checkpoint_bindings)


def _ack_siming_staging_request(event: AuthorityEvent) -> None:
    token = _cognition_origin.set(_cognition_output_routes.resolve(event.causation_id))
    try:
        _ack_siming_staging_request_from_origin(event)
    finally:
        _cognition_origin.reset(token)


def _handle_siming_environment_request(event: AuthorityEvent) -> None:
    """Protocol 09 stub: forward siming.environment_request to ESM.

    Receives siming.environment_request from the authority bus (produced by
    siming_event_producer when selected_path == "environment_change_path") and
    resolves it through ESM, publishing the resulting world_result authority event.
    """
    payload = event.payload
    request = EnvironmentRequest(
        request_id=f"siming:{event.causation_id}",
        room_id=event.room_id,
        scene_id=event.scene_id,
        zone_id=event.zone_id,
        source={"system": "siming", "event_id": event.event_id},
        target_entity_refs={"environment_ids": [str(payload.get("target_environment_id", "") or "env_default")]},
        goal=str(payload.get("goal", "") or "environment_change"),
        requested_change_type=str(payload.get("requested_change_type", "") or "light_level_drop"),
        requested_strength=str(payload.get("requested_strength", "medium") or "medium"),
        reason_tag="siming_environment_request",
        producer_ts=event.producer_ts,
        causation_id=event.causation_id,
        correlation_id=event.correlation_id,
    )
    resolution, _environment_result = esm_service.resolve_environment_request(request)
    _publish_world_result_authority_event(resolution, source_event=request)


def _ack_siming_staging_request_from_origin(event: AuthorityEvent) -> None:
    payload = event.payload
    target_actor_id = str(payload.get("target_actor_id", "") or "")
    character_accepted = character_agent_runtime.supports_actor(target_actor_id)
    character_reason = "" if character_accepted else "unsupported_actor"
    if character_accepted:
        supervision = character_agent_runtime.get_supervision_state_record(
            target_actor_id
        )
        character_accepted = (
            (
                supervision.current_level == "weak"
                or supervision.active_constraints.allow_proactive_initiation
            )
            and character_agent_runtime.is_command_allowed_for_mode(
                character_agent_runtime.get_control_mode(target_actor_id), "speak"
            )
        )
        if not character_accepted:
            character_reason = "actor_control_mode_disallows_staging"
    _publish_runtime_staging_ack(
        event,
        source="character",
        accepted=character_accepted,
        reason=character_reason,
        producer_ts=event.producer_ts + 1,
    )

    esm_accepted = all(
        isinstance(payload.get(key), str) and bool(payload[key])
        for key in ("node_id", "obligation_id", "realization_signature")
    )
    _publish_runtime_staging_ack(
        event,
        source="esm",
        accepted=esm_accepted,
        reason="" if esm_accepted else "invalid_staging_contract",
        producer_ts=event.producer_ts + 2,
    )


def _legacy_supply_projection_is_authorized(
    projection: PopulationProjection,
    *,
    cadence: PopulationCadenceInput,
    store: GameplayEventStore,
    organization_projection: Mapping[str, object],
) -> bool:
    payload = projection.payload
    if set(payload) != {
        "actor_ref",
        "candidate_kind",
        "capability_id",
        "priority",
        "state_deltas",
        "presentation_seed",
        "activation_hints",
        "exposure_basis",
        "summary",
        "source_event_refs",
        "schedule_gated_supply_source_context",
    }:
        return False
    actor_ref = payload.get("actor_ref")
    source_event_refs = payload.get("source_event_refs")
    context = payload.get("schedule_gated_supply_source_context")
    if (
        projection.ref != "projection:bakery:supply:char_a"
        or actor_ref != "character:char_a"
        or payload.get("candidate_kind") != "schedule_gated_supply"
        or payload.get("capability_id") != "population:schedule-gated-supply:v1"
        or not isinstance(source_event_refs, (list, tuple))
        or not source_event_refs
        or not isinstance(context, dict)
        or set(context)
        != {
            "mode",
            "candidate",
            "social_input",
            "household_input",
            "organization_input",
            "base_event_digest",
            "base_checkpoint_sequence",
            "tail_boundary",
        }
    ):
        return False
    try:
        mode = WorldModeProfile.model_validate(context["mode"])
        candidate = BatchIntentCandidate.model_validate(context["candidate"])
        social = FrozenSocialPlanningInput.model_validate(context["social_input"])
        household = HouseholdScheduleInput.model_validate(context["household_input"])
        organization = OrganizationScheduleInput.model_validate(
            context["organization_input"]
        )
        source_events = tuple(store.get_event(str(ref)) for ref in source_event_refs)
    except (KeyError, TypeError, ValueError):
        return False
    organization_stream = f"gameplay:organization:{organization.organization_ref}"
    return (
        mode.world_ref == cadence.world_ref
        and mode.revision == cadence.world_mode_revision
        and "supply" in mode.allowed_intent_kinds
        and candidate.intent_kind == "supply"
        and candidate.profile_ref == actor_ref
        and candidate.profile_ref
        == social.recipient_ref
        == household.recipient_ref
        == organization.recipient_ref
        and candidate.privacy_scope == cadence.report_scope
        and candidate.expected_revisions == projection.revision_vector
        and organization.source_revision_vector == projection.revision_vector
        and organization_projection.get("organization_ref")
        == organization.organization_ref
        and candidate.payload.get("organization_ref") == organization.organization_ref
        and set(candidate.payload)
        == {
            "organization_ref",
            "counterparty_organization_ref",
            "commitment_ref",
            "organization_grant_refs",
            "budget_reservation_refs",
            "schedule_work_order_ref",
        }
        and context["base_event_digest"] == cadence.base_checkpoint_digest
        and all(
            event.event_type
            in {
                "gameplay.organization.membership_recorded",
                "gameplay.organization.role_term_recorded",
                "gameplay.organization.shift_offer_recorded",
                "gameplay.organization.work_order_recorded",
            }
            and event.stream_id == organization_stream
            and event.stream_revision <= projection.revision_vector.get(organization_stream, 0)
            and event.visibility_policy == cadence.report_scope
            and event.payload.get("recipient_ref") == actor_ref
            for event in source_events
        )
    )


def publish_authorized_population_cadence(
    *,
    cadence: PopulationCadenceInput,
    store: GameplayEventStore,
    organization_projection: Mapping[str, object],
    room_id: str,
    scene_id: str,
    zone_id: str,
    causation_id: str,
    correlation_id: str,
    legacy_projections: tuple[PopulationProjection, ...] = (),
    population_projections: tuple[PopulationProjection, ...] = (),
    population_owner_receipt: PopulationOwnerReceipt | None = None,
) -> AuthorityEvent | None:
    """复用可独立验证的授权发布链路，并排空本地观察消息。"""
    event = _publish_authorized_population_cadence(
        cadence=cadence, store=store, organization_projection=organization_projection,
        room_id=room_id, scene_id=scene_id, zone_id=zone_id,
        causation_id=causation_id, correlation_id=correlation_id,
        legacy_projections=legacy_projections, population_projections=population_projections,
        population_owner_receipt=population_owner_receipt, event_bus=authority_event_bus,
        legacy_projection_authorizer=_legacy_supply_projection_is_authorized,
    )
    if event is not None:
        drain = getattr(globals().get("siming_event_pipeline"), "drain_observatory_messages", None)
        if callable(drain):
            drain()
    return event


def publish_population_cadence_window(
    *,
    world_runtime: WorldContinuityRuntime,
    window_start: int,
    window_end: int,
    room_id: str,
    scene_id: str,
    zone_id: str,
    causation_id: str,
    correlation_id: str,
    population_views: Mapping[str, object] | None = None,
) -> AuthorityEvent | None:
    """Publish one World Runtime-owned generic population window."""
    cadence = world_runtime.build_population_cadence(
        window_start=window_start,
        window_end=window_end,
    )
    return publish_authorized_population_cadence(
        cadence=cadence,
        store=world_runtime.store,
        organization_projection={},
        room_id=room_id,
        scene_id=scene_id,
        zone_id=zone_id,
        causation_id=causation_id,
        correlation_id=correlation_id,
        population_projections=world_runtime.build_population_projections(
            cadence,
            population_views=population_views,
        ),
    )


def _publish_population_cadence_at_game_start() -> AuthorityEvent | None:
    """Construct one committed game-start cadence and hand it to the publisher."""
    if authority_event_bus.list_events(
        event_type="population_cadence_event", include_realtime=True, current_only=False
    ):
        return None
    mode = _bakery_population_mode()
    # 重启不重复写入世界启动事务，也不绕过持久 outbox 重放人口窗口。
    if gameplay_event_store.get_stream_head(f"world:{mode.world_ref}") > 0:
        return None
    mode_receipt = WorldContinuityRuntime(store=gameplay_event_store, mode=mode, roster=population_roster).resume()
    if not mode_receipt.committed:
        return None
    world_source_ref = f"world:{mode.world_ref}"
    world_source_revision = int(mode_receipt.revision_vector.get(world_source_ref, 0))
    if world_source_revision <= 0:
        return None
    recipient_ref = "character:char_a"
    observed_at = "2026-08-30T00:00:00Z"
    organization = OrganizationAuthority(store=gameplay_event_store)
    schedule_result = organization.record_schedule(
        command_id="runtime-start:organization-schedule:bakery",
        organization_ref="org:bakery",
        recipient_ref=recipient_ref,
        membership_ref="membership:runtime-start:char-a",
        assignment_ref="assignment:runtime-start:char-a",
        role="baker",
        shift_ref="shift:runtime-start",
        operating_window_ref="window:runtime-start",
        work_order_ref="work:bread",
        effective_from=observed_at,
        effective_to=None,
        visibility_scope="organization:summary",
    )
    if not schedule_result.committed:
        return None
    organization_view = organization.schedule_view_for(
        organization_ref="org:bakery", recipient_ref=recipient_ref, observed_at=observed_at
    )
    organization_input = OrganizationScheduleInput.freeze(
        recipient_ref=recipient_ref, observed_at=observed_at, view=organization_view
    )
    empty_household_rows: tuple[dict[str, object], ...] = ()
    household_digest = "sha256:" + hashlib.sha256(
        json.dumps(
            {"household_memberships": empty_household_rows, "source_revision_vector": {}},
            sort_keys=True, separators=(",", ":"), default=str,
        ).encode("utf-8")
    ).hexdigest()
    household_input = HouseholdScheduleInput(
        recipient_ref=recipient_ref,
        observed_at=observed_at,
        owner_principal_ref="authority:p5:social",
        projection_digest=household_digest,
        source_revision_vector={},
        household_memberships=empty_household_rows,
    )
    social_input = FrozenSocialPlanningInput(
        recipient_ref=recipient_ref,
        observed_at=observed_at,
        projection_digest="sha256:runtime-start-social",
        source_revision_vector={},
        relationship_facts=(),
        knowledge_facts=(),
        reputation={},
    )
    organization_stream = f"gameplay:organization:{organization_input.organization_ref}"
    base_vector = {organization_stream: organization_input.source_revision_vector.get(organization_stream, 0)}
    if base_vector[organization_stream] <= 0:
        return None
    candidate = BatchIntentCandidate(
        intent_ref="intent:runtime-start:bakery:supply",
        profile_ref=recipient_ref,
        intent_kind="supply",
        payload={
            "organization_ref": organization_input.organization_ref,
            "counterparty_organization_ref": "org:supplier",
            "commitment_ref": "commitment:runtime-start:bakery:supply",
            "organization_grant_refs": [],
            "budget_reservation_refs": [],
            "schedule_work_order_ref": "work:bread",
        },
        priority=2,
        claim_refs=("claim:supply",),
        expected_revisions=dict(base_vector),
        policy_revision=mode.revision,
        package_revision="package:bakery-authored-agents:v1",
        idempotency_key="intent:runtime-start:bakery:supply",
        correlation_id="population:bakery-district:game-start:v4",
        source_ref="population:siming",
        privacy_scope="organization:summary",
    )
    tail_boundary = len(gameplay_event_store.read_events())
    base_checkpoint_digest = _population_digest(
        [event.model_dump(mode="json") for event in gameplay_event_store.read_events()]
    )
    cadence = PopulationCadenceInput(
        cadence_id="cadence:bakery-district:game-start:v4",
        world_ref=mode.world_ref,
        world_mode_ref="world-mode:bakery-district",
        world_mode_revision=mode.revision,
        cadence_source_ref=organization_stream,
        cadence_source_revision=base_vector[organization_stream],
        window_start=world_source_revision,
        window_end=world_source_revision + 1,
        base_checkpoint_ref=f"checkpoint:game-start:{tail_boundary}",
        base_checkpoint_digest=base_checkpoint_digest,
        base_revision_vector=base_vector,
        policy_revision="policy:population:v1",
        selector_revision="selector:generic:population:v1",
        ruleset_revision="rules:population:v1",
        deterministic_seed="seed:bakery-district:game-start",
        catch_up_limit=mode.catch_up_limit,
        budget=mode.batch_limit,
        report_scope="organization:summary",
    )
    candidate_projection = PopulationProjection(
        ref="projection:bakery:supply:char_a",
        scope="organization:summary",
        revision_vector=base_vector,
        payload={
            "actor_ref": recipient_ref,
            "candidate_kind": "schedule_gated_supply",
            "capability_id": "population:schedule-gated-supply:v1",
            "priority": candidate.priority,
            "state_deltas": {"dynamic_state": {"stress_load": 0.1}},
            "presentation_seed": {"task": "replenish_family_food"},
            "activation_hints": ["player_dialogue"],
            "exposure_basis": "affected_directly",
            "summary": "bakery supply commitment accepted",
            "source_event_refs": list(schedule_result.committed_event_ids),
            "schedule_gated_supply_source_context": {
                "mode": mode.model_dump(mode="json"),
                "candidate": candidate.model_dump(mode="json"),
                "social_input": social_input.model_dump(mode="json"),
                "household_input": household_input.model_dump(mode="json"),
                "organization_input": organization_input.model_dump(mode="json"),
                "base_event_digest": base_checkpoint_digest,
                "base_checkpoint_sequence": 0,
                "tail_boundary": tail_boundary,
            },
        },
    )
    return publish_authorized_population_cadence(
        cadence=cadence,
        store=gameplay_event_store,
        organization_projection={
            **organization_input.model_dump(mode="json"),
            "_world_mode_projection": {
                "world_ref": mode.world_ref,
                "mode": mode.mode,
                "revision": mode.revision,
                "committed_event_ids": list(mode_receipt.committed_event_ids),
            },
            "_social_projection": social_input.model_dump(mode="json"),
            "_household_projection": household_input.model_dump(mode="json"),
        },
        room_id="room:bakery",
        scene_id="scene:bakery",
        zone_id="zone:bakery",
        causation_id=(mode_receipt.committed_event_ids[0] if mode_receipt.committed_event_ids else "game-start:bakery"),
        correlation_id="population:bakery-district:game-start:v4",
        legacy_projections=(candidate_projection,),
    )


def _bakery_population_mode() -> WorldModeProfile:
    clock_suffix = ("" if settings.population_runtime_profile == "production" else
                    ":clock:" + _population_digest(population_clock_profile(settings.population_runtime_profile)))
    return WorldModeProfile(
        world_ref="world:bakery-district",
        mode="simulation",
        revision="mode:bakery-district:v1" + clock_suffix,
        cadence_class="daily" if not clock_suffix else "benchmark" + clock_suffix,
        batch_limit=4,
        wake_budget=4,
        catch_up_limit=2,
        allowed_intent_kinds=("work", "supply", "inspection"),
        survival_mode="narrative",
        degraded_threshold=3,
    )


def _population_digest(value: object) -> str:
    return "sha256:" + hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()


def _close_status_runtime():
    global status_tag_registry, status_tag_service, status_temporal_consumer, ecology_temporal_consumer, economy_temporal_consumer, economy_random_caller, attention_temporal_consumer
    if status_temporal_consumer is not None:
        status_temporal_consumer.close()
    status_temporal_consumer = status_tag_service = status_tag_registry = None
    if ecology_temporal_consumer is not None:
        ecology_temporal_consumer.close()
    ecology_temporal_consumer = None
    if economy_temporal_consumer is not None:
        economy_temporal_consumer.close()
    economy_temporal_consumer = None
    attention_temporal_consumer = None
    economy_random_caller = None


def _assemble_status_runtime():
    global status_tag_registry, status_tag_service, status_temporal_consumer
    configurations = tuple(Phase3MirrorActorConfiguration.model_validate(item)
                           for item in settings.gameplay_mirror_phase3_actor_configs)
    definitions, bindings = {}, {}
    for config in configurations:
        if config.actor_ref in bindings:
            raise ValueError("status_actor_configuration_duplicate")
        bindings[config.actor_ref] = config.status_time_binding
        for definition in config.status_tag_definitions:
            if definition.tag_id in definitions and definitions[definition.tag_id] != definition:
                raise ValueError("status_definition_configuration_conflict")
            definitions[definition.tag_id] = definition
    status_tag_registry = StatusTagRegistry()
    for definition in definitions.values():
        status_tag_registry.register(definition)
    status_tag_service = StatusTagAuthorityService(store=gameplay_event_store, registry=status_tag_registry)
    # Persisted statuses must not silently disappear when configuration is removed.
    # Check each status_tag event type separately to use the events_type_sequence index.
    status_event_types = (
        "gameplay.status_tag.applied",
        "gameplay.status_tag.expired",
        "gameplay.status_tag.removed",
        "gameplay.status_tag.stack_changed",
        "gameplay.status_tag.time_migrated",
    )
    for event_type in status_event_types:
        if any(e.payload.get("actor_ref") not in bindings
               for e in gameplay_event_store.read_events(event_type=event_type)):
            raise ValueError("status_actor_configuration_missing")
    status_temporal_consumer = StatusTemporalConsumer(service=status_tag_service, bindings=bindings)


def _assemble_settlement_batch_runtime() -> None:
    global _settlement_batch_coordinator
    from app.world_runtime.batch_settlement import (
        BatchSettlementCoordinator, OrganizationWindowBatchAdapter, EconomyWageBatchAdapter,
    )
    from app.gameplay.econ1_economy_runtime import EconomyAuthority
    _settlement_batch_coordinator = BatchSettlementCoordinator(adapters=(
        OrganizationWindowBatchAdapter(owner=OrganizationAuthority(store=gameplay_event_store), store=gameplay_event_store),
        EconomyWageBatchAdapter(owner=EconomyAuthority(store=gameplay_event_store), store=gameplay_event_store),
    ))


def close_runtime_resources() -> None:
    """关闭进程持有的持久资源，成功收口后才释放存档锁。"""
    global _runtime_storage_lease
    _close_status_runtime()
    for session_ref, (connection_ref, sink) in tuple(_mirror_transport_routes.items()):
        sink.close("runtime_shutdown")
        _drop_mirror_transport_session(WebSocketConnectionContext(remote_host="", observed_at=int(time()),
            connection_ref=connection_ref), session_ref)
    _close_character_continuations(reason="shutdown")
    checkpoint_close_failure = None
    try:
        _close_sqlite_wal_checkpoint_worker()
    except BaseException as exc:
        checkpoint_close_failure = exc
    _close_failed_runtime_resources()
    previous_character = globals().get("character_agent_runtime")
    if isinstance(previous_character, CharacterAgentRuntime):
        previous_character.close()
    previous_graph = globals().get("heavenly_graph")
    if isinstance(previous_graph, SQLiteHeavenlyGraphAdapter):
        previous_graph.close()
    previous_audit = globals().get("siming_audit_writer")
    if isinstance(previous_audit, SqliteSimingAuditWriter):
        previous_audit.close()
    previous_gameplay = globals().get('gameplay_event_store')
    if isinstance(previous_gameplay, DurableGameplayEventStore):
        previous_gameplay.close()
    previous_trace = globals().get("harness_execution_trace")
    if isinstance(previous_trace, HarnessExecutionTraceService):
        previous_trace.close()
    previous_capabilities = globals().get("harness_capability_store")
    if isinstance(previous_capabilities, HarnessCapabilityStore):
        previous_capabilities.close()
    if _runtime_storage_lease is not None:
        _runtime_storage_lease.close()
        _runtime_storage_lease = None
    if checkpoint_close_failure is not None:
        raise checkpoint_close_failure


def _publish_staging_ack_once(event: AuthorityEvent, *, source: str) -> bool:
    key = (event.correlation_id, source)
    with _staging_ack_lock:
        if key in _staging_ack_keys:
            _staging_ack_keys.move_to_end(key)
            return False
        authority_event_bus.publish(event)
        _staging_ack_keys[key] = None
        if len(_staging_ack_keys) > _STAGING_ACK_DEDUP_LIMIT:
            _staging_ack_keys.popitem(last=False)
        return True


def _publish_runtime_staging_ack(
    event: AuthorityEvent,
    *,
    source: str,
    accepted: bool,
    reason: str,
    producer_ts: int,
) -> None:
    ack = StagingAck(
        source=source,
        correlation_id=event.correlation_id,
        accepted=accepted,
        reason=reason,
    )
    _publish_staging_ack_once(
        authority_event_adapter.staging_ack_event(
            ack,
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            producer_ts=producer_ts,
        ),
        source=source,
    )


@app.get("/health")
def health() -> dict[str, object]:
    execution = runtime_execution.snapshot() if runtime_execution is not None else None
    return {
        "status": "unhealthy" if _population_runtime_failure is not None or (
            execution is not None and execution["state"] != "running"
        ) else "ok",
        "runtime_execution": execution,
        "population_failure": type(_population_runtime_failure).__name__ if _population_runtime_failure else None,
        "build": BACKEND_BUILD,
        "worktree_root": WORKTREE_ROOT,
    }


@app.get("/debug/panel", response_class=HTMLResponse)
def debug_panel() -> str:
    return (STATIC_DIR / "debug-panel.html").read_text(encoding="utf-8")


@app.get("/debug/static/debug-panel.js")
def debug_panel_js() -> Response:
    return Response(
        content=(STATIC_DIR / "debug-panel.js").read_text(encoding="utf-8"),
        media_type="application/javascript",
    )


@app.get("/debug/siming/read-model/{room_id}")
async def debug_siming_read_model(room_id: str) -> dict[str, object]:
    read_model = await _dialogue_owner_call(runtime_execution, lambda: siming_audit_writer.latest_read_model(room_id=room_id))
    if read_model is None:
        return {"room_id": room_id, "status": "missing"}
    return read_model.model_dump(exclude_none=True)


@app.post("/interaction/orchestrate")
async def orchestrate_structured_interaction(payload: StructuredInteractionRequest) -> dict[str, object]:
    return await _dialogue_owner_call(runtime_execution, lambda: interaction_orchestration_service.execute(payload).model_dump())


@app.post("/internal/trusted-local-gameplay-mirror-enrollment")
async def issue_trusted_local_gameplay_mirror_enrollment(
    payload: TrustedLocalGameplayMirrorEnrollmentRequest,
    request: Request,
    launcher_secret: str | None = Header(default=None, alias="X-Gameplay-Mirror-Launcher-Secret"),
) -> dict[str, object]:
    peer_host = request.client.host if request.client is not None else ""
    if peer_host not in _LOOPBACK_HOSTS:
        raise HTTPException(
            status_code=403,
            detail={"error_code": "trusted_local_gameplay_mirror_launcher_requires_loopback"},
        )
    if (
        gameplay_mirror_trusted_local_enrollment_issuer is None
        or not gameplay_mirror_launcher_bootstrap_secret
        or launcher_secret is None
        or not compare_digest(launcher_secret, gameplay_mirror_launcher_bootstrap_secret)
    ):
        raise HTTPException(
            status_code=403,
            detail={"error_code": "trusted_local_gameplay_mirror_launcher_unauthorized"},
        )
    def command():
        try:
            enrollment = gameplay_mirror_trusted_local_enrollment_issuer.issue_for_launch_profile(
                payload.launch_profile_ref,
                now=int(time()),
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail={"error_code": str(exc)}) from exc
        return enrollment.model_dump(exclude_none=True)
    return await _dialogue_owner_call(runtime_execution, command)


@app.post("/internal/trusted-local-embodied-controller-enrollment")
async def issue_trusted_local_embodied_controller_enrollment(
    payload: TrustedLocalEmbodiedControllerEnrollmentRequest,
    request: Request,
    launcher_secret: str | None = Header(default=None, alias="X-Embodied-Controller-Launcher-Secret"),
) -> dict[str, object]:
    peer_host = request.client.host if request.client is not None else ""
    if peer_host not in _LOOPBACK_HOSTS:
        raise HTTPException(
            status_code=403,
            detail={"error_code": "trusted_local_embodied_controller_launcher_requires_loopback"},
        )
    if (
        embodied_controller_trusted_local_enrollment_issuer is None
        or not embodied_controller_launcher_bootstrap_secret
        or launcher_secret is None
        or not compare_digest(launcher_secret, embodied_controller_launcher_bootstrap_secret)
    ):
        raise HTTPException(
            status_code=403,
            detail={"error_code": "trusted_local_embodied_controller_launcher_unauthorized"},
        )
    def command():
        try:
            enrollment = embodied_controller_trusted_local_enrollment_issuer.issue_for_launch_profile(
                payload.launch_profile_ref,
                now=int(time()),
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail={"error_code": str(exc)}) from exc
        return enrollment.model_dump(exclude_none=True)
    return await _dialogue_owner_call(runtime_execution, command)


def _require_trusted_local_gameplay_mirror_live_probe(
    *,
    request: Request,
    launcher_secret: str | None,
) -> None:
    peer_host = request.client.host if request.client is not None else ""
    if peer_host not in _LOOPBACK_HOSTS:
        raise HTTPException(status_code=403, detail={"error_code": "trusted_local_gameplay_mirror_launcher_requires_loopback"})
    if (
        not gameplay_mirror_launcher_bootstrap_secret
        or launcher_secret is None
        or not compare_digest(launcher_secret, gameplay_mirror_launcher_bootstrap_secret)
    ):
        raise HTTPException(status_code=403, detail={"error_code": "trusted_local_gameplay_mirror_launcher_unauthorized"})


@app.post("/internal/trusted-local-gameplay-mirror-live-probe-commit")
async def commit_trusted_local_gameplay_mirror_live_probe(
    request: Request,
    launcher_secret: str | None = Header(default=None, alias="X-Gameplay-Mirror-Launcher-Secret"),
    payload: TrustedLocalGameplayMirrorLiveProbeCommitRequest | None = None,
) -> dict[str, object]:
    """Verifier-only initial committed update selected entirely from server configuration."""

    del payload
    _require_trusted_local_gameplay_mirror_live_probe(request=request, launcher_secret=launcher_secret)
    def command():
        return _commit_configured_trusted_local_gameplay_mirror_live_probe(configuration_index=0)
    return await _dialogue_owner_call(runtime_execution, command)


@app.post("/internal/trusted-local-gameplay-mirror-live-probe-reconnect-commit")
async def commit_trusted_local_gameplay_mirror_live_probe_reconnect(
    request: Request,
    launcher_secret: str | None = Header(default=None, alias="X-Gameplay-Mirror-Launcher-Secret"),
    payload: TrustedLocalGameplayMirrorLiveProbeCommitRequest | None = None,
) -> dict[str, object]:
    """Verifier-only replacement-scope update; actor selection remains server-owned."""

    del payload
    _require_trusted_local_gameplay_mirror_live_probe(request=request, launcher_secret=launcher_secret)
    def command():
        return _commit_configured_trusted_local_gameplay_mirror_live_probe(configuration_index=1)
    return await _dialogue_owner_call(runtime_execution, command)


@app.post("/internal/trusted-local-gameplay-mirror-live-probe-prediction-confirm")
async def confirm_trusted_local_gameplay_mirror_live_prediction(
    request: Request,
    launcher_secret: str | None = Header(default=None, alias="X-Gameplay-Mirror-Launcher-Secret"),
    payload: TrustedLocalGameplayMirrorLiveProbeCommitRequest | None = None,
) -> dict[str, object]:
    """Verifier-only authority commit followed by its server-issued prediction confirmation."""

    del payload
    _require_trusted_local_gameplay_mirror_live_probe(request=request, launcher_secret=launcher_secret)
    def command():
        committed = _commit_configured_trusted_local_gameplay_mirror_live_probe(
            configuration_index=0,
            resource_delta=-1,
        )
        delivered = _deliver_trusted_local_gameplay_mirror_prediction_resolutions(
            actor_ref=str(committed["actor_ref"]),
            resolutions=(
                GameplayMirrorPredictionResolution(
                    prediction_id="prediction:live:stamina-confirm",
                    command_id="command:live:stamina-confirm",
                    resolution="confirmed",
                    transaction_id=str(committed["transaction_id"]),
                ),
            ),
        )
        view = gameplay_godot_projection_repository.view_for(str(committed["actor_ref"]))
        return {
            **committed,
            "prediction_resolution_deliveries": delivered,
            "facade_revision": view.source_facade_revision,
            "source_revision_vector": dict(view.source_revision_vector),
        }
    return await _dialogue_owner_call(runtime_execution, command)


@app.post("/internal/trusted-local-gameplay-mirror-live-probe-prediction-reject")
async def reject_trusted_local_gameplay_mirror_live_prediction(
    request: Request,
    launcher_secret: str | None = Header(default=None, alias="X-Gameplay-Mirror-Launcher-Secret"),
    payload: TrustedLocalGameplayMirrorLiveProbeCommitRequest | None = None,
) -> dict[str, object]:
    """Verifier-only stale-revision rejection with no event-batch write."""

    del payload
    _require_trusted_local_gameplay_mirror_live_probe(request=request, launcher_secret=launcher_secret)
    def command():
        if not settings.gameplay_mirror_phase3_actor_configs:
            raise HTTPException(status_code=409, detail={"error_code": "trusted_local_gameplay_mirror_live_probe_source_unavailable"})
        configuration = Phase3MirrorActorConfiguration.model_validate(settings.gameplay_mirror_phase3_actor_configs[0])
        actor_ref = configuration.actor_ref
        resource_stream = f"gameplay:resources:{actor_ref}"
        head = gameplay_event_store.get_stream_head(resource_stream)
        if head < 1:
            raise HTTPException(status_code=409, detail={"error_code": "trusted_local_gameplay_mirror_prediction_base_required"})
        transaction_id = f"tx:trusted-local-mirror-live:prediction-reject:{uuid4()}"
        command_id = f"cmd:trusted-local-mirror-live:prediction-reject:{uuid4()}"
        event_count_before = len(gameplay_event_store.read_events())
        rejected = gameplay_event_store.append_batch(
            {
                "transaction_id": transaction_id,
                "command_id": command_id,
                "expected_stream_revisions": {resource_stream: head - 1},
                "pinned_revisions": {},
                "events": [
                    {
                        "event_id": f"evt:trusted-local-mirror-live:prediction-reject:{uuid4()}",
                        "event_type": "gameplay.resource.adjusted",
                        "schema_version": 1,
                        "stream_id": resource_stream,
                        "stream_revision": 0,
                        "global_sequence": 0,
                        "transaction_id": transaction_id,
                        "command_id": command_id,
                        "causation_id": command_id,
                        "correlation_id": transaction_id,
                        "visibility_policy": "authority_only",
                        "payload": {
                            "actor_ref": actor_ref,
                            "resource_id": "core.stamina",
                            "delta": -1,
                            "reason_ref": "trusted_local_live_prediction_reject",
                        },
                    }
                ],
                "idempotency_record": {
                    "principal_ref": "trusted_local_gameplay_mirror_live_probe",
                    "idempotency_key": command_id,
                    "payload_digest": f"sha256:{command_id}",
                },
                "outbox_entries": [],
                "result_digest": f"sha256:{transaction_id}",
                "projection_refresh_hints": [],
            }
        )
        if rejected.committed:
            raise HTTPException(status_code=500, detail={"error_code": "trusted_local_gameplay_mirror_prediction_rejection_committed"})
        if len(gameplay_event_store.read_events()) != event_count_before:
            raise HTTPException(status_code=500, detail={"error_code": "trusted_local_gameplay_mirror_prediction_rejection_mutated"})
        error_code = rejected.failure.error_code if rejected.failure is not None else "stream_revision_conflict"
        delivered = _deliver_trusted_local_gameplay_mirror_prediction_resolutions(
            actor_ref=actor_ref,
            resolutions=(
                GameplayMirrorPredictionResolution(
                    prediction_id="prediction:live:stamina-reject",
                    command_id="command:live:stamina-reject",
                    resolution="rejected",
                    error_code=error_code,
                ),
            ),
        )
        view = gameplay_godot_projection_repository.view_for(actor_ref)
        return {
            "actor_ref": actor_ref,
            "transaction_id": transaction_id,
            "error_code": error_code,
            "mutation_count": 0,
            "prediction_resolution_deliveries": delivered,
            "facade_revision": view.source_facade_revision,
            "source_revision_vector": dict(view.source_revision_vector),
        }
    return await _dialogue_owner_call(runtime_execution, command)


@app.post("/internal/trusted-local-gameplay-mirror-live-probe-controlled-close")
async def close_trusted_local_gameplay_mirror_live_probe_transport(
    payload: TrustedLocalGameplayMirrorLiveProbeControlledCloseRequest,
    request: Request,
    launcher_secret: str | None = Header(default=None, alias="X-Gameplay-Mirror-Launcher-Secret"),
) -> dict[str, object]:
    """Verifier-only transport revocation that cannot mutate Gameplay authority state."""

    _require_trusted_local_gameplay_mirror_live_probe(request=request, launcher_secret=launcher_secret)
    connection_ref = gameplay_mirror_connection_registry.connection_ref_for(session_ref=payload.session_ref)
    if connection_ref is None:
        raise HTTPException(status_code=404, detail={"error_code": "mirror_live_probe_transport_unknown"})
    if not await _dialogue_owner_call(runtime_execution, lambda: _revoke_websocket_session_for_transport(
        session_ref=payload.session_ref,
        connection_ref=connection_ref,
        reason_code="mirror_delivery_unrecoverable",
        now=int(time()),
    )):
        raise HTTPException(status_code=409, detail={"error_code": "mirror_live_probe_transport_revocation_failed"})
    if runtime_execution is not None:
        closer = websocket_transport_closers.get(connection_ref)
        if closer is not None:
            closer("mirror_delivery_unrecoverable")
    return {"session_ref": payload.session_ref, "reason_code": "mirror_delivery_unrecoverable"}


def _deliver_trusted_local_gameplay_mirror_prediction_resolutions(
    *,
    actor_ref: str,
    resolutions: tuple[GameplayMirrorPredictionResolution, ...],
) -> int:
    view = gameplay_godot_projection_repository.view_for(actor_ref)
    delivered = 0
    for session_ref in gameplay_mirror_subscription_registry.subscribed_session_refs(actor_ref=actor_ref):
        if runtime_execution is None:
            gameplay_mirror_connection_registry.deliver_prediction_resolutions(
                session_ref=session_ref, actor_ref=actor_ref,
                facade_revision=view.source_facade_revision, resolutions=resolutions)
        else:
            _mirror_sink_for(session_ref).post_prediction({"actor_ref": actor_ref,
                "facade_revision": view.source_facade_revision,
                "resolutions": [item.model_dump(mode="json") for item in resolutions]})
        delivered += 1
    if delivered == 0:
        raise HTTPException(status_code=409, detail={"error_code": "trusted_local_gameplay_mirror_prediction_subscriber_required"})
    return delivered


def _commit_configured_trusted_local_gameplay_mirror_live_probe(
    *,
    configuration_index: int,
    resource_delta: int = 0,
) -> dict[str, object]:
    if not settings.gameplay_mirror_phase3_actor_configs:
        raise HTTPException(status_code=409, detail={"error_code": "trusted_local_gameplay_mirror_live_probe_source_unavailable"})
    if configuration_index >= len(settings.gameplay_mirror_phase3_actor_configs):
        raise HTTPException(status_code=409, detail={"error_code": "trusted_local_gameplay_mirror_live_probe_source_unavailable"})
    configuration = Phase3MirrorActorConfiguration.model_validate(settings.gameplay_mirror_phase3_actor_configs[configuration_index])
    actor_ref = configuration.actor_ref
    transaction_id = f"tx:trusted-local-mirror-live:{uuid4()}"
    command_id = f"cmd:trusted-local-mirror-live:{uuid4()}"
    lifecycle_stream = f"gameplay:state_groups:{actor_ref}"
    resource_stream = f"gameplay:resources:{actor_ref}"
    event_prefix = f"evt:trusted-local-mirror-live:{uuid4()}"
    events = [
        {
            "event_id": f"{event_prefix}:materialize",
            "event_type": "gameplay.state_group.materialized",
            "schema_version": 1,
            "stream_id": lifecycle_stream,
            "stream_revision": 0,
            "global_sequence": 0,
            "transaction_id": transaction_id,
            "command_id": command_id,
            "causation_id": command_id,
            "correlation_id": transaction_id,
            "visibility_policy": "authority_only",
            "payload": {"actor_ref": actor_ref, "group_id": "core.resources", "definition_version": "1", "source_patch_revision": configuration.active_patch_set_revision},
        },
        {
            "event_id": f"{event_prefix}:enable",
            "event_type": "gameplay.state_group.enabled",
            "schema_version": 1,
            "stream_id": lifecycle_stream,
            "stream_revision": 0,
            "global_sequence": 0,
            "transaction_id": transaction_id,
            "command_id": command_id,
            "causation_id": command_id,
            "correlation_id": transaction_id,
            "visibility_policy": "authority_only",
            "payload": {"actor_ref": actor_ref, "group_id": "core.resources", "definition_version": "1", "source_patch_revision": configuration.active_patch_set_revision},
        },
        {
            "event_id": f"{event_prefix}:resource",
            "event_type": "gameplay.resource.materialized",
            "schema_version": 1,
            "stream_id": resource_stream,
            "stream_revision": 0,
            "global_sequence": 0,
            "transaction_id": transaction_id,
            "command_id": command_id,
            "causation_id": command_id,
            "correlation_id": transaction_id,
            "visibility_policy": "authority_only",
            "payload": {"actor_ref": actor_ref, "resource_id": "core.stamina", "minimum": 0, "maximum": 10, "current": 6},
        },
    ]
    if gameplay_event_store.get_stream_head(lifecycle_stream) > 0:
        # Later probe updates reuse the already committed lifecycle state.
        events = events[2:]
    if gameplay_event_store.get_stream_head(resource_stream) > 0:
        events[-1]["event_type"] = "gameplay.resource.adjusted"
        events[-1]["payload"] = {
            "actor_ref": actor_ref,
            "resource_id": "core.stamina",
            "delta": resource_delta,
            "reason_ref": "trusted_local_live_probe_refresh",
        }
    result = gameplay_event_store.append_batch(
        {
            "transaction_id": transaction_id,
            "command_id": command_id,
            "expected_stream_revisions": {lifecycle_stream: gameplay_event_store.get_stream_head(lifecycle_stream), resource_stream: gameplay_event_store.get_stream_head(resource_stream)},
            "pinned_revisions": {},
            "events": events,
            "idempotency_record": {"principal_ref": "trusted_local_gameplay_mirror_live_probe", "idempotency_key": command_id, "payload_digest": f"sha256:{command_id}"},
            "outbox_entries": [
                {
                    "outbox_id": f"outbox:{event_prefix}:resource",
                    "transaction_id": transaction_id,
                    "event_id": f"{event_prefix}:resource",
                    "global_sequence": 0,
                    "topic": "gameplay.committed",
                    "audience": "godot_room",
                    "payload_projection": {"room_id": "room_demo", "scene_id": "scene_demo", "zone_id": "zone_focus", "source": {"layer": "gameplay", "system": "trusted_local_live_probe"}, "routing": {"audience_mode": "room", "routing_mode": "event_type", "target_ids": ["godot_mirror"]}, "priority": "p1", "durability": "replayable", "payload": {"actor_ref": actor_ref}},
                    "delivery_state": "pending",
                    "attempt_count": 0,
                    "last_error": None,
                }
            ],
            "result_digest": f"sha256:{transaction_id}",
            "projection_refresh_hints": [{"projection_id": "godot_mirror", "stream_id": resource_stream, "reason": "trusted_local_live_probe", "actor_refs": [actor_ref]}],
        }
    )
    if not result.committed:
        raise HTTPException(status_code=409, detail={"error_code": result.failure.error_code if result.failure else "trusted_local_gameplay_mirror_live_probe_commit_failed"})
    gameplay_outbox_dispatcher.dispatch_pending()
    return {"actor_ref": actor_ref, "transaction_id": transaction_id, "mutation_count": len(events)}


@app.post("/internal/trusted-local-adventure-basic-live-probe-commit")
async def commit_trusted_local_adventure_basic_live_probe(
    request: Request,
    launcher_secret: str | None = Header(default=None, alias="X-Gameplay-Mirror-Launcher-Secret"),
    payload: TrustedLocalGameplayMirrorLiveProbeCommitRequest | None = None,
) -> dict[str, object]:
    """Run one server-configured Adventure Basic authority path for live mirror proof."""

    del payload
    _require_trusted_local_gameplay_mirror_live_probe(request=request, launcher_secret=launcher_secret)
    def command():
        if adventure_basic_mirror_runtime is None:
            raise HTTPException(status_code=409, detail={"error_code": "adventure_basic_live_probe_source_unavailable"})
        try:
            result = adventure_basic_mirror_runtime.execute_canonical_success()
        except AdventureBasicMirrorRuntimeError as exc:
            raise HTTPException(status_code=409, detail={"error_code": str(exc)}) from exc
        return {
            "scenario_id": result.scenario_id,
            "actor_ref": adventure_basic_mirror_runtime.actor_ref,
            "transaction_ids": list(result.transaction_ids),
        }
    return await _dialogue_owner_call(runtime_execution, command)


async def _dialogue_owner_call(execution, command):
    if execution is None:
        # 未启动 lifespan 的既有同步测试兼容面。
        return command()
    while True:
        try:
            future = execution.submit(command)
        except RuntimeQueueFull:
            await asyncio.sleep(0.02)
        else:
            return await asyncio.shield(asyncio.wrap_future(future))


class WorldAdminFactionRelationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    world_ref: str = Field(min_length=1, pattern=r"^\S+$")
    timeline_ref: str = Field(min_length=1, pattern=r"^\S+$")
    actor_ref: str = Field(pattern=r"^character:[^\s:]+$")
    target_ref: str = Field(pattern=r"^character:[^\s:]+$")
    hostile: bool
    command_id: str = Field(min_length=1, pattern=r"^\S+$")
    idempotency_key: str = Field(min_length=1, pattern=r"^\S+$")
    causation_id: str = Field(min_length=1, pattern=r"^\S+$")
    correlation_id: str = Field(min_length=1, pattern=r"^\S+$")


@app.post("/admin/combat-faction-relations")
async def record_world_admin_faction_relation(
    payload: WorldAdminFactionRelationRequest,
    request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    """Explicit world-admin faction truth; no hit, encounter or life inference."""
    verifier = world_admin_credential_verifier
    if not verifier.enabled:
        raise HTTPException(status_code=503, detail={"error_code": "world_admin_unconfigured"})
    peer_host = request.client.host if request.client is not None else ""
    if request.url.scheme != "https" and peer_host not in _LOOPBACK_HOSTS:
        raise HTTPException(status_code=403, detail={"error_code": "world_admin_secure_transport_required"})
    token = authorization[7:] if authorization and authorization.startswith("Bearer ") else None
    identity = verifier.authenticate(token, world_ref=payload.world_ref, now=int(time()))
    if identity is None:
        raise HTTPException(status_code=403, detail={"error_code": "world_admin_unauthorized"})
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise HTTPException(status_code=503, detail={"error_code": "runtime_stopped"})

    def command():
        current = world_admin_credential_verifier.authenticate(token, world_ref=payload.world_ref, now=int(time()))
        if current is None or current != identity:
            raise HTTPException(status_code=403, detail={"error_code": "world_admin_unauthorized"})
        driver = _population_runtime_driver
        if driver is None or driver.world_runtime.mode.world_ref != identity.world_ref:
            raise ValueError("world_admin_runtime_world_mismatch")
        from app.gameplay.canonical_combat_authority import CombatFactionRelationAuthority, FactionRelationRequest
        owner = CombatFactionRelationAuthority(store=gameplay_event_store, authorized_callers=("world_admin",))
        return owner.record(FactionRelationRequest(
            **payload.model_dump(), authorized_caller="world_admin",
            authenticated_principal_ref=identity.principal_ref, credential_ref=identity.credential_ref))

    try:
        result = await _dialogue_owner_call(execution, command)
    except (RuntimeStopped, RuntimeQueueFull) as exc:
        raise HTTPException(status_code=503, detail={"error_code": "runtime_stopped"}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail={"error_code": str(exc)}) from exc
    if not result.committed:
        raise HTTPException(status_code=409, detail={"error_code": result.failure.error_code})
    return result.model_dump(exclude_none=True)


class WorldAdminCadenceRevocationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    world_ref: str = Field(min_length=1)
    cadence_id: str = Field(min_length=1)
    reason_code: str = Field(min_length=1)
    command_id: str = Field(min_length=1)


@app.post("/admin/cadence-revocations")
async def revoke_world_admin_cadence(
    payload: WorldAdminCadenceRevocationRequest,
    request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    verifier = world_admin_credential_verifier
    if not verifier.enabled:
        raise HTTPException(status_code=503, detail={"error_code": "world_admin_unconfigured"})
    peer_host = request.client.host if request.client is not None else ""
    if request.url.scheme != "https" and peer_host not in _LOOPBACK_HOSTS:
        raise HTTPException(status_code=403, detail={"error_code": "world_admin_secure_transport_required"})
    token = authorization[7:] if authorization and authorization.startswith("Bearer ") else None
    identity = verifier.authenticate(token, world_ref=payload.world_ref, now=int(time()))
    if identity is None:
        raise HTTPException(status_code=403, detail={"error_code": "world_admin_unauthorized"})
    execution = runtime_execution
    if execution is None or not _mirror_transport_accepting:
        raise HTTPException(status_code=503, detail={"error_code": "runtime_stopped"})

    def command():
        current_identity = world_admin_credential_verifier.authenticate(
            token, world_ref=payload.world_ref, now=int(time()))
        if current_identity is None or current_identity != identity:
            raise HTTPException(status_code=403, detail={"error_code": "world_admin_unauthorized"})
        driver = _population_runtime_driver
        if driver is None or driver.world_runtime.mode.world_ref != identity.world_ref:
            raise ValueError("world_admin_runtime_world_mismatch")
        return driver.publish_window.revoke_cadence(
            cadence_id=payload.cadence_id,
            reason_code=payload.reason_code,
            command_id=payload.command_id,
            caller_principal_ref="world_admin",
            authenticated_principal_ref=identity.principal_ref,
            credential_ref=identity.credential_ref,
        )

    try:
        result = await _dialogue_owner_call(execution, command)
    except (RuntimeStopped, RuntimeQueueFull) as exc:
        raise HTTPException(status_code=503, detail={"error_code": "runtime_stopped"}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail={"error_code": str(exc)}) from exc
    if not result.committed:
        raise HTTPException(status_code=409, detail={"error_code": result.failure.error_code})
    return result.model_dump(exclude_none=True)


_transport_cognition_inputs = ContextVar('transport_cognition_inputs', default=None)
_transient_cognition_turns = {}
_transient_cognition_tasks = set()


def _capture_transport_cognition(command, context=None):
    if runtime_execution is None:
        return command(), []
    inputs = []
    token = _transport_cognition_inputs.set(inputs)
    origin_token = _cognition_origin.set(CognitionOrigin(context.connection_ref,
        _get_dialogue_coordinator()._binding_pin(context.binding)) if context is not None else None)
    try:
        return command(), inputs
    finally:
        _transport_cognition_inputs.reset(token)
        _cognition_origin.reset(origin_token)


def _ingest_transport_cognition(source_kind, event):
    inputs = _transport_cognition_inputs.get()
    if inputs is None:
        return getattr(character_agent_runtime, source_kind)(event)
    inputs.append((source_kind, event.model_dump_json(), event.actor_id))
    return []


def _schedule_background_cognition(source_actor, producer_ts, *, source_event=None):
    if os.environ.get('SIMING_HEAVENLY_AUTOTEST_SETUP') == '1' or _transport_cognition_inputs.get() is not None:
        return
    if _scheduled_cognition_source is None:
        character_agent_runtime.run_scheduled_background_cognition_ticks(producer_ts)
        return
    _scheduled_cognition_source.admit(source_actor=source_actor, producer_ts=producer_ts,
        now=time(), source_event=source_event)


def _prepare_transport_cognition(connection_ref, source_kind, payload_json, binding_pin):
    if not _get_dialogue_coordinator()._connection_current(connection_ref, binding_pin):
        return CognitionAdvance('zero_write', reason='disconnected')
    payload = json.loads(payload_json)
    advance = character_agent_runtime.prepare_cognition_job(source_kind=source_kind,
        payload=payload, deadline_monotonic=monotonic()+30.,
        parallel_decision=source_kind == 'ingest_character_perceived_event')
    if advance.status == 'completed':
        _schedule_background_cognition(payload['actor_id'], int(payload['producer_ts']))
    if advance.next_job is not None:
        _transient_cognition_turns[(connection_ref, advance.next_job.turn_id)] = advance.next_job
    return advance


def _cancel_transport_cognition(connection_ref):
    for key in tuple(_transient_cognition_turns):
        if key[0] == connection_ref:
            character_agent_runtime.cancel_cognition_turn(key[1], reason='disconnected')
            _transient_cognition_turns.pop(key)


def _dialogue_connection_envelope(envelope_json: str, context: WebSocketConnectionContext):
    # context 是 loop 的复制品；owner 从不修改原 transport context。
    context.observed_at = int(time())
    envelope = Envelope.model_validate_json(envelope_json)
    outbound = _handle_websocket_envelope(envelope, context)
    if runtime_execution is not None and context.binding is not None:
        session_ref = context.binding.session_ref
        route = _mirror_transport_routes.get(session_ref)
        accepted = bool(outbound and outbound[0].get("payload", {}).get("accepted"))
        initial_types = {"gameplay_mirror_subscribe", "gameplay_mirror_snapshot_request",
                         "gameplay_mirror_resync_request", "gameplay_government_drought_advisory_subscribe"}
        if accepted and envelope.message_type in initial_types:
            try:
                sink = _mirror_sink_for(session_ref)
                if envelope.message_type == "gameplay_mirror_resync_request":
                    sink.drop_actor(str(envelope.payload["actor_ref"]))
                projection = outbound[1]
                if projection.get("message_type") == "government_drought_advisory_projection":
                    projection = projection["payload"]
                sink.post_initial_snapshot(outbound[0], projection)
                outbound = []
            except GameplayMirrorConnectionError as exc:
                _revoke_mirror_delivery_session(session_ref)
                outbound = _gameplay_mirror_error(envelope.message_type, str(exc))
        elif accepted and envelope.message_type == "gameplay_mirror_unsubscribe" and route is not None:
            route[1].drop_actor(str(envelope.payload["actor_ref"]))
    coordinator = _get_dialogue_coordinator()
    if any(message.get("message_type") in {
        "websocket_session_bound", "websocket_session_renewal_enrollment"} for message in outbound):
        _cancel_transport_cognition(context.connection_ref)
        coordinator.bind(context.connection_ref, context.binding)
    return outbound, context


def _disconnect_dialogue_connection(coordinator, context):
    coordinator.disconnect(context.connection_ref)
    embodied_controller_auth_service.disconnect_connection(context.connection_ref)
    _cognition_output_routes.disconnect(context.connection_ref)
    _cancel_transport_cognition(context.connection_ref)
    if context.binding is not None:
        route = _mirror_transport_routes.get(context.binding.session_ref)
        if route is not None and route[0] != context.connection_ref:
            return
        _drop_mirror_transport_session(context, context.binding.session_ref)
        coordinator.auth.disconnect_session(context.binding.session_ref, now=int(time()))
        if character_agent_runtime is not None:
            character_agent_runtime.invalidate_action_capability_snapshots(
                session_ref=context.binding.session_ref,
            )


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    if runtime_execution is not None and not _mirror_transport_accepting:
        await websocket.close(code=1013, reason="runtime_shutdown")
        return
    raw_stream_mode = websocket.query_params.get("stream_mode")
    stream_mode = normalize_stream_mode(raw_stream_mode)
    if not is_known_stream_mode(raw_stream_mode):
        _publish_debug_event(
            build_debug_event(
                producer_ts=0,
                domain="backend",
                stage="unknown_stream_mode",
                summary="Unknown websocket stream mode; using full projection.",
                detail={"raw_stream_mode": raw_stream_mode},
            )
        )
    connection_context = WebSocketConnectionContext(
        remote_host=websocket.client.host if websocket.client is not None else "",
        observed_at=int(time()),
        connection_ref=getattr(websocket, "connection_ref", None) or f"ws_connection:{uuid4()}",
    )
    execution = runtime_execution
    coordinator = await _dialogue_owner_call(execution, _get_dialogue_coordinator)
    try:
        await _dialogue_owner_call(execution, lambda: coordinator.connect(connection_context.connection_ref))
    except BaseException:
        with CancelScope(shield=True):
            await asyncio.shield(_dialogue_owner_call(execution, lambda: coordinator.disconnect(connection_context.connection_ref)))
        raise
    transport_close_requested = asyncio.Event()
    transport_close_revocation_received = asyncio.Event()
    transport_close_reason = ""
    connection_loop = asyncio.get_running_loop()
    synchronize_binding = getattr(websocket, "synchronize_binding", None)
    connection_registry = gameplay_mirror_connection_registry
    connection_generation = _mirror_transport_generation
    mirror_sink = None
    mirror_delivery_task = None
    mirror_session_ref = None
    actor_versions: dict[str, int] = {}
    mirror_delta_encoder = GameplayMirrorDeltaEncoder()
    initial_ack = None
    cleanup_tasks: set[asyncio.Task] = set()

    def detach_mirror() -> None:
        nonlocal mirror_sink, mirror_session_ref
        if mirror_session_ref is not None:
            connection_registry.unregister(session_ref=mirror_session_ref, connection_ref=connection_context.connection_ref)
        old_sink = mirror_sink
        mirror_sink = None
        mirror_session_ref = None
        actor_versions.clear()
        mirror_delta_encoder.clear()
        mirror_delivery_queue.clear()
        if old_sink is not None:
            old_sink.close("session_replaced")

    def enqueue_mirror(delivery) -> None:
        actor_ref = str(delivery.get("payload", {}).get("actor_ref", ""))
        item = {**delivery, "_fence": (mirror_sink, actor_versions.get(actor_ref, 0))}
        if initial_ack is not None:
            mirror_delivery_queue.enqueue_initial_batch(initial_ack, item)
        else:
            mirror_delivery_queue.enqueue_delivery(item)

    async def cleanup_failed_mirror(session_ref, connection_ref) -> None:
        with suppress(RuntimeStopped):
            await _dialogue_owner_call(execution, lambda: _revoke_websocket_session_for_transport(
                session_ref=session_ref, connection_ref=connection_ref,
                reason_code="mirror_delivery_unrecoverable", now=int(time())))

    def receive_mirror(kind, data, sink, session_ref) -> None:
        nonlocal initial_ack
        if sink is not mirror_sink:
            return
        if connection_generation != _mirror_transport_generation and kind != "close":
            request_transport_close("runtime_shutdown")
            return
        if kind == "close":
            reason = str(data["reason_code"])
            detach_mirror()
            if reason != "session_replaced":
                request_transport_close(reason)
                task = asyncio.create_task(cleanup_failed_mirror(session_ref, connection_context.connection_ref))
                cleanup_tasks.add(task)
                task.add_done_callback(cleanup_tasks.discard)
            return
        if kind == "drop_actor":
            actor_ref = str(data["actor_ref"])
            actor_versions[actor_ref] = actor_versions.get(actor_ref, 0) + 1
            mirror_delta_encoder.drop_actor(actor_ref)
            mirror_delivery_queue.drop_actor(actor_ref)
        elif kind == "prediction":
            connection_registry.deliver_prediction_resolutions(session_ref=session_ref,
                actor_ref=data["actor_ref"], facade_revision=data["facade_revision"],
                resolutions=tuple(GameplayMirrorPredictionResolution.model_validate(item) for item in data["resolutions"]))
        else:
            projection = data["projection"] if kind == "initial_snapshot" else data
            initial_ack = data["ack"] if kind == "initial_snapshot" else None
            try:
                if kind == "advisory" or projection.get("projection_kind") == "government_drought_advisory.project.v1":
                    connection_registry.deliver_government_drought_advisory(session_ref, projection)
                else:
                    connection_registry.deliver(session_ref, projection)
            finally:
                initial_ack = None


    def create_mirror_sink(session_ref):
        # 每次 bind 的闭包冻结本次 sink，旧 epoch drain 不得命中新绑定。
        sink = GameplayMirrorTransportSink(capacity=settings.gameplay_mirror_projection_queue_capacity,
            deliver=lambda kind, data: receive_mirror(kind, data, sink, session_ref))
        return sink

    def request_transport_close(reason_code: str) -> None:
        def request_on_connection_loop() -> None:
            nonlocal transport_close_reason
            if transport_close_requested.is_set():
                return
            transport_close_reason = reason_code
            if synchronize_binding is not None:
                task = synchronize_binding(coordinator._binding_pin(connection_context.binding), revoked=True)
                cleanup_tasks.add(task)
                task.add_done_callback(cleanup_tasks.discard)
                task.add_done_callback(lambda done: None if done.cancelled() else done.exception())
            detach_mirror()
            if mirror_delivery_task is not None:
                mirror_delivery_task.cancel()
            transport_close_requested.set()
            for cancelled, wake, _task, _ticket in active_dialogue_streams.values():
                cancelled.set()
                wake.set()

        try:
            current_loop = asyncio.get_running_loop()
        except RuntimeError:
            current_loop = None
        if current_loop is connection_loop:
            request_on_connection_loop()
        else:
            connection_loop.call_soon_threadsafe(request_on_connection_loop)

    websocket_transport_closers[connection_context.connection_ref] = request_transport_close
    active_dialogue_streams: dict[str, tuple[ThreadEvent, asyncio.Event, asyncio.Task, str]] = {}
    raw_fact_followup_tasks: set[asyncio.Task[None]] = set()
    speech_execution_tasks: set[asyncio.Task[None]] = set()
    cognition_output_tasks: set[asyncio.Task[None]] = set()
    cognition_output_started: set[asyncio.Task[None]] = set()
    admitted_commands = asyncio.Queue(maxsize=128)
    admitted_futures = {}
    admission_pump = None
    send_lock = asyncio.Lock()
    mirror_delivery_queue = GameplayMirrorOutboundQueue(
        projection_capacity=settings.gameplay_mirror_projection_queue_capacity,
        control_capacity=settings.gameplay_mirror_control_queue_capacity,
        dirty_actor_limit=settings.gameplay_mirror_dirty_actor_limit,
    )
    drop_first_live_probe_delivery = settings.gameplay_mirror_live_probe_drop_first_delivery
    live_probe_delivery_delay_seconds = settings.gameplay_mirror_live_probe_delivery_delay_seconds

    async def send(message: dict[str, object]) -> None:
        async with send_lock:
            await websocket.send_json(message)

    async def send_batch(messages: list[dict[str, object]]) -> None:
        for message in project_outbound_messages(messages, stream_mode=stream_mode):
            if message.get("message_type") == "embodied_interaction_session_event":
                payload = message.get("payload")
                async with send_lock:
                    current = None
                    if isinstance(payload, dict) and isinstance(payload.get("session_id"), str):
                        current = _session_initiator_event(
                            payload["session_id"], connection_context, now=int(time()),
                        )
                    if (current is None or current.event_id != payload.get("event_id")
                            or current.global_sequence != payload.get("global_sequence")):
                        await websocket.send_json(_session_projection_denied()[0])
                    else:
                        await websocket.send_json(message)
                continue
            await send(message)

    async def send_cognition_output(payload, closed):
        sent, reason = 0, 'connection_unavailable'
        origin = CognitionOrigin(payload['connection_ref'], tuple(payload['binding_pin']))
        try:
            if closed or cognition_sink.closed:
                reason = 'disconnected'
                return
            async with send_lock:
                for message in project_outbound_messages(payload['messages'], stream_mode=stream_mode):
                    current = await _dialogue_owner_call(execution,
                        lambda: _cognition_origin_current(origin, payload['actor_id']))
                    if (not current or transport_close_requested.is_set()
                            or coordinator._binding_pin(connection_context.binding) != origin.binding_pin
                            or int(time()) > origin.binding_pin[2]):
                        break
                    await websocket.send_json(message)
                    sent += 1
                else:
                    reason = 'socket_send_returned'
        except asyncio.CancelledError:
            reason = 'disconnected'
            raise
        except Exception:
            reason = 'socket_send_failed'
        finally:
            receipt = {'status': 'sent' if reason == 'socket_send_returned' else 'not_sent',
                'reason': reason, 'sent_frames': sent}
            def record():
                store = character_agent_runtime._session_store
                prior = store.read_receipt(payload['actor_id'], kind='cognition_transport', key=payload['child_key'])
                if prior is None:
                    store.save_receipt(payload['actor_id'], kind='cognition_transport', key=payload['child_key'], receipt=receipt)
            await asyncio.shield(_dialogue_owner_call(execution, record))

    def enqueue_cognition_output(payload, release, closed):
        async def finish():
            task = asyncio.current_task()
            cognition_output_started.add(task)
            try:
                await send_cognition_output(payload, closed)
            finally:
                release()
                await asyncio.shield(_dialogue_owner_call(execution, lambda:
                    _cognition_output_routes.release(connection_context.connection_ref, cognition_sink)))
                cognition_output_started.discard(task)
        task = asyncio.create_task(finish())
        cognition_output_tasks.add(task)
        _transient_cognition_tasks.add(task)
        task.add_done_callback(cognition_output_tasks.discard)
        task.add_done_callback(_transient_cognition_tasks.discard)
        task.add_done_callback(lambda done: None if done.cancelled() else done.exception())

    cognition_sink = CognitionOutputSink(deliver=enqueue_cognition_output)
    try:
        await _dialogue_owner_call(execution, lambda: _cognition_output_routes.connections.__setitem__(
            connection_context.connection_ref, cognition_sink))
    except BaseException:
        cognition_sink.close()
        if websocket_transport_closers.get(connection_context.connection_ref) == request_transport_close:
            websocket_transport_closers.pop(connection_context.connection_ref, None)
        with CancelScope(shield=True):
            await asyncio.shield(_dialogue_owner_call(execution, lambda:
                _disconnect_dialogue_connection(coordinator, connection_context)))
        raise

    async def send_controlled_transport_close() -> None:
        await transport_close_requested.wait()
        try:
            await send(
                _as_envelope(
                    "websocket_session_revoked",
                    {
                        "reason_code": transport_close_reason,
                        "route": "gameplay_mirror_transport",
                    },
                )
            )
            try:
                await asyncio.wait_for(transport_close_revocation_received.wait(), timeout=1.0)
            except TimeoutError:
                pass
            await websocket.close(code=4403, reason=transport_close_reason)
        except RuntimeError:
            # The peer may have disconnected after server revocation. Either
            # way, the transport state was already removed synchronously.
            return

    def mirror_fence_active(fence, actor_ref: str) -> bool:
        return ((mirror_sink is not None or execution is None)
                and fence == (mirror_sink, actor_versions.get(actor_ref, 0))
                and not transport_close_requested.is_set()
                and connection_generation == _mirror_transport_generation)

    async def send_mirror_deliveries() -> None:
        nonlocal drop_first_live_probe_delivery
        while True:
            try:
                payload = mirror_delivery_queue.pop_next()
            except Exception:
                if mirror_sink is not None:
                    mirror_sink.close("mirror_delivery_unrecoverable")
                else:
                    request_transport_close("mirror_delivery_unrecoverable")
                return
            if payload is None:
                await asyncio.sleep(0.02)
                continue
            actor_ref = str(payload.get("payload", {}).get("actor_ref", ""))
            sent_session_ref = mirror_session_ref
            fence = payload.get("_fence", (mirror_sink, actor_versions.get(actor_ref, 0)))
            async with send_lock:
                # pop 与获取 send_lock 之间可能已经退订/renew/revoke。
                if not mirror_fence_active(fence, actor_ref):
                    continue
                send_context = replace(connection_context)
                lease = None
                if execution is not None:
                    lease = await _dialogue_owner_call(execution, lambda: _mirror_send_lease(send_context, fence[0]))
                    if lease is None or not mirror_fence_active(fence, actor_ref):
                        continue
                is_initial = "_initial_batch" in payload
                if (drop_first_live_probe_delivery and not is_initial
                        and payload.get("message_type") == "gameplay_mirror_delivery"
                        and payload.get("payload", {}).get("delivery_kind") == "snapshot"):
                    drop_first_live_probe_delivery = False
                    continue
                messages = payload.get("_initial_batch", [payload])
                try:
                    for message in messages:
                        # ACK 的 send 也可能让出 loop；每个实际 wire frame 都重验。
                        if not mirror_fence_active(fence, actor_ref):
                            break
                        # owner 排队或前一帧发送均可能跨过 deadline；loop 只读冻结整数。
                        if lease is not None and int(time()) >= lease:
                            await _dialogue_owner_call(execution, lambda: _mirror_send_lease(send_context, fence[0]))
                            break
                        wire_message, target_snapshot = message, None
                        profile = connection_context.capability_profile
                        if profile is not None and profile.supports_delta:
                            wire_message, target_snapshot = mirror_delta_encoder.prepare(message, force_snapshot=is_initial)
                        # 编码也可能跨 deadline；紧邻实际发送重验，拒绝后不推进 base/receipt。
                        if lease is not None and int(time()) >= lease:
                            await _dialogue_owner_call(execution, lambda: _mirror_send_lease(send_context, fence[0]))
                            break
                        clean_message = {key: value for key, value in wire_message.items() if not key.startswith("_")}
                        if hasattr(websocket, "send_fenced_json"):
                            await websocket.send_fenced_json(clean_message, lease_deadline=lease)
                        else:
                            await websocket.send_json(clean_message)
                        if mirror_fence_active(fence, actor_ref):
                            mirror_delta_encoder.sent(wire_message, target_snapshot)
                        if execution is not None and message.get("message_type") in {"gameplay_mirror_delivery", "government_drought_advisory_delivery"}:
                            wire = message["payload"]
                            connection_registry.mark_sent(session_ref=sent_session_ref,
                                connection_ref=connection_context.connection_ref,
                                connection_epoch=wire["connection_epoch"], delivery_sequence=wire["delivery_sequence"])
                except Exception:
                    mirror_sink.close("mirror_delivery_unrecoverable")
                    raise
            if live_probe_delivery_delay_seconds:
                await asyncio.sleep(live_probe_delivery_delay_seconds)

    async def run_dialogue_stream(advance, request_id, actor_id, target_actor_id, slot, cancelled, wake, deadline, source_type):
        partial_chars = sequence = 0
        fallback_used = False
        ticket_id = advance.job.ticket_id if advance.job else ""
        active_jobs = {}
        queued_jobs = {}
        started_tokens = set()
        extra_slots = set()
        stream_queue = asyncio.Queue(maxsize=32)
        delta_capacity = BoundedSemaphore(32)
        overflow = ThreadEvent()
        loop = asyncio.get_running_loop()

        def enqueue(delta):
            if cancelled.is_set():
                delta_capacity.release()
                return
            stream_queue.put_nowait(delta)

        def emit(delta):
            if cancelled.is_set():
                return
            if not delta_capacity.acquire(blocking=False):
                if not overflow.is_set():
                    overflow.set()
                    cancelled.set()
                    loop.call_soon_threadsafe(wake.set)
                return
            loop.call_soon_threadsafe(enqueue, delta)

        async def send_delta(delta):
            nonlocal partial_chars, sequence
            delta_capacity.release()
            partial_chars += len(delta)
            sequence += 1
            await send(_as_envelope("dialogue_stream_delta", {
                "request_id": request_id, "sequence": sequence,
                "delta": delta, "accumulated_chars": partial_chars}))

        def queue_jobs(current):
            jobs = []
            if current.job is not None:
                jobs.append((current.job, current.provider))
            jobs.extend(current.concurrent_jobs)
            for job, provider in jobs:
                if job.token in started_tokens:
                    continue
                existing = queued_jobs.get(job.token)
                if existing is not None and existing[0] != job:
                    raise ValueError("dialogue_job_token_conflict")
                queued_jobs[job.token] = (job, provider)

        try:
            # deadline 从 owner admission 起覆盖 ack、send_lock、delta 与 provider 等待。
            async with asyncio.timeout(max(0.0, deadline - monotonic())):
                await send(_as_envelope("ack", {"accepted": True,
                    "source_type": source_type, "route": "character_service"}))
                await send(_as_envelope("dialogue_stream_start", {
                    "request_id": request_id, "actor_id": actor_id,
                    "target_actor_id": target_actor_id}))
                queue_jobs(advance)
                while advance.status == "pending":
                    if cancelled.is_set():
                        break
                    async with send_lock:
                        messages = await _dialogue_owner_call(execution,
                            lambda: coordinator.drain_execution_messages(ticket_id))
                        for message in messages:
                            current = await _dialogue_owner_call(execution,
                                lambda: coordinator.execution_is_current(ticket_id))
                            if not current or transport_close_requested.is_set():
                                cancelled.set()
                                break
                            await websocket.send_json(message)
                    if cancelled.is_set():
                        break
                    queue_jobs(advance)
                    for token, (job, provider) in tuple(queued_jobs.items()):
                        primary_in_use = any(is_primary for _, _, is_primary in active_jobs.values())
                        provider_slot = slot if not primary_in_use else _dialogue_provider_slots.acquire()
                        if provider_slot is None:
                            break
                        is_primary = provider_slot is slot
                        if not is_primary:
                            extra_slots.add(provider_slot)
                        future = asyncio.wrap_future(provider_slot.submit(job, provider, cancelled, emit))
                        active_jobs[future] = (job, provider_slot, is_primary)
                        queued_jobs.pop(token)
                        started_tokens.add(token)
                    if not active_jobs:
                        if queued_jobs:
                            await asyncio.sleep(.02)
                            continue
                        raise ValueError("pending dialogue has no scheduled jobs")

                    while True:
                        if cancelled.is_set():
                            break
                        while not stream_queue.empty():
                            await send_delta(stream_queue.get_nowait())
                        futures = set(active_jobs)
                        completed = {future for future in futures if future.done()}
                        if completed:
                            break
                        delta_task = asyncio.create_task(stream_queue.get())
                        wake_task = asyncio.create_task(wake.wait())
                        try:
                            done, _ = await asyncio.wait(futures | {delta_task, wake_task},
                                timeout=max(0.0, deadline - monotonic()), return_when=asyncio.FIRST_COMPLETED)
                            if not done:
                                raise TimeoutError("dialogue deadline expired")
                            if delta_task in done:
                                await send_delta(delta_task.result())
                            completed = {future for future in done if future in active_jobs}
                        finally:
                            for task in (delta_task, wake_task):
                                if not task.done():
                                    task.cancel()
                            await asyncio.gather(delta_task, wake_task, return_exceptions=True)
                    if cancelled.is_set():
                        break
                    for future in completed:
                        job, provider_slot, is_primary = active_jobs.pop(future)
                        if not is_primary:
                            provider_slot.close()
                            extra_slots.discard(provider_slot)
                        completion = future.result()
                        advance = await _dialogue_owner_call(execution,
                            lambda job=job, completion=completion: coordinator.advance(job, completion))
                        fallback_used = advance.fallback_used
                        queue_jobs(advance)
                        if advance.status != "pending":
                            break
                if cancelled.is_set():
                    await _dialogue_owner_call(execution, lambda: coordinator.cancel(ticket_id, reason="cancelled"))
                    status = "failed" if overflow.is_set() else "cancelled"
                elif advance.status == "completed":
                    messages = json.loads(advance.messages_json)
                    await send(messages[0])
                    if not partial_chars:
                        partial_chars = len(messages[0]["payload"]["content"])
                    await send(_dialogue_stream_end(request_id, "completed", partial_chars, fallback_used))
                    await send_batch(messages[1:])
                    return
                else:
                    status = "requeued" if advance.status == "zero_write" else advance.status
                await send(_dialogue_stream_end(request_id, status, partial_chars, fallback_used,
                    reason=advance.reason if advance is not None else ""))
        except Exception as exc:
            cancelled.set()
            # owner 停止时由 on_stop 保留并完成清理；transport 仍须给出终结消息。
            with suppress(RuntimeStopped):
                await _dialogue_owner_call(execution, lambda: coordinator.cancel(ticket_id, reason="failed"))
            status = "timed_out" if isinstance(exc, TimeoutError) else "failed"
            # 终结消息也可能阻塞；业务清理和空闲槽归还不能依赖 transport 可写。
            slot.close()
            with suppress(TimeoutError):
                await asyncio.wait_for(send(_dialogue_stream_end(
                    request_id, status, partial_chars, fallback_used)), timeout=1.0)
        finally:
            cancelled.set()
            try:
                with suppress(RuntimeStopped):
                    await asyncio.shield(_dialogue_owner_call(execution,
                        lambda: coordinator.cancel(ticket_id, reason="transport_finished")))
            finally:
                slot.close()
                for provider_slot in extra_slots:
                    provider_slot.close()
                active_dialogue_streams.pop(request_id, None)

    async def send_cognition_inputs(inputs, binding_pin):
        from app.services.cognition_wait import finish_cognition_wait
        for source_kind, payload_json, actor_id in inputs:
            advance = None
            decision_published = False
            try:
                preparation = asyncio.create_task(_dialogue_owner_call(execution, lambda: _prepare_transport_cognition(
                    connection_context.connection_ref, source_kind, payload_json, binding_pin)))
                try:
                    advance = await asyncio.shield(preparation)
                except asyncio.CancelledError:
                    while not preparation.done():
                        try:
                            await asyncio.shield(preparation)
                        except asyncio.CancelledError:
                            continue
                    advance = preparation.result()
                    if advance.next_job is not None:
                        await _dialogue_owner_call(execution, lambda: character_agent_runtime.cancel_cognition_turn(
                            advance.next_job.turn_id, reason='cancelled'))
                    raise
                async def publish_decision(progress):
                    nonlocal decision_published

                    def outbound():
                        if not _get_dialogue_coordinator()._connection_current(
                                connection_context.connection_ref, binding_pin):
                            return []
                        return [*_as_character_agent_execution_envelopes(progress.result or []),
                            *_as_character_agent_suggestion_envelopes(
                                character_agent_runtime.drain_suggestion_packets(actor_id))]

                    messages = await _dialogue_owner_call(execution, outbound)
                    async with send_lock:
                        for message in messages:
                            current = await _dialogue_owner_call(execution,
                                lambda: _get_dialogue_coordinator()._connection_current(
                                    connection_context.connection_ref, binding_pin))
                            if (not current or _get_dialogue_coordinator()._binding_pin(connection_context.binding) != binding_pin
                                    or (binding_pin and int(time()) > binding_pin[2])
                                    or transport_close_requested.is_set()):
                                break
                            await websocket.send_json(message)
                    decision_published = True

                result = await finish_cognition_wait(runtime=character_agent_runtime, advance=advance,
                    owner_call=lambda command: _dialogue_owner_call(execution, command), slots=_dialogue_provider_slots,
                    connection_current=lambda: _get_dialogue_coordinator()._connection_current(connection_context.connection_ref, binding_pin),
                    on_completed=lambda _: _schedule_background_cognition(actor_id, int(json.loads(payload_json)['producer_ts'])),
                    on_decision_ready=publish_decision)
                if result.status == 'completed':
                    def outbound():
                        if not _get_dialogue_coordinator()._connection_current(connection_context.connection_ref, binding_pin):
                            return []
                        commands = [] if decision_published else result.result or []
                        return [*_as_character_agent_execution_envelopes(commands),
                            *_as_character_agent_suggestion_envelopes(character_agent_runtime.drain_suggestion_packets(actor_id))]
                    messages = await _dialogue_owner_call(execution, outbound)
                    async with send_lock:
                        for message in messages:
                            current = await _dialogue_owner_call(execution, lambda: _get_dialogue_coordinator()._connection_current(
                                connection_context.connection_ref, binding_pin))
                            if (not current or _get_dialogue_coordinator()._binding_pin(connection_context.binding) != binding_pin
                                    or (binding_pin and int(time()) > binding_pin[2])
                                    or transport_close_requested.is_set()):
                                break
                            await websocket.send_json(message)
            except Exception as error:
                await send(_as_error_ack(source_type=source_kind, route='character_cognition_failed', error=error))
            finally:
                if advance is not None and advance.next_job is not None:
                    key = (connection_context.connection_ref, advance.next_job.turn_id)
                    await asyncio.shield(_dialogue_owner_call(execution, lambda: _transient_cognition_turns.pop(key, None)))

    def start_cognition_inputs(inputs, context):
        if not inputs:
            return
        task = asyncio.create_task(send_cognition_inputs(inputs, _get_dialogue_coordinator()._binding_pin(context.binding)))
        raw_fact_followup_tasks.add(task)
        _transient_cognition_tasks.add(task)
        task.add_done_callback(raw_fact_followup_tasks.discard)
        task.add_done_callback(_transient_cognition_tasks.discard)
        def completed(done):
            if not done.cancelled() and done.exception() is not None:
                error = done.exception()
                _publish_debug_event(build_debug_event(producer_ts=0, domain='backend',
                    stage='character_cognition_transport_failed', summary='character cognition transport failed',
                    detail={'error_type': type(error).__name__, 'error': str(error)}))
        task.add_done_callback(completed)

    async def send_agent_speech_execution(envelope, copied_context, slot) -> None:
        cancelled = ThreadEvent()
        try:
            # Another socket can commit after this request first read the owner
            # but before it acquired a slot. Recheck under the speech reservation.
            current = await _dialogue_owner_call(execution, lambda: _handle_envelope(
                envelope, connection_context=replace(copied_context, observed_at=int(time())),
                defer_agent_speech=True,
            ))
            if (transport_close_requested.is_set() or connection_generation != _mirror_transport_generation
                    or connection_context.binding != copied_context.binding):
                return
            if not isinstance(current, _PreparedAgentSpeech):
                await send_batch(current)
                return
            job = current.job
            async with asyncio.timeout(max(0.0, job.speech_lease.expires_at_monotonic - monotonic())):
                completion = json.loads(await asyncio.wrap_future(
                    slot.submit(job, current.provider, cancelled, lambda _: None),
                ))
            if (transport_close_requested.is_set() or connection_generation != _mirror_transport_generation
                    or connection_context.binding != copied_context.binding):
                return
            if "output" not in completion:
                reason = completion.get("reason") or (
                    "speech_lease_expired" if completion.get("cancelled") else "speech_synthesis_failed"
                )
                raise UtteranceRejected(reason)
            audio = DialogueAudio.model_validate(completion["output"])

            def commit():
                if (transport_close_requested.is_set() or connection_generation != _mirror_transport_generation
                        or connection_context.binding != copied_context.binding):
                    return []
                copied_context.observed_at = int(time())
                return _handle_envelope(envelope, connection_context=copied_context, speech_audio=audio)

            outbound = await _dialogue_owner_call(execution, commit)
            await send_batch(outbound)
        except TimeoutError:
            await send(_speech_rejection_ack(UtteranceRejected("speech_lease_expired"),
                source_type=envelope.message_type))
        except UtteranceRejected as error:
            await send(_speech_rejection_ack(error, source_type=envelope.message_type))
        finally:
            cancelled.set()
            slot.close()

    async def send_raw_fact_followups(envelope: Envelope, authority_ack: dict[str, object], copied_context) -> None:
        try:
            outbound, inputs = await _dialogue_owner_call(execution,
                lambda: _capture_transport_cognition(lambda: _handle_raw_fact_followup(envelope, connection_context=copied_context), copied_context))
            start_cognition_inputs(inputs, copied_context)
            await send_batch(_drop_matching_authority_ack(outbound, authority_ack))
        except WebSocketDisconnect:
            return
        except (ValidationError, ValueError, TypeError) as exc:
            with suppress(WebSocketDisconnect):
                await send(_as_error_ack(source_type=envelope.message_type, route="raw_fact_followup_failed", error=exc))
        except Exception as exc:
            _publish_debug_event(
                build_debug_event(
                    producer_ts=0,
                    domain="backend",
                    stage="raw_fact_followup_failed",
                    summary="raw fact follow-up failed after authority acknowledgement",
                    detail={"error_type": type(exc).__name__, "error": str(exc)},
                )
            )
            with suppress(WebSocketDisconnect):
                await send(_as_error_ack(source_type=envelope.message_type, route="raw_fact_followup_failed", error=exc))

    async def finish_admitted(item):
        request_id, _future, _context, request_sequence = item
        admitted_futures.pop(request_id, None)
        admitted_commands.task_done()
        if hasattr(websocket, 'finish_runtime_request'):
            await websocket.finish_runtime_request(request_id, request_sequence)

    async def complete_admitted_commands():
        batch = []
        carry = None
        try:
            while carry is not None or not admitted_commands.empty():
                batch.append(carry if carry is not None else admitted_commands.get_nowait())
                carry = None
                # 等待首项，再只收集已完成 FIFO 前缀；未完成项不能复用本批授权。
                try:
                    await asyncio.wrap_future(batch[0][1])
                except Exception:
                    pass
                while not admitted_commands.empty():
                    item = admitted_commands.get_nowait()
                    if not item[1].done():
                        carry = item
                        break
                    batch.append(item)
                pins = [coordinator._binding_pin(item[2].binding) for item in batch]
                identities = tuple((item[2].connection_ref, pin)
                                   for item, pin in zip(batch, pins, strict=True))
                def authorize_completed():
                    return [coordinator._connection_current(connection_ref, pin)
                            for connection_ref, pin in identities]
                current = await _dialogue_owner_call(execution, authorize_completed)
                for allowed, pin in zip(current, pins, strict=True):
                    item = batch[0]
                    request_id, future, copied_context, request_sequence = item
                    try:
                        try:
                            outbound, inputs = await asyncio.wrap_future(future)
                        except Exception as error:
                            outbound, inputs = [_as_error_ack(source_type='runtime_enqueue',
                                route='runtime_execution_failed', error=error)], ()
                        start_cognition_inputs(inputs, copied_context)
                        async with send_lock:
                            if (allowed and not transport_close_requested.is_set()
                                    and coordinator._binding_pin(connection_context.binding) == pin
                                    and int(time()) <= pin[2]):
                                completion = _as_envelope('runtime_completion', {
                                    'request_id': request_id, 'status': 'owner_finished',
                                    'messages': project_outbound_messages(outbound, stream_mode=stream_mode)})
                                if request_sequence is None:
                                    await websocket.send_json(completion)
                                else:
                                    await websocket.send_runtime_completion(completion, request_sequence=request_sequence)
                    finally:
                        batch.pop(0)
                        await finish_admitted(item)
        finally:
            if carry is not None:
                batch.append(carry)
            while not admitted_commands.empty():
                batch.append(admitted_commands.get_nowait())
            for item in batch:
                item[1].cancel()
                await finish_admitted(item)

    async def enqueue_runtime(request, *, transferred=False, expected_pin=None, request_sequence=None):
        nonlocal admission_pump
        request_id = request.request_id
        reason = ('duplicate_pending_request' if request_id in admitted_futures else
                  'connection_queue_full' if len(admitted_futures) >= 128 else
                  'runtime_unavailable' if execution is None else None)
        if reason is not None:
            if transferred:
                raise ValueError(reason)
            await send(_as_envelope('runtime_admission', {'request_id': request_id,
                'accepted': False, 'reason': reason}))
            return
        if request.command.message_type == 'raw_fact_event':
            RawFactEvent.model_validate(request.command.payload)
        command_json = request.command.model_dump_json()
        copied_context = replace(connection_context, observed_at=int(time()))
        binding_pin = tuple(expected_pin) if transferred else coordinator._binding_pin(copied_context.binding)
        def execute():
            command = Envelope.model_validate_json(command_json)
            actor_id = (str(command.payload.get('actor_id', '')) if command.message_type == 'character_actor_status'
                else RawFactEvent.model_validate(command.payload).source.actor_id)
            if not _cognition_origin_current(CognitionOrigin(copied_context.connection_ref, binding_pin), actor_id):
                return [_as_error_ack(source_type=command.message_type,
                    route='actor_unauthorized', error=ValueError('actor_unauthorized'))], ()
            if not coordinator._connection_current(copied_context.connection_ref, binding_pin):
                return [_as_error_ack(source_type=command.message_type,
                    route='connection_unavailable', error=ValueError('connection_unavailable'))], ()
            try:
                (outbound, _), inputs = _capture_transport_cognition(lambda:
                    _dialogue_connection_envelope(command_json, copied_context), copied_context)
                return outbound, inputs
            except (ValidationError, ValueError, TypeError) as error:
                return [_as_error_ack(source_type=command.message_type, route='invalid_payload', error=error)], ()
        try:
            future = execution.submit_admitted(execute) if transferred else execution.submit(execute)
        except (RuntimeQueueFull, RuntimeStopped) as error:
            if transferred:
                raise
            await send(_as_envelope('runtime_admission', {'request_id': request_id,
                'accepted': False, 'reason': str(error)}))
            return
        admitted_futures[request_id] = future
        admitted_commands.put_nowait((request_id, future, copied_context, request_sequence))
        if admission_pump is None or admission_pump.done():
            admission_pump = asyncio.create_task(complete_admitted_commands())
            _transient_cognition_tasks.add(admission_pump)
            admission_pump.add_done_callback(_transient_cognition_tasks.discard)
            def completed(task):
                if not task.cancelled() and task.exception() is not None:
                    request_transport_close('runtime_completion_delivery_failed')
            admission_pump.add_done_callback(completed)
        if not transferred:
            await send(_as_envelope('runtime_admission', {'request_id': request_id, 'accepted': True}))

    if hasattr(websocket, "runtime_enqueue"):
        websocket.runtime_enqueue = enqueue_runtime
    mirror_delivery_task = asyncio.create_task(send_mirror_deliveries())
    controlled_close_task = asyncio.create_task(send_controlled_transport_close())
    try:
        while True:
            try:
                raw = await websocket.receive_json()
                envelope = Envelope(**raw)
                if (transport_close_requested.is_set() or connection_generation != _mirror_transport_generation) and envelope.message_type != "websocket_session_revocation_received":
                    continue
                if envelope.message_type == 'runtime_enqueue':
                    await enqueue_runtime(RuntimeEnqueueRequest.model_validate(envelope.payload))
                    continue
                # 绑定、续期及旧入口在此前已接纳命令之后执行，保持原连接顺序。
                await admitted_commands.join()
                if envelope.message_type == "dialogue_stream_cancel":
                    request_id = str(envelope.payload.get("request_id", "") or "")
                    active = active_dialogue_streams.get(request_id)
                    if active is None:
                        await send(
                            _as_envelope(
                                "ack",
                                {"accepted": False, "source_type": envelope.message_type, "route": "dialogue_stream_unknown"},
                            )
                        )
                    else:
                        active[0].set()
                        await _dialogue_owner_call(execution,
                            lambda: coordinator.cancel(active[3], reason="cancelled"))
                        await send(
                            _as_envelope(
                                "ack",
                                {"accepted": True, "source_type": envelope.message_type, "route": "dialogue_stream_cancel"},
                            )
                        )
                        active[1].set()
                    continue
                speech_io_private = envelope.message_type == "player_input" and envelope.payload.get("intent_type") == "dialogue_audio_submit"
                if speech_io_private:
                    try:
                        audio_event = DialogueAudioSubmit(**envelope.payload)
                        dialogue_event, asr_result = await asyncio.to_thread(_audio_submit_to_dialogue, audio_event)
                    except ASRProviderError as exc:
                        await send(_as_envelope("ack", {"accepted": False, "source_type": "player_input",
                            "route": "asr", "error_code": exc.code}))
                        continue
                    await send(_as_envelope("ack", {"accepted": True, "source_type": "player_input",
                        "route": "asr", "transcript": asr_result.text, "provider": asr_result.provider,
                        "model": asr_result.model, "duration_ms": asr_result.duration_ms,
                        "request_id": asr_result.request_id, "language": asr_result.language,
                        "language_hint_applied": asr_result.language_hint_applied}))
                    envelope = envelope.model_copy(update={"payload": dialogue_event.model_dump()})
                stream_event = _streamable_dialogue_submit(envelope)
                if stream_event is not None:
                    request_id = stream_event.request_id or f"dialogue:{uuid4()}"
                    stream_event.request_id = request_id
                    slot = None if request_id in active_dialogue_streams else _dialogue_provider_slots.acquire()
                    if slot is None:
                        await send(_as_envelope("ack", {"accepted": False, "source_type": envelope.message_type,
                            "route": "dialogue_stream_duplicate" if request_id in active_dialogue_streams else "dialogue_provider_capacity"}))
                        continue
                    event_json = stream_event.model_dump_json().encode()
                    connection_ref = connection_context.connection_ref
                    advance = None
                    try:
                        deadline = monotonic() + 60.0
                        activation_actor_id = (stream_event.actor_id
                            if stream_event.player_id == "character_agent" else stream_event.target_actor_id)
                        while True:
                            def begin_dialogue():
                                event_copy = DialogueSubmit.model_validate_json(event_json)
                                route = runtime.accept_player_input(event_copy)
                                if route["route"] != "character_service":
                                    raise ValueError("dialogue_route_invalid")
                                privacy_token = _speech_io_private_dialogue.set(speech_io_private)
                                try:
                                    result = coordinator.begin(event_json, connection_ref=connection_ref,
                                                               deadline_monotonic=deadline)
                                finally:
                                    _speech_io_private_dialogue.reset(privacy_token)
                                # 同一 owner 命令内固定冲突持有者；lease 可在结果交付前释放。
                                non_player = (result.status == "requeued"
                                    and result.reason == "activation_lock_conflict"
                                    and character_agent_runtime.activation_is_non_player(activation_actor_id))
                                return result, non_player
                            advance, non_player = await _dialogue_owner_call(execution, begin_dialogue)
                            if (advance.status != "requeued"
                                    or advance.reason != "activation_lock_conflict"):
                                break
                            remaining = deadline - monotonic()
                            if not non_player or remaining <= 0:
                                break
                            await asyncio.sleep(min(0.02, remaining))
                        if advance.status != "pending":
                            slot.close()
                            await send(_as_envelope("ack", {"accepted": False,
                                "source_type": envelope.message_type, "route": "character_service"}))
                            await send(_dialogue_stream_end(request_id, "requeued", 0, False,
                                reason=advance.reason))
                            slot.close()
                            continue
                        cancelled, wake = ThreadEvent(), asyncio.Event()
                        actor_id = stream_event.actor_id if stream_event.player_id == "character_agent" else stream_event.target_actor_id
                        target_actor_id = stream_event.target_actor_id if stream_event.player_id == "character_agent" else stream_event.actor_id
                        task = asyncio.create_task(run_dialogue_stream(advance, request_id, actor_id, target_actor_id,
                            slot, cancelled, wake, deadline, envelope.message_type))
                        active_dialogue_streams[request_id] = (cancelled, wake, task, advance.job.ticket_id)
                    except BaseException:
                        if advance is not None and advance.job is not None:
                            await asyncio.shield(_dialogue_owner_call(execution,
                                lambda: coordinator.cancel(advance.job.ticket_id, reason="transport_failed")))
                        slot.close()
                        raise
                    continue
                if envelope.message_type == "raw_fact_event":
                    authority_ack = await _dialogue_owner_call(execution, lambda: _raw_fact_fast_authority_ack(envelope))
                    await send(authority_ack)
                    task = asyncio.create_task(send_raw_fact_followups(envelope, authority_ack, replace(connection_context, observed_at=int(time()))))
                    raw_fact_followup_tasks.add(task)
                    task.add_done_callback(raw_fact_followup_tasks.discard)
                    continue
                if (envelope.message_type == "character_agent_execution"
                        and isinstance(envelope.payload, dict)
                        and envelope.payload.get("semantic_intent_id") in _SPEECH_EXECUTION_INTENTS
                        and not transport_close_requested.is_set()
                        and connection_generation == _mirror_transport_generation):
                    copied_context = replace(connection_context, observed_at=int(time()))
                    prepared = await _dialogue_owner_call(execution, lambda: _handle_envelope(
                        envelope, connection_context=copied_context, defer_agent_speech=True,
                    ))
                    if not isinstance(prepared, _PreparedAgentSpeech):
                        await send_batch(prepared)
                        continue
                    try:
                        slot = _dialogue_provider_slots.acquire_speech(prepared.job)
                    except UtteranceRejected as error:
                        await send(_speech_rejection_ack(error, source_type=envelope.message_type))
                        continue
                    if slot is None:
                        await send(_speech_rejection_ack(UtteranceRejected("speech_synthesis_busy"),
                            source_type=envelope.message_type))
                        continue
                    task = asyncio.create_task(send_agent_speech_execution(envelope, copied_context, slot))
                    speech_execution_tasks.add(task)
                    task.add_done_callback(speech_execution_tasks.discard)
                    task.add_done_callback(lambda _task, speech_slot=slot: speech_slot.close())
                    continue
                if envelope.message_type == "websocket_session_revocation_received":
                    payload = envelope.payload if isinstance(envelope.payload, dict) else {}
                    if (
                        transport_close_requested.is_set()
                        and str(payload.get("reason_code", "")) == transport_close_reason
                        and str(payload.get("route", "")) == "gameplay_mirror_transport"
                    ):
                        transport_close_revocation_received.set()
                    continue
                if transport_close_requested.is_set() or connection_generation != _mirror_transport_generation:
                    continue
                if envelope.message_type == "gameplay_mirror_receipt":
                    if mirror_sink is None and execution is not None:
                        outbound = _gameplay_mirror_error(envelope.message_type, "mirror_connection_unavailable")
                    else:
                        # 仅 receipt telemetry；不进入逻辑 owner，也不访问 source/auth。
                        outbound = _handle_mirror_receipt(envelope, replace(connection_context, observed_at=int(time())), connection_registry)
                else:
                    if envelope.message_type == "transport_barrier" and raw_fact_followup_tasks:
                        await asyncio.gather(*tuple(raw_fact_followup_tasks), return_exceptions=True)
                    copied_context = replace(connection_context, observed_at=int(time()))
                    (outbound, updated_context), inputs = await _dialogue_owner_call(execution,
                        lambda: _capture_transport_cognition(lambda: _dialogue_connection_envelope(envelope.model_dump_json(), copied_context), copied_context))
                    start_cognition_inputs(inputs, copied_context)
                    connection_context.binding = updated_context.binding
                    connection_context.capability_profile = updated_context.capability_profile
                    if synchronize_binding is not None:
                        await synchronize_binding(coordinator._binding_pin(connection_context.binding))
                    if any(item.get("message_type") in {"websocket_session_bound", "websocket_session_renewal_enrollment"}
                           for item in outbound):
                        for cancelled, wake, _task, _ticket in active_dialogue_streams.values():
                            cancelled.set()
                            wake.set()
                        for task in (*raw_fact_followup_tasks, *speech_execution_tasks):
                            task.cancel()
                    if any(item.get("message_type") == "websocket_session_renewal_enrollment" for item in outbound):
                        detach_mirror()
                if _session_bound_by(outbound, envelope.message_type, connection_context):
                    detach_mirror()
                    mirror_session_ref = connection_context.binding.session_ref
                    if execution is not None:
                        session_ref = mirror_session_ref
                        sink = create_mirror_sink(session_ref)
                        mirror_sink = sink
                    try:
                        connection_registry.register(
                            session_ref=mirror_session_ref,
                            connection_ref=connection_context.connection_ref,
                            connection_epoch=connection_context.binding.connection_epoch,
                            deliver=enqueue_mirror if execution is not None else mirror_delivery_queue.enqueue_delivery,
                            defer_receipts=execution is not None,
                            # 两级缓冲及一个发送中项均可在一次无阻塞发送轮内完成；窗口仍有硬上限。
                            receipt_window=(2 * settings.gameplay_mirror_projection_queue_capacity
                                + settings.gameplay_mirror_control_queue_capacity + settings.gameplay_mirror_dirty_actor_limit + 1
                                if execution is not None else 32),
                        )
                        if execution is not None:
                            await _dialogue_owner_call(execution, lambda: _install_mirror_route(
                                session_ref, connection_context.connection_ref, sink))
                    except BaseException:
                        copied_context = replace(connection_context)
                        detach_mirror()
                        await asyncio.shield(_dialogue_owner_call(execution,
                            lambda: _disconnect_dialogue_connection(coordinator, copied_context)))
                        connection_context.binding = None
                        request_transport_close("mirror_delivery_unrecoverable")
                        raise
            except (ValidationError, ValueError, TypeError) as exc:
                source_type = "unknown"
                if isinstance(raw, dict):
                    source_type = str(raw.get("message_type", "unknown"))
                outbound = [_as_error_ack(source_type=source_type, route="invalid_payload", error=exc)]
            except WebSocketDisconnect:
                return
            except Exception as exc:
                source_type = "unknown"
                payload: dict[str, object] = {}
                if isinstance(raw, dict):
                    source_type = str(raw.get("message_type", "unknown"))
                    raw_payload = raw.get("payload", {})
                    if isinstance(raw_payload, dict):
                        payload = raw_payload
                _publish_debug_event(
                    build_debug_event(
                        producer_ts=int(payload.get("producer_ts", 0) or 0),
                        domain="backend",
                        stage="websocket_handler_failed",
                        actor_id=str(payload.get("actor_id", "") or "") or None,
                        summary="结构化 WebSocket 请求处理失败，返回相关错误确认。",
                        detail={
                            "source_type": source_type,
                            "intent_type": str(payload.get("intent_type", "") or ""),
                            "request_id": str(payload.get("request_id", "") or ""),
                            "error_type": type(exc).__name__,
                        },
                    )
                )
                outbound = [
                    _as_error_ack(
                        source_type=source_type,
                        route="handler_failed",
                        error=exc,
                        request_id=str(payload.get("request_id", "") or ""),
                        intent_type=str(payload.get("intent_type", "") or ""),
                        producer_ts=int(payload.get("producer_ts", 0) or 0),
                    )
                ]
            await send_batch(outbound)
    except WebSocketDisconnect:
        return
    finally:
        with CancelScope(shield=True):
            # 先在 loop 取消尚未执行的命令；解绑不能排到这些命令之后才撤销它们。
            for future in tuple(admitted_futures.values()):
                future.cancel()
            if admission_pump is not None:
                admission_pump.cancel()
                await asyncio.gather(admission_pump, return_exceptions=True)
            while not admitted_commands.empty():
                request_id, future, _, request_sequence = admitted_commands.get_nowait()
                admitted_futures.pop(request_id, None)
                admitted_commands.task_done()
            cognition_sink.close()
            detach_mirror()
            if websocket_transport_closers.get(connection_context.connection_ref) == request_transport_close:
                websocket_transport_closers.pop(connection_context.connection_ref, None)
            copied_context = replace(connection_context)
            try:
                with suppress(RuntimeStopped):
                    await asyncio.shield(_dialogue_owner_call(execution,
                        lambda: _disconnect_dialogue_connection(coordinator, copied_context)))
            finally:
                mirror_delivery_task.cancel()
                controlled_close_task.cancel()
                mirror_delivery_queue.clear()
                tasks = [task for _cancelled, _wake, task, _ticket in active_dialogue_streams.values()]
                for cancelled, wake, _task, _ticket in active_dialogue_streams.values():
                    cancelled.set()
                    wake.set()
                for task in tasks:
                    task.cancel()
                for task in (*raw_fact_followup_tasks, *speech_execution_tasks):
                    task.cancel()
                if tasks:
                    await asyncio.gather(*tasks, return_exceptions=True)
                if raw_fact_followup_tasks or speech_execution_tasks:
                    await asyncio.gather(*raw_fact_followup_tasks, *speech_execution_tasks, return_exceptions=True)
                # 已开始的网络等待可取消并走 finally；未启动任务自行记录关闭终态。
                for task in tuple(cognition_output_started):
                    task.cancel()
                while cognition_sink.pending or cognition_output_tasks:
                    await asyncio.sleep(.02)
                await asyncio.gather(mirror_delivery_task, return_exceptions=True)
                await asyncio.gather(controlled_close_task, return_exceptions=True)
                if cleanup_tasks:
                    await asyncio.gather(*cleanup_tasks, return_exceptions=True)



@app.websocket("/debug/ws")
async def debug_websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    history, queue = debug_stream.snapshot_and_subscribe()
    event_task = disconnect_task = None
    try:
        for event in history:
            await websocket.send_json(event)
        while True:
            event_task = asyncio.create_task(queue.get())
            disconnect_task = asyncio.create_task(websocket.receive_text())
            done, pending = await asyncio.wait(
                {event_task, disconnect_task},
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)

            if disconnect_task in done:
                disconnect_task.result()

            if event_task in done:
                event = event_task.result()
                if event is None:
                    await websocket.close(code=1013, reason="debug_stream_resync_required")
                    return
                await websocket.send_json(event)
    except (WebSocketDisconnect, asyncio.CancelledError):
        return
    finally:
        debug_stream.unsubscribe(queue)
        tasks = [task for task in (event_task, disconnect_task) if task is not None]
        for task in tasks:
            task.cancel()
        with CancelScope(shield=True):
            await asyncio.gather(*tasks, return_exceptions=True)


def _handle_raw_fact_followup(
    envelope: Envelope,
    *,
    connection_context: WebSocketConnectionContext,
) -> list[dict[str, object]]:
    with _raw_fact_followup_lock:
        result = _handle_envelope(envelope, connection_context=connection_context)
        return result


def _handle_websocket_envelope(
    envelope: Envelope,
    connection_context: WebSocketConnectionContext,
) -> list[dict[str, object]]:
    try:
        return _handle_envelope(envelope, connection_context=connection_context)
    except TypeError as exc:
        if "unexpected keyword argument 'connection_context'" not in str(exc):
            raise
    return _handle_envelope(envelope)


def _admit_local_coordination_signal(
    event: RawFactEvent | VisualFactEvent,
    connection_context: WebSocketConnectionContext,
) -> RawFactEvent | VisualFactEvent:
    signal = getattr(event, "coordination_signal", None)
    if signal is None:
        return event
    binding = connection_context.binding
    source_actor_id = str(getattr(getattr(event, "source", None), "actor_id", "") or "")
    source_actor_ref = (
        source_actor_id
        if source_actor_id.startswith("character:")
        else f"character:{source_actor_id}" if source_actor_id else ""
    )
    current_binding = (
        websocket_session_auth_service.resolve_binding(binding.session_ref)
        if binding is not None else None
    )
    admitted = (
        binding is not None
        and current_binding == binding
        and binding.binding_state == "bound_active"
        and connection_context.observed_at < binding.lease_expires_at
        and source_actor_ref in binding.allowed_actor_refs
        and source_actor_id == signal.source
        and getattr(getattr(event, "source", None), "system", "") == "character_actor"
    )
    return event if admitted else event.model_copy(update={"coordination_signal": None})


def _admit_ue_observer_event(
    event: RawFactEvent,
    connection_context: WebSocketConnectionContext,
) -> dict[str, object]:
    evidence = event.observer_evidence
    if evidence is None:
        raise ValueError("observer_evidence_required")
    binding = connection_context.binding
    if binding is None or connection_context.connection_ref == "direct_handler":
        raise ValueError("observer_session_required")
    current_binding = websocket_session_auth_service.resolve_binding(binding.session_ref)
    if (current_binding != binding or binding.binding_state != "bound_active"
            or binding.lease_expires_at <= connection_context.observed_at):
        raise ValueError("observer_session_stale")
    if (evidence.observer_actor_ref not in binding.allowed_actor_refs
            or event.source.system != "ue_character_observer"):
        raise ValueError("observer_actor_scope_denied")
    actor_id = evidence.observer_actor_ref.removeprefix("character:")
    identity = character_agent_runtime.action_capability_snapshot_identity(actor_id)
    if identity is None or identity.get("connection_epoch") != binding.connection_epoch:
        raise ValueError("observer_binding_unavailable")
    return character_agent_runtime.admit_observer_evidence(event, identity=identity)


def _player_activation_decision(
    event: DialogueSubmit | FocusTargetChange | InteractIntent,
    *,
    cognition_callback: Callable[[], object] | None = None,
):
    if isinstance(event, DialogueSubmit):
        target_actor_id, interaction_type, focused = (
            event.target_actor_id,
            "dialogue",
            True,
        )
    elif isinstance(event, FocusTargetChange):
        target_actor_id, interaction_type, focused = (
            event.target_actor_id or "",
            "none",
            bool(event.target_actor_id),
        )
    else:
        target_actor_id = event.target_object_id.removeprefix("character:")
        interaction_type, focused = event.interaction_type, True
    if not target_actor_id:
        return "", None
    activation_authority = getattr(character_agent_runtime, "_activation_authority", None)
    if activation_authority is None:
        store = globals().get("gameplay_event_store")
        if isinstance(store, GameplayEventStore) and hasattr(
            character_agent_runtime, "set_activation_authority"
        ):
            character_agent_runtime.set_activation_authority(
                ProfileActivationAuthority(
                    registry=character_agent_runtime._profile_registry,
                    store=store,
                ), world_ref=_bakery_population_mode().world_ref
            )
    supported_actor = character_agent_runtime.supports_actor(target_actor_id)
    projection = (
        character_agent_runtime.get_seed_projection(target_actor_id)
        if supported_actor
        else {}
    )
    policy_interaction_type = interaction_type
    if isinstance(event, InteractIntent) and cognition_callback is None:
        policy_interaction_type = "none"
    decision = activation_policy.evaluate(
        actor_id=target_actor_id,
        distance_m=runtime.distance_between(event.actor_id, target_actor_id) or float("inf"),
        focused=focused,
        interaction_type=policy_interaction_type,
        pending_seed=bool(projection.get("activation_hints"))
        or (
            supported_actor
            and bool(character_agent_runtime.get_pending_seed_candidates(target_actor_id))
        ),
        budget=int(
            character_agent_runtime.get_runtime_population_policy()[
                "max_active_actors_per_tick"
            ]
        ),
        supported_actor=supported_actor,
    )
    return target_actor_id, decision


def _activate_character_for_player_input(
    event: DialogueSubmit | FocusTargetChange | InteractIntent,
    *, cognition_callback: Callable[[], object] | None = None,
) -> ActivationReceipt | None:
    target_actor_id, decision = _player_activation_decision(event, cognition_callback=cognition_callback)
    if decision is None:
        return None
    receipt = (
        character_agent_runtime.activate_actor(
            target_actor_id,
            decision,
            producer_ts=event.producer_ts,
            cognition_callback=cognition_callback,
        )
        if decision.state == "active"
        else None
    )
    _publish_debug_event(
        build_debug_event(
            producer_ts=event.producer_ts,
            domain="character",
            stage=f"activation_{decision.state}",
            actor_id=target_actor_id,
            summary=f"角色激活策略：{decision.state}",
            detail={
                "decision": decision.model_dump(),
                "receipt": receipt.model_dump() if receipt is not None else {},
            },
        )
    )
    return receipt


def activation_lock_is_active(actor_id: str) -> bool:
    """Read activation state through Character Core's public runtime seam."""
    return character_agent_runtime.activation_lock_is_active(actor_id)


def _activation_requeue_messages(
    event: DialogueSubmit,
    receipt: ActivationReceipt | None,
    *,
    reason: str = "activation_not_owned",
) -> list[dict[str, object]]:
    error_code = str(receipt.stop_reason or reason) if receipt is not None else reason
    return _finalize_outbound_messages(
        [
            _as_envelope(
                "ack",
                {
                    "accepted": False,
                    "source_type": "player_input",
                    "route": "character_activation",
                    "request_id": event.request_id,
                    "intent_type": event.intent_type,
                    "producer_ts": event.producer_ts,
                    "error_code": error_code,
                },
            )
        ]
    )


def _handle_mirror_receipt(envelope, connection_context, connection_registry):
    if connection_context.binding is None:
        return _gameplay_mirror_error(envelope.message_type, "websocket_session_required")
    if connection_context.binding.lease_expires_at and connection_context.binding.lease_expires_at <= connection_context.observed_at:
        return _gameplay_mirror_error(envelope.message_type, "websocket_session_expired")
    if connection_context.capability_profile is None or not connection_context.capability_profile.supports_receipt:
        return _gameplay_mirror_error(envelope.message_type, "mirror_capability_incompatible")
    try:
        receipt = GameplayMirrorReceipt.model_validate(envelope.payload)
        connection_registry.acknowledge(
            session_ref=connection_context.binding.session_ref,
            receipt=receipt,
        )
    except (GameplayMirrorDeliveryError, GameplayMirrorConnectionError, ValidationError) as exc:
        return _gameplay_mirror_error(envelope.message_type, _error_code(exc))
    return [
        _as_envelope(
            "ack",
            {"accepted": True, "source_type": envelope.message_type, "route": "gameplay_mirror_receipt"},
        )
    ]


_SPEECH_EXECUTION_INTENTS = ("speak_public", "speak_private", "share_info", "withhold")


@dataclass(frozen=True)
class _PreparedAgentSpeech:
    job: PreparedDialogueJob
    provider: object


def _handle_envelope(
    envelope: Envelope,
    *,
    connection_context: WebSocketConnectionContext | None = None,
    defer_agent_speech: bool = False,
    speech_audio: DialogueAudio | None = None,
) -> list[dict[str, object]] | _PreparedAgentSpeech:
    global unified_character_action_settlement_service
    connection_context = connection_context or WebSocketConnectionContext.direct_handler_compatibility()
    if envelope.message_type == "character_agent_action_capability_snapshot":
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        binding = connection_context.binding
        try:
            if payload.get("schema_version") != "ue-action-capability.v1":
                raise ValueError("capability_schema_version_unsupported")
            if binding is None or connection_context.connection_ref == "direct_handler":
                raise ValueError("capability_session_required")
            current_binding = websocket_session_auth_service.resolve_binding(binding.session_ref)
            if (current_binding != binding or binding.binding_state != "bound_active"
                    or binding.lease_expires_at <= connection_context.observed_at):
                raise ValueError("capability_session_stale")
            actor_ref = payload.get("actor_ref")
            if not isinstance(actor_ref, str) or actor_ref not in binding.allowed_actor_refs:
                raise ValueError("capability_actor_scope_denied")
            projection = ActionCapabilityProjection.model_validate(payload.get("projection"))
            result = character_agent_runtime.publish_action_capability_snapshot(
                projection,
                actor_ref=actor_ref,
                allowed_actor_refs=binding.allowed_actor_refs,
                capability_tick=payload.get("capability_tick"),
                cancellation_generation=payload.get("cancellation_generation"),
                binding_revision=payload.get("binding_revision", ""),
                connection_epoch=binding.connection_epoch,
                clock_domain=payload.get("clock_domain", ""),
                session_ref=binding.session_ref,
                session_lease_expires_at=binding.lease_expires_at,
            )
            current_binding = websocket_session_auth_service.resolve_binding(binding.session_ref)
            if (current_binding != binding or binding.binding_state != "bound_active"
                    or binding.lease_expires_at <= connection_context.observed_at):
                character_agent_runtime.invalidate_action_capability_snapshots(
                    session_ref=binding.session_ref,
                )
                raise ValueError("capability_session_stale")
        except (ValidationError, ValueError, TypeError) as error:
            return [_as_error_ack(source_type=envelope.message_type,
                                  route="action_capability_snapshot", error=error)]
        return [_as_envelope("character_agent_action_capability_snapshot_result", result)]
    if envelope.message_type == "character_agent_execution_feedback":
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        binding = connection_context.binding
        try:
            if binding is None or connection_context.connection_ref == "direct_handler":
                raise ValueError("execution_feedback_session_required")
            current_binding = websocket_session_auth_service.resolve_binding(binding.session_ref)
            if (current_binding != binding or binding.binding_state != "bound_active"
                    or binding.lease_expires_at <= connection_context.observed_at):
                raise ValueError("execution_feedback_session_stale")
            feedback = CharacterExecutionFeedback.model_validate(payload)
            if feedback.actor_ref not in binding.allowed_actor_refs:
                raise ValueError("execution_feedback_actor_scope_denied")
            contract = character_agent_runtime.read_recorded_execution_contract(
                feedback.actor_ref.removeprefix("character:"), feedback.execution_contract_ref,
            )
            if contract.actor_ref != feedback.actor_ref:
                raise ValueError("execution_feedback_actor_mismatch")
            identity = character_agent_runtime.action_capability_snapshot_identity(
                contract.actor_id,
            )
            if identity is None or identity.get("connection_epoch") != binding.connection_epoch:
                raise ValueError("execution_feedback_binding_unavailable")
            event = character_agent_runtime.record_execution_feedback(
                contract, feedback, identity=identity,
            )
        except (ValidationError, ValueError, TypeError) as error:
            return [_as_error_ack(source_type=envelope.message_type,
                                  route="execution_feedback", error=error)]
        return [_as_envelope("character_agent_execution_feedback_result", {
            "accepted": True, "feedback_id": feedback.feedback_id,
            "receipt_ref": event["event_id"],
            "replayed": bool(event.get("replayed", False)),
        })]
    if envelope.message_type == "character_agent_speech_playback_receipt":
        try:
            receipt = SpeechPlaybackReceipt.model_validate(envelope.payload)
        except ValidationError as error:
            return [_as_error_ack(
                source_type=envelope.message_type,
                route="speech_playback_receipt",
                error=error,
            )]
        if connection_context.connection_ref != "direct_handler":
            binding = connection_context.binding
            if binding is None:
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="speech_playback_receipt_session",
                    error=ValueError("websocket_session_required"),
                )]
            current_binding = websocket_session_auth_service.resolve_binding(binding.session_ref)
            if (current_binding != binding or binding.binding_state != "bound_active"
                    or binding.lease_expires_at <= connection_context.observed_at):
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="speech_playback_receipt_session",
                    error=ValueError("websocket_session_stale"),
                )]
            required_actors = {
                f"character:{receipt.speaker_actor_id}",
                f"character:{receipt.receiver_actor_id}",
            }
            if not required_actors.issubset(binding.allowed_actor_refs):
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="speech_playback_receipt_session",
                    error=ValueError("speech_playback_actor_scope_denied"),
                )]
            if receipt.schema_version == "character-speech-playback.v1":
                if not all((receipt.speech_lease_ref, receipt.audio_ref,
                            receipt.binding_revision, receipt.clock_domain,
                            receipt.playback_observer_actor_ref)) or receipt.connection_epoch is None:
                    return [_as_error_ack(source_type=envelope.message_type,
                        route="speech_playback_receipt_session",
                        error=ValueError("speech_playback_identity_required"))]
                if receipt.connection_epoch != binding.connection_epoch:
                    return [_as_error_ack(source_type=envelope.message_type,
                        route="speech_playback_receipt_session",
                        error=ValueError("speech_playback_epoch_stale"))]
                observer_actor_ref = f"character:{receipt.receiver_actor_id}"
                identity = character_agent_runtime.action_capability_snapshot_identity(
                    receipt.receiver_actor_id,
                )
                if (receipt.playback_observer_actor_ref != observer_actor_ref
                        or observer_actor_ref not in binding.allowed_actor_refs
                        or identity is None
                        or identity.get("binding_revision") != receipt.binding_revision
                        or identity.get("connection_epoch") != receipt.connection_epoch
                        or identity.get("clock_domain") != receipt.clock_domain):
                    return [_as_error_ack(source_type=envelope.message_type,
                        route="speech_playback_receipt_session",
                        error=ValueError("speech_playback_binding_mismatch"))]
        speech_runtime = globals().get("character_agent_runtime")
        if speech_runtime is None:
            return [_as_envelope("character_agent_speech_playback_receipt_result", {
                "recorded": False,
                "error_code": "character_agent_runtime_unavailable",
            })]
        try:
            event = speech_runtime.record_speech_playback_receipt(receipt)
        except (ValueError, RuntimeError) as error:
            return [_as_envelope("character_agent_speech_playback_receipt_result", {
                "recorded": False,
                "error_code": str(error),
            })]
        return [_as_envelope("character_agent_speech_playback_receipt_result", {
            "recorded": True,
            "receipt_ref": event["event_id"],
            "replayed": bool(event.get("replayed", False)),
        })]
    if envelope.message_type == "character_agent_suggestion_decision":
        try:
            decision = CharacterSuggestionDecision.model_validate(envelope.payload)
        except ValidationError as error:
            return [_as_error_ack(
                source_type=envelope.message_type,
                route="character_agent_suggestion_decision",
                error=error,
            )]
        if connection_context.connection_ref != "direct_handler":
            binding = connection_context.binding
            if binding is None:
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="character_agent_suggestion_decision_session",
                    error=ValueError("suggestion_session_required"),
                )]
            current_binding = websocket_session_auth_service.resolve_binding(binding.session_ref)
            if (current_binding != binding or binding.binding_state != "bound_active"
                    or (binding.lease_expires_at is not None
                        and binding.lease_expires_at <= connection_context.observed_at)):
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="character_agent_suggestion_decision_session",
                    error=ValueError("suggestion_session_stale"),
                )]
            if f"character:{decision.actor_id}" not in binding.allowed_actor_refs:
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="character_agent_suggestion_decision_session",
                    error=ValueError("suggestion_actor_scope_denied"),
                )]
        suggestion_runtime = globals().get("character_agent_runtime")
        if suggestion_runtime is None:
            return [_as_envelope("character_agent_suggestion_decision_result", {
                "recorded": False,
                "error_code": "character_agent_runtime_unavailable",
            })]
        cognition_driver = globals().get("_character_cognition_driver")
        cognition_coordinator = getattr(cognition_driver, "coordinator", None)
        if getattr(cognition_coordinator, "runtime", None) is not suggestion_runtime:
            cognition_coordinator = None
        try:
            receipt = suggestion_runtime.resolve_suggestion_decision(
                decision,
                now_server_epoch_s=connection_context.observed_at,
                acceptance_revalidator=(
                    (lambda packet: cognition_coordinator.revalidate_suggestion_acceptance(
                        decision=decision, packet=packet, now_monotonic=monotonic(),
                    ))
                    if callable(getattr(cognition_coordinator, "revalidate_suggestion_acceptance", None))
                    else None
                ),
            )
        except (ValueError, RuntimeError) as error:
            return [_as_envelope("character_agent_suggestion_decision_result", {
                "recorded": False,
                "error_code": str(error),
            })]
        return [_as_envelope("character_agent_suggestion_decision_result", {
            "recorded": True,
            "receipt": receipt.model_dump(mode="json", exclude_none=True),
        })]
    if envelope.message_type == "economy_random_command":
        try:
            command = EconomyRandomCommand.model_validate(envelope.payload)
            if economy_random_caller is None:
                raise ValueError("economy_random_runtime_unavailable")
            result = EconomyRandomCommandService(
                store=gameplay_event_store, controller_auth=embodied_controller_auth_service,
                caller=economy_random_caller,
            ).submit(command, connection_ref=connection_context.connection_ref)
        except (ValueError, KeyError) as exc:
            return [_as_envelope("economy_random_command_result", {
                "accepted": False, "error_code": str(exc),
            })]
        return [_as_envelope("economy_random_command_result", {
            "accepted": True, "operation_ref": result.operation_ref,
            "trigger_receipt": result.trigger_receipt.model_dump(mode="json"),
            "economy_receipt": result.economy_receipt.model_dump(mode="json"),
            "candidate_ref": result.candidate_ref, "result_ref": result.result_ref,
        })]
    if envelope.message_type == "resource_conversion":
        try:
            command = ResourceConversionCommand.model_validate(envelope.payload)
            def conversion_scope():
                driver = _population_runtime_driver
                if driver is None:
                    raise ValueError("resource_conversion_temporal_runtime_unavailable")
                return ConversionWorldScope(
                    world_ref=driver.world_runtime.mode.world_ref,
                    timeline_ref=driver.clock.timeline.timeline_id,
                )
            stream = f"gameplay:resources:{command.actor_ref}"
            resources = ResourceBodyRuntimeProjector().rebuild_resources(
                command.actor_ref, gameplay_event_store.read_stream(stream)
            )
            service = ResourceConversionService(
                store=gameplay_event_store,
                controller_auth=embodied_controller_auth_service,
                scope_resolver=conversion_scope,
                policy_source=load_conversion_rules,
                capability_resolver=resource_conversion_capability_resolver,
            )
            result = service.submit(
                command,
                connection_ref=connection_context.connection_ref,
                resources=resources,
            )
        except (ValueError, KeyError, TypeError) as exc:
            return [_as_envelope("resource_conversion_result", {
                "accepted": False, "error_code": str(exc),
            })]
        return [_as_envelope("resource_conversion_result", {
            "accepted": bool(result.committed),
            "receipt": result.model_dump(mode="json"),
        })]
    if envelope.message_type == "equipment_command":
        try:
            command = EquipmentCommand.model_validate(envelope.payload)
            service = globals().get("equipment_command_service")
            if service is None or service.store is not gameplay_event_store:
                service = _assemble_equipment_runtime()
            result = service.submit(command, connection_ref=connection_context.connection_ref)
        except (ValueError, KeyError) as exc:
            return [_as_envelope("equipment_command_result", {
                "accepted": False, "error_code": str(exc),
            })]
        return [_as_envelope("equipment_command_result", {
            "accepted": bool(result.committed),
            "receipt": result.model_dump(mode="json"),
        })]
    if envelope.message_type == "equipment_prediction":
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        try:
            service = globals().get("equipment_command_service")
            if service is None or service.store is not gameplay_event_store:
                service = _assemble_equipment_runtime()
            prediction_service = globals().get("equipment_prediction_service")
            if (prediction_service is None or prediction_service.equipment is not service
                    or prediction_service.prediction.store is not gameplay_event_store):
                prediction_service = EquipmentPredictionService(
                    equipment=service,
                    prediction=PredictionAuthority(store=gameplay_event_store),
                    now=lambda: int(time()),
                )
                globals()["equipment_prediction_service"] = prediction_service
            operation = payload.get("operation")
            prediction_id = payload.get("prediction_id")
            if not isinstance(prediction_id, str) or not prediction_id:
                raise ValueError("prediction_id_required")
            if operation in {"preview", "confirm"}:
                idempotency_key = payload.get("idempotency_key")
                if not isinstance(idempotency_key, str) or not idempotency_key:
                    raise ValueError("prediction_idempotency_key_required")
                command = EquipmentCommand.model_validate(payload.get("command"))
                if operation == "preview":
                    result = prediction_service.preview(
                        command, connection_ref=connection_context.connection_ref,
                        prediction_id=prediction_id,
                        idempotency_key=idempotency_key,
                        ttl=payload.get("ttl", 30),
                    )
                else:
                    result = prediction_service.confirm(
                        command, connection_ref=connection_context.connection_ref,
                        prediction_id=prediction_id,
                        confirm_idempotency_key=idempotency_key,
                    )
                prediction_payload = (result.prediction.model_dump(mode="json")
                                      if hasattr(result.prediction, "model_dump")
                                      else asdict(result.prediction))
                accepted = (bool(result.prediction.committed) if operation == "preview"
                            else bool(result.owner is not None and result.owner.committed
                                      and result.confirmation is not None
                                      and result.confirmation.committed))
                body = {"accepted": accepted, "prediction": prediction_payload}
                if result.owner is not None:
                    body["owner_receipt"] = result.owner.model_dump(mode="json")
                if result.confirmation is not None:
                    body["confirmation_receipt"] = result.confirmation.model_dump(mode="json")
            elif operation == "lookup":
                state = prediction_service.lookup(
                    prediction_id, actor_id=payload.get("actor_id"),
                    connection_ref=connection_context.connection_ref)
                body = {"accepted": True, "state": asdict(state)}
            elif operation in {"revoke", "expire"}:
                actor_id = payload.get("actor_id")
                key = payload.get("idempotency_key")
                if not isinstance(key, str) or not key:
                    raise ValueError("prediction_idempotency_key_required")
                if operation == "revoke":
                    receipt = prediction_service.revoke(
                        prediction_id=prediction_id, actor_id=actor_id,
                        connection_ref=connection_context.connection_ref,
                        idempotency_key=key, reason=payload.get("reason", "caller_revoked"))
                else:
                    receipt = prediction_service.expire(
                        prediction_id=prediction_id, actor_id=actor_id,
                        connection_ref=connection_context.connection_ref,
                        idempotency_key=key, reason=payload.get("reason", "operational_deadline"))
                body = {"accepted": bool(receipt.committed), "receipt": receipt.model_dump(mode="json"),
                        "state": asdict(prediction_service.prediction.state(prediction_id))}
            else:
                raise ValueError("equipment_prediction_operation_invalid")
        except (ValueError, KeyError, TypeError) as exc:
            return [_as_envelope("equipment_prediction_result", {
                "accepted": False, "error_code": str(exc),
            })]
        return [_as_envelope("equipment_prediction_result", body)]
    if envelope.message_type == "stormnight_player_intent":
        try:
            intent = StormnightPlayerIntent.model_validate(envelope.payload)
        except ValidationError as exc:
            return [_as_error_ack(source_type=envelope.message_type, route="stormnight_player_intent", error=exc)]
        response = stormnight_realtime_session_service.handle(intent)
        return [{"message_type": "stormnight_case_projection", "payload": response.model_dump(mode="json")}]
    if envelope.message_type == "transport_barrier":
        barrier = TransportBarrier(**envelope.payload)
        return [
            {
                "message_type": "ack",
                "payload": {
                    "accepted": True,
                    "source_type": "transport_barrier",
                    "route": "transport_barrier",
                    "request_id": barrier.request_id,
                    "producer_ts": barrier.producer_ts,
                },
            }
        ]
    if envelope.message_type == "street_combat_recovery_snapshot_request":
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        binding = connection_context.binding
        if binding is None or binding.binding_state != "bound_active":
            return [_as_envelope("street_combat_recovery_snapshot", {"accepted": False, "error_code": "websocket_session_required"})]
        connection_epoch = payload.get("connection_epoch")
        if not isinstance(connection_epoch, int) or isinstance(connection_epoch, bool) or connection_epoch < 1:
            return [_as_envelope("street_combat_recovery_snapshot", {"accepted": False, "error_code": "connection_epoch_required"})]
        current = unified_character_action_settlement_service.street_transport_state()
        current_epoch = int(current.get("connection_epoch", 1))
        if connection_epoch < current_epoch:
            return [_as_envelope("street_combat_recovery_snapshot", {"accepted": False, "error_code": "connection_epoch_stale", "connection_epoch": current_epoch})]
        if connection_epoch > current_epoch:
            if connection_epoch != current_epoch + 1:
                return [_as_envelope("street_combat_recovery_snapshot", {"accepted": False, "error_code": "connection_epoch_gap", "connection_epoch": current_epoch})]
            unified_character_action_settlement_service.reconnect_street_transport()
        snapshot = {
            "connection_epoch": connection_epoch,
            "actors": {
                actor_id: unified_character_action_settlement_service.street_actor_state(actor_id)
                for actor_id in ("street_bandage", "char_a", "char_b")
            },
        }
        if combat_threat_authority is not None and durable_embodied_combat_adapter is not None:
            encounters = combat_threat_authority.active_encounters_for_binding(
                session_ref=binding.session_ref, principal_ref=binding.principal_ref,
                allowed_actor_refs=binding.allowed_actor_refs,
                connection_epoch=binding.connection_epoch,
                lease_expires_at=binding.lease_expires_at,
                now=connection_context.observed_at,
            )
            snapshot["combat_encounters"] = [
                {**encounter, "settlements": durable_embodied_combat_adapter.replay_settlements(encounter["encounter_ref"])}
                for encounter in encounters
            ]
        snapshot_digest = "sha256:" + hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")).hexdigest()
        resync_marker = f"resync:street:{connection_epoch}"
        unified_character_action_settlement_service.accept_street_snapshot(connection_epoch, snapshot_digest=snapshot_digest, resync_marker=resync_marker)
        return [_as_envelope("street_combat_recovery_snapshot", {"accepted": True, "connection_epoch": connection_epoch, "snapshot_digest": snapshot_digest, "resync_marker": resync_marker, "snapshot": snapshot})]
    if envelope.message_type == "street_combat_pose":
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        actor_id = payload.get("actor_id")
        connection_epoch = payload.get("connection_epoch")
        raw_position = payload.get("position")
        physics_tick = payload.get("physics_tick")
        valid = (
            isinstance(actor_id, str)
            and isinstance(raw_position, list)
            and len(raw_position) == 3
            and all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in raw_position)
            and isinstance(physics_tick, int)
            and not isinstance(physics_tick, bool)
        )
        binding_result = (embodied_controller_auth_service.resolve_controller_binding(
            actor_id=actor_id, connection_ref=connection_context.connection_ref)
            if isinstance(actor_id, str) else None)
        if not valid:
            error_code = "invalid_street_pose"
        elif binding_result is None or not binding_result.accepted or binding_result.binding is None:
            error_code = binding_result.error_code if binding_result is not None else "controller_binding_required"
        elif type(connection_epoch) is not int or connection_epoch != binding_result.binding.connection_epoch:
            error_code = "stale_connection_epoch"
        else:
            error_code = ""
        accepted = bool(valid) and unified_character_action_settlement_service.record_street_pose(
            actor_id,
            tuple(float(value) for value in raw_position),
            physics_tick=physics_tick,
        ) if not error_code else False
        return [_as_envelope("street_combat_pose_result", {"actor_id": actor_id if isinstance(actor_id, str) else "", "physics_tick": physics_tick if isinstance(physics_tick, int) else -1, "accepted": accepted, "error_code": error_code, "actor_state": unified_character_action_settlement_service.street_actor_state(actor_id) if accepted else {}})]
    if envelope.message_type == "street_combat_encounter_admit":
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        binding = connection_context.binding
        if binding is None:
            return [_as_envelope("street_combat_encounter_result", {
                "accepted": False, "error_code": "websocket_session_required"})]
        try:
            actor_ref = payload["actor_ref"]
            target_ref = payload["target_ref"]
            source = combat_threat_authority.resolve_current_sources(
                actor_ref=actor_ref, target_ref=target_ref,
                world_ref=payload["world_ref"], timeline_ref=payload["timeline_ref"])
            if source is None:
                return [_as_envelope("street_combat_encounter_result", {
                    "accepted": False, "error_code": "encounter_source_unavailable"})]
            request = EncounterAdmissionRequest(
                world_ref=payload["world_ref"], timeline_ref=payload["timeline_ref"],
                actor_ref=actor_ref, target_ref=target_ref,
                actor_incarnation_ref=source["actor_incarnation_ref"],
                target_incarnation_ref=source["target_incarnation_ref"],
                presence_event_ids=(source["source_event_ids"][0], source["source_event_ids"][1]),
                life_event_ids=(source["source_event_ids"][2], source["source_event_ids"][3]),
                faction_event_id=source["source_event_ids"][4],
                session_ref=binding.session_ref, principal_ref=binding.principal_ref,
                allowed_actor_refs=binding.allowed_actor_refs,
                connection_epoch=binding.connection_epoch,
                lease_expires_at=binding.lease_expires_at,
                command_id=payload["command_id"], idempotency_key=payload["idempotency_key"],
                causation_id=payload["causation_id"], correlation_id=payload["correlation_id"],
                now=connection_context.observed_at,
            )
        except (KeyError, TypeError, ValueError):
            return [_as_envelope("street_combat_encounter_result", {
                "accepted": False, "error_code": "invalid_encounter_admission"})]
        owner = combat_threat_authority
        if owner is None:
            return [_as_envelope("street_combat_encounter_result", {
                "accepted": False, "error_code": "combat_owner_unavailable"})]
        result = owner.begin_admitted_encounter(
            request, authorized_caller="backend:street-combat",
            session_auth=websocket_session_auth_service)
        body = {"accepted": bool(result.committed), "receipt": result.model_dump(mode="json")}
        if result.committed and result.committed_event_ids:
            event = gameplay_event_store.get_event(result.committed_event_ids[0])
            body["encounter_ref"] = event.payload.get("encounter_ref")
        elif result.failure is not None:
            body["error_code"] = result.failure.error_code
        return [_as_envelope("street_combat_encounter_result", body)]
    if envelope.message_type == "street_combat_attempt":
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        try:
            attempt = ActionAttempt.model_validate(payload.get("attempt"))
        except ValidationError as exc:
            return [_as_envelope("street_combat_result", {"accepted": False, "error_code": f"invalid_action_attempt:{exc.errors()[0]['type']}"})]
        if len(attempt.target_refs) != 1:
            return [_as_envelope("street_combat_result", {"accepted": False, "error_code": "single_target_required"})]
        binding_result = embodied_controller_auth_service.resolve_controller_binding(
            actor_id=attempt.actor_ref.removeprefix("character:"), connection_ref=connection_context.connection_ref)
        if not binding_result.accepted or binding_result.binding is None:
            return [_as_envelope("street_combat_result", {"accepted": False, "error_code": binding_result.error_code})]
        if attempt.connection_epoch != binding_result.binding.connection_epoch:
            return [_as_envelope("street_combat_result", {"accepted": False, "error_code": "stale_connection_epoch"})]
        binding = connection_context.binding
        if binding is None or binding.binding_state != "bound_active":
            return [_as_envelope("street_combat_result", {"accepted": False, "error_code": "websocket_session_required"})]
        owner = combat_threat_authority
        receipt_authority = physics_contact_receipt_authority
        adapter = durable_embodied_combat_adapter
        if owner is None or receipt_authority is None or adapter is None:
            return [_as_envelope("street_combat_result", {"accepted": False, "error_code": "combat_owner_unavailable"})]
        target_ref = attempt.target_refs[0]
        encounter = owner.resolve_active_admitted_encounter(
            session_ref=binding.session_ref, principal_ref=binding.principal_ref,
            connection_epoch=binding.connection_epoch, lease_expires_at=binding.lease_expires_at,
            now=connection_context.observed_at, actor_ref=attempt.actor_ref, target_ref=target_ref,
        )
        if encounter is None:
            return [_as_envelope("street_combat_result", {"accepted": False, "error_code": "active_encounter_unavailable"})]
        try:
            sources = owner.resolve_current_sources(
                actor_ref=attempt.actor_ref, target_ref=target_ref,
                world_ref=encounter["world_ref"], timeline_ref=encounter["timeline_ref"],
            )
            contact_receipt = PhysicsContactReceipt.model_validate(payload.get("contact_receipt"))
        except (ValidationError, KeyError, TypeError, ValueError):
            return [_as_envelope("street_combat_result", {"accepted": False, "error_code": "contact_receipt_invalid"})]
        if (sources is None or sources["source_event_ids"] != encounter["source_event_ids"]
                or sources["actor_incarnation_ref"] != encounter["actor_incarnation_ref"]
                or sources["target_incarnation_ref"] != encounter["target_incarnation_ref"]):
            return [_as_envelope("street_combat_result", {"accepted": False, "error_code": "combat_truth_source_unavailable"})]
        contact_result = receipt_authority.record(
            contact_receipt, attempt=attempt,
            target_incarnation_ref=encounter["target_incarnation_ref"],
        )
        if not contact_result.committed:
            code = contact_result.failure.error_code if contact_result.failure else "contact_receipt_unverified"
            return [_as_envelope("street_combat_result", {"accepted": False, "error_code": code})]
        source = CombatSourceContext(
            world_ref=encounter["world_ref"], timeline_ref=encounter["timeline_ref"],
            encounter_ref=encounter["encounter_ref"],
            actor_incarnation_ref=encounter["actor_incarnation_ref"],
            target_incarnation_ref=encounter["target_incarnation_ref"],
            presence_source_event_ids=tuple(encounter["source_event_ids"][:2]),
            life_state_source_event_ids=tuple(encounter["source_event_ids"][2:4]),
            faction_source_event_id=encounter["source_event_ids"][4],
        )
        durable = adapter.settle_and_record(
            attempt, source=source, command_id=f"combat:{attempt.attempt_id}",
            idempotency_key=f"combat:{attempt.attempt_id}",
            contact_receipt=contact_receipt,
        )
        if durable.error_code or durable.authority_result.outcome != "committed" or durable.append_result is None:
            return [_as_envelope("street_combat_result", {
                "accepted": False, "error_code": durable.error_code or durable.authority_result.failed_code or "combat_settlement_failed",
                "action_receipt": durable.authority_result.model_dump(mode="json"),
                "contact_receipt": contact_result.model_dump(mode="json"),
            })]
        threat_result = adapter.consume_committed_hit(
            attempt, source=source, command_id=f"threat:{attempt.attempt_id}",
            idempotency_key=f"threat:{attempt.attempt_id}",
            authority_result=durable.authority_result,
        )
        return [_as_envelope("street_combat_result", {
            "accepted": threat_result.committed,
            "error_code": "" if threat_result.committed else (threat_result.failure.error_code if threat_result.failure else "threat_settlement_failed"),
            "action_receipt": durable.authority_result.model_dump(mode="json"),
            "settlement_receipt": durable.append_result.model_dump(mode="json"),
            "threat_receipt": threat_result.model_dump(mode="json"),
            "contact_receipt": contact_result.model_dump(mode="json"),
        })]
    if envelope.message_type == "unified_character_action_recovery_snapshot_request":
        if "unified_character_action_settlement_service" not in globals():
            unified_character_action_settlement_service = EmbodiedAuthoritySettlementService(
                store=gameplay_event_store if "gameplay_event_store" in globals() else None
            )
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        connection_epoch = payload.get("connection_epoch")
        if not isinstance(connection_epoch, int) or isinstance(connection_epoch, bool) or connection_epoch < 1:
            return [_as_envelope("unified_character_action_recovery_snapshot", {"accepted": False, "error_code": "connection_epoch_required"})]
        current_epoch = int(unified_character_action_settlement_service.transport_state()["connection_epoch"])
        if connection_epoch < current_epoch:
            return [_as_envelope("unified_character_action_recovery_snapshot", {"accepted": False, "error_code": "connection_epoch_stale", "connection_epoch": current_epoch})]
        if connection_epoch > current_epoch:
            if connection_epoch != current_epoch + 1:
                return [_as_envelope("unified_character_action_recovery_snapshot", {"accepted": False, "error_code": "connection_epoch_gap", "connection_epoch": current_epoch})]
            unified_character_action_settlement_service.reconnect_transport()
        snapshot = {"connection_epoch": connection_epoch, "transport": "unified_character_action_foundation"}
        snapshot_digest = "sha256:" + hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
        resync_marker = f"resync:unified:{connection_epoch}"
        accepted = unified_character_action_settlement_service.accept_transport_snapshot(connection_epoch, snapshot_digest=snapshot_digest, resync_marker=resync_marker)
        return [_as_envelope("unified_character_action_recovery_snapshot", {"accepted": accepted, "connection_epoch": connection_epoch, "snapshot_digest": snapshot_digest, "resync_marker": resync_marker, "snapshot": snapshot})]
    if envelope.message_type == "siming_staging_ack":
        payload = envelope.payload
        required_text = ("room_id", "scene_id", "zone_id", "correlation_id")
        if any(not isinstance(payload.get(key), str) or not payload[key] for key in required_text):
            return _as_error_ack(
                source_type=envelope.message_type,
                route="siming_staging_ack",
                error=ValueError("missing_staging_ack_context"),
            )
        if not isinstance(payload.get("producer_ts"), int) or isinstance(payload.get("producer_ts"), bool):
            return _as_error_ack(
                source_type=envelope.message_type,
                route="siming_staging_ack",
                error=ValueError("invalid_staging_ack_timestamp"),
            )
        try:
            ack = StagingAck(
                source="godot",
                correlation_id=payload["correlation_id"],
                accepted=payload["accepted"],
                reason=payload.get("reason", ""),
            )
        except (KeyError, ValidationError, TypeError) as exc:
            return _as_error_ack(
                source_type=envelope.message_type,
                route="siming_staging_ack",
                error=exc,
            )
        published = _publish_staging_ack_once(
            authority_event_adapter.staging_ack_event(
                ack,
                room_id=payload["room_id"],
                scene_id=payload["scene_id"],
                zone_id=payload["zone_id"],
                producer_ts=payload["producer_ts"],
            ),
            source=ack.source,
        )
        if not published:
            event_trace.record("siming_staging_ack_duplicate_suppressed")
            return _finalize_outbound_messages(
                [{
                    "message_type": "ack",
                    "payload": {
                        "accepted": True,
                        "source_type": envelope.message_type,
                        "route": "siming_staging_ack_duplicate",
                    },
                }]
            )
        event_trace.record("siming_staging_ack")
        return _finalize_outbound_messages(
            [
                {
                    "message_type": "ack",
                    "payload": {
                        "accepted": True,
                        "source_type": envelope.message_type,
                        "route": "siming_staging_ack",
                    },
                }
            ]
        )
    if envelope.message_type == "embodied_interaction_session_probe":
        return _handle_embodied_interaction_session_probe(envelope)

    if envelope.message_type == "unified_character_action_foundation_probe":
        return _handle_unified_character_action_foundation_probe(envelope)

    if envelope.message_type == "embodied_interaction_session_projection_pull":
        return _handle_embodied_interaction_session_projection_pull(envelope, connection_context)

    if envelope.message_type == "embodied_handoff_probe":
        return _handle_embodied_handoff_probe(envelope)

    if envelope.message_type == "embodied_grab_carry_place_probe":
        return _handle_embodied_grab_carry_place_probe(envelope)

    if envelope.message_type == "embodied_spatial_resume_request":
        payload = envelope.payload
        if (not isinstance(payload, dict) or set(payload) != {"actor_id"}
                or not isinstance(payload["actor_id"], str) or not payload["actor_id"]):
            return [_as_envelope("embodied_spatial_resume_result", {"accepted": False, "error_code": "invalid_payload"})]
        try:
            state = embodied_spatial_source.resume(actor_id=payload["actor_id"],
                connection_ref=connection_context.connection_ref)
        except ValueError as exc:
            return [_as_envelope("embodied_spatial_resume_result", {"accepted": False, "error_code": str(exc)})]
        return [_as_envelope("embodied_spatial_resume_result", {"accepted": True, **state})]

    if envelope.message_type == "embodied_spatial_sample":
        try:
            sample = EmbodiedSpatialSample.model_validate(envelope.payload)
            receipt = embodied_spatial_source.accept(sample, connection_ref=connection_context.connection_ref)
        except ValidationError as exc:
            return [_as_envelope("embodied_spatial_sample_result", {
                "accepted": False, "error_code": f"invalid_payload:{exc.errors()[0]['type']}",
            })]
        except ValueError as exc:
            return [_as_envelope("embodied_spatial_sample_result", {
                "accepted": False, "error_code": str(exc),
            })]
        return [_as_envelope("embodied_spatial_sample_result", {
            "accepted": bool(receipt.committed), "receipt": receipt.model_dump(mode="json"),
        })]

    if envelope.message_type == "embodied_controller_bind":
        try:
            enrollment = EmbodiedControllerEnrollment.model_validate(envelope.payload)
        except ValidationError as exc:
            return EmbodiedExecutionIngress.protocol_error(envelope.message_type, f"invalid_payload:{exc.errors()[0]['type']}")
        result = embodied_controller_auth_service.bind_controller(
            enrollment,
            remote_host=connection_context.remote_host,
            now=(100 if connection_context.connection_ref == "direct_handler" else int(time())),
            connection_ref=connection_context.connection_ref,
        )
        if not result.accepted or result.binding is None:
            return EmbodiedExecutionIngress.protocol_error(envelope.message_type, result.error_code)
        return [
            {
                "message_type": "ack",
                "payload": {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "embodied_controller_auth",
                },
            },
            {
                "message_type": "embodied_controller_bound",
                "payload": result.binding.model_dump(mode="json"),
            },
        ]

    if envelope.message_type == "websocket_session_bind":
        if connection_context.binding is not None:
            return _websocket_session_bind_error(envelope.message_type, "websocket_session_already_bound")
        try:
            enrollment = WebSocketSessionEnrollment.model_validate(envelope.payload)
        except ValidationError as exc:
            return _websocket_session_bind_error(envelope.message_type, f"invalid_payload:{exc.errors()[0]['type']}")
        profile = _select_gameplay_mirror_capability_profile(enrollment.capability_offer)
        if profile is None:
            return _websocket_session_bind_error(envelope.message_type, "mirror_capability_incompatible")
        result = websocket_session_auth_service.bind_session(
            enrollment,
            remote_host=connection_context.remote_host,
            now=connection_context.observed_at,
        )
        if not result.accepted or result.binding is None:
            return _websocket_session_bind_error(envelope.message_type, result.error_code)
        connection_context.binding = result.binding
        connection_context.capability_profile = profile
        return [
            {
                "message_type": "ack",
                "payload": {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "websocket_session_auth",
                },
            },
            {
                "message_type": "websocket_session_bound",
                "payload": {**result.binding.model_dump(mode="json"), "capability_profile": profile.model_dump(mode="json")},
            },
        ]

    if envelope.message_type == "websocket_session_renewal":
        try:
            WebSocketSessionRenewalRequest.model_validate(envelope.payload)
        except ValidationError as exc:
            return _websocket_session_renewal_error(envelope.message_type, f"invalid_payload:{exc.errors()[0]['type']}")
        binding = connection_context.binding
        if binding is None:
            return _websocket_session_renewal_error(envelope.message_type, "renewal_enrollment_required")
        try:
            replacement = websocket_session_auth_service.issue_replacement_enrollment(
                binding.session_ref,
                connection_context.observed_at,
            )
        except ValueError:
            return _websocket_session_renewal_error(envelope.message_type, "renewal_denied")
        _drop_mirror_transport_session(connection_context, binding.session_ref)
        connection_context.binding = None
        _publish_debug_event(
            build_debug_event(
                producer_ts=connection_context.observed_at,
                domain="backend",
                stage="websocket_session_renewal_issued",
                summary="WebSocket session renewal enrollment issued.",
                detail={"connection_ref": connection_context.connection_ref, "previous_session_ref": binding.session_ref},
            )
        )
        return [
            _as_envelope(
                "ack",
                {"accepted": True, "source_type": envelope.message_type, "route": "websocket_session_renewal"},
            ),
            _as_envelope("websocket_session_renewal_enrollment", replacement.model_dump(mode="json", exclude_none=True)),
        ]

    if envelope.message_type == "gameplay_mirror_subscribe":
        try:
            request = GameplayMirrorSubscriptionRequest.model_validate(envelope.payload)
            projection = gameplay_mirror_session_access_service.subscribe(
                context=connection_context,
                request=request,
            )
        except (GameplayMirrorSessionAccessError, GameplayMirrorDeliveryError, ValidationError) as exc:
            return _gameplay_mirror_error(envelope.message_type, _error_code(exc))
        return [
            _as_envelope(
                "ack",
                {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "gameplay_mirror_subscribe",
                },
            ),
            projection,
        ]

    if envelope.message_type == "gameplay_government_drought_advisory_subscribe":
        try:
            request = GovernmentDroughtAdvisorySubscriptionRequest.model_validate(envelope.payload)
            projection = government_drought_advisory_presentation_service.subscribe(
                context=connection_context,
                jurisdiction_ref=request.jurisdiction_ref,
            )
        except (GovernmentDroughtAdvisoryPresentationError, ValidationError) as exc:
            return _government_drought_advisory_presentation_error(
                envelope.message_type, _error_code(exc)
            )
        return [
            _as_envelope(
                "ack",
                {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "government_drought_advisory_presentation",
                },
            ),
            _as_envelope("government_drought_advisory_projection", projection),
        ]

    if envelope.message_type == "gameplay_mirror_snapshot_request":
        try:
            request = GameplayMirrorActorRequest.model_validate(envelope.payload)
            projection = gameplay_mirror_session_access_service.snapshot(
                context=connection_context,
                actor_ref=request.actor_ref,
            )
        except (GameplayMirrorSessionAccessError, GameplayMirrorDeliveryError, ValidationError) as exc:
            return _gameplay_mirror_error(envelope.message_type, _error_code(exc))
        return [
            _as_envelope(
                "ack",
                {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "gameplay_mirror_snapshot",
                },
            ),
            projection,
        ]

    if envelope.message_type == "gameplay_mirror_resync_request":
        try:
            request = GameplayMirrorActorRequest.model_validate(envelope.payload)
            projection = gameplay_mirror_session_access_service.snapshot(
                context=connection_context,
                actor_ref=request.actor_ref,
            )
        except (GameplayMirrorSessionAccessError, GameplayMirrorDeliveryError, ValidationError) as exc:
            return _gameplay_mirror_error(envelope.message_type, _error_code(exc))
        return [
            _as_envelope(
                "ack",
                {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "gameplay_mirror_resync",
                },
            ),
            projection,
        ]

    if envelope.message_type == "gameplay_mirror_receipt":
        return _handle_mirror_receipt(envelope, connection_context, gameplay_mirror_connection_registry)

    if envelope.message_type == "gameplay_mirror_unsubscribe":
        try:
            request = GameplayMirrorActorRequest.model_validate(envelope.payload)
            removed = gameplay_mirror_session_access_service.unsubscribe(
                context=connection_context,
                actor_ref=request.actor_ref,
            )
        except (GameplayMirrorSessionAccessError, GameplayMirrorDeliveryError, ValidationError) as exc:
            return _gameplay_mirror_error(envelope.message_type, _error_code(exc))
        return [
            _as_envelope(
                "ack",
                {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "gameplay_mirror_unsubscribe",
                    "subscription_removed": removed,
                },
            )
        ]

    if envelope.message_type == "embodied_phase_event":
        result = embodied_execution_ingress.handle_phase_event(
            envelope.payload,
            connection_ref=connection_context.connection_ref,
        )
        if not result.accepted:
            return EmbodiedExecutionIngress.protocol_error(envelope.message_type, result.error_code)
        grant_id = str(envelope.payload.get("grant_id", "") or "")
        if default_scene_archive_door_embodied_service.handles_grant(grant_id):
            if not default_scene_archive_door_embodied_service.record_phase_event(
                envelope.payload,
                now=int(envelope.payload.get("observed_at", 0) or 0),
            ):
                return EmbodiedExecutionIngress.protocol_error(envelope.message_type, "evidence_ledger_rejected")
        return result.outbound

    if envelope.message_type == "embodied_local_outcome":
        grant_id = str(envelope.payload.get("controller_grant_id", "") or "")
        if default_scene_archive_door_embodied_service.handles_grant(grant_id):
            result = default_scene_archive_door_embodied_service.handle_local_outcome(
                envelope.payload,
                connection_ref=connection_context.connection_ref,
                now=int(envelope.payload.get("observed_at", 0) or 0),
            )
            if not result.accepted:
                return EmbodiedExecutionIngress.protocol_error(envelope.message_type, result.error_code)
            outbound = [
                _as_envelope(
                    "ack",
                    {
                        "accepted": True,
                        "source_type": envelope.message_type,
                        "route": "default_scene_archive_door_embodied_authority",
                    },
                ),
            ]
            if result.settlement_payload is not None:
                outbound.append(_as_envelope("embodied_settlement_result", result.settlement_payload))
            if result.object_result is not None:
                outbound.extend(_publish_world_result_authority_event(result.object_result, source_event=envelope))
                outbound.append(_as_world_result_envelope(result.object_result.model_dump(mode="json")))
            return outbound
        result = embodied_execution_ingress.handle_local_outcome(
            envelope.payload,
            now=int(envelope.payload.get("observed_at", 0) or 0),
            connection_ref=connection_context.connection_ref,
        )
        if not result.accepted:
            return EmbodiedExecutionIngress.protocol_error(envelope.message_type, result.error_code)
        session_id = str(envelope.payload.get("session_id", "") or "")
        if session_id:
            task_result = embodied_harness_task_coordinator.record_terminal_observation(
                task_id=session_id,
                participant_ref=str(envelope.payload.get("actor_id", "") or ""),
                attempt_ref=str(envelope.payload.get("interaction_attempt_id", "") or ""),
                terminal_status=str(envelope.payload.get("terminal_status", "failed") or "failed"),
                payload_digest=str(envelope.payload.get("payload_digest", "") or ""),
                producer_ts=int(envelope.payload.get("observed_at", 0) or 0),
            )
            if not task_result.accepted:
                return EmbodiedExecutionIngress.protocol_error(envelope.message_type, task_result.error_code)
        return result.outbound

    if envelope.message_type == "embodied_presentation_observed":
        result = default_scene_archive_door_embodied_service.record_presentation_observation(
            envelope.payload,
            connection_ref=connection_context.connection_ref,
            now=int(time() * 1000),
        )
        if not result.accepted:
            return EmbodiedExecutionIngress.protocol_error(envelope.message_type, result.error_code)
        return [
            _as_envelope(
                "ack",
                {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "default_scene_archive_door_presentation_evidence",
                    "idempotent": result.idempotent,
                },
            )
        ]

    if envelope.message_type == "embodied_resync_request":
        return [
            {
                "message_type": "ack",
                "payload": {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "embodied_resync",
                },
            },
            {
                "message_type": "embodied_resync_projection",
                "payload": {
                    "resume_allowed": False,
                    "reason": "authority_grant_required_after_resync",
                },
            },
        ]

    if envelope.message_type == "visual_fact_event":
        event = _admit_local_coordination_signal(
            VisualFactEvent(**envelope.payload), connection_context
        )
        _publish_debug_event(
            build_debug_event(
                producer_ts=event.producer_ts,
                domain="world",
                stage="l1_raw_fact_ingress",
                actor_id=event.actor_id,
                summary=summarize_raw_fact_event(event),
                detail=event.to_legacy_payload(),
            )
        )
        _publish_debug_event(
            build_debug_event(
                producer_ts=event.producer_ts,
                domain="character",
                stage="character_input_received",
                actor_id=event.actor_id,
                summary=summarize_character_input_from_fact(event),
                detail=event.to_legacy_payload(),
            )
        )
        messages = handle_visual_fact_event(
            event,
            envelope.message_type,
            _build_visual_fact_handler_context(),
        )
        messages.extend(_character_agent_messages_from_fact_candidates(
            event, now_ts=connection_context.observed_at
        ))
        _publish_route_event(event, messages)
        return _finalize_outbound_messages(messages)

    if envelope.message_type == "raw_fact_event":
        raw_payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        provider_refs = _l1_provider_refs_from_payload(raw_payload)
        event = _admit_local_coordination_signal(
            RawFactEvent(**raw_payload), connection_context
        )
        if event.observer_evidence is not None:
            try:
                admission = _admit_ue_observer_event(event, connection_context)
            except ValueError as error:
                return [_as_error_ack(source_type=envelope.message_type,
                                      route="observer_admission", error=error)]
            if admission.get("replayed"):
                return [_as_envelope("observer_admission_result", admission)]
        _publish_debug_event(
            build_debug_event(
                producer_ts=event.producer_ts,
                domain="world",
                stage="l1_raw_fact_ingress",
                actor_id=event.source.actor_id or None,
                summary=summarize_raw_fact_event(event),
                detail=event.model_dump(),
            )
        )
        if event.source.actor_id != "":
            _publish_debug_event(
                build_debug_event(
                    producer_ts=event.producer_ts,
                    domain="character",
                    stage="character_input_received",
                    actor_id=event.source.actor_id,
                summary=summarize_character_input_from_fact(event),
                detail=event.model_dump(),
            )
        )
        is_observer_sample = event.observer_evidence is not None
        projected_facts = [] if is_observer_sample else _ingest_l1_world_fact_foundation(event)
        character_agent_messages = _character_agent_messages_from_fact_candidates(
            event, now_ts=connection_context.observed_at
        )
        messages = ([ _as_envelope("observer_admission_result", admission) ]
                    if is_observer_sample else route_raw_fact_event(
                        event,
                        source_type=envelope.message_type,
                        context=_build_visual_fact_handler_context(),
                    ))
        messages.extend(character_agent_messages)
        messages.extend(_messages_from_projected_l1_facts(
            projected_facts,
            provider_refs=provider_refs,
            now_ts=connection_context.observed_at,
        ))
        _publish_route_event(event, messages)
        return _finalize_outbound_messages(messages)

    if envelope.message_type == "environment_request":
        event = EnvironmentRequest(**envelope.payload)
        action_request = esm_service.build_environment_action_request(event)
        messages: list[dict[str, object]] = [
            {
                "message_type": "ack",
                "payload": {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "esm_service",
                },
            }
        ]
        _publish_debug_event(
            build_debug_event(
                producer_ts=event.producer_ts,
                domain="world",
                stage="world_interaction_requested",
                actor_id=None,
                summary="收到 environment_request，目标是 %s。" % ",".join(event.target_entity_refs.get("environment_ids", [])),
                detail=event.model_dump(),
            )
        )
        event_trace.record("environment_request")
        event_trace.record("action_request")
        messages.append(_as_action_request_envelope(action_request.model_dump()))
        resolution, environment_result = esm_service.resolve_environment_request(event)
        event_trace.record(resolution.result_type)
        messages.extend(_publish_world_result_authority_event(resolution, source_event=event))
        if environment_result is not None:
            l1_occupancy_service.apply_environment_result(environment_result)
            messages.extend(_messages_from_projected_l1_facts(
                _project_l1_facts_for_dirty_zones(environment_result.producer_ts),
                now_ts=connection_context.observed_at,
            ))
            transition_trigger_type = "environment_request.light_level_drop"
            transition_from_state = "stable"
            if event.requested_change_type == "thermal_level_rise":
                transition_trigger_type = "environment_request.thermal_level_rise"
            elif event.requested_change_type == "smoke_density_rise":
                transition_trigger_type = "environment_request.smoke_density_rise"
            elif event.requested_change_type == "noise_level_rise":
                transition_trigger_type = "environment_request.noise_level_rise"
            elif event.requested_change_type == "light_level_restore":
                transition_trigger_type = "environment_request.light_level_restore"
                transition_from_state = "alerted"
            transition = esm_service.emit_state_machine_transition(
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                entity_id="env_lamp",
                machine_id=environment_result.machine_id,
                from_state=transition_from_state,
                to_state=environment_result.current_state,
                trigger_type=transition_trigger_type,
                transition_reason="environment request accepted",
                producer_ts=environment_result.producer_ts,
                causation_id=event.causation_id,
                correlation_id=event.correlation_id,
            )
            event_trace.record(transition.event_type)
            event_trace.record(environment_result.result_type)
            messages.extend(_publish_state_machine_transition_authority_event(transition))
            messages.extend(_publish_world_result_authority_event(environment_result, source_event=event))
        return _finalize_outbound_messages(messages)

    if envelope.message_type == "character_actor_status":
        return [
            {
                "message_type": "ack",
                "payload": {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": "character_actor_runtime_status",
                },
            }
        ]

    if envelope.message_type == "character_agent_execution":
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        if connection_context.connection_ref != "direct_handler":
            binding = connection_context.binding
            if binding is None:
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="character_agent_execution_session",
                    error=ValueError("execution_session_required"),
                )]
            current_binding = websocket_session_auth_service.resolve_binding(binding.session_ref)
            if (current_binding != binding
                    or (binding.lease_expires_at and binding.lease_expires_at <= connection_context.observed_at)):
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="character_agent_execution_session",
                    error=ValueError("execution_session_stale"),
                )]
            actor_ref = payload.get("actor_ref")
            if not isinstance(actor_ref, str) or not actor_ref:
                actor_id = str(payload.get("actor_id", "") or "")
                actor_ref = actor_id if actor_id.startswith("character:") else f"character:{actor_id}"
            if actor_ref not in binding.allowed_actor_refs:
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="character_agent_execution_session",
                    error=ValueError("execution_actor_scope_denied"),
                )]
        legacy_bundle = payload.get("action_request_bundle")
        is_legacy_bundle = (
            "turn_id" not in payload
            and isinstance(legacy_bundle, dict)
            and isinstance(legacy_bundle.get("requested_actions"), list)
        )
        if is_legacy_bundle:
            producer_ts = int(payload.get("producer_ts", 0) or 0)
            actor_id = str(payload.get("actor_id", "") or "")
            requested_actions = [
                action for action in legacy_bundle["requested_actions"]
                if isinstance(action, dict)
            ]
            if not requested_actions:
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="character_agent_execution_legacy",
                    error=ValueError("legacy action_request_bundle has no requested actions"),
                )]
            if any(
                str(action.get("request_type", "") or "") == "share_info"
                for action in requested_actions
            ):
                return [_speech_rejection_ack(
                    UtteranceRejected("source_evidence_unavailable"),
                    source_type=envelope.message_type,
                )]
            if any(
                str(action.get("request_type", "") or "") in {
                    "speak_public", "speak_private", "withhold",
                }
                for action in requested_actions
            ):
                return [_speech_rejection_ack(
                    UtteranceRejected("speech_lease_required"),
                    source_type=envelope.message_type,
                )]
            execution_contract = SimpleNamespace(
                actor_id=actor_id,
                producer_ts=producer_ts,
                turn_id="",
                idempotency_key=f"legacy:{producer_ts}:{actor_id}",
                causation_id=f"legacy:{producer_ts}:{actor_id}",
                correlation_id=f"legacy:{producer_ts}:{actor_id}",
                expected_revision_vector={"legacy": 0},
                expected_memory_revision_vector={},
                expected_snapshot_revision=0,
            )
            execution_payload = payload
            if any(
                str(action.get("request_type", "") or "") in {
                    "approach", "follow_target", "seek_private_distance", "withdraw", "break_contact",
                }
                for action in requested_actions
            ):
                return [_as_envelope("ack", {
                    "accepted": False,
                    "source_type": envelope.message_type,
                    "route": "social_spatial_owner",
                    "error_code": "legacy_social_spatial_source_unavailable",
                })]
        else:
            try:
                execution_contract = CharacterExecutionContract.model_validate(payload)
            except ValidationError as error:
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="character_agent_execution_contract",
                    error=error,
                )]
            try:
                character_agent_runtime.verify_recorded_execution_contract(execution_contract)
            except ValueError as error:
                return [_as_error_ack(
                    source_type=envelope.message_type,
                    route="character_agent_execution_source",
                    error=error,
                )]
            actor_id = execution_contract.actor_id
            requested_actions = [_semantic_action_from_execution_contract(execution_contract)]
            if requested_actions[0].get("rejection_reason_code"):
                return [_as_envelope("ack", {
                    "accepted": False, "source_type": envelope.message_type,
                    "route": "character_service",
                    "error_code": requested_actions[0]["rejection_reason_code"],
                })]
            execution_payload = execution_contract.model_dump()
            if str(requested_actions[0].get("request_type", "")) == "interact":
                try:
                    event, request, result, receipt = character_object_execution.execute(execution_contract)
                except ValueError as error:
                    return [_as_error_ack(source_type=envelope.message_type,
                        route="character_object_execution", error=error)]
                messages = [_as_envelope("ack", {
                    "accepted": receipt is not None and receipt.committed,
                    "source_type": envelope.message_type, "route": "character_object_execution",
                    "owner_receipt": receipt.model_dump(mode="json") if receipt is not None else None,
                }), _as_envelope("action_request", request.model_dump(mode="json"))]
                messages.extend(_publish_world_result_authority_event(result, source_event=event))
                return _finalize_outbound_messages(messages)
            if any(
                str(action.get("request_type", "") or "") in {
                    "approach", "follow_target", "seek_private_distance", "withdraw", "break_contact",
                }
                for action in requested_actions
                if isinstance(action, dict)
            ):
                action = next(action for action in requested_actions if isinstance(action, dict))
                if social_spatial_owner is not None:
                    action_profile = str(action.get("request_type", "") or "")
                    target_actor_id = str(action.get("target_actor_id", "") or "")
                    expected_targets = execution_contract.expected_observation.get("target_refs", ())
                    if expected_targets:
                        if not isinstance(expected_targets, (list, tuple)):
                            return [_as_envelope("ack", {
                                "accepted": False, "source_type": envelope.message_type,
                                "route": "social_spatial_owner", "error_code": "target_contract_invalid",
                            })]
                        normalized_expected = tuple(
                            str(item) if str(item).startswith("character:") else f"character:{item}"
                            for item in expected_targets
                        )
                        normalized_contract = tuple(
                            str(item) if str(item).startswith("character:") else f"character:{item}"
                            for item in execution_contract.target_refs
                            if str(item).startswith(("character:", "char_"))
                        )
                        if normalized_expected != normalized_contract or len(normalized_expected) != 1:
                            return [_as_envelope("ack", {
                                "accepted": False, "source_type": envelope.message_type,
                                "route": "social_spatial_owner", "error_code": "target_contract_mismatch",
                            })]
                        if normalized_expected[0] != (target_actor_id if target_actor_id.startswith("character:") else f"character:{target_actor_id}"):
                            return [_as_envelope("ack", {
                                "accepted": False, "source_type": envelope.message_type,
                                "route": "social_spatial_owner", "error_code": "target_contract_mismatch",
                            })]
                    target_lookup = target_actor_id.removeprefix("character:")
                    prior = social_spatial_owner.store.get_by_idempotency(
                        SOCIAL_SPATIAL_PRINCIPAL, execution_contract.idempotency_key,
                    )
                    if prior is None and (not target_lookup or target_lookup == actor_id
                            or not character_agent_runtime.supports_actor(target_lookup)):
                        return [_as_envelope("ack", {
                            "accepted": False, "source_type": envelope.message_type,
                            "route": "social_spatial_owner", "error_code": "target_unavailable",
                        })]
                    snapshot = character_agent_runtime.get_private_snapshot(actor_id)
                    target_ref = target_actor_id if target_actor_id.startswith("character:") else f"character:{target_actor_id}"
                    admission_digest = execution_contract.expected_observation.get("target_admission_digest")
                    descriptors = (character_object_execution.project_character_targets(snapshot)
                        if prior is None and snapshot is not None and character_object_execution is not None else [])
                    admitted_descriptor = next((descriptor for descriptor in descriptors
                        if descriptor.get("target_ref") in {target_ref, target_lookup}
                        and descriptor.get("owner_route") == "social_spatial_owner"
                        and action_profile in descriptor.get("supported_intents", ())
                        and descriptor.get("affordance_result", {}).get("status") == "available"
                        and descriptor.get("target_admission_digest") == admission_digest
                        and admission_digest
                        and descriptor.get("target_ref") in snapshot.visible_target_refs), None) \
                        if snapshot is not None else None
                    admitted = admitted_descriptor is not None
                    if prior is None and not admitted:
                        return [_as_envelope("ack", {
                            "accepted": False, "source_type": envelope.message_type,
                            "route": "social_spatial_owner", "error_code": "target_unavailable",
                        })]
                    replay_source_set = None
                    replay_source_context = None
                    if prior is not None:
                        try:
                            prior_event = social_spatial_owner.store.get_event(prior.committed_event_ids[0])
                            replay_source_set = prior_event.payload.get("source_read_set")
                            replay_source_context = prior_event.payload.get("source_context")
                        except (IndexError, KeyError, TypeError):
                            pass
                    receipt = social_spatial_owner.submit(
                        actor_ref=execution_contract.actor_id,
                        target_ref=(target_actor_id if target_actor_id.startswith("character:")
                                    else f"character:{target_actor_id}"),
                        action_profile=action_profile,
                        request_ref=f"{execution_contract.idempotency_key}:0",
                        turn_id=execution_contract.turn_id,
                        idempotency_key=execution_contract.idempotency_key,
                        causation_id=execution_contract.causation_id,
                        correlation_id=execution_contract.correlation_id,
                        producer_ts=execution_contract.producer_ts,
                        expected_revision_vector=dict(execution_contract.expected_revision_vector),
                        expected_memory_revision_vector=dict(execution_contract.expected_memory_revision_vector),
                        expected_snapshot_revision=execution_contract.expected_snapshot_revision,
                        source_read_set=(dict(admitted_descriptor.get("target_revision_vector", {}))
                                         if admitted_descriptor is not None else replay_source_set),
                        source_context=(dict(admitted_descriptor.get("social_source_context", {}))
                                        if admitted_descriptor is not None else replay_source_context),
                    )
                    if receipt.committed:
                        event = social_spatial_owner.store.get_event(receipt.committed_event_ids[0])
                        result = _social_spatial_owner_result(event.payload)
                        character_agent_runtime.record_settlement_result(
                            actor_id=execution_contract.actor_id,
                            producer_ts=int(result["producer_ts"]), payload=result,
                        )
                        messages = [_as_envelope("ack", {
                            "accepted": True, "source_type": envelope.message_type,
                            "route": "social_spatial_owner",
                            "owner_receipt": receipt.model_dump(mode="json"),
                        }), _as_world_result_envelope(result)]
                        social_result = _as_social_spatial_runtime_result(result)
                        if social_result is not None:
                            messages.append(social_result)
                        return _finalize_outbound_messages(messages)
                    return [_as_envelope("ack", {
                        "accepted": False, "source_type": envelope.message_type,
                        "route": "social_spatial_owner",
                        "error_code": receipt.failure.error_code if receipt.failure else "owner_rejected",
                    })]
                # No registered owner: canonical contracts remain fail-closed.
                return [_as_envelope("ack", {
                    "accepted": False,
                    "source_type": envelope.message_type,
                    "route": "social_spatial_owner",
                    "error_code": "owner_unavailable",
                })]
        route_name = "esm_service"
        if str(requested_actions[0].get("request_type", "") or "") in {
            "speak_public", "speak_private", "share_info", "withhold"
        }:
            route_name = "character_service"
        messages: list[dict[str, object]] = [
            {
                "message_type": "ack",
                "payload": {
                    "accepted": True,
                    "source_type": envelope.message_type,
                    "route": route_name,
                },
            }
        ]
        action_requests = _as_character_agent_action_request_envelopes(
            execution_payload, producer_ts=execution_contract.producer_ts
        )
        messages.extend(action_requests)
        for action_index, action in enumerate(requested_actions):
            if not isinstance(action, dict):
                continue
            request_type = str(action.get("request_type", "") or "")
            if is_legacy_bundle:
                execution_contract.producer_ts = len(
                    character_agent_runtime.get_session_timeline(actor_id)
                ) + action_index
                execution_contract.idempotency_key = (
                    f"legacy:{execution_contract.producer_ts}:{actor_id}:{action_index}:{request_type}:"
                    f"{str(action.get('target_actor_id', '') or action.get('target_object_id', '') or '')}"
                )
                execution_contract.causation_id = execution_contract.idempotency_key
                execution_contract.correlation_id = execution_contract.idempotency_key
            if str(action.get("request_type", "") or "") in {"speak_public", "speak_private", "share_info", "withhold"}:
                try:
                    response = _handle_character_agent_speech_action(
                        actor_id=actor_id,
                        action=action,
                        producer_ts=execution_contract.producer_ts,
                        execution_contract=None if is_legacy_bundle else execution_contract,
                        defer=defer_agent_speech,
                        audio=speech_audio,
                    )
                except UtteranceRejected as exc:
                    return [_speech_rejection_ack(exc, source_type=envelope.message_type)]
                if isinstance(response, _PreparedAgentSpeech):
                    return response
                messages.append(
                    {
                        "message_type": "dialogue_response",
                        "payload": response.model_dump(),
                    }
                )
                continue
            if is_legacy_bundle:
                character_agent_runtime.record_execution_request(
                    actor_id=actor_id,
                    producer_ts=execution_contract.producer_ts,
                    payload=action,
                )
            if request_type == "approach":
                world_result = _actor_target_action_settlement(
                    request_type=request_type,
                    target_actor_id=str(action.get("target_actor_id", "") or ""),
                    execution_contract=execution_contract,
                )
                character_agent_runtime.record_settlement_result(
                    actor_id=actor_id,
                    producer_ts=int(world_result["producer_ts"]),
                    payload=world_result,
                )
                messages.append(_as_world_result_envelope(world_result))
                var_social_spatial_result = _as_social_spatial_runtime_result(world_result)
                if var_social_spatial_result is not None:
                    messages.append(var_social_spatial_result)
                continue
            if request_type == "follow_target":
                world_result = _actor_target_action_settlement(
                    request_type=request_type,
                    target_actor_id=str(action.get("target_actor_id", "") or ""),
                    execution_contract=execution_contract,
                )
                character_agent_runtime.record_settlement_result(
                    actor_id=actor_id,
                    producer_ts=int(world_result["producer_ts"]),
                    payload=world_result,
                )
                messages.append(_as_world_result_envelope(world_result))
                var_social_spatial_result = _as_social_spatial_runtime_result(world_result)
                if var_social_spatial_result is not None:
                    messages.append(var_social_spatial_result)
                continue
            if request_type == "seek_private_distance":
                world_result = _actor_target_action_settlement(
                    request_type=request_type,
                    target_actor_id=str(action.get("target_actor_id", "") or ""),
                    execution_contract=execution_contract,
                )
                character_agent_runtime.record_settlement_result(
                    actor_id=actor_id,
                    producer_ts=int(world_result["producer_ts"]),
                    payload=world_result,
                )
                messages.append(_as_world_result_envelope(world_result))
                var_social_spatial_result = _as_social_spatial_runtime_result(world_result)
                if var_social_spatial_result is not None:
                    messages.append(var_social_spatial_result)
                continue
            if request_type == "withdraw":
                world_result = _actor_target_action_settlement(
                    request_type=request_type,
                    target_actor_id=str(action.get("target_actor_id", "") or ""),
                    execution_contract=execution_contract,
                )
                character_agent_runtime.record_settlement_result(
                    actor_id=actor_id,
                    producer_ts=int(world_result["producer_ts"]),
                    payload=world_result,
                )
                messages.append(_as_world_result_envelope(world_result))
                var_social_spatial_result = _as_social_spatial_runtime_result(world_result)
                if var_social_spatial_result is not None:
                    messages.append(var_social_spatial_result)
                continue
            if request_type == "break_contact":
                world_result = _actor_target_action_settlement(
                    request_type=request_type,
                    target_actor_id=str(action.get("target_actor_id", "") or ""),
                    execution_contract=execution_contract,
                )
                character_agent_runtime.record_settlement_result(
                    actor_id=actor_id,
                    producer_ts=int(world_result["producer_ts"]),
                    payload=world_result,
                )
                messages.append(_as_world_result_envelope(world_result))
                var_social_spatial_result = _as_social_spatial_runtime_result(world_result)
                if var_social_spatial_result is not None:
                    messages.append(var_social_spatial_result)
                continue
            if request_type != "interact":
                continue
            action_request = ActionRequest.model_validate(action_requests[0]["payload"])
            interact_event = InteractIntent(
                player_id="character_agent",
                room_id=action_request.room_id,
                scene_id=action_request.scene_id,
                zone_id=action_request.zone_id,
                actor_id=str(action.get("actor_id", "") or actor_id),
                intent_type="interact_intent",
                producer_ts=action_request.producer_ts,
                target_object_id=str(action.get("target_object_id", "") or ""),
                interaction_type=str(action.get("interaction_type", "inspect") or "inspect"),
            )
            world_result = esm_service.resolve_interaction(
                interact_event,
                action_request=action_request,
            )
            character_agent_runtime.record_settlement_result(
                actor_id=interact_event.actor_id,
                producer_ts=int(world_result.producer_ts or 0),
                payload=world_result.model_dump(exclude_none=True),
            )
            messages.extend(_publish_world_result_authority_event(world_result, source_event=interact_event))
        return _finalize_outbound_messages(messages)

    if envelope.message_type == "character_supervision_authorization":
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        state = character_agent_runtime.apply_supervision_authorization(payload)
        return _finalize_outbound_messages(
            [
                {
                    "message_type": "ack",
                    "payload": {
                        "accepted": True,
                        "source_type": envelope.message_type,
                        "route": "character_supervision_runtime",
                    },
                },
                {
                    "message_type": "character_supervision_state",
                    "payload": state.model_dump(),
                },
            ]
        )

    if envelope.message_type == "character_supervision_clear":
        payload = envelope.payload if isinstance(envelope.payload, dict) else {}
        actor_id = str(payload.get("actor_id", "") or "")
        producer_ts = int(payload.get("producer_ts", 0) or 0)
        reason = str(payload.get("reason", "") or "external_supervision_clear")
        state = character_agent_runtime.clear_supervision_authorization(
            actor_id=actor_id,
            producer_ts=producer_ts,
            reason=reason,
        )
        return _finalize_outbound_messages(
            [
                {
                    "message_type": "ack",
                    "payload": {
                        "accepted": True,
                        "source_type": envelope.message_type,
                        "route": "character_supervision_runtime",
                    },
                },
                {
                    "message_type": "character_supervision_state",
                    "payload": state.model_dump(),
                },
            ]
        )

    if envelope.message_type != "player_input":
        return [
            {
                "message_type": "ack",
                "payload": {
                    "accepted": False,
                    "source_type": envelope.message_type,
                    "route": "unknown",
                },
            }
        ]

    event = _parse_player_input(envelope.payload)
    route = runtime.accept_player_input(event)
    if (route["route"] == "esm_service" and isinstance(event, InteractIntent)
            and event.target_object_id in {"obj_plaque", "obj_worktable"}):
        rejected = [{"message_type": "ack", "payload": {
            "accepted": False, "source_type": envelope.message_type,
            "route": "esm_service", "request_id": event.request_id,
            "error_code": "object_interaction_source_unavailable",
        }}]
        binding = embodied_controller_auth_service.resolve_controller_binding(
            actor_id=event.actor_id, connection_ref=connection_context.connection_ref)
        scopes = [scope for scope in settings.embodied_spatial_scopes
                  if (scope.actor_id, scope.room_id, scope.scene_id, scope.zone_id)
                  == (event.actor_id, event.room_id, event.scene_id, event.zone_id)]
        if (not binding.accepted or binding.binding is None or len(scopes) != 1
                or not event.request_id or event.execution_contract_ref or event.turn_id
                or (event.target_object_id, event.interaction_type) not in {
                    ("obj_plaque", "inspect"), ("obj_worktable", "use"),
                    ("obj_worktable", "finish_use")}):
            return rejected
        scope = scopes[0]
        identity = hashlib.sha256(json.dumps(
            [binding.binding.binding_id, event.request_id], separators=(",", ":")
        ).encode()).hexdigest()
        canonical = event.model_copy(update={"turn_id": f"player-object:{identity}",
                                             "execution_contract_ref": f"player-object:{identity}"})
        request = esm_service.build_action_request(canonical)
        try:
            prior = esm_service.find_object_settlement(canonical, action_request=request)
            policy = esm_service.interaction_policy_for(
                canonical.target_object_id, canonical.interaction_type, room_id=canonical.room_id,
                scene_id=canonical.scene_id, zone_id=canonical.zone_id, actor_id=canonical.actor_id)
            if prior is None:
                evidence = embodied_spatial_source.read(
                    actor_id=scope.actor_id, room_id=scope.room_id, scene_id=scope.scene_id,
                    scene_instance_id=scope.scene_instance_id, zone_id=scope.zone_id,
                    scene_revision=scope.scene_revision, connection_ref=connection_context.connection_ref)
                result, receipt = esm_service.settle_object_interaction(
                    canonical, action_request=request, actor_position=evidence.position,
                    read_stream_revisions=evidence.read_stream_revisions)
            else:
                result, receipt = prior
        except (ValueError, KeyError):
            return rejected
        messages = [{"message_type": "ack", "payload": {
            "accepted": True, "source_type": envelope.message_type, "route": "esm_service",
            "request_id": event.request_id,
        }}, _as_world_result_envelope(result.model_dump(mode="json"))]
        if receipt is not None and receipt.committed and policy is not None:
            stream = next(iter(receipt.resulting_stream_revisions))
            head = gameplay_event_store.get_stream_head(stream)
            latest = gameplay_event_store.read_stream(stream, from_revision=head, limit=1)[0]
            current = str(latest.payload["current_state"])
            projected = l1_occupancy_service.snapshot().object_states.get(canonical.target_object_id)
            if projected is None or projected.state != current or projected.zone_id != canonical.zone_id:
                l1_occupancy_service.apply_object_state_update(
                    object_id=canonical.target_object_id, zone_id=canonical.zone_id, state=current,
                    affordances=[str(value) for value in policy["affordances"]],
                    occludes=bool(policy["occludes"]),
                    producer_ts=int(latest.payload["result"]["producer_ts"]), source_ref=latest.event_id)
        if prior is None and receipt is not None and receipt.committed and policy is not None:
            state = esm_service.emit_object_state_result(
                room_id=canonical.room_id, scene_id=canonical.scene_id, zone_id=canonical.zone_id,
                actor_id=canonical.actor_id, target_object_id=canonical.target_object_id,
                previous_state=str(policy["previous_state"]), current_state=str(policy["current_state"]),
                machine_id=str(policy["machine_id"]), producer_ts=result.producer_ts + 1,
                request_ref=result.request_ref, causation_id=result.causation_id,
                correlation_id=result.correlation_id, settlement_id=receipt.transaction_id)
            messages.append(_as_world_result_envelope(state.model_dump(mode="json")))
        return _finalize_outbound_messages(messages)
    activated_dialogue_response: DialogueResponse | None = None
    if isinstance(event, DialogueSubmit) and route["route"] == "character_service":
        def run_dialogue_cognition() -> None:
            nonlocal activated_dialogue_response
            activated_dialogue_response = _handle_player_dialogue_submit(event)

        try:
            activation_receipt = _activate_character_for_player_input(
                event, cognition_callback=run_dialogue_cognition
            )
        except UtteranceRejected as exc:
            return [_speech_rejection_ack(exc, source_type=envelope.message_type,
                                          request_id=event.request_id or "")]
        except Exception as exc:
            return _activation_requeue_messages(
                event, None, reason=f"activation_failed:{type(exc).__name__}"
            )
        if activation_receipt is None or not activation_receipt.committed:
            return _activation_requeue_messages(event, activation_receipt)
    elif isinstance(event, (FocusTargetChange, InteractIntent)):
        _activate_character_for_player_input(event)
    messages: list[dict[str, object]] = [
        {
            "message_type": "ack",
            "payload": {
                "accepted": route["accepted"],
                "source_type": envelope.message_type,
                "route": route["route"],
                "request_id": event.request_id,
                "intent_type": event.intent_type,
                "producer_ts": event.producer_ts,
            },
        }
    ]
    _publish_debug_event(
        build_debug_event(
            producer_ts=event.producer_ts,
            domain="backend",
            stage="player_input_routed",
            actor_id=getattr(event, "actor_id", None),
            summary="后端接受了玩家输入，并路由到 %s。" % route["route"],
            detail={"intent_type": event.intent_type, "route": route["route"]},
        )
    )

    event_trace.record(event.intent_type)

    if route["route"] == "character_service" and isinstance(event, DialogueSubmit):
        _publish_debug_event(
            build_debug_event(
                producer_ts=event.producer_ts,
                domain="character",
                stage="character_input_received",
                actor_id=event.target_actor_id,
                summary=summarize_character_input(event.target_actor_id, "收到玩家对话输入"),
                detail=event.model_dump(),
            )
        )
        response = activated_dialogue_response or _handle_player_dialogue_submit(event)
        event_trace.record(response.output_type)
        messages.append(_as_envelope("dialogue_response", response.model_dump()))
        return _finalize_outbound_messages(messages)

    if route["route"] == "local_motion" and isinstance(event, MoveIntent):
        _publish_debug_event(
            build_debug_event(
                producer_ts=event.producer_ts,
                domain="character",
                stage="character_input_received",
                actor_id=event.actor_id,
                summary=summarize_character_input(event.actor_id, "收到移动输入"),
                detail=event.model_dump(),
            )
        )
        messages.extend(_ensure_runtime_snapshot_messages(event))
        return _finalize_outbound_messages(messages)

    if route["route"] == "character_service" and isinstance(event, FocusTargetChange):
        _publish_debug_event(
            build_debug_event(
                producer_ts=event.producer_ts,
                domain="character",
                stage="character_input_received",
                actor_id=event.actor_id,
                summary=summarize_character_input(event.actor_id, "收到焦点切换输入"),
                detail=event.model_dump(),
            )
        )
        state = focus_state.update_focus(event)
        conversation_relation_service.apply_focus_state(
            actor_id=event.actor_id,
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            target_actor_id=event.target_actor_id or "",
            target_object_id=event.target_object_id or "",
            producer_ts=event.producer_ts,
        )
        summary = character_service.handle_focus_target_change(event)
        event_trace.record("focus_target_change")
        event_trace.record(summary["summary"])
        messages.append(_as_envelope("focus_state", state))
        messages.extend(_ensure_runtime_snapshot_messages(event))

        focus_delta = _project_runtime_delta(event.actor_id, event.producer_ts)
        if focus_delta is not None:
            messages.append(focus_delta)

        candidate = conversation_relation_service.build_candidate_event(
            actor_id=event.actor_id,
            causation_id=f"focus:{event.producer_ts}",
            correlation_id=f"focus:{event.producer_ts}",
        )
        messages.extend(_candidate_messages(candidate))
        _publish_debug_event(
            build_debug_event(
                producer_ts=event.producer_ts,
                domain="character",
                stage="character_interpretation_updated",
                actor_id=event.actor_id,
                summary=summarize_character_interpretation(event.actor_id, {"current_focus_target": event.target_actor_id or event.target_object_id or "", "current_attention_source": "focus_state"}),
                detail=state,
            )
        )
        return _finalize_outbound_messages(messages)

    if route["route"] == "default_scene_pickup_authority" and isinstance(event, PickupIntent):
        return _finalize_outbound_messages(_handle_default_scene_pickup(event))
    if route["route"] == "default_scene_inventory_authority" and isinstance(event, StowIntent):
        return _finalize_outbound_messages(_handle_default_scene_stow(event))
    if route["route"] == "default_scene_inventory_authority" and isinstance(event, RetrieveIntent):
        return _finalize_outbound_messages(_handle_default_scene_retrieve(event))

    if route["route"] == "esm_service" and isinstance(event, InteractIntent):
        action_request = esm_service.build_action_request(event)
        _publish_debug_event(
            build_debug_event(
                producer_ts=event.producer_ts,
                domain="world",
                stage="world_interaction_requested",
                actor_id=event.actor_id,
                summary="玩家请求与 %s 交互。" % event.target_object_id,
                detail=event.model_dump(),
            )
        )
        event_trace.record("action_request")
        messages.append(_as_action_request_envelope(action_request.model_dump()))
        actor_position = runtime.get_actor_position(event.actor_id)
        if event.target_object_id == "obj_archive_door" and event.interaction_type in {"open", "close"}:
            preflight = default_scene_archive_door_embodied_service.preflight(
                event=event,
                action_request=action_request,
                turn_correlation=TurnExecutionCorrelation.from_payload(event.model_dump()),
                actor_position=actor_position,
                connection_ref=connection_context.connection_ref,
                now=event.producer_ts,
            )
            if preflight.constraint is not None:
                messages.extend(_publish_world_result_authority_event(preflight.constraint, source_event=event))
                messages.append(_as_world_result_envelope(preflight.constraint.model_dump(mode="json")))
            elif preflight.embodied_action_request is not None:
                messages.append(_as_envelope("embodied_action_request", preflight.embodied_action_request))
            return _finalize_outbound_messages(messages)
        interaction_policy = esm_service.interaction_policy_for(
            event.target_object_id,
            event.interaction_type,
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            actor_id=event.actor_id,
        )
        if interaction_policy is None:
            world_result = esm_service.reject_unsupported_interaction(event)
        elif not bool(interaction_policy.get("state_match", True)):
            world_result = esm_service.reject_interaction_state(
                event,
                expected_state=str(interaction_policy["previous_state"]),
                actual_state=esm_service.interaction_state_for(
                    room_id=event.room_id,
                    scene_id=event.scene_id,
                    zone_id=event.zone_id,
                    target_object_id=event.target_object_id,
                ),
            )
        elif not bool(interaction_policy.get("owner_match", True)):
            world_result = esm_service.reject_interaction_owner(
                event,
                expected_owner=event.actor_id,
                actual_owner=esm_service.interaction_owner_for(
                    room_id=event.room_id,
                    scene_id=event.scene_id,
                    zone_id=event.zone_id,
                    target_object_id=event.target_object_id,
                ),
            )
        else:
            world_result = esm_service.resolve_interaction(event, actor_position=actor_position)
        print(
            "phase0_failed_interaction_diag actor_id=%s target_object_id=%s actor_position=%s result_type=%s"
            % (
                event.actor_id,
                event.target_object_id,
                actor_position,
                world_result.result_type,
            )
        )
        event_trace.record(world_result.result_type)

        if world_result.result_type == "action_resolution_result":
            if interaction_policy is None:
                raise RuntimeError("accepted interaction must have a registered ESM policy")
            previous_object_state = str(interaction_policy["previous_state"])
            current_object_state = str(interaction_policy["current_state"])
            object_affordances = [str(value) for value in interaction_policy["affordances"]]
            messages.extend(_publish_world_result_authority_event(world_result, source_event=event))
            _publish_debug_event(
                build_debug_event(
                    producer_ts=world_result.producer_ts,
                    domain="character",
                    stage="character_input_received",
                    actor_id=event.actor_id,
                    summary=summarize_character_input_from_world_result(event.actor_id, world_result.model_dump()),
                    detail=world_result.model_dump(exclude={"read_content", "read_source_ref"}),
                )
            )
            transition = esm_service.emit_state_machine_transition(
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                entity_id=event.target_object_id,
                machine_id=str(interaction_policy["machine_id"]),
                from_state=previous_object_state,
                to_state=current_object_state,
                trigger_type="interact.%s" % event.interaction_type,
                transition_reason="player interaction accepted by registered ESM policy",
                producer_ts=world_result.producer_ts + 1,
                causation_id=world_result.causation_id,
                correlation_id=world_result.correlation_id,
            )
            event_trace.record(transition.event_type)
            messages.extend(_publish_state_machine_transition_authority_event(transition))

            object_state_result = esm_service.emit_object_state_result(
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                actor_id=event.actor_id,
                target_object_id=event.target_object_id,
                previous_state=previous_object_state,
                current_state=current_object_state,
                machine_id=str(interaction_policy["machine_id"]),
                producer_ts=world_result.producer_ts + 2,
                request_ref=world_result.request_ref,
                causation_id=world_result.causation_id,
                correlation_id=world_result.correlation_id,
            )
            l1_occupancy_service.apply_object_state_update(
                object_id=object_state_result.target_object_id,
                zone_id=object_state_result.zone_id,
                state=object_state_result.current_state,
                affordances=object_affordances,
                occludes=bool(interaction_policy["occludes"]),
                producer_ts=object_state_result.producer_ts,
                source_ref=object_state_result.result_id,
            )
            event_trace.record(object_state_result.result_type)
            messages.extend(_publish_world_result_authority_event(object_state_result, source_event=event))
            esm_service.commit_interaction_state(
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                target_object_id=event.target_object_id,
                current_state=object_state_result.current_state,
                actor_id=event.actor_id,
                interaction_type=event.interaction_type,
            )

            body_state_result = esm_service.emit_body_state_result(
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                actor_id=event.actor_id,
                body_state_class=str(interaction_policy.get("body_state_class", "interaction_strain")),
                previous_state=str(interaction_policy.get("body_previous_state", "steady")),
                current_state=str(interaction_policy.get("body_current_state", "engaged")),
                producer_ts=world_result.producer_ts + 3,
                request_ref=world_result.request_ref,
                causation_id=world_result.causation_id,
                correlation_id=world_result.correlation_id,
            )
            event_trace.record(body_state_result.result_type)
            messages.extend(_publish_world_result_authority_event(body_state_result, source_event=event))
            self_body_perceived = SelfBodyPerceivedEvent(
                actor_id=event.actor_id,
                body_state_class=body_state_result.body_state_class,
                producer_ts=body_state_result.producer_ts,
                room_id=body_state_result.room_id,
                scene_id=body_state_result.scene_id,
                zone_id=body_state_result.zone_id,
                perceived_summary="%s is %s" % (body_state_result.body_state_class, body_state_result.current_state),
                source_body_result_id=body_state_result.result_id,
            )
            _ = character_perceived_input_service.apply_self_body_perceived_event(self_body_perceived)
            messages.append(_as_envelope("self_body_perceived_event", self_body_perceived.model_dump()))
            self_body_commands = _ingest_transport_cognition('ingest_self_body_perceived_event', self_body_perceived)
            messages.extend(_as_character_agent_execution_envelopes(self_body_commands))
            if os.environ.get("SIMING_HEAVENLY_AUTOTEST_SETUP") != "1":
                _schedule_background_cognition(self_body_perceived.actor_id, self_body_perceived.producer_ts)
            if event.actor_id != "char_c":
                messages.extend(
                    _as_character_agent_suggestion_envelopes(
                        character_agent_runtime.drain_suggestion_packets(event.actor_id)
                    )
                )

            if str(interaction_policy["environment_transition"]) == "alert_lamp":
                environment_result = esm_service.emit_environment_shift(
                    room_id=event.room_id,
                    scene_id=event.scene_id,
                    zone_id=event.zone_id,
                    actor_id=event.actor_id,
                    target_environment_id="env_lamp",
                    previous_state="stable",
                    current_state="alerted",
                    producer_ts=world_result.producer_ts + 4,
                    request_ref=world_result.request_ref,
                    causation_id=world_result.causation_id,
                    correlation_id=world_result.correlation_id,
                )
                l1_occupancy_service.apply_environment_result(environment_result)
                messages.extend(_messages_from_projected_l1_facts(
                    _project_l1_facts_for_dirty_zones(environment_result.producer_ts),
                    now_ts=connection_context.observed_at,
                ))
                event_trace.record(environment_result.result_type)
                messages.extend(_publish_world_result_authority_event(environment_result, source_event=event))

            conversation_relation_service.apply_world_result(
                actor_id=event.actor_id,
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                target_object_id=event.target_object_id,
                result_type=world_result.result_type,
                producer_ts=event.producer_ts,
            )
            messages.extend(_ensure_runtime_snapshot_messages(event))
            projection_delta = _project_runtime_delta(event.actor_id, event.producer_ts)
            if projection_delta is not None:
                messages.append(projection_delta)
            candidate = conversation_relation_service.build_candidate_event(
                actor_id=event.actor_id,
                causation_id=f"world:{event.producer_ts}",
                correlation_id=f"world:{event.producer_ts}",
            )
            messages.extend(_candidate_messages(candidate))
        else:
            messages.extend(_publish_world_result_authority_event(world_result, source_event=event))
            _publish_debug_event(
                build_debug_event(
                    producer_ts=world_result.producer_ts,
                    domain="character",
                    stage="character_input_received",
                    actor_id=event.actor_id,
                    summary=summarize_character_input_from_world_result(event.actor_id, world_result.model_dump()),
                    detail=world_result.model_dump(),
                )
            )
        return _finalize_outbound_messages(messages)

    return messages


def _websocket_session_bind_error(source_type: str, error_code: str) -> list[dict[str, object]]:
    return [
        {
            "message_type": "ack",
            "payload": {
                "accepted": False,
                "source_type": source_type,
                "route": "websocket_session_auth",
                "error_code": error_code,
            },
        }
    ]


def _select_gameplay_mirror_capability_profile(
    offer: GameplayMirrorCapabilityOffer | None,
) -> GameplayMirrorCapabilityProfile | None:
    """Intersect untrusted feature preferences with the fixed server policy."""

    if offer is None:
        return GameplayMirrorCapabilityProfile(
            protocol_version=1,
            supports_snapshot=True,
            supports_delta=False,
            supports_receipt=False,
            projection_schema="gameplay_runtime_state.godot.v1",
        )
    if not offer.supports_snapshot or "gameplay_runtime_state.godot.v1" not in offer.projection_schemas:
        return None
    return GameplayMirrorCapabilityProfile(
        protocol_version=min(offer.protocol_version, 2),
        supports_snapshot=True,
        supports_delta=offer.protocol_version >= 2 and offer.supports_delta,
        supports_receipt=offer.supports_receipt,
        projection_schema="gameplay_runtime_state.godot.v1",
    )


def _websocket_session_renewal_error(source_type: str, error_code: str) -> list[dict[str, object]]:
    return [
        _as_envelope(
            "ack",
            {
                "accepted": False,
                "source_type": source_type,
                "route": "websocket_session_renewal",
                "error_code": error_code,
            },
        )
    ]


def _drop_mirror_transport_session(connection_context: WebSocketConnectionContext, session_ref: str) -> None:
    """Remove only disposable delivery state; committed gameplay data is intentionally untouched."""

    route = _mirror_transport_routes.get(session_ref)
    if route is not None and route[0] != connection_context.connection_ref:
        return
    gameplay_mirror_session_access_service.drop_session(session_ref=session_ref)
    government_drought_advisory_presentation_service.drop_session(session_ref=session_ref)
    if runtime_execution is None:
        gameplay_mirror_connection_registry.unregister(session_ref=session_ref, connection_ref=connection_context.connection_ref)
    elif route is not None:
        _mirror_transport_routes.pop(session_ref, None)
        route[1].close("session_replaced")


def _revoke_mirror_delivery_session(session_ref: str) -> None:
    if runtime_execution is None:
        connection_ref = gameplay_mirror_connection_registry.connection_ref_for(session_ref=session_ref)
    else:
        route = _mirror_transport_routes.get(session_ref)
        connection_ref = route[0] if route else None
    if connection_ref is None:
        gameplay_mirror_session_access_service.drop_session(session_ref=session_ref)
        government_drought_advisory_presentation_service.drop_session(session_ref=session_ref)
        return
    if not _revoke_websocket_session_for_transport(session_ref=session_ref, connection_ref=connection_ref,
            reason_code="mirror_delivery_unrecoverable", now=int(time())):
        # 已撤销/过期的 auth 也必须收掉该固定 token 的 disposable scope。
        _drop_mirror_transport_session(WebSocketConnectionContext(remote_host="", observed_at=int(time()),
            connection_ref=connection_ref), session_ref)


def revoke_websocket_session_for_transport(*, session_ref: str, connection_ref: str, reason_code: str, now: int) -> bool:
    def revoke():
        return _revoke_websocket_session_for_transport(session_ref=session_ref,
            connection_ref=connection_ref, reason_code=reason_code, now=now)
    if runtime_execution is None:
        return revoke()
    return runtime_execution.submit(revoke).result()


def _revoke_websocket_session_for_transport(
    *,
    session_ref: str,
    connection_ref: str,
    reason_code: str,
    now: int,
) -> bool:
    """Server-only lifecycle hook that cannot alter committed gameplay authority data."""

    route = _mirror_transport_routes.get(session_ref)
    if route is not None and route[0] != connection_ref:
        return False
    revoked = websocket_session_auth_service.revoke_session(
        session_ref,
        reason_code=reason_code,
        now=now,
    )
    if not revoked:
        return False
    if character_agent_runtime is not None:
        character_agent_runtime.invalidate_action_capability_snapshots(session_ref=session_ref)
    if _dialogue_coordinator is not None:
        _dialogue_coordinator.cancel_connection(connection_ref, reason="revoked")
    _cancel_transport_cognition(connection_ref)
    if route is not None:
        route[1].close(reason_code)
    _drop_mirror_transport_session(
        WebSocketConnectionContext(remote_host="", observed_at=now, connection_ref=connection_ref),
        session_ref,
    )
    _publish_debug_event(
        build_debug_event(
            producer_ts=now,
            domain="backend",
            stage="websocket_session_revoked",
            summary="WebSocket session transport revoked.",
            detail={"connection_ref": connection_ref, "session_ref": session_ref, "reason_code": reason_code},
        )
    )
    if runtime_execution is None:
        closer = websocket_transport_closers.get(connection_ref)
        if closer is not None:
            closer(reason_code)
    return True


def _gameplay_mirror_error(source_type: str, error_code: str) -> list[dict[str, object]]:
    return [
        _as_envelope(
            "ack",
            {
                "accepted": False,
                "source_type": source_type,
                "route": "gameplay_mirror",
                "error_code": error_code,
            },
        )
    ]


def _government_drought_advisory_presentation_error(
    source_type: str, error_code: str
) -> list[dict[str, object]]:
    return [
        _as_envelope(
            "ack",
            {
                "accepted": False,
                "source_type": source_type,
                "route": "government_drought_advisory_presentation",
                "error_code": error_code,
            },
        )
    ]


def _session_bound_by(
    messages: list[dict[str, object]],
    source_type: str,
    connection_context: WebSocketConnectionContext,
) -> bool:
    if source_type != "websocket_session_bind" or connection_context.binding is None:
        return False
    return any(
        message.get("message_type") == "ack"
        and isinstance(message.get("payload"), dict)
        and message["payload"].get("accepted") is True
        and message["payload"].get("route") == "websocket_session_auth"
        for message in messages
    )


def _error_code(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return f"invalid_payload:{exc.errors()[0]['type']}"
    return str(exc)


def _handle_embodied_interaction_session_probe(envelope: Envelope) -> list[dict[str, object]]:
    # This harness path accepts client-chosen participants and auto-accepts them;
    # it cannot establish participant disclosure or consent authority.
    return [
        _as_envelope(
            "ack",
            {
                "accepted": False,
                "source_type": "embodied_interaction_session_probe",
                "route": "embodied_interaction_session",
                "error_code": "session_access_unavailable",
            },
        ),
    ]


def _handle_unified_character_action_foundation_probe(envelope: Envelope) -> list[dict[str, object]]:
    global unified_character_action_settlement_service
    if "unified_character_action_settlement_service" not in globals():
        unified_character_action_settlement_service = EmbodiedAuthoritySettlementService(
            store=gameplay_event_store if "gameplay_event_store" in globals() else None
        )
    payload = envelope.payload if isinstance(envelope.payload, dict) else {}
    raw_attempt = payload.get("attempt", {})
    if not isinstance(raw_attempt, dict):
        return EmbodiedExecutionIngress.protocol_error(envelope.message_type, "attempt_required")
    try:
        attempt = ActionAttempt.model_validate(raw_attempt)
    except ValidationError as exc:
        return EmbodiedExecutionIngress.protocol_error(envelope.message_type, f"invalid_action_attempt:{exc.errors()[0]['type']}")
    result = unified_character_action_settlement_service.settle(attempt)
    return [
        _as_envelope(
            "unified_character_action_foundation_result",
            {
                "package_ids": [str(item) for item in payload.get("package_ids", [])] if isinstance(payload.get("package_ids", []), list) else [],
                "authority_result": result.to_payload(),
                "mode": "B",
                "body_stream_seen": False,
            },
        )
    ]


def _session_initiator_event(
    session_id: str,
    connection_context: WebSocketConnectionContext,
    *,
    now: int,
):
    presented = connection_context.binding
    if presented is None:
        return None
    current = websocket_session_auth_service.resolve_binding(presented.session_ref)
    if (current is None or current != presented or current.binding_state != "bound_active"
            or now >= current.lease_expires_at or not current.principal_ref):
        return None
    events = gameplay_event_store.read_stream(f"session:{session_id}")
    event = next((item for item in events
                  if item.event_type == "embodied.interaction_session.proposed"), None)
    if event is None or event.schema_version != 2:
        return None
    payload = event.payload
    initiator_ref = payload.get("initiator_ref")
    participants = payload.get("participant_refs")
    if (payload.get("session_id") != session_id or not isinstance(initiator_ref, str)
            or not initiator_ref or not isinstance(participants, list)
            or any(not isinstance(actor, str) or not actor for actor in participants)
            or not participants.count(initiator_ref) == 1):
        return None
    roles = set(participants).intersection(current.allowed_actor_refs)
    if roles != {initiator_ref}:
        return None
    return event


def _session_projection_denied() -> list[dict[str, object]]:
    return [_as_envelope("embodied_interaction_session_projection_denied", {
        "error_code": "session_access_unavailable",
    })]


def _handle_embodied_interaction_session_projection_pull(
    envelope: Envelope,
    connection_context: WebSocketConnectionContext,
) -> list[dict[str, object]]:
    payload = envelope.payload
    if (not isinstance(payload, dict) or set(payload) != {"session_id", "after_global_sequence"}
            or not isinstance(payload["session_id"], str) or not payload["session_id"]
            or type(payload["after_global_sequence"]) is not int
            or payload["after_global_sequence"] < 0):
        return _session_projection_denied()
    event = _session_initiator_event(
        payload["session_id"], connection_context, now=int(time()),
    )
    if event is None:
        return _session_projection_denied()
    if event.global_sequence <= payload["after_global_sequence"]:
        return []
    projection = _build_committed_session_event_projection(event.event_id)
    return [projection]


def _build_committed_session_event_projection(event_id: str) -> dict[str, object]:
    """Build the initiator proposal projection from one committed v2 event."""
    try:
        committed_event = gameplay_event_store.get_event(event_id)
    except KeyError as exc:
        raise ValueError("session_access_unavailable") from exc
    payload = committed_event.payload
    session_id = payload.get("session_id")
    if (committed_event.event_id != event_id
            or committed_event.schema_version != 2
            or committed_event.event_type != "embodied.interaction_session.proposed"
            or committed_event.stream_id != f"session:{session_id}"
            or committed_event.visibility_policy != "session_public_safe"
            or type(payload.get("known_time")) is not int
            or payload["known_time"] < 0
            or not isinstance(payload.get("participant_refs"), list)
            or not isinstance(payload.get("initiator_ref"), str)):
        raise ValueError("session_access_unavailable")
    state = payload.get("state")
    if not isinstance(state, str) or not state:
        raise ValueError("session_access_unavailable")
    safe_payload: dict[str, object] = {
        "session_id": session_id,
        "semantic_action": payload.get("semantic_action"),
        "state": state,
        "safe_phase": state,
        "initiator_ref": payload["initiator_ref"],
        "participant_refs": payload["participant_refs"],
        "known_time": payload["known_time"],
        "event_id": committed_event.event_id,
        "global_sequence": committed_event.global_sequence,
        "next_global_sequence": committed_event.global_sequence,
    }
    return _as_envelope("embodied_interaction_session_event", safe_payload)


def _handle_embodied_handoff_probe(envelope: Envelope) -> list[dict[str, object]]:
    # This probe accepts client-selected actors and synthesizes both terminal
    # observations. Keep the network path closed until those facts have trusted
    # command, participant and presentation evidence.
    return [
        _as_envelope(
            "ack",
            {
                "accepted": False,
                "source_type": "embodied_handoff_probe",
                "route": "embodied_handoff_authority",
                "error_code": "session_access_unavailable",
            },
        ),
    ]


def _embodied_handoff_event_envelope_from_authority_event(event: AuthorityEvent) -> dict[str, object] | None:
    if event.event_type != "embodied.handoff.settled":
        return None
    payload = dict(event.payload)
    committed_payload = payload.get("committed_payload", {})
    if not isinstance(committed_payload, dict):
        committed_payload = {}
    safe_payload: dict[str, object] = {
        "event_type": event.event_type,
        "transaction_id": str(payload.get("transaction_id", "") or ""),
        "event_id": str(payload.get("event_id", "") or event.event_id),
        "stream_id": str(payload.get("stream_id", "") or ""),
        "stream_revision": int(payload.get("stream_revision", 0) or 0),
        "global_sequence": int(payload.get("global_sequence", 0) or 0),
    }
    allowed_fields = {
        "session_id",
        "asset_ref",
        "from_actor_ref",
        "to_actor_ref",
        "custody_holder_ref",
        "owner_ref",
        "settlement_ref",
        "attachment_directive",
    }
    for field_name in allowed_fields:
        if field_name in payload:
            safe_payload[field_name] = payload[field_name]
        elif field_name in committed_payload:
            safe_payload[field_name] = committed_payload[field_name]
    return _as_envelope("embodied_handoff_event", safe_payload)


def _handle_embodied_grab_carry_place_probe(envelope: Envelope) -> list[dict[str, object]]:
    # This probe accepts client-selected actor and scene references and
    # synthesizes completion observations; it cannot authorize a live settlement.
    return [
        _as_envelope(
            "ack",
            {
                "accepted": False,
                "source_type": "embodied_grab_carry_place_probe",
                "route": "embodied_carry_place_authority",
                "error_code": "session_access_unavailable",
            },
        ),
    ]


def _handle_default_scene_pickup(event: PickupIntent) -> list[dict[str, object]]:
    """Settles a reviewed pickup without accepting client-controlled world refs."""

    resolution = default_scene_pickup_policy_service.resolve(
        target_object_id=event.target_object_id,
        interaction_type=event.interaction_type,
        actor_id=event.actor_id,
        room_id=event.room_id,
        scene_id=event.scene_id,
        zone_id=event.zone_id,
        actor_position=runtime.get_actor_position(event.actor_id),
    )
    if not resolution.accepted or resolution.policy is None:
        return _default_scene_pickup_rejection(event, resolution.error_code)

    policy = resolution.policy
    session_id = f"session:default-scene-pickup:{event.actor_id}:{event.target_object_id}:{event.producer_ts}"
    bus_start = authority_event_bus.cursor()
    started = embodied_carry_place_authority_service.start_carry_place(
        session_id=session_id,
        asset_ref=policy.asset_ref,
        actor_ref=resolution.actor_ref,
        source_holder_ref=policy.source_holder_ref,
        drop_target_ref=resolution.drop_target_ref,
        causation_id=f"cmd:{session_id}:start",
        correlation_id=f"corr:{session_id}",
    )
    if not started.accepted:
        return _default_scene_pickup_rejection(event, started.error_code)

    settled = embodied_carry_place_authority_service.settle_carry_place(
        session_id=session_id,
        asset_ref=policy.asset_ref,
        actor_ref=resolution.actor_ref,
        source_holder_ref=policy.source_holder_ref,
        drop_target_ref=resolution.drop_target_ref,
        participant_observations={
            resolution.actor_ref: f"digest:terminal:{session_id}:{resolution.actor_ref}",
            resolution.drop_target_ref: f"digest:terminal:{session_id}:{resolution.drop_target_ref}",
        },
        idempotency_key=f"default-scene-pickup:{session_id}:settle",
        payload_digest=f"digest:default-scene-pickup:{session_id}",
    )
    if not settled.accepted:
        return _default_scene_pickup_rejection(event, settled.error_code)

    carry_place_messages = [
        outbound
        for authority_event in authority_event_bus.list_events(after_cursor=bus_start)
        if (outbound := _embodied_carry_place_event_envelope_from_authority_event(authority_event)) is not None
    ]
    return [
        _as_envelope(
            "ack",
            {
                "accepted": True,
                "source_type": "player_input",
                "route": "default_scene_pickup_authority",
            },
        ),
        _as_envelope(
            "embodied_pickup_result",
            {
                "accepted": True,
                "target_object_id": event.target_object_id,
                "interaction_type": event.interaction_type,
                "policy_revision": policy.policy_revision,
                "possession_semantics": "custody_only",
            },
        ),
        *carry_place_messages,
    ]


def _default_scene_pickup_rejection(event: PickupIntent, error_code: str) -> list[dict[str, object]]:
    return [
        _as_envelope(
            "ack",
            {
                "accepted": False,
                "source_type": "player_input",
                "route": "default_scene_pickup_authority",
            },
        ),
        _as_envelope(
            "embodied_pickup_result",
            {
                "accepted": False,
                "target_object_id": event.target_object_id,
                "interaction_type": event.interaction_type,
                "constraint_type": "pickup_authority_constraint",
                "constraint_code": error_code or "pickup_rejected",
            },
        ),
    ]


def _handle_default_scene_stow(event: StowIntent) -> list[dict[str, object]]:
    resolution = default_scene_pickup_policy_service.resolve_stow(
        target_object_id=event.target_object_id,
        actor_id=event.actor_id,
        room_id=event.room_id,
        scene_id=event.scene_id,
        zone_id=event.zone_id,
    )
    if not resolution.accepted or resolution.policy is None:
        return _as_default_scene_stow_result(event, False, resolution.error_code)

    policy = resolution.policy
    destination_container_id = DefaultScenePickupPolicyService.inventory_destination_for(
        policy,
        event.actor_id,
    )
    if not destination_container_id:
        return _as_default_scene_stow_result(event, False, "inventory_destination_unavailable")
    command_id = f"stow:{event.actor_id}:{event.target_object_id}:{event.producer_ts}"
    result = embodied_custody_inventory_authority_service.stow_from_custody(
        command_id=command_id,
        actor_ref=resolution.actor_ref,
        asset_ref=policy.asset_ref,
        item_id=policy.asset_ref,
        definition_id=policy.inventory_definition_id,
        quantity=policy.inventory_quantity,
        source_holder_ref=resolution.drop_target_ref,
        destination_container_id=destination_container_id,
        idempotency_key=command_id,
        causation_id=f"stow:{event.producer_ts}",
        correlation_id=f"stow:{event.producer_ts}",
    )
    return _as_default_scene_stow_result(
        event,
        result.accepted,
        result.error_code,
        result.transaction_id,
    )


def _as_default_scene_stow_result(event: StowIntent, accepted: bool, error_code: str = "", transaction_id: str = "") -> list[dict[str, object]]:
    payload: dict[str, object] = {
        "accepted": accepted,
        "target_object_id": event.target_object_id,
        "constraint_code": error_code,
        "transaction_id": transaction_id,
        "possession_semantics": "inventory_location" if accepted else "",
    }
    if accepted:
        payload["presentation_directive"] = {
            "mode": "inventory_stowed_for_presentation",
            "authority_only": True,
        }
    return [
        _as_envelope(
            "ack",
            {
                "accepted": accepted,
                "source_type": "player_input",
                "route": "default_scene_inventory_authority",
                "request_id": event.request_id,
                "intent_type": event.intent_type,
                "producer_ts": event.producer_ts,
            },
        ),
        _as_envelope(
            "embodied_inventory_stow_result",
            payload,
        ),
    ]


def _handle_default_scene_retrieve(event: RetrieveIntent) -> list[dict[str, object]]:
    resolution = default_scene_pickup_policy_service.resolve_retrieve(
        target_object_id=event.target_object_id,
        actor_id=event.actor_id,
        room_id=event.room_id,
        scene_id=event.scene_id,
        zone_id=event.zone_id,
        actor_position=runtime.get_actor_position(event.actor_id),
    )
    if not resolution.accepted or resolution.policy is None:
        return _as_default_scene_retrieve_result(event, False, resolution.error_code)

    policy = resolution.policy
    command_id = f"retrieve:{event.actor_id}:{event.target_object_id}:{event.producer_ts}"
    result = embodied_custody_inventory_authority_service.retrieve_to_custody(
        command_id=command_id,
        actor_ref=resolution.actor_ref,
        asset_ref=policy.asset_ref,
        item_id=policy.item_id,
        source_container_id=resolution.source_container_id,
        destination_receiver_ref=resolution.destination_receiver_ref,
        expected_definition_id=policy.expected_definition_id,
        idempotency_key=command_id,
        causation_id=f"retrieve:{event.producer_ts}",
        correlation_id=f"retrieve:{event.producer_ts}",
    )
    return _as_default_scene_retrieve_result(
        event,
        result.accepted,
        result.error_code,
        result.transaction_id,
        policy.asset_ref,
    )


def _as_default_scene_retrieve_result(
    event: RetrieveIntent,
    accepted: bool,
    error_code: str = "",
    transaction_id: str = "",
    asset_ref: str = "",
) -> list[dict[str, object]]:
    payload: dict[str, object] = {
        "accepted": accepted,
        "target_object_id": event.target_object_id,
        "constraint_code": error_code,
        "transaction_id": transaction_id,
        "possession_semantics": "custody_only" if accepted else "",
        "asset_ref": asset_ref if accepted else "",
    }
    if accepted:
        payload["presentation_directive"] = {
            "mode": "inventory_retrieved_for_presentation",
            "authority_only": True,
        }
    return [
        _as_envelope(
            "ack",
            {
                "accepted": accepted,
                "source_type": "player_input",
                "route": "default_scene_inventory_authority",
                "request_id": event.request_id,
                "intent_type": event.intent_type,
                "producer_ts": event.producer_ts,
            },
        ),
        _as_envelope("embodied_inventory_retrieve_result", payload),
    ]


def _embodied_carry_place_event_envelope_from_authority_event(event: AuthorityEvent) -> dict[str, object] | None:
    if event.event_type != "embodied.place.settled":
        return None
    payload = dict(event.payload)
    committed_payload = payload.get("committed_payload", {})
    if not isinstance(committed_payload, dict):
        committed_payload = {}
    safe_payload: dict[str, object] = {
        "event_type": event.event_type,
        "transaction_id": str(payload.get("transaction_id", "") or ""),
        "event_id": str(payload.get("event_id", "") or event.event_id),
        "stream_id": str(payload.get("stream_id", "") or ""),
        "stream_revision": int(payload.get("stream_revision", 0) or 0),
        "global_sequence": int(payload.get("global_sequence", 0) or 0),
    }
    allowed_fields = {
        "session_id",
        "asset_ref",
        "actor_ref",
        "source_holder_ref",
        "drop_target_ref",
        "custody_holder_ref",
        "owner_ref",
        "settlement_ref",
        "placement_directive",
    }
    for field_name in allowed_fields:
        if field_name in payload:
            safe_payload[field_name] = payload[field_name]
        elif field_name in committed_payload:
            safe_payload[field_name] = committed_payload[field_name]
    return _as_envelope("embodied_carry_place_event", safe_payload)


def _parse_player_input(payload: dict) -> MoveIntent | DialogueSubmit | DialogueAudioSubmit | InteractIntent | PickupIntent | StowIntent | RetrieveIntent | FocusTargetChange:
    intent_type = payload.get("intent_type", "")
    if intent_type == "dialogue_audio_submit":
        return DialogueAudioSubmit(**payload)
    if intent_type == "dialogue_submit":
        return DialogueSubmit(**payload)
    if intent_type == "interact_intent":
        return InteractIntent(**payload)
    if intent_type == "pickup_intent":
        return PickupIntent(**payload)
    if intent_type == "stow_intent":
        return StowIntent(**payload)
    if intent_type == "retrieve_intent":
        return RetrieveIntent(**payload)
    if intent_type == "move_intent":
        return MoveIntent(**payload)
    if intent_type == "focus_target_change":
        return FocusTargetChange(**payload)
    raise ValueError(f"unsupported intent_type: {intent_type}")


def _audio_submit_to_dialogue(event: DialogueAudioSubmit):
    import base64
    import binascii

    if len(event.audio_base64) > ((settings.asr_max_audio_bytes + 2) // 3) * 4:
        raise ASRProviderError("audio_size_invalid")
    try:
        audio = base64.b64decode(event.audio_base64, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ASRProviderError("audio_format_invalid") from exc
    validate_audio(audio, event.audio_format, event.sample_rate_hz, settings)
    result = ASRService(settings).transcribe(audio=audio, audio_format=event.audio_format,
                                             sample_rate_hz=event.sample_rate_hz, language_hint=event.language_hint)
    if not isinstance(result.text, str) or not result.text.strip():
        raise ASRProviderError("provider_empty_transcript")
    fields = event.model_dump(exclude={"audio_base64", "audio_format", "sample_rate_hz", "language_hint"})
    fields.update(intent_type="dialogue_submit", content=result.text)
    return DialogueSubmit(**fields), result


def _begin_dialogue_activation(event: DialogueSubmit, deadline: float):
    actor_id, decision = _player_activation_decision(event)
    if decision is None:
        return None, None
    # Player dialogue has priority over a scheduled background lease.  End the
    # scheduled admission through its normal stale/release path before trying
    # the player activation; never reuse or bypass another owner's token.
    if decision.state == "active" and _character_cognition_driver is not None:
        _character_cognition_driver.preempt_actor(actor_id)
    return character_agent_runtime.begin_actor_activation(
        actor_id, decision, producer_ts=event.producer_ts, deadline_monotonic=deadline)


def _prepare_dialogue_cognition(event: DialogueSubmit, handle, on_finished):
    _publish_debug_event(build_debug_event(
        producer_ts=event.producer_ts, domain="character", stage="character_input_received",
        actor_id=event.target_actor_id, summary=summarize_character_input(event.target_actor_id, "收到玩家对话输入"),
        detail=event.model_dump(exclude={"content"}) if _speech_io_private_dialogue.get() else event.model_dump()))
    event_trace.record(event.intent_type)
    if not _is_agent_dialogue_target(event.target_actor_id):
        return CognitionAdvance("completed", result=[])
    perceived = _dialogue_submit_to_character_perceived_event(event)
    character_perceived_input_service.apply_character_perceived_event(perceived)
    if _dialogue_cascade_depth(perceived) >= settings.character_dialogue_cascade_limit:
        character_agent_runtime.record_character_perceived_event_without_cognition(perceived)
        return CognitionAdvance("completed", result=[])
    return character_agent_runtime.prepare_cognition_job(
        source_kind="ingest_character_perceived_event", payload=perceived,
        deadline_monotonic=handle.deadline_monotonic,
        activation_lock_ref=handle.lock_ref, activation_token=handle.token,
        activation_is_current=character_agent_runtime.activation_is_current,
        on_finished=on_finished, parallel_decision=True)


def _finish_dialogue_response(response: DialogueResponse):
    _record_completed_dialogue_response(response)
    event_trace.record(response.output_type)
    return [_as_envelope("dialogue_response", response.model_dump()), *_observatory_messages_from_outbound([])]


def _get_dialogue_coordinator() -> DialogueCoordinator:
    global _dialogue_coordinator
    if _dialogue_coordinator is None:
        _dialogue_coordinator = DialogueCoordinator(
            runtime=character_agent_runtime, character_service=character_service,
            auth=websocket_session_auth_service, begin_activation=_begin_dialogue_activation,
            prepare_cognition=_prepare_dialogue_cognition, speech_content=_first_speech_command_content,
            finish_response=_finish_dialogue_response, prepare_execution=_prepare_dialogue_execution)
    return _dialogue_coordinator


def _handle_player_dialogue_submit(event: DialogueSubmit) -> DialogueResponse:
    direct_content = _dialogue_direct_content(event)
    if direct_content:
        response = _direct_dialogue_response(event, direct_content)
    else:
        response = character_service.handle_dialogue(event)
    _record_completed_dialogue_response(response)
    return response


def _dialogue_direct_content_with_activation(event: DialogueSubmit) -> str:
    events = _stream_dialogue_with_activation(event, lambda: False)
    direct = next(
        (
            str(item.get("content", "") or "")
            for item in events
            if item.get("event") == "direct"
        ),
        "",
    )
    return direct


def _stream_dialogue_with_activation(
    event: DialogueSubmit,
    cancelled: Callable[[], bool],
    *,
    emit: Callable[[dict[str, object]], None] | None = None,
) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []

    def publish(item: dict[str, object]) -> None:
        if emit is None:
            events.append(item)
        else:
            emit(item)

    def run_cognition() -> None:
        direct_content = _dialogue_direct_content(event)
        if direct_content:
            publish({"event": "direct", "content": direct_content})
            return
        for stream_event in character_service.stream_dialogue(
            event, cancelled=cancelled
        ):
            if isinstance(stream_event, dict):
                publish(dict(stream_event))

    try:
        receipt = _activate_character_for_player_input(
            event, cognition_callback=run_cognition
        )
    except Exception as exc:
        publish(
            {
                "event": "activation_error",
                "reason": f"activation_failed:{type(exc).__name__}",
            }
        )
        return events
    publish(
        {
            "event": "activation_result",
            "committed": bool(receipt is not None and receipt.committed),
            "reason": (
                receipt.stop_reason
                if receipt is not None and receipt.stop_reason
                else "activation_not_owned"
            ),
        }
    )
    return events


def _dialogue_direct_content(event: DialogueSubmit) -> str:
    commands: list[CharacterGoalCommand] = []
    if _is_agent_dialogue_target(event.target_actor_id):
        perceived = _dialogue_submit_to_character_perceived_event(event)
        commands = _ingest_dialogue_perception(perceived)
    return _first_speech_command_content(commands)


def _direct_dialogue_response(event: DialogueSubmit, content: str) -> DialogueResponse:
    ensure_safe_utterance(content, actor_id=event.target_actor_id)
    audio = character_service.tts.synthesize(event.target_actor_id, content)
    return DialogueResponse(
        actor_id=event.target_actor_id,
        room_id=event.room_id,
        output_type="dialogue_response",
        causation_id=f"dialogue:{event.producer_ts}",
        producer_ts=event.producer_ts + 1,
        target_actor_id=event.actor_id,
        content=content,
        tone="neutral",
        tts_required=True,
        audio=audio,
        request_id=event.request_id,
    )


def _speech_rejection_ack(error: UtteranceRejected, *, source_type: str,
                          request_id: str = "") -> dict[str, object]:
    message = _as_error_ack(source_type=source_type, route="character_service",
                            error=error, request_id=request_id)
    message["payload"]["error_code"] = error.reason_code
    return message


def _record_completed_dialogue_response(response: DialogueResponse) -> None:
    if _is_agent_dialogue_target(response.actor_id):
        character_agent_runtime.record_dialogue_response(
            actor_id=response.actor_id,
            producer_ts=int(response.producer_ts or 0),
            payload=response.model_dump(),
        )


def _streamable_dialogue_submit(envelope: Envelope) -> DialogueSubmit | None:
    if envelope.message_type != "player_input":
        return None
    event = _parse_player_input(envelope.payload)
    return event if isinstance(event, DialogueSubmit) else None


def _next_dialogue_stream_event(stream) -> tuple[bool, dict[str, object] | None]:
    try:
        return True, next(stream)
    except StopIteration:
        return False, None


def _dialogue_stream_end(
    request_id: str,
    status: str,
    partial_chars: int,
    fallback_used: bool,
    reason: str = "",
) -> dict[str, object]:
    payload = {
        "request_id": request_id,
        "status": status,
        "partial_chars": partial_chars,
        "fallback_used": fallback_used,
    }
    if reason:
        payload["reason"] = reason
    return _as_envelope("dialogue_stream_end", payload)


def _handle_character_agent_speech_action(
    *,
    actor_id: str,
    action: dict[str, object],
    producer_ts: int,
    execution_contract: CharacterExecutionContract | None = None,
    defer: bool = False,
    audio: DialogueAudio | None = None,
) -> DialogueResponse | _PreparedAgentSpeech:
    request_type = str(action.get("request_type", "") or "")
    speaking_actor_id = str(action.get("actor_id", "") or actor_id)
    content = str(action.get("content", "") or "")
    target_actor_id = str(action.get("target_actor_id", "") or "")
    tone = str(action.get("tone", "") or "neutral")
    room_id = str(action.get("room_id", "") or "room_demo")
    ensure_safe_utterance(content, actor_id=speaking_actor_id, policy="template")
    response = DialogueResponse(
        actor_id=speaking_actor_id,
        room_id=room_id,
        output_type="dialogue_response",
        causation_id=(
            execution_contract.causation_id
            if execution_contract is not None
            else f"dialogue:{producer_ts}"
        ),
        correlation_id=(
            execution_contract.correlation_id
            if execution_contract is not None
            else f"dialogue:{producer_ts}"
        ),
        producer_ts=producer_ts + 1,
        target_actor_id=target_actor_id,
        content=content,
        tone=tone,
        tts_required=True,
        audio=None,
        request_id=(
            f"{execution_contract.idempotency_key}:0"
            if execution_contract is not None
            else None
        ),
        turn_id=execution_contract.turn_id if execution_contract is not None else "",
        idempotency_key=(
            execution_contract.idempotency_key if execution_contract is not None else ""
        ),
        expected_revision_vector=(
            dict(execution_contract.expected_revision_vector)
            if execution_contract is not None else {}
        ),
        expected_memory_revision_vector=(
            dict(execution_contract.expected_memory_revision_vector)
            if execution_contract is not None else {}
        ),
        expected_snapshot_revision=(
            execution_contract.expected_snapshot_revision
            if execution_contract is not None else 0
        ),
    )
    action_ref = response.request_id or (
        f"character_speech:{speaking_actor_id}:{producer_ts}:{request_type}:{target_actor_id}")
    delivery_plan = character_expression_delivery.prepare(
        response, intent=request_type,
        action_ref=action_ref,
        limit=settings.character_speech_receiver_limit,
    )
    if delivery_plan.replayed:
        return character_expression_delivery.get_replayed_response(response)

    speech_lease = execution_contract.speech_lease if execution_contract is not None else None
    if speech_lease is None:
        raise UtteranceRejected("speech_lease_required")
    if execution_contract is None or request_type != execution_contract.semantic_intent_id:
        raise UtteranceRejected("speech_lease_identity_mismatch")
    presentation = execution_contract.allowed_realization_hints.get("presentation", {})
    speech_state = presentation.get("speech_state", {}) if isinstance(presentation, Mapping) else {}
    expected_content = (
        str(speech_state.get("utterance_request", "") or "")
        if isinstance(speech_state, Mapping) else ""
    )
    if content != expected_content:
        raise UtteranceRejected("speech_content_contract_mismatch")
    audience_scope = "public" if request_type == "speak_public" else "target"
    lease_target_actor_id = None if audience_scope == "public" else target_actor_id.removeprefix("character:")

    def validate_speech_lease() -> None:
        if not speech_lease.permits(
            now_monotonic=monotonic(),
            actor_id=speaking_actor_id,
            target_actor_id=lease_target_actor_id,
            request_id=execution_contract.idempotency_key,
            audience_scope=audience_scope,
        ):
            raise UtteranceRejected("speech_lease_expired")
        if not character_agent_runtime.speech_lease_is_current(speech_lease):
            raise UtteranceRejected("speech_lease_activation_invalid")

    validate_speech_lease()
    if defer:
        job = PreparedDialogueJob(
            ticket_id=action_ref, token=action_ref, stage="tts", actor_id=speaking_actor_id,
            request_json=json.dumps({"actor_id": speaking_actor_id, "content": content}).encode(),
            speech_lease=speech_lease,
        )
        return _PreparedAgentSpeech(job, character_service.tts)
    if audio is None:
        audio = character_service.tts.synthesize(speaking_actor_id, content)
        validate_speech_lease()
    response = response.model_copy(update={"audio": audio})
    character_agent_runtime.record_dialogue_response(
        actor_id=response.actor_id,
        producer_ts=int(response.producer_ts or 0),
        payload={**response.model_dump(),
                 "expression_delivery_plan": delivery_plan.as_record()},
        )
    return response


def _is_agent_dialogue_target(actor_id: str) -> bool:
    return (
        actor_id not in _PLAYER_SHELL_ACTOR_IDS
        and actor_id != ""
        and character_agent_runtime.supports_actor(actor_id)
    )


def _dialogue_submit_to_character_perceived_event(event: DialogueSubmit) -> CharacterPerceivedEvent:
    if event.request_id:
        source_event_id = (
            f"dialogue_submit:{event.room_id}:{event.actor_id}:"
            f"{event.target_actor_id}:{event.request_id}"
        )
    else:
        source_event_id = f"dialogue_submit:{event.producer_ts}:{event.actor_id}:{event.target_actor_id}"
    return CharacterPerceivedEvent(
        actor_id=event.target_actor_id,
        percept_channel="auditory",
        producer_ts=event.producer_ts,
        room_id=event.room_id,
        scene_id=event.scene_id,
        zone_id=event.zone_id,
        perceived_summary=f'{event.actor_id}对你说："{event.content}"',
        source_candidate_event_id=source_event_id,
        source_actor_id=event.actor_id,
        target_actor_id=event.target_actor_id,
        subject_ref=event.actor_id,
        target_ref=event.target_actor_id,
        source_ref_lineage=[source_event_id],
        clarity_score=1.0,
        certainty_score=1.0,
    )


def _ingest_dialogue_perception(perceived: CharacterPerceivedEvent) -> list[CharacterGoalCommand]:
    if not _is_agent_dialogue_target(perceived.actor_id):
        return []
    character_perceived_input_service.apply_character_perceived_event(perceived)
    if _dialogue_cascade_depth(perceived) >= settings.character_dialogue_cascade_limit:
        character_agent_runtime.record_character_perceived_event_without_cognition(perceived)
        return []
    return character_agent_runtime.ingest_character_perceived_event(perceived)


def _dialogue_cascade_depth(perceived: CharacterPerceivedEvent) -> int:
    return len(perceived.source_ref_lineage)


def _first_speech_command_content(commands: list[CharacterGoalCommand]) -> str:
    for command in commands:
        if command.command_type != "speak":
            continue
        if command.dialogue_text:
            return command.dialogue_text
        payload = command.execution_payload or {}
        bundle = payload.get("action_request_bundle", {})
        if not isinstance(bundle, dict):
            continue
        requested_actions = bundle.get("requested_actions", [])
        if not isinstance(requested_actions, list):
            continue
        for action in requested_actions:
            if not isinstance(action, dict):
                continue
            if str(action.get("request_type", "") or "") not in _SPEECH_REQUEST_TYPES:
                continue
            content = str(action.get("content", "") or "")
            if content:
                return content
    return ""


def _as_envelope(message_type: str, payload: dict[str, object]) -> dict[str, object]:
    return {
        "message_type": message_type,
        "payload": payload,
    }


def _prepare_dialogue_execution(commands, actor_id):
    admitted = []
    for raw in commands:
        command = CharacterGoalCommand.model_validate(raw)
        contract_raw = (command.execution_payload or {}).get("execution_contract")
        if not isinstance(contract_raw, dict):
            continue
        contract = CharacterExecutionContract.model_validate(contract_raw)
        if (contract.actor_ref == "character:" + actor_id and contract.expected_observation.get("owner_route") == "esm.interaction"
                and contract.semantic_intent_id in {"inspect_object", "use_object", "finish_use"}):
            admitted.append(command)
    return _as_character_agent_execution_envelopes(admitted)


def _as_character_agent_execution_envelopes(commands: list[CharacterGoalCommand]) -> list[dict[str, object]]:
    envelopes: list[dict[str, object]] = []
    for command in commands:
        execution_payload = command.execution_payload or {}
        raw_contract = execution_payload.get("execution_contract")
        if isinstance(raw_contract, dict):
            contract = CharacterExecutionContract.model_validate(raw_contract)
            if contract.semantic_intent_id in {"inspect_object", "use_object", "finish_use"}:
                character_object_execution.offer(contract)
            envelopes.append(
                {
                    "message_type": "character_agent_execution",
                    "payload": contract.model_dump(),
                }
            )
            continue
    return envelopes


def _semantic_action_from_execution_contract(
    contract: CharacterExecutionContract,
) -> dict[str, object]:
    """Project a contract into the one semantic authority request it permits."""
    expected_observation = contract.expected_observation
    requested_action = str(
        expected_observation.get("requested_action", "") or contract.semantic_intent_id
    )
    target_actor_id = ""
    target_object_id = ""
    target_environment_id = ""
    for target_ref in contract.target_refs:
        if target_ref.startswith(("character:", "char_")) and not target_actor_id:
            target_actor_id = target_ref.removeprefix("character:")
        elif target_ref.startswith(("object:", "obj_")) and not target_object_id:
            target_object_id = target_ref.removeprefix("object:")
        elif target_ref.startswith(("environment:", "env_")) and not target_environment_id:
            target_environment_id = target_ref.removeprefix("environment:")

    presentation = contract.allowed_realization_hints.get("presentation", {})
    speech_state = (
        presentation.get("speech_state", {})
        if isinstance(presentation, Mapping)
        else {}
    )
    content = (
        str(speech_state.get("utterance_request", "") or "")
        if isinstance(speech_state, Mapping)
        else ""
    )
    expression_plan = contract.allowed_realization_hints.get("expression_plan", {})
    speech_channel = expression_plan.get("speech_channel", {}) if isinstance(expression_plan, Mapping) else {}
    rejection_reason = speech_channel.get("rejection_reason_code", "") if isinstance(speech_channel, Mapping) else ""
    interaction_type = contract.semantic_action_id
    interaction_actions = {
        "inspect_object": ("action:inspect", "inspect"),
        "use_object": ("action:use", "use"),
        "finish_use": ("action:finish_use", "finish_use"),
    }
    expected_interaction = interaction_actions.get(contract.semantic_intent_id)
    if (expected_interaction is not None
        and requested_action in {contract.semantic_intent_id, "interact"}
        and contract.semantic_action_id == expected_interaction[0]):
        requested_action = "interact"
        interaction_type = expected_interaction[1]
    return {
        "request_type": requested_action,
        "actor_id": contract.actor_id,
        "target_actor_id": target_actor_id,
        "target_object_id": target_object_id,
        "target_environment_id": target_environment_id,
        "interaction_type": interaction_type,
        "content": content,
        "rejection_reason_code": rejection_reason,
    }


def _as_character_agent_contract_action_request_envelopes(
    contract: CharacterExecutionContract,
    *,
    producer_ts: int,
) -> list[dict[str, object]]:
    action = _semantic_action_from_execution_contract(contract)
    request_type = str(action["request_type"])
    actor_id = contract.actor_id
    target_actor_id = str(action["target_actor_id"])
    target_object_id = str(action["target_object_id"])
    target_environment_id = str(action["target_environment_id"])
    request_identity = f"{contract.idempotency_key}:0"
    contract_pins: dict[str, object] = {
        "turn_id": contract.turn_id,
        "idempotency_key": contract.idempotency_key,
        "expected_revision_vector": dict(contract.expected_revision_vector),
        "expected_memory_revision_vector": dict(contract.expected_memory_revision_vector),
        "expected_snapshot_revision": contract.expected_snapshot_revision,
        "causation_id": contract.causation_id,
        "correlation_id": contract.correlation_id,
    }
    if request_type in {"speak_public", "speak_private", "share_info", "withhold"}:
        if action["rejection_reason_code"]:
            return []
        return [{
            "message_type": "character_agent_dialogue_request",
            "payload": {
                "request_id": request_identity,
                "actor_id": actor_id,
                "target_actor_id": target_actor_id,
                "content": str(action["content"]),
                "producer_ts": producer_ts,
                "source_system": "character_agent_l4",
                **contract_pins,
            },
        }]

    if request_type not in {
        "interact", "approach", "seek_private_distance", "withdraw", "follow_target", "break_contact",
    }:
        return []
    scope = contract.expected_observation.get("execution_scope", {})
    payload: dict[str, object] = {
        "request_id": request_identity,
        "request_type": request_type,
        "room_id": str(scope.get("room_id", "room_demo")),
        "scene_id": str(scope.get("scene_id", "scene_demo")),
        "zone_id": str(scope.get("zone_id", "zone_focus")),
        "actor_id": actor_id,
        "action_type": "character_agent_execution",
        "source": {"layer": "L4", "system": "character_agent_l4", "actor_id": actor_id},
        "target_entity_refs": {
            "actor_ids": [target_actor_id] if target_actor_id else [],
            "object_ids": [target_object_id] if target_object_id else [],
            "environment_ids": [target_environment_id] if target_environment_id else [],
        },
        "action_profile": (
            str(action["interaction_type"]) if request_type == "interact" else request_type
        ),
        "intent_strength": "normal",
        "constraints_hint": {},
        "producer_ts": producer_ts,
        "target_actor_id": target_actor_id,
        "target_object_id": target_object_id,
        "target_environment_id": target_environment_id,
        "payload": (
            {"interaction_type": str(action["interaction_type"])}
            if request_type == "interact" else {}
        ),
        **contract_pins,
    }
    return [_as_action_request_envelope(payload)]


def _as_character_agent_action_request_envelopes(
    execution_payload: dict[str, object],
    *,
    producer_ts: int,
) -> list[dict[str, object]]:
    if "turn_id" in execution_payload:
        return _as_character_agent_contract_action_request_envelopes(
            CharacterExecutionContract.model_validate(execution_payload),
            producer_ts=producer_ts,
        )
    bundle = execution_payload.get("action_request_bundle", {})
    if not isinstance(bundle, dict):
        return []
    requested_actions = bundle.get("requested_actions", [])
    if not isinstance(requested_actions, list):
        return []

    messages: list[dict[str, object]] = []
    actor_id = str(execution_payload.get("actor_id", "") or "")
    for idx, action in enumerate(requested_actions):
        if not isinstance(action, dict):
            continue
        request_type = str(action.get("request_type", "") or "")
        if request_type == "interact":
            target_object_id = str(action.get("target_object_id", "") or "")
            payload = {
                "request_id": f"character_agent:{producer_ts}:{actor_id}:{idx}",
                "request_type": "interact",
                "room_id": "room_demo",
                "scene_id": "scene_demo",
                "zone_id": "zone_focus",
                "actor_id": actor_id,
                "action_type": "character_agent_execution",
                "source": {
                    "layer": "L4",
                    "system": "character_agent_l4",
                    "actor_id": actor_id,
                },
                "target_entity_refs": {
                    "actor_ids": [],
                    "object_ids": [target_object_id] if target_object_id else [],
                    "environment_ids": [],
                },
                "action_profile": str(action.get("interaction_type", "inspect") or "inspect"),
                "intent_strength": "normal",
                "constraints_hint": {},
                "producer_ts": producer_ts,
                "causation_id": f"character_agent:{producer_ts}:{actor_id}",
                "correlation_id": f"character_agent:{producer_ts}:{actor_id}",
                "target_object_id": target_object_id,
                "payload": {
                    "interaction_type": str(action.get("interaction_type", "inspect") or "inspect"),
                },
            }
            messages.append(_as_action_request_envelope(payload))
        elif request_type == "approach":
            target_actor_id = str(action.get("target_actor_id", "") or "")
            payload = {
                "request_id": f"character_agent:{producer_ts}:{actor_id}:{idx}",
                "request_type": "approach",
                "room_id": "room_demo",
                "scene_id": "scene_demo",
                "zone_id": "zone_focus",
                "actor_id": actor_id,
                "action_type": "character_agent_execution",
                "source": {
                    "layer": "L4",
                    "system": "character_agent_l4",
                    "actor_id": actor_id,
                },
                "target_entity_refs": {
                    "actor_ids": [target_actor_id] if target_actor_id else [],
                    "object_ids": [],
                    "environment_ids": [],
                },
                "action_profile": "approach",
                "intent_strength": "normal",
                "constraints_hint": {},
                "producer_ts": producer_ts,
                "causation_id": f"character_agent:{producer_ts}:{actor_id}",
                "correlation_id": f"character_agent:{producer_ts}:{actor_id}",
                "target_actor_id": target_actor_id,
                "payload": {},
            }
            messages.append(_as_action_request_envelope(payload))
        elif request_type == "seek_private_distance":
            target_actor_id = str(action.get("target_actor_id", "") or "")
            payload = {
                "request_id": f"character_agent:{producer_ts}:{actor_id}:{idx}",
                "request_type": "seek_private_distance",
                "room_id": "room_demo",
                "scene_id": "scene_demo",
                "zone_id": "zone_focus",
                "actor_id": actor_id,
                "action_type": "character_agent_execution",
                "source": {
                    "layer": "L4",
                    "system": "character_agent_l4",
                    "actor_id": actor_id,
                },
                "target_entity_refs": {
                    "actor_ids": [target_actor_id] if target_actor_id else [],
                    "object_ids": [],
                    "environment_ids": [],
                },
                "action_profile": "seek_private_distance",
                "intent_strength": "normal",
                "constraints_hint": {},
                "producer_ts": producer_ts,
                "causation_id": f"character_agent:{producer_ts}:{actor_id}",
                "correlation_id": f"character_agent:{producer_ts}:{actor_id}",
                "target_actor_id": target_actor_id,
                "payload": {},
            }
            messages.append(_as_action_request_envelope(payload))
        elif request_type == "withdraw":
            target_actor_id = str(action.get("target_actor_id", "") or "")
            payload = {
                "request_id": f"character_agent:{producer_ts}:{actor_id}:{idx}",
                "request_type": "withdraw",
                "room_id": "room_demo",
                "scene_id": "scene_demo",
                "zone_id": "zone_focus",
                "actor_id": actor_id,
                "action_type": "character_agent_execution",
                "source": {
                    "layer": "L4",
                    "system": "character_agent_l4",
                    "actor_id": actor_id,
                },
                "target_entity_refs": {
                    "actor_ids": [target_actor_id] if target_actor_id else [],
                    "object_ids": [],
                    "environment_ids": [],
                },
                "action_profile": "withdraw",
                "intent_strength": "normal",
                "constraints_hint": {},
                "producer_ts": producer_ts,
                "causation_id": f"character_agent:{producer_ts}:{actor_id}",
                "correlation_id": f"character_agent:{producer_ts}:{actor_id}",
                "target_actor_id": target_actor_id,
                "payload": {},
            }
            messages.append(_as_action_request_envelope(payload))
        elif request_type == "follow_target":
            target_actor_id = str(action.get("target_actor_id", "") or "")
            payload = {
                "request_id": f"character_agent:{producer_ts}:{actor_id}:{idx}",
                "request_type": "follow_target",
                "room_id": "room_demo",
                "scene_id": "scene_demo",
                "zone_id": "zone_focus",
                "actor_id": actor_id,
                "action_type": "character_agent_execution",
                "source": {
                    "layer": "L4",
                    "system": "character_agent_l4",
                    "actor_id": actor_id,
                },
                "target_entity_refs": {
                    "actor_ids": [target_actor_id] if target_actor_id else [],
                    "object_ids": [],
                    "environment_ids": [],
                },
                "action_profile": "follow_target",
                "intent_strength": "normal",
                "constraints_hint": {},
                "producer_ts": producer_ts,
                "causation_id": f"character_agent:{producer_ts}:{actor_id}",
                "correlation_id": f"character_agent:{producer_ts}:{actor_id}",
                "target_actor_id": target_actor_id,
                "payload": {},
            }
            messages.append(_as_action_request_envelope(payload))
        elif request_type == "break_contact":
            target_actor_id = str(action.get("target_actor_id", "") or "")
            payload = {
                "request_id": f"character_agent:{producer_ts}:{actor_id}:{idx}",
                "request_type": "break_contact",
                "room_id": "room_demo",
                "scene_id": "scene_demo",
                "zone_id": "zone_focus",
                "actor_id": actor_id,
                "action_type": "character_agent_execution",
                "source": {
                    "layer": "L4",
                    "system": "character_agent_l4",
                    "actor_id": actor_id,
                },
                "target_entity_refs": {
                    "actor_ids": [target_actor_id] if target_actor_id else [],
                    "object_ids": [],
                    "environment_ids": [],
                },
                "action_profile": "break_contact",
                "intent_strength": "normal",
                "constraints_hint": {},
                "producer_ts": producer_ts,
                "causation_id": f"character_agent:{producer_ts}:{actor_id}",
                "correlation_id": f"character_agent:{producer_ts}:{actor_id}",
                "target_actor_id": target_actor_id,
                "payload": {},
            }
            messages.append(_as_action_request_envelope(payload))
        elif request_type == "speak_public":
            target_actor_id = str(action.get("target_actor_id", "") or "")
            messages.append(
                {
                    "message_type": "character_agent_dialogue_request",
                    "payload": {
                        "actor_id": actor_id,
                        "target_actor_id": target_actor_id,
                        "content": str(action.get("content", "") or ""),
                        "producer_ts": producer_ts,
                        "source_system": "character_agent_l4",
                    },
                }
            )
        elif request_type == "speak_private":
            target_actor_id = str(action.get("target_actor_id", "") or "")
            messages.append(
                {
                    "message_type": "character_agent_dialogue_request",
                    "payload": {
                        "actor_id": actor_id,
                        "target_actor_id": target_actor_id,
                        "content": str(action.get("content", "") or ""),
                        "producer_ts": producer_ts,
                        "source_system": "character_agent_l4",
                    },
                }
            )
        elif request_type == "share_info":
            target_actor_id = str(action.get("target_actor_id", "") or "")
            messages.append(
                {
                    "message_type": "character_agent_dialogue_request",
                    "payload": {
                        "actor_id": actor_id,
                        "target_actor_id": target_actor_id,
                        "content": str(action.get("content", "") or ""),
                        "producer_ts": producer_ts,
                        "source_system": "character_agent_l4",
                    },
                }
            )
        elif request_type == "withhold":
            target_actor_id = str(action.get("target_actor_id", "") or "")
            messages.append(
                {
                    "message_type": "character_agent_dialogue_request",
                    "payload": {
                        "actor_id": actor_id,
                        "target_actor_id": target_actor_id,
                        "content": str(action.get("content", "") or ""),
                        "producer_ts": producer_ts,
                        "source_system": "character_agent_l4",
                    },
                }
            )
    return messages


def _as_character_agent_suggestion_envelopes(
    packets: list[CharacterSuggestionPacket],
) -> list[dict[str, object]]:
    return [
        {
            "message_type": "character_agent_suggestion",
            "payload": packet.model_dump(exclude_none=True),
        }
        for packet in packets
    ]


def _queue_siming_character_dispatch_messages(authority_event_id: str, result: SimingCharacterDispatchResult) -> None:
    messages: list[dict[str, object]] = []
    commands_by_actor = getattr(result, "commands_by_actor", {})
    if isinstance(commands_by_actor, dict):
        for commands in commands_by_actor.values():
            if isinstance(commands, list):
                messages.extend(_as_character_agent_execution_envelopes(commands))
    delivery_inputs = getattr(result, "delivery_inputs", [])
    for delivery_input in delivery_inputs if isinstance(delivery_inputs, list) else []:
        actor_id = str(getattr(delivery_input, "actor_id", "") or "")
        producer_ts = int(getattr(delivery_input, "producer_ts", 0) or 0)
        if producer_ts > 0:
            _schedule_background_cognition(actor_id, producer_ts)
        messages.extend(
            _as_character_agent_suggestion_envelopes(character_agent_runtime.drain_suggestion_packets(actor_id))
        )
    if messages:
        _pending_siming_character_dispatch_messages.setdefault(authority_event_id, []).extend(messages)


def _drain_siming_character_dispatch_messages(authority_event_id: str) -> list[dict[str, object]]:
    return _pending_siming_character_dispatch_messages.pop(authority_event_id, [])


def _should_suppress_character_agent_candidate_from_focus_mirror(
    *,
    candidate: object,
    actor_id: str,
) -> bool:
    if getattr(candidate, "source_fact_family", "") != "visual_fact":
        return False
    if getattr(candidate, "source_fact_type", "") != "fixed_gaze_on_target":
        return False

    focus = focus_state.get_focus(getattr(candidate, "source_actor_id", "") or "")
    if not isinstance(focus, dict):
        return False

    target_actor_id = str(getattr(candidate, "target_actor_id", "") or "")
    target_object_id = str(getattr(candidate, "target_object_id", "") or "")
    if target_actor_id != "" and target_actor_id != actor_id and actor_id != str(
        getattr(candidate, "source_actor_id", "") or ""
    ):
        return False
    if target_object_id != "":
        focus_target = str(focus.get("target_object_id", "") or "")
        if focus_target != target_object_id:
            return False
    elif target_actor_id != "":
        focus_target = str(focus.get("target_actor_id", "") or "")
        if focus_target != target_actor_id:
            return False
    else:
        return False

    focus_ts = int(str(focus.get("producer_ts", "0") or "0"))
    producer_ts = int(getattr(candidate, "producer_ts", 0) or 0)
    return abs(focus_ts - producer_ts) <= 160


def _ingest_l1_world_fact_foundation(event: RawFactEvent) -> list[RawFactEvent]:
    if event.source.system == "world_runtime.l1_fact_projection":
        return []
    if event.fact_family != "spatial_access_fact":
        return []
    if event.fact_type == "actor_entered_zone":
        l1_occupancy_service.apply_actor_zone_update(
            actor_id=event.source.actor_id,
            previous_zone_id="",
            next_zone_id=event.zone_id,
            producer_ts=event.producer_ts,
            source_ref=f"raw_fact_event:{event.fact_type}:{event.producer_ts}",
        )
    elif event.fact_type == "actor_left_zone":
        l1_occupancy_service.apply_actor_zone_update(
            actor_id=event.source.actor_id,
            previous_zone_id=event.zone_id,
            next_zone_id="",
            producer_ts=event.producer_ts,
            source_ref=f"raw_fact_event:{event.fact_type}:{event.producer_ts}",
        )
    elif event.fact_type == "actor_left_actor_range":
        l1_occupancy_service.apply_actor_proximity_update(
            actor_id=event.source.actor_id,
            target_actor_id=event.targets.actor_id,
            producer_ts=event.producer_ts,
            source_ref=f"raw_fact_event:{event.fact_type}:{event.producer_ts}",
            is_near=False,
        )
    elif event.fact_type == "actor_left_object_range":
        l1_occupancy_service.apply_actor_proximity_update(
            actor_id=event.source.actor_id,
            target_object_id=event.targets.object_id,
            producer_ts=event.producer_ts,
            source_ref=f"raw_fact_event:{event.fact_type}:{event.producer_ts}",
            is_near=False,
        )
    elif event.fact_type in {"actor_approached_actor", "actor_approached_object"}:
        l1_occupancy_service.apply_actor_proximity_update(
            actor_id=event.source.actor_id,
            target_actor_id=event.targets.actor_id,
            target_object_id=event.targets.object_id,
            distance_m=event.world.distance_m,
            producer_ts=event.producer_ts,
            source_ref=f"raw_fact_event:{event.fact_type}:{event.producer_ts}",
        )
    else:
        return []
    if event.targets.actor_id == "" and event.targets.object_id == "":
        return []
    return l1_projection_layer.project_actor_target_facts(
        l1_occupancy_service.snapshot(),
        actor_id=event.source.actor_id,
        target_actor_id=event.targets.actor_id,
        target_object_id=event.targets.object_id,
        producer_ts=event.producer_ts + 1,
    )


def _project_l1_facts_for_dirty_zones(producer_ts: int) -> list[RawFactEvent]:
    snapshot = l1_occupancy_service.snapshot()
    facts: list[RawFactEvent] = []
    for zone_id in snapshot.dirty_zone_ids:
        zone = snapshot.zone_states.get(zone_id)
        if zone is None:
            continue
        target_object_id = zone.object_ids[0] if zone.object_ids else ""
        for actor_id in zone.actor_ids:
            facts.extend(
                l1_projection_layer.project_actor_target_facts(
                    snapshot,
                    actor_id=actor_id,
                    target_object_id=target_object_id,
                    producer_ts=producer_ts + 1,
                )
            )
    return facts


def _l1_provider_refs_from_payload(payload: dict[str, object]) -> dict[str, list[dict[str, object]]] | None:
    raw_refs = payload.get("l1_provider_refs") or payload.get("provider_refs")
    if not isinstance(raw_refs, dict):
        return None

    normalized: dict[str, list[dict[str, object]]] = {}
    direct_keys = {
        "visual_inputs",
        "spatial_inputs",
        "auditory_inputs",
        "embodied_inputs",
        "skeletal_inputs",
        "environment_inputs",
    }
    artifact_key_map = {
        "visual_ref": "visual_inputs",
        "spatial_ref": "spatial_inputs",
        "auditory_ref": "auditory_inputs",
        "embodied_ref": "embodied_inputs",
    }

    for key in direct_keys:
        entries = raw_refs.get(key)
        if isinstance(entries, list):
            normalized[key] = _normalize_l1_provider_ref_entries(entries)

    for artifact_key, bridge_key in artifact_key_map.items():
        entry = raw_refs.get(artifact_key)
        if isinstance(entry, dict):
            normalized.setdefault(bridge_key, []).extend(_normalize_l1_provider_ref_entries([entry]))

    normalized = {key: entries for key, entries in normalized.items() if entries}
    return normalized or None


def _normalize_l1_provider_ref_entries(entries: list[object]) -> list[dict[str, object]]:
    normalized: list[dict[str, object]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        provider_kind = str(entry.get("provider_kind", "") or "")
        if provider_kind == "":
            provider_kind = _provider_kind_from_ref_entry(entry)
        ref_id = _ref_id_from_ref_entry(entry) or str(entry.get("ref_id", "") or "")
        if provider_kind == "" or ref_id == "":
            continue
        normalized_entry: dict[str, object] = {
                "provider_kind": provider_kind,
                "ref_id": ref_id,
                "summary": str(entry.get("summary", "") or entry.get("semantic_summary", "") or "runtime provider ref"),
                "retention": str(entry.get("retention", "") or "debug_artifact"),
        }
        for passthrough_key in (
            "runtime_source_refs",
            "stable_source_ref",
            "camera_pose",
            "actor_node_path",
            "target_ref",
            "actor_frame_ref",
            "camera_frame_ref",
            "listener_frame_ref",
        ):
            if passthrough_key in entry:
                normalized_entry[passthrough_key] = entry[passthrough_key]
        for capture_key in (
            "capture_root_id",
            "capture_id",
            "clock_domain",
            "monotonic_tick",
            "source_frame_index",
            "wall_clock_ts",
            "sample_ref_id",
        ):
            if capture_key in entry:
                normalized_entry[capture_key] = entry[capture_key]
        normalized.append(normalized_entry)
    return normalized


def _provider_kind_from_ref_entry(entry: dict[str, object]) -> str:
    ref_type = str(entry.get("ref_type", "") or entry.get("kind", "") or "")
    if ref_type in {"visual_patch", "spatial_patch", "auditory_context", "embodied_state"}:
        return ref_type
    source = str(entry.get("source", "") or "")
    if "visual" in source or "camera" in source or "viewport" in source:
        return "visual_patch"
    if "spatial" in source or "occupancy" in source:
        return "spatial_patch"
    if "auditory" in source:
        return "auditory_context"
    if "embodied" in source or "actor" in source:
        return "embodied_state"
    return ""


def _ref_id_from_ref_entry(entry: dict[str, object]) -> str:
    for key in ("artifact_ref", "runtime_source_ref", "viewport_capture_ref"):
        value = entry.get(key)
        if isinstance(value, str) and value:
            return value
    runtime_refs = entry.get("runtime_source_refs")
    if isinstance(runtime_refs, list):
        for value in runtime_refs:
            if isinstance(value, str) and value:
                return value
    camera_pose = entry.get("camera_pose")
    if isinstance(camera_pose, dict):
        capture_ref = camera_pose.get("viewport_capture_ref") or camera_pose.get("artifact_ref")
        if isinstance(capture_ref, str) and capture_ref:
            return capture_ref
    return ""


def _messages_from_projected_l1_facts(
    projected_facts: list[RawFactEvent],
    *,
    provider_refs: dict[str, list[dict[str, object]]] | None = None,
    now_ts: int | None = None,
) -> list[dict[str, object]]:
    messages: list[dict[str, object]] = []
    projected_by_actor: dict[str, list[RawFactEvent]] = {}
    for fact in projected_facts:
        _publish_debug_event(
            build_debug_event(
                producer_ts=fact.producer_ts,
                domain="world",
                stage="l1_fact_projected",
                actor_id=fact.source.actor_id or None,
                summary=summarize_raw_fact_event(fact),
                detail=fact.model_dump(),
            )
        )
        messages.extend(
            route_raw_fact_event(
                fact,
                source_type="raw_fact_event",
                context=_build_visual_fact_handler_context(),
            )
        )
        messages.extend(_character_agent_messages_from_fact_candidates(fact, now_ts=now_ts))
        actor_id = fact.source.actor_id or fact.targets.actor_id
        if actor_id:
            projected_by_actor.setdefault(actor_id, []).append(fact)
    if not projected_by_actor:
        return messages
    actor_projections = [
        _projection_input_for_actor(actor_id, actor_facts, provider_refs)
        for actor_id, actor_facts in projected_by_actor.items()
    ]
    latest_ts = max(fact.producer_ts for fact in projected_facts)
    try:
        bridge_result = l1_perception_bridge.consume_multi_actor_projected_facts(
            occupancy=l1_occupancy_service.snapshot(),
            actor_projections=actor_projections,
            character_runtime=character_agent_runtime,
            siming_runtime=siming_event_pipeline,
        )
    except MixedPerceptionCaptureError as exc:
        _publish_debug_event(
            build_debug_event(
                producer_ts=latest_ts,
                domain="world",
                stage="l1_canonical_bundle_bridge_failed",
                summary="L1 canonical bundle bridge rejected mixed capture batch",
                detail={
                    "error": str(exc),
                    "actor_ids": list(projected_by_actor.keys()),
                    "capture_roots": sorted({fact.capture_root_id for fact in projected_facts if fact.capture_root_id}),
                    "clock_domains": sorted({fact.clock_domain for fact in projected_facts if fact.clock_domain}),
                    "monotonic_ticks": sorted({int(fact.monotonic_tick) for fact in projected_facts if fact.monotonic_tick is not None}),
                },
            )
        )
        return messages
    except Exception as exc:
        _publish_debug_event(
            build_debug_event(
                producer_ts=latest_ts,
                domain="world",
                stage="l1_canonical_bundle_bridge_failed",
                summary=f"L1 canonical bundle bridge failed: {type(exc).__name__}",
                detail={"error": str(exc), "actor_ids": list(projected_by_actor.keys())},
            )
        )
        return messages
    if bridge_result is None:
        return messages
    for actor_id, actor_result in bridge_result.actor_results.items():
        _publish_debug_event(
            build_debug_event(
                producer_ts=latest_ts,
                domain="world",
                stage="l1_perception_query_frame_assembled",
                actor_id=actor_id,
                summary="L1 projected facts assembled into character and Siming PQFs",
                detail={
                    "character_frame": actor_result.get("character_frame", {}),
                    "siming_frame": bridge_result.siming_frame,
                    "context_isolation": bridge_result.context_isolation,
                },
            )
        )
        _publish_debug_event(
            build_debug_event(
                producer_ts=latest_ts,
                domain="world",
                stage="l1_canonical_percept_bundle_consumed",
                actor_id=actor_id,
                summary="L1 canonical percept bundles consumed by character and Siming runtimes",
                detail={
                    **actor_result,
                    "siming_frame": bridge_result.siming_frame,
                    "siming_bundle": bridge_result.siming_bundle,
                    "siming_result": bridge_result.siming_result,
                    "multi_actor_patch": bridge_result.multi_actor_patch,
                    "context_isolation": bridge_result.context_isolation,
                },
            )
        )
    return messages


def _projection_input_for_actor(
    actor_id: str,
    actor_facts: list[RawFactEvent],
    provider_refs: dict[str, list[dict[str, object]]] | None,
) -> L1ActorProjectionInput:
    scoped_refs = _provider_refs_for_actor(actor_id, provider_refs)
    view_refs = _projection_view_refs(actor_id, scoped_refs)
    return L1ActorProjectionInput(
        actor_id=actor_id,
        projected_facts=actor_facts,
        provider_refs=scoped_refs,
        actor_frame_ref=view_refs["actor_frame_ref"],
        camera_frame_ref=view_refs["camera_frame_ref"],
        listener_frame_ref=view_refs["listener_frame_ref"],
    )


def _provider_refs_for_actor(
    actor_id: str,
    provider_refs: dict[str, list[dict[str, object]]] | None,
) -> dict[str, list[dict[str, object]]]:
    if provider_refs is None:
        return {}
    scoped: dict[str, list[dict[str, object]]] = {}
    actor_marker = actor_id
    for key, entries in provider_refs.items():
        filtered: list[dict[str, object]] = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            runtime_refs = entry.get("runtime_source_refs")
            ref_id = str(entry.get("ref_id", "") or "")
            actor_node_path = str(entry.get("actor_node_path", "") or "")
            target_ref = str(entry.get("target_ref", "") or "")
            matches_actor = (
                actor_marker in ref_id
                or actor_marker in actor_node_path
                or target_ref == actor_marker
                or (
                    isinstance(runtime_refs, list)
                    and any(actor_marker in str(value) for value in runtime_refs)
                )
            )
            if matches_actor or key in {"spatial_inputs", "environment_inputs", "visual_inputs"}:
                filtered.append(dict(entry))
        if filtered:
            scoped[key] = filtered
    return scoped


def _projection_view_refs(
    actor_id: str,
    provider_refs: dict[str, list[dict[str, object]]],
) -> dict[str, str]:
    actor_frame_ref = ""
    camera_frame_ref = ""
    listener_frame_ref = ""

    embodied_entries = provider_refs.get("embodied_inputs", [])
    if embodied_entries:
        first = embodied_entries[0]
        actor_frame_ref = str(first.get("actor_frame_ref", "") or first.get("actor_node_path", "") or "")
        if actor_frame_ref == "":
            runtime_refs = first.get("runtime_source_refs")
            if isinstance(runtime_refs, list):
                actor_frame_ref = next((str(value) for value in runtime_refs if actor_id in str(value)), "")

    visual_entries = provider_refs.get("visual_inputs", [])
    if visual_entries:
        first = visual_entries[0]
        camera_pose = first.get("camera_pose")
        if isinstance(camera_pose, dict):
            camera_frame_ref = str(
                camera_pose.get("runtime_source_ref", "")
                or camera_pose.get("node_path", "")
                or camera_pose.get("viewport_artifact_ref", "")
                or ""
            )
        if camera_frame_ref == "":
            camera_frame_ref = str(first.get("camera_frame_ref", "") or first.get("ref_id", "") or "")

    auditory_entries = provider_refs.get("auditory_inputs", [])
    if auditory_entries:
        first = auditory_entries[0]
        listener_frame_ref = str(first.get("listener_frame_ref", "") or first.get("ref_id", "") or "")
        if listener_frame_ref == "":
            runtime_refs = first.get("runtime_source_refs")
            if isinstance(runtime_refs, list):
                listener_frame_ref = next((str(value) for value in runtime_refs if actor_id in str(value)), "")

    return {
        "actor_frame_ref": actor_frame_ref,
        "camera_frame_ref": camera_frame_ref,
        "listener_frame_ref": listener_frame_ref,
    }


def _character_agent_messages_from_fact_candidates(
    event: RawFactEvent,
    *,
    now_ts: int | None = None,
) -> list[dict[str, object]]:
    if (event.observer_evidence is not None
            and event.observer_evidence.sample_result in {
                "not_visible", "not_audible", "not_detected", "unknown",
            }):
        return []
    character_agent_messages: list[dict[str, object]] = []
    candidates = compile_candidate_percepts(event)
    for candidate in candidates:
        _publish_debug_event(
            build_debug_event(
                producer_ts=candidate.producer_ts,
                domain="backend",
                stage="candidate_percept_compiled",
                actor_id=candidate.source_actor_id or None,
                summary=summarize_character_input_from_candidate(candidate),
                detail=candidate.model_dump(),
            )
        )
        candidate_actor_ids: list[str] = []
        if event.observer_evidence is not None:
            candidate_actor_ids.append(event.observer_evidence.observer_actor_ref.removeprefix("character:"))
        elif candidate.percept_channel == "visual" and candidate.source_actor_id != "":
            candidate_actor_ids.append(candidate.source_actor_id)
        elif candidate.target_actor_id != "":
            candidate_actor_ids.append(candidate.target_actor_id)
        elif event.source.actor_id:
            candidate_actor_ids.append(event.source.actor_id)

        for actor_id in candidate_actor_ids:
            if os.environ.get("SIMING_HEAVENLY_AUTOTEST_SETUP") == "1" and actor_id == "char_c":
                continue
            perceived = filter_candidate_for_actor(
                candidate,
                actor_id=actor_id,
                context={
                    "is_facing_target": True,
                    **({"now_ts": now_ts} if isinstance(now_ts, int) else {}),
                },
            )
            if perceived is None:
                continue
            if _should_suppress_character_agent_candidate_from_focus_mirror(
                candidate=candidate,
                actor_id=actor_id,
            ):
                continue
            _ = character_perceived_input_service.apply_character_perceived_event(perceived)
            _publish_debug_event(
                build_debug_event(
                    producer_ts=perceived.producer_ts,
                    domain="character",
                    stage="character_perceived_applied",
                    actor_id=perceived.actor_id,
                    summary=summarize_character_input_from_character_perceived(perceived),
                    detail=perceived.model_dump(),
                )
            )
            character_agent_commands = _ingest_transport_cognition('ingest_character_perceived_event', perceived)
            character_agent_messages.extend(_as_character_agent_execution_envelopes(character_agent_commands))
            if os.environ.get("SIMING_HEAVENLY_AUTOTEST_SETUP") != "1":
                _schedule_background_cognition(perceived.actor_id, perceived.producer_ts)
            character_agent_messages.extend(
                _as_character_agent_suggestion_envelopes(
                    character_agent_runtime.drain_suggestion_packets(actor_id)
                )
            )
    return character_agent_messages


def _raw_fact_fast_authority_ack(envelope: Envelope) -> dict[str, object]:
    raw_payload = envelope.payload if isinstance(envelope.payload, dict) else {}
    event = RawFactEvent(**raw_payload)
    return build_raw_fact_authority_ack(event, source_type=envelope.message_type)


def _drop_matching_authority_ack(
    messages: list[dict[str, object]],
    authority_ack: dict[str, object],
) -> list[dict[str, object]]:
    if not messages:
        return messages
    first = messages[0]
    if first.get("message_type") == "ack" and _ack_payloads_match(first.get("payload", {}), authority_ack.get("payload", {})):
        return messages[1:]
    return messages


def _ack_payloads_match(first_payload: object, second_payload: object) -> bool:
    if not isinstance(first_payload, dict) or not isinstance(second_payload, dict):
        return False
    keys = ("accepted", "source_type", "route", "fact_family", "fact_type", "relation_type", "fact_key")
    return all(first_payload.get(key) == second_payload.get(key) for key in keys)


def _as_error_ack(
    *,
    source_type: str,
    route: str,
    error: Exception,
    request_id: str = "",
    intent_type: str = "",
    producer_ts: int = 0,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "accepted": False,
        "source_type": source_type,
        "route": route,
        "error_type": type(error).__name__,
        "error_message": str(error),
    }
    if request_id:
        payload["request_id"] = request_id
    if intent_type:
        payload["intent_type"] = intent_type
    if producer_ts:
        payload["producer_ts"] = producer_ts
    return {
        "message_type": "ack",
        "payload": payload,
    }


def _as_action_request_envelope(payload: dict[str, object]) -> dict[str, object]:
    source = payload.get("source", {})
    if not isinstance(source, dict):
        source = {}
    return {
        "message_type": "action_request",
        "event_id": str(payload.get("request_id", "") or ""),
        "event_type": "action_request",
        "producer_ts": int(payload.get("producer_ts", 0) or 0),
        "room_id": str(payload.get("room_id", "") or ""),
        "scene_id": str(payload.get("scene_id", "") or ""),
        "zone_id": str(payload.get("zone_id", "") or ""),
        "source": {
            "layer": str(source.get("layer", "") or ""),
            "system": str(source.get("system", "") or ""),
            "actor_id": str(source.get("actor_id", "") or ""),
            "object_id": str(source.get("object_id", "") or ""),
        },
        "routing": {
            "audience_mode": "authority_broadcast",
            "routing_mode": "authoritative_event_bus",
            "dialog_group_id": None,
            "target_ids": [],
        },
        "priority": "p1",
        "ttl": payload.get("constraints_hint", {}).get("ttl") if isinstance(payload.get("constraints_hint"), dict) else None,
        "durability": "replayable",
        "causation_id": str(payload.get("causation_id", "") or ""),
        "correlation_id": str(payload.get("correlation_id", "") or ""),
        "payload": payload,
    }


def _as_state_machine_transition_envelope(payload: dict[str, object]) -> dict[str, object]:
    return {
        "message_type": "state_machine_transition",
        "event_id": str(payload.get("event_id", "") or ""),
        "event_type": str(payload.get("event_type", "state_machine_transition") or "state_machine_transition"),
        "room_id": str(payload.get("room_id", "") or ""),
        "scene_id": str(payload.get("scene_id", "") or ""),
        "zone_id": str(payload.get("zone_id", "") or ""),
        "entity_id": str(payload.get("entity_id", "") or ""),
        "machine_id": str(payload.get("machine_id", "") or ""),
        "from_state": str(payload.get("from_state", "") or ""),
        "to_state": str(payload.get("to_state", "") or ""),
        "trigger_type": str(payload.get("trigger_type", "") or ""),
        "transition_reason": str(payload.get("transition_reason", "") or ""),
        "producer_ts": int(payload.get("producer_ts", 0) or 0),
        "causation_id": str(payload.get("causation_id", "") or ""),
        "correlation_id": str(payload.get("correlation_id", "") or ""),
        "payload": payload,
    }


def _as_world_result_envelope(payload: dict[str, object]) -> dict[str, object]:
    target_object_id = str(payload.get("target_object_id", "") or "")
    target_environment_id = str(payload.get("target_environment_id", "") or "")
    entity_id = str(payload.get("entity_id", "") or "")
    object_id = entity_id or target_object_id or target_environment_id or None
    envelope_payload = dict(payload)
    delta = project_world_result_delta(envelope_payload)
    if delta is not None:
        envelope_payload["world_runtime_delta"] = delta.model_dump()
    return {
        "message_type": "world_result",
        "event_id": str(payload.get("result_id", "") or ""),
        "event_type": str(payload.get("result_type", "world_result") or "world_result"),
        "producer_ts": int(payload.get("producer_ts", 0) or 0),
        "room_id": str(payload.get("room_id", "") or ""),
        "scene_id": str(payload.get("scene_id", "") or ""),
        "zone_id": str(payload.get("zone_id", "") or ""),
        "entity_id": entity_id,
        "source": {
            "layer": "L1",
            "system": "esm",
            "actor_id": str(payload.get("actor_id", "") or ""),
            "object_id": object_id,
        },
        "routing": {
            "audience_mode": "authority_broadcast",
            "routing_mode": "authoritative_event_bus",
            "dialog_group_id": None,
            "target_ids": [],
        },
        "priority": "p1",
        "ttl": None,
        "durability": "replayable",
        "causation_id": str(payload.get("causation_id", "") or ""),
        "correlation_id": str(payload.get("correlation_id", "") or ""),
        "payload": envelope_payload,
    }


def _as_social_spatial_runtime_result(payload: dict[str, object]) -> dict[str, object] | None:
    if str(payload.get("result_type", "") or "") != "action_resolution_result":
        return None
    action_profile = str(payload.get("action_profile", "") or "")
    if action_profile not in {
        "approach",
        "follow_target",
        "seek_private_distance",
        "withdraw",
        "break_contact",
    }:
        return None
    return {
        "message_type": "social_spatial_runtime_result",
        "payload": {
            "actor_id": str(payload.get("actor_id", "") or ""),
            "target_actor_id": str(payload.get("target_actor_id", "") or ""),
            "action_profile": action_profile,
            "settlement_status": str(payload.get("settlement_status", "") or ""),
            "producer_ts": int(payload.get("producer_ts", 0) or 0),
        },
    }


def _social_spatial_owner_result(payload: dict[str, object]) -> dict[str, object]:
    """Project a committed owner event into the existing world-result shape."""
    action_profile = str(payload.get("action_profile", "") or "")
    target_ref = str(payload.get("target_ref", "") or "")
    target_actor_id = target_ref.removeprefix("character:")
    request_ref = str(payload.get("request_ref", "") or "")
    return {
        "request_ref": request_ref,
        "result_id": f"action_resolution:{request_ref}",
        "room_id": "room_demo", "scene_id": "scene_demo", "zone_id": "zone_focus",
        "actor_id": str(payload.get("actor_ref", "") or "").removeprefix("character:"),
        "source_type": "social_spatial_owner", "entity_id": target_actor_id,
        "result_type": "action_resolution_result",
        "causation_id": str(payload.get("causation_id", "") or ""),
        "correlation_id": str(payload.get("correlation_id", "") or ""),
        "turn_id": str(payload.get("turn_id", "") or ""),
        "idempotency_key": str(payload.get("idempotency_key", "") or ""),
        "expected_revision_vector": dict(payload.get("expected_revision_vector", {})),
        "expected_memory_revision_vector": dict(payload.get("expected_memory_revision_vector", {})),
        "expected_snapshot_revision": int(payload.get("expected_snapshot_revision", 0) or 0),
        "producer_ts": int(payload.get("producer_ts", 0) or 0),
        "resolution_status": "accepted", "resolved_entities": [target_actor_id],
        "applied_state_changes": ["social_spatial_state_result"],
        "stable_state_summary": f"{action_profile} accepted", "settlement_status": "accepted",
        "target_actor_id": target_actor_id, "action_profile": action_profile,
        "source_action_request_type": action_profile,
    }


def _publish_visual_fact_authority_event(event: VisualFactEvent) -> list[dict[str, object]]:
    authority_event = authority_event_adapter.visual_fact_event(event)
    authority_event_bus.publish(authority_event)
    event_trace.record(authority_event.event_type)
    return _drain_frontend_authority_events()


def _actor_target_action_settlement(
    *,
    request_type: str,
    target_actor_id: str,
    execution_contract: CharacterExecutionContract,
) -> dict[str, object]:
    request_ref = f"{execution_contract.idempotency_key}:0"
    owner = globals().get("social_spatial_owner")
    if owner is not None:
        actor_ref = str(getattr(execution_contract, "actor_id", "") or "")
        target_ref = target_actor_id if target_actor_id.startswith("character:") else f"character:{target_actor_id}"
        target_lookup = target_ref.removeprefix("character:")
        runtime = globals().get("character_agent_runtime")
        if (not target_lookup or target_lookup == actor_ref.removeprefix("character:")
                or runtime is None or not runtime.supports_actor(target_lookup)):
            return {
                "request_ref": request_ref, "result_id": f"action_resolution:{request_ref}",
                "room_id": "room_demo", "scene_id": "scene_demo", "zone_id": "zone_focus",
                "actor_id": actor_ref.removeprefix("character:"), "source_type": "social_spatial_owner",
                "entity_id": target_lookup, "result_type": "action_resolution_result",
                "turn_id": str(getattr(execution_contract, "turn_id", "") or request_ref),
                "idempotency_key": str(getattr(execution_contract, "idempotency_key", "") or request_ref),
                "causation_id": str(getattr(execution_contract, "causation_id", "") or request_ref),
                "correlation_id": str(getattr(execution_contract, "correlation_id", "") or request_ref),
                "producer_ts": int(getattr(execution_contract, "producer_ts", 0) or 0),
                "resolution_status": "rejected", "settlement_status": "rejected",
                "error_code": "target_unavailable", "action_profile": request_type,
                "target_actor_id": target_lookup, "source_action_request_type": request_type,
            }
        receipt = owner.submit(
            actor_ref=actor_ref if actor_ref.startswith("character:") else f"character:{actor_ref}",
            target_ref=target_ref,
            action_profile=request_type,
            request_ref=request_ref,
            turn_id=str(getattr(execution_contract, "turn_id", "") or request_ref),
            idempotency_key=str(getattr(execution_contract, "idempotency_key", "") or request_ref),
            causation_id=str(getattr(execution_contract, "causation_id", "") or request_ref),
            correlation_id=str(getattr(execution_contract, "correlation_id", "") or request_ref),
            producer_ts=int(getattr(execution_contract, "producer_ts", 0) or 0),
            expected_revision_vector=dict(getattr(execution_contract, "expected_revision_vector", {}) or {}),
            expected_memory_revision_vector=dict(getattr(execution_contract, "expected_memory_revision_vector", {}) or {}),
            expected_snapshot_revision=int(getattr(execution_contract, "expected_snapshot_revision", 0) or 0),
        )
        if receipt.committed:
            event = owner.store.get_event(receipt.committed_event_ids[0])
            return _social_spatial_owner_result(event.payload)
    return {
        "request_ref": request_ref,
        "result_id": f"action_resolution:{request_ref}",
        "room_id": "room_demo",
        "scene_id": "scene_demo",
        "zone_id": "zone_focus",
        "actor_id": execution_contract.actor_id,
        "source_type": "system",
        "entity_id": target_actor_id,
        "result_type": "action_resolution_result",
        "causation_id": execution_contract.causation_id,
        "correlation_id": execution_contract.correlation_id,
        "turn_id": execution_contract.turn_id,
        "idempotency_key": execution_contract.idempotency_key,
        "expected_revision_vector": dict(execution_contract.expected_revision_vector),
        "expected_memory_revision_vector": dict(
            execution_contract.expected_memory_revision_vector
        ),
        "expected_snapshot_revision": execution_contract.expected_snapshot_revision,
        "producer_ts": execution_contract.producer_ts + 1,
        "resolution_status": "accepted",
        "resolved_entities": [target_actor_id] if target_actor_id else [],
        "applied_state_changes": ["social_spatial_state_result"],
        "stable_state_summary": f"{request_type} accepted",
        "settlement_status": "accepted",
        "target_actor_id": target_actor_id,
        "action_profile": request_type,
        "source_action_request_type": request_type,
    }


def _publish_world_result_authority_event(
    result: WorldResultBase,
    *,
    source_event: object,
) -> list[dict[str, object]]:
    if (getattr(result, "read_content", None) and getattr(result, "read_source_ref", None)
        and result.actor_id == getattr(source_event, "actor_id", None)):
        character_agent_runtime.record_settlement_result(
            actor_id=result.actor_id, producer_ts=result.producer_ts, payload=result.model_dump(exclude_none=True))
    authority_event = authority_event_adapter.world_result_event(result, source_event=source_event)
    frontend_authority_event_projector.handle_event(authority_event)
    authority_event_bus.publish(authority_event)
    event_trace.record(authority_event.event_type)
    return _drain_frontend_authority_events()


def _publish_candidate_authority_event(event: ConversationCandidateEvent) -> list[dict[str, object]]:
    authority_event = authority_event_adapter.conversation_candidate_event(event)
    frontend_authority_event_projector.handle_event(authority_event)
    authority_event_bus.publish(authority_event)
    event_trace.record(authority_event.event_type)
    return _drain_frontend_authority_events()


def _publish_state_machine_transition_authority_event(event: object) -> list[dict[str, object]]:
    authority_event = authority_event_adapter.state_machine_transition_event(event)
    frontend_authority_event_projector.handle_event(authority_event)
    authority_event_bus.publish(authority_event)
    event_trace.record(authority_event.event_type)
    return _drain_frontend_authority_events()


def _drain_frontend_authority_events() -> list[dict[str, object]]:
    return frontend_authority_event_projector.drain()


def _finalize_outbound_messages(messages: list[dict[str, object]]) -> list[dict[str, object]]:
    messages.extend(_drain_frontend_authority_events())
    messages = _insert_character_agent_execution_after_siming(messages)
    messages.extend(_observatory_messages_from_outbound(messages))
    messages = _move_authority_events_to_tail(messages)
    _emit_debug_from_messages(messages)
    return messages


def _move_authority_events_to_tail(messages: list[dict[str, object]]) -> list[dict[str, object]]:
    authority_events = [message for message in messages if message.get("message_type") == "authority_event"]
    if not authority_events:
        return messages
    non_authority_events = [message for message in messages if message.get("message_type") != "authority_event"]
    return non_authority_events + authority_events


def _insert_character_agent_execution_after_siming(messages: list[dict[str, object]]) -> list[dict[str, object]]:
    ordered: list[dict[str, object]] = []
    for message in messages:
        ordered.append(message)
        if message.get("message_type") == "siming_output":
            payload = message.get("payload", {})
            authority_event_id = str(payload.get("authority_event_id", "") or "") if isinstance(payload, dict) else ""
            ordered.extend(_drain_siming_character_dispatch_messages(authority_event_id))
    return ordered


def _publish_debug_event(event: dict[str, object]) -> None:
    debug_stream.publish(event)


def _publish_route_event(event: RawFactEvent | VisualFactEvent, messages: list[dict[str, object]]) -> None:
    if not messages:
        return
    first = messages[0]
    if first.get("message_type") != "ack":
        return
    payload = first.get("payload", {})
    if not isinstance(payload, dict):
        return
    route = str(payload.get("route", "unknown"))
    producer_ts = int(getattr(event, "producer_ts", 0))
    actor_id = None
    if isinstance(event, RawFactEvent):
        actor_id = event.source.actor_id or None
    else:
        actor_id = event.actor_id
    _publish_debug_event(
        build_debug_event(
            producer_ts=producer_ts,
            domain="backend",
            stage="fact_routed",
            actor_id=actor_id,
            summary=summarize_backend_route(event, route),
            detail={"route": route, "fact_family": getattr(event, "fact_family", "visual_fact"), "fact_type": event.fact_type},
        )
    )


def _ensure_runtime_snapshot_messages(event: MoveIntent | DialogueSubmit | InteractIntent | FocusTargetChange) -> list[dict[str, object]]:
    return _ensure_runtime_snapshot(
        actor_id=event.actor_id,
        room_id=event.room_id,
        scene_id=event.scene_id,
        zone_id=event.zone_id,
        producer_ts=event.producer_ts,
    )


def _ensure_runtime_snapshot_for_visual_fact(event: VisualFactEvent) -> list[dict[str, object]]:
    return _ensure_runtime_snapshot(
        actor_id=event.actor_id,
        room_id=event.room_id,
        scene_id=event.scene_id,
        zone_id=event.zone_id,
        producer_ts=event.producer_ts,
    )


def _build_visual_fact_handler_context() -> VisualFactHandlerContext:
    return VisualFactHandlerContext(
        conversation_relation_service=conversation_relation_service,
        event_trace=event_trace,
        ensure_runtime_snapshot_for_event=_ensure_runtime_snapshot_for_visual_fact,
        project_runtime_delta=_project_runtime_delta,
        candidate_messages=_candidate_messages,
        publish_visual_fact=_publish_visual_fact_authority_event,
    )


def _ensure_runtime_snapshot(*, actor_id: str, room_id: str, scene_id: str, zone_id: str, producer_ts: int) -> list[dict[str, object]]:
    if character_runtime_state_service.get_snapshot(actor_id) is not None:
        return []

    snapshot = character_runtime_state_service.get_or_create_snapshot(
        actor_id=actor_id,
        room_id=room_id,
        scene_id=scene_id,
        zone_id=zone_id,
        producer_ts=producer_ts,
    )
    event_trace.record("character_runtime_state_snapshot")
    return [_as_envelope("character_runtime_state_snapshot", snapshot.model_dump())]


def _project_runtime_delta(actor_id: str, fallback_producer_ts: int) -> dict[str, object] | None:
    projection = conversation_relation_service.project_runtime_state(actor_id)
    if not isinstance(projection, dict):
        return None

    runtime_delta = character_runtime_state_service.apply_runtime_projection(
        actor_id=actor_id,
        room_id=str(projection.get("room_id", "")),
        scene_id=str(projection.get("scene_id", "")),
        zone_id=str(projection.get("zone_id", "")),
        producer_ts=int(projection.get("producer_ts", fallback_producer_ts)),
        current_focus_target=str(projection.get("current_focus_target", "")),
        current_attention_source=str(projection.get("current_attention_source", "")),
        nearby_actor_refs=[str(entry) for entry in projection.get("nearby_actor_refs", [])],
        nearby_object_refs=[str(entry) for entry in projection.get("nearby_object_refs", [])],
        nearby_environment_refs=[str(entry) for entry in projection.get("nearby_environment_refs", [])],
        conversation_candidate_refs=[str(entry) for entry in projection.get("conversation_candidate_refs", [])],
        engagement_pressure=str(projection.get("engagement_pressure", "")),
        privacy_risk_hint=str(projection.get("privacy_risk_hint", "")),
    )
    if runtime_delta is None:
        return None

    event_trace.record("character_runtime_state_delta")
    return _as_envelope("character_runtime_state_delta", runtime_delta.model_dump(exclude_none=True))


def _candidate_messages(candidate: object) -> list[dict[str, object]]:
    from app.models.runtime_state import ConversationCandidateEvent

    if not isinstance(candidate, ConversationCandidateEvent):
        return []
    if os.environ.get("SIMING_HEAVENLY_AUTOTEST_SETUP") == "1":
        return []
    if not conversation_relation_service.should_emit_candidate(candidate):
        return []

    event_trace.record("conversation_candidate_event")
    conversation_relation_service.apply_candidate_summary(candidate)
    runtime_delta = _project_runtime_delta(candidate.actor_id, candidate.producer_ts)
    messages = _publish_candidate_authority_event(candidate)
    if runtime_delta is not None:
        insert_index = 1 if messages and messages[0].get("message_type") == "conversation_candidate_event" else len(messages)
        messages.insert(insert_index, runtime_delta)
    return messages


def _emit_debug_from_messages(messages: list[dict[str, object]]) -> None:
    for message in messages:
        message_type = str(message.get("message_type", ""))
        payload = message.get("payload", {})
        if not isinstance(payload, dict):
            continue
        producer_ts = int(payload.get("producer_ts", 0) or 0)
        if message_type == "character_runtime_state_delta":
            actor_id = str(payload.get("actor_id", ""))
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="character",
                    stage="character_interpretation_updated",
                    actor_id=actor_id,
                    summary=summarize_character_interpretation(actor_id, payload),
                    detail=payload,
                )
            )
        elif message_type == "conversation_candidate_event":
            actor_id = str(payload.get("actor_id", ""))
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="character",
                    stage="character_candidate_updated",
                    actor_id=actor_id,
                    summary=summarize_character_candidate(actor_id, payload),
                    detail=payload,
                )
            )
        elif message_type == "dialogue_response":
            actor_id = str(payload.get("actor_id", ""))
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="character",
                    stage="character_output_emitted",
                    actor_id=actor_id,
                    summary=summarize_character_output(actor_id, message_type, payload),
                    detail=payload,
                )
            )
        elif message_type == "spatial_access_runtime_state_snapshot":
            actor_id = str(payload.get("actor_id", ""))
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="character",
                    stage="character_interpretation_updated",
                    actor_id=actor_id,
                    summary=summarize_character_interpretation(actor_id, payload),
                    detail=payload,
                )
            )
        elif message_type == "world_result":
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="world",
                    stage="world_result_emitted",
                    actor_id=str(payload.get("actor_id", "")) or None,
                    summary=summarize_world_result(payload),
                    detail=payload,
                )
            )
        elif message_type == "state_machine_transition":
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="world",
                    stage="world_result_emitted",
                    actor_id=None,
                    summary="状态机转移：%s %s -> %s。"
                    % (
                        str(payload.get("entity_id", "") or "entity"),
                        str(payload.get("from_state", "") or "unknown"),
                        str(payload.get("to_state", "") or "unknown"),
                    ),
                    detail=payload,
                )
            )
        elif message_type == "siming_output":
            target_actor_id = str(payload.get("target_actor_id", "")) or None
            if target_actor_id:
                _publish_debug_event(
                    build_debug_event(
                        producer_ts=producer_ts,
                        domain="character",
                        stage="character_input_received",
                        actor_id=target_actor_id,
                        summary=summarize_character_input_from_siming_output(payload),
                        detail=payload,
                    )
                )
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="siming",
                    stage="siming_output_emitted",
                    actor_id=target_actor_id,
                    summary=summarize_siming_output(payload),
                    detail=payload,
                )
            )
        elif message_type == "character_agent_debug_event":
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="character",
                    stage=str(payload.get("stage", "") or ""),
                    actor_id=str(payload.get("actor_id", "")) or None,
                    summary=str(payload.get("summary", "") or ""),
                    detail=payload,
                )
            )
        elif message_type == "character_agent_debug_snapshot":
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="character",
                    stage="character_observatory_snapshot",
                    actor_id=str(payload.get("actor_id", "")) or None,
                    summary=str(payload.get("why_now_summary", "") or payload.get("decision_summary", "") or ""),
                    detail=payload,
                )
            )
        elif message_type == "siming_debug_snapshot":
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="siming",
                    stage="siming_observatory_snapshot",
                    actor_id=None,
                    summary=str(payload.get("reason_summary", "") or payload.get("fairness_summary", "") or ""),
                    detail=payload,
                )
            )
        elif message_type == "world_outcome_trace":
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="world",
                    stage="world_outcome_trace",
                    actor_id=str(payload.get("actor_id", "")) or None,
                    summary=str(payload.get("dramatic_consequence_summary", "") or ""),
                    detail=payload,
                )
            )
        elif message_type == "script_beat_event":
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="world",
                    stage="script_beat_event",
                    actor_id=None,
                    summary=str(payload.get("dramatic_summary", "") or ""),
                    detail=payload,
                )
            )
        elif message_type == "scheduling_round_trace":
            _publish_debug_event(
                build_debug_event(
                    producer_ts=producer_ts,
                    domain="world",
                    stage="scheduling_round_trace",
                    actor_id=str(payload.get("lead_actor_id", "")) or None,
                    summary=str(payload.get("round_summary", "") or ""),
                    detail=payload,
                )
            )


def _observatory_messages_from_outbound(messages: list[dict[str, object]]) -> list[dict[str, object]]:
    extras: list[dict[str, object]] = []
    extras.extend(_public_actor_observatory_message(message) for message in character_agent_runtime.drain_observatory_messages())
    extras.extend(siming_event_pipeline.drain_observatory_messages())
    actor_events: list[dict[str, object]] = []
    siming_events: list[dict[str, object]] = []
    world_events: list[dict[str, object]] = []
    for message in messages:
        message_type = str(message.get("message_type", "") or "")
        payload = message.get("payload", {})
        if not isinstance(payload, dict):
            continue
        if message_type == "world_result":
            for world_message in _world_outcome_observatory_messages_from_payload(payload):
                extras.append(world_message)
                world_payload = world_message.get("payload", {})
                if world_message.get("message_type") == "world_outcome_trace" and isinstance(world_payload, dict):
                    world_events.append(world_payload)
    for message in extras:
        payload = message.get("payload", {})
        if not isinstance(payload, dict):
            continue
        if message.get("message_type") == "character_agent_debug_event":
            actor_events.append(payload)
        elif message.get("message_type") == "siming_debug_event":
            siming_events.append(payload)
    extras.extend(_scheduling_round_trace_messages_from_actor_events(actor_events))
    extras.extend(_script_beat_messages_from_observatory_events(actor_events, siming_events, world_events))
    return extras


def _public_actor_observatory_message(message: dict[str, object]) -> dict[str, object]:
    payload = message.get("payload", {})
    if not isinstance(payload, dict):
        return message
    if message.get("message_type") == "character_agent_debug_snapshot":
        # 公开观测保留协议形状；人物私有记忆正文不进入房间广播。
        return {**message, "payload": {**payload, "memory_summary": ""}}
    if message.get("message_type") == "character_agent_debug_event" and payload.get("stage") == "dialogue_writeback":
        detail = payload.get("detail", {})
        if isinstance(detail, dict) and "expression_delivery_plan" in detail:
            public_detail = {key: value for key, value in detail.items()
                if key != "expression_delivery_plan"}
            return {**message, "payload": {**payload, "detail": public_detail}}
    if message.get("message_type") == "character_agent_debug_event" and payload.get("stage") == "settlement_result":
        detail = payload.get("detail", {})
        if isinstance(detail, dict):
            public_detail = {key: value for key, value in detail.items()
                if key not in {"read_content", "read_source_ref"}}
            if isinstance(public_detail.get("detail"), dict):
                public_detail["detail"] = {key: value for key, value in public_detail["detail"].items()
                    if key not in {"read_content", "read_source_ref"}}
            return {**message, "payload": {**payload, "detail": public_detail}}
    return message


def _world_outcome_observatory_messages_from_payload(payload: dict[str, object]) -> list[dict[str, object]]:
    world_event = world_outcome_debug_projection.project(message_type="world_result", payload=payload)
    return [
        {
            "message_type": "world_outcome_trace",
            "payload": world_event.model_dump(exclude_none=True),
        },
    ]


def _scheduling_round_trace_messages_from_actor_events(
    actor_events: list[dict[str, object]],
) -> list[dict[str, object]]:
    traces: list[dict[str, object]] = []
    seen_round_ids: set[int] = set()
    for event in actor_events:
        if str(event.get("stage", "") or "") != "scheduling_round_state":
            continue
        detail = event.get("detail", {})
        if not isinstance(detail, dict):
            continue
        round_id = int(detail.get("round_id", 0) or 0)
        if round_id in seen_round_ids:
            continue
        seen_round_ids.add(round_id)
        traces.append(
            {
                "message_type": "scheduling_round_trace",
                "payload": dict(detail),
            }
        )
    return traces


def _script_beat_messages_from_observatory_events(
    actor_events: list[dict[str, object]],
    siming_events: list[dict[str, object]],
    world_events: list[dict[str, object]],
) -> list[dict[str, object]]:
    if not actor_events and not siming_events and not world_events:
        return []
    actor_models = [
        character_agent_debug_projection.project_stage_event(
            actor_id=str(event.get("actor_id", "") or ""),
            producer_ts=int(event.get("producer_ts", 0) or 0),
            stage=str(event.get("stage", "") or ""),
            summary=str(event.get("summary", "") or ""),
            focus_target=str(event.get("focus_target", "") or ""),
            intent_label=str(event.get("intent_label", "") or ""),
            participants=[str(value) for value in event.get("participants", [])],
            detail=dict(event.get("detail", {})) if isinstance(event.get("detail", {}), dict) else {},
        )
        for event in actor_events
        if str(event.get("actor_id", "") or "") != ""
    ]
    siming_models = [
        siming_debug_projection.project_event(
            source_event=_observatory_authority_event_from_payload(
                event,
                event_type="siming_debug_event",
                event_id=str(event.get("causation_id", "") or "siming_debug_event"),
            ),
            stage=str(event.get("stage", "") or ""),
            summary=str(event.get("summary", "") or ""),
            selected_path=str(event.get("selected_path", "") or ""),
            intervention_band=str(event.get("intervention_band", "") or ""),
            target_ref=str(event.get("target_ref", "") or ""),
            reason_summary=str(event.get("reason_summary", "") or ""),
            downstream_status=str(event.get("downstream_status", "") or ""),
            no_action_reason=str(event.get("no_action_reason", "") or ""),
        )
        for event in siming_events
    ]
    world_models = [
        world_outcome_debug_projection.project(message_type="world_result", payload=event)
        for event in world_events
    ]
    if not actor_models and not siming_models and not world_models:
        return []
    beat = script_beat_projection.project(actor_models, siming_models, world_models)
    return [
        {
            "message_type": "script_beat_event",
            "payload": beat.model_dump(exclude_none=True),
        }
    ]


def _observatory_authority_event_from_payload(
    payload: dict[str, object],
    *,
    event_type: str,
    event_id: str,
) -> AuthorityEvent:
    return AuthorityEvent(
        event_id=event_id,
        event_type=event_type,
        producer_ts=int(payload.get("producer_ts", 0) or 0),
        room_id=str(payload.get("room_id", "room_demo") or "room_demo"),
        scene_id=str(payload.get("scene_id", "scene_demo") or "scene_demo"),
        zone_id=str(payload.get("zone_id", "zone_focus") or "zone_focus"),
        source=AuthorityEventSource(
            layer="L2",
            system="siming.observatory",
            actor_id=str(payload.get("target_actor_id", "") or "") or None,
        ),
        routing=AuthorityEventRouting(
            audience_mode="targeted",
            routing_mode="event_type",
            target_ids=[],
        ),
        priority="p2",
        ttl=5000,
        durability="replayable",
        causation_id=str(payload.get("causation_id", "") or event_id),
        correlation_id=str(payload.get("correlation_id", "") or event_id),
        payload=dict(payload),
    )

# 显式组件接缝只供 child/组件测试；生产入口始终使用单 spawn child。
component_app = app
from app.services.runtime_asgi import create_runtime_app, RUNTIME_WEBSOCKET_PROTOCOL
app = create_runtime_app(component_app)
