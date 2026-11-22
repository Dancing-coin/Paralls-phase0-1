from app.character_agent.models.cognition_update import CharacterCognitionUpdate
from app.character_agent.models.decision_context import CandidateAdmissionEvidence, DecisionContext
from app.character_agent.models.cognition_proposal import CognitionProposal
from app.character_agent.models.dynamic_state import CharacterDynamicState
from app.character_agent.models.event_memory import CharacterEventMemoryRecord
from app.character_agent.models.goal_runtime import (
    CharacterActiveGoalFrame,
    CharacterGoalHint,
    CharacterGoalStateRecord,
)
from app.character_agent.models.higher_order_memory import CharacterHigherOrderMemoryRecord
from app.character_agent.models.knowledge_memory import CharacterKnowledgeMemoryRecord
from app.character_agent.models.memory_record_bundle import CharacterMemoryRecordBundle
from app.character_agent.models.mind_frame import (
    CharacterMindFrame,
    CharacterMindFrameTrigger,
    CognitionWorkspace,
    FrozenMindFrameEnvelope,
    L2InterpretationView,
    L3PlanningView,
    L4ExecutionView,
    MentalFactorProjectionCard,
    MindDeltaLedger,
    MindFrameLayer,
    MindFrameProvenance,
    WritebackView,
)
from app.character_agent.models.observation_memory import CharacterObservationMemoryRecord
from app.character_agent.models.social_memory import CharacterSocialMemoryRecord
from app.character_agent.models.working_memory_state import CharacterWorkingMemoryState
from app.character_agent.models.turn_context import (
    CharacterTurnContext,
    CharacterTurnReceipt,
    CharacterTurnStageEvent,
    TurnLifecycleError,
)
from app.character_agent.models.character_execution import (
    CharacterExecutionContract,
    CharacterExecutionFeedback,
    ExecutionAdmission,
    ExecutionFeedbackAdmission,
    ExecutionLifecycleReceipt,
)
from app.character_agent.models.self_state_snapshot import SelfStateSnapshot
from app.character_agent.models.external_percept_snapshot import ExternalPerceptSnapshot
from app.character_agent.models.action_execution_state import ActionExecutionState

__all__ = [
    "CharacterActiveGoalFrame",
    "CharacterCognitionUpdate",
    "CandidateAdmissionEvidence",
    "CognitionProposal",
    "DecisionContext",
    "CharacterDynamicState",
    "CharacterExecutionContract",
    "CharacterExecutionFeedback",
    "ExecutionAdmission",
    "ExecutionFeedbackAdmission",
    "ExecutionLifecycleReceipt",
    "SelfStateSnapshot",
    "ExternalPerceptSnapshot",
    "ActionExecutionState",
    "CharacterEventMemoryRecord",
    "CharacterGoalHint",
    "CharacterGoalStateRecord",
    "CharacterHigherOrderMemoryRecord",
    "CharacterKnowledgeMemoryRecord",
    "CharacterMemoryRecordBundle",
    "CharacterMindFrame",
    "CharacterMindFrameTrigger",
    "CharacterObservationMemoryRecord",
    "CharacterPrivateWorldSnapshot",
    "CharacterSocialMemoryRecord",
    "CharacterTurnContext",
    "CharacterTurnReceipt",
    "CharacterTurnStageEvent",
    "CharacterWorkingMemoryState",
    "CognitionWorkspace",
    "FrozenMindFrameEnvelope",
    "L2InterpretationView",
    "L3PlanningView",
    "L4ExecutionView",
    "MentalFactorProjectionCard",
    "MindDeltaLedger",
    "MindFrameLayer",
    "MindFrameProvenance",
    "WritebackView",
    "TurnLifecycleError",
]


def __getattr__(name: str) -> object:
    if name == "CharacterPrivateWorldSnapshot":
        from app.character_agent.models.private_world_snapshot import CharacterPrivateWorldSnapshot

        return CharacterPrivateWorldSnapshot
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
