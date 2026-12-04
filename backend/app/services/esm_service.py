import hashlib
import json
import math
from copy import copy
from threading import RLock

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.event_schema_registry import EventSchemaRegistration
from app.gameplay.models import AppendBatchResult
from app.gameplay.settlement_plan import build_multi_stream_atomic_event_batch

from app.contracts.l1.action_request import ActionRequest
from app.models.environment_request import EnvironmentRequest
from app.models.environment_proposal import EnvironmentProposal
from app.models.feasibility_response import FeasibilityResponse
from app.models.constraint_probe import ConstraintProbe, ConstraintStateResult as ProbeConstraintStateResult
from app.models.environment_target import EnvironmentTargetConstraints
from app.models.esm_execution_state import ExecutionConfirmation
from app.models.player_input import InteractIntent
from app.models.environment_field import EnvironmentFieldState
from app.models.state_machine_transition import StateMachineTransitionEvent
from app.models.world_result import (
    ActionResolutionResult,
    BodyStateResult,
    ConstraintStateResult,
    EnvironmentStateResult,
    ObjectStateResult,
)


ESM_OBJECT_SETTLEMENT_SCHEMA = EventSchemaRegistration(
    "gameplay.esm.object_settled", 1, "sha256:esm:object-settled:v1",
)


class ESMService:
    LEARNING_DISCLOSURE_SCHEMA = EventSchemaRegistration(
        "gameplay.esm.personal_action_disclosed", 1, "sha256:esm:personal-action-disclosed:v1",
    )
    INTERACTION_RANGE = 3.0
    WORKBENCH_HISTORY_LIMIT = 2
    SUPPORTED_ENVIRONMENT_CHANGE_TYPES = {"light_level_drop", "light_level_restore", "thermal_level_rise", "smoke_density_rise", "noise_level_rise"}
    UNSUPPORTED_ENVIRONMENT_CHANGE_TYPES = {"thermal_spike"}
    ENVIRONMENT_EFFECTS: dict[str, dict[str, str]] = {
        "light_level_drop": {"light_level": "low", "noise_level": "elevated", "thermal_level": "warm", "smoke_density": "light", "visibility_level": "reduced"},
        "light_level_restore": {},
        "thermal_level_rise": {"thermal_level": "hot"},
        "smoke_density_rise": {"smoke_density": "dense", "visibility_level": "reduced"},
        "noise_level_rise": {"noise_level": "loud"},
    }
    OBJECT_POSITIONS: dict[str, tuple[float, float, float]] = {
        "obj_letter": (0.0, 0.95, -2.0),
        "obj_plaque": (-2.2, 1.2, -2.0),
        "obj_lamp_switch": (2.2, 1.2, -2.0),
        # Keep authority geometry aligned with the live MainDemo instance:
        # ArchiveDoorPhysical is placed at (0, 1.2, -8.8).
        "obj_archive_door": (0.0, 1.2, -8.8),
        "obj_worktable": (-0.9, 0.85, -2.0),
        "obj_observation_bench": (15.4, 0.7, -6.6),
    }
    # An interaction target is not authoritative merely because a Godot node
    # names it. The main demo's small policy catalog keeps the authority
    # boundary explicit while broader object-family ownership is still pending.
    INTERACTION_POLICIES: dict[str, dict[str, object]] = {
        # Shared orchestration fixture; production scene objects remain explicit below.
        "obj_box": {
            "allowed_interactions": {"inspect", "take_object", "move_obstacle", "contact", "push", "grab"},
            "machine_id": "generic_object",
            "affordances": ["inspect", "take_object", "move_obstacle", "contact", "push", "grab"],
            "occludes": False,
            "environment_transition": "none",
        },
        "obj_letter": {
            "allowed_interactions": {"inspect", "read", "destroy"},
            "machine_id": "visibility",
            "affordances": ["inspect", "read"],
            "occludes": False,
            "environment_transition": "alert_lamp",
            "initial_state": "partially_visible",
            "stateful": True,
            "transitions": {
                "inspect": {
                    "previous_state": "partially_visible",
                    "current_state": "visible",
                },
                "read": {
                    "previous_state": "partially_visible",
                    "current_state": "visible",
                },
                "destroy": {
                    "previous_state": "visible",
                    "current_state": "removed_from_surface",
                },
            },
        },
        "obj_plaque": {
            "allowed_interactions": {"inspect", "read"},
            "machine_id": "visibility",
            "previous_state": "partially_visible",
            "current_state": "visible",
            "affordances": ["inspect", "read"],
            "occludes": False,
            "environment_transition": "none",
        },
        "obj_lamp_switch": {
            "allowed_interactions": {"press"},
            "machine_id": "switch",
            "previous_state": "idle",
            "current_state": "activated",
            "affordances": ["press"],
            "occludes": False,
            "environment_transition": "alert_lamp",
        },
        "obj_archive_door": {
            "allowed_interactions": {"open", "close"},
            "machine_id": "door",
            "affordances": ["open", "close"],
            "occludes": False,
            "environment_transition": "none",
            "initial_state": "closed",
            "stateful": True,
            "transitions": {
                "open": {"previous_state": "closed", "current_state": "open"},
                "close": {"previous_state": "open", "current_state": "closed"},
            },
        },
        "obj_worktable": {
            "allowed_interactions": {"use", "finish_use"},
            "machine_id": "work_surface",
            "affordances": ["use", "finish_use"],
            "occludes": False,
            "environment_transition": "none",
            "initial_state": "ready",
            "stateful": True,
            "transitions": {
                "use": {"previous_state": "ready", "current_state": "engaged"},
                "finish_use": {"previous_state": "engaged", "current_state": "ready"},
            },
        },
        "obj_observation_bench": {
            "allowed_interactions": {"sit", "stand"},
            "machine_id": "seat_occupancy",
            "affordances": ["sit", "stand"],
            "occludes": False,
            "environment_transition": "none",
            "initial_state": "available",
            "stateful": True,
            "actor_scoped": True,
            "transitions": {
                "sit": {
                    "previous_state": "available",
                    "current_state": "occupied",
                    "owner_requirement": "unclaimed",
                    "owner_effect": "claim",
                    "body_state_class": "posture",
                    "body_previous_state": "standing",
                    "body_current_state": "seated",
                },
                "stand": {
                    "previous_state": "occupied",
                    "current_state": "available",
                    "owner_requirement": "actor_is_owner",
                    "owner_effect": "release",
                    "body_state_class": "posture",
                    "body_previous_state": "seated",
                    "body_current_state": "standing",
                },
            },
        },
    }
    STATE_MACHINE_TEMPLATES: dict[str, dict[str, object]] = {
        "burning": {
            "machine_id": "burning",
            "entity_type": "object",
            "state_list": [
                {
                    "state_id": "idle",
                    "display_name": "Idle",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "heated",
                    "display_name": "Heated",
                    "is_terminal": False,
                    "is_stable": False,
                    "material_requirements": ["burnable"],
                },
                {
                    "state_id": "burning",
                    "display_name": "Burning",
                    "is_terminal": False,
                    "is_stable": False,
                    "material_requirements": ["burnable"],
                },
                {
                    "state_id": "charred",
                    "display_name": "Charred",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": ["burnable"],
                },
                {
                    "state_id": "extinguished",
                    "display_name": "Extinguished",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": ["burnable"],
                },
            ],
            "transition_list": [
                {
                    "from_state": "idle",
                    "to_state": "heated",
                    "trigger_type": "heat_applied",
                    "constraint_checks": ["material_constraint"],
                    "effect_profile": "temperature_rise",
                    "cooldown_ms": 0,
                },
                {
                    "from_state": "heated",
                    "to_state": "burning",
                    "trigger_type": "ignite",
                    "constraint_checks": ["material_constraint"],
                    "effect_profile": "smoke_and_flame",
                    "cooldown_ms": 0,
                },
            ],
            "entry_effects": ["smoke_density_delta"],
            "exit_effects": ["visibility_change"],
            "stable_state_tags": ["idle", "charred", "extinguished"],
        },
        "lock": {
            "machine_id": "lock",
            "entity_type": "object",
            "state_list": [
                {
                    "state_id": "locked",
                    "display_name": "Locked",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "unlocked",
                    "display_name": "Unlocked",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "jammed",
                    "display_name": "Jammed",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "broken",
                    "display_name": "Broken",
                    "is_terminal": True,
                    "is_stable": True,
                    "material_requirements": [],
                },
            ],
            "transition_list": [
                {
                    "from_state": "locked",
                    "to_state": "unlocked",
                    "trigger_type": "unlock",
                    "constraint_checks": ["lock_state_constraint"],
                    "effect_profile": "access_open",
                    "cooldown_ms": 0,
                }
            ],
            "entry_effects": ["lock_feedback"],
            "exit_effects": [],
            "stable_state_tags": ["locked", "unlocked", "jammed", "broken"],
        },
        "visibility": {
            "machine_id": "visibility",
            "entity_type": "object",
            "state_list": [
                {
                    "state_id": "hidden",
                    "display_name": "Hidden",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "partially_visible",
                    "display_name": "Partially Visible",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "visible",
                    "display_name": "Visible",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "removed_from_surface",
                    "display_name": "Removed From Surface",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
            ],
            "transition_list": [
                {
                    "from_state": "hidden",
                    "to_state": "partially_visible",
                    "trigger_type": "light_level_change",
                    "constraint_checks": ["occlusion_constraint"],
                    "effect_profile": "visibility_raise",
                    "cooldown_ms": 0,
                }
            ],
            "entry_effects": ["visibility_change"],
            "exit_effects": [],
            "stable_state_tags": ["hidden", "partially_visible", "visible", "removed_from_surface"],
        },
        "integrity": {
            "machine_id": "integrity",
            "entity_type": "object",
            "state_list": [
                {
                    "state_id": "intact",
                    "display_name": "Intact",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "disturbed",
                    "display_name": "Disturbed",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "cracked",
                    "display_name": "Cracked",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "broken",
                    "display_name": "Broken",
                    "is_terminal": True,
                    "is_stable": True,
                    "material_requirements": [],
                },
            ],
            "transition_list": [
                {
                    "from_state": "intact",
                    "to_state": "disturbed",
                    "trigger_type": "apply_force",
                    "constraint_checks": ["material_constraint"],
                    "effect_profile": "integrity_loss",
                    "cooldown_ms": 0,
                }
            ],
            "entry_effects": ["integrity_feedback"],
            "exit_effects": [],
            "stable_state_tags": ["intact", "disturbed", "cracked", "broken"],
        },
        "moisture": {
            "machine_id": "moisture",
            "entity_type": "object",
            "state_list": [
                {
                    "state_id": "dry",
                    "display_name": "Dry",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "damp",
                    "display_name": "Damp",
                    "is_terminal": False,
                    "is_stable": False,
                    "material_requirements": ["absorbs_moisture"],
                },
                {
                    "state_id": "wet",
                    "display_name": "Wet",
                    "is_terminal": False,
                    "is_stable": False,
                    "material_requirements": ["absorbs_moisture"],
                },
                {
                    "state_id": "soaked",
                    "display_name": "Soaked",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": ["absorbs_moisture"],
                },
                {
                    "state_id": "drying",
                    "display_name": "Drying",
                    "is_terminal": False,
                    "is_stable": False,
                    "material_requirements": ["absorbs_moisture"],
                },
            ],
            "transition_list": [
                {
                    "from_state": "dry",
                    "to_state": "damp",
                    "trigger_type": "humidity_rise",
                    "constraint_checks": ["material_constraint"],
                    "effect_profile": "moisture_gain",
                    "cooldown_ms": 0,
                }
            ],
            "entry_effects": ["moisture_feedback"],
            "exit_effects": [],
            "stable_state_tags": ["dry", "soaked"],
        },
        "light_source": {
            "machine_id": "light_source",
            "entity_type": "environment",
            "state_list": [
                {
                    "state_id": "stable",
                    "display_name": "Stable",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "alerted",
                    "display_name": "Alerted",
                    "is_terminal": False,
                    "is_stable": False,
                    "material_requirements": [],
                },
            ],
            "transition_list": [
                {
                    "from_state": "stable",
                    "to_state": "alerted",
                    "trigger_type": "environment_request.light_level_drop",
                    "constraint_checks": [],
                    "effect_profile": "visibility_reduction",
                    "cooldown_ms": 0,
                },
                {
                    "from_state": "alerted",
                    "to_state": "stable",
                    "trigger_type": "environment_request.light_level_restore",
                    "constraint_checks": [],
                    "effect_profile": "visibility_restore",
                    "cooldown_ms": 0,
                }
            ],
            "entry_effects": ["light_level_delta", "visibility_change"],
            "exit_effects": [],
            "stable_state_tags": ["stable"],
        },
        "heat_source": {
            "machine_id": "heat_source",
            "entity_type": "environment",
            "state_list": [
                {
                    "state_id": "stable",
                    "display_name": "Stable",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "heated",
                    "display_name": "Heated",
                    "is_terminal": False,
                    "is_stable": False,
                    "material_requirements": [],
                },
            ],
            "transition_list": [
                {
                    "from_state": "stable",
                    "to_state": "heated",
                    "trigger_type": "environment_request.thermal_level_rise",
                    "constraint_checks": [],
                    "effect_profile": "thermal_rise",
                    "cooldown_ms": 0,
                }
            ],
            "entry_effects": ["thermal_level_delta"],
            "exit_effects": [],
            "stable_state_tags": ["stable"],
        },
        "smoke_source": {
            "machine_id": "smoke_source",
            "entity_type": "environment",
            "state_list": [
                {
                    "state_id": "stable",
                    "display_name": "Stable",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "smoke_rising",
                    "display_name": "Smoke Rising",
                    "is_terminal": False,
                    "is_stable": False,
                    "material_requirements": [],
                },
            ],
            "transition_list": [
                {
                    "from_state": "stable",
                    "to_state": "smoke_rising",
                    "trigger_type": "environment_request.smoke_density_rise",
                    "constraint_checks": [],
                    "effect_profile": "smoke_density_rise",
                    "cooldown_ms": 0,
                }
            ],
            "entry_effects": ["smoke_density_delta", "visibility_change"],
            "exit_effects": [],
            "stable_state_tags": ["stable"],
        },
        "noise_source": {
            "machine_id": "noise_source",
            "entity_type": "environment",
            "state_list": [
                {
                    "state_id": "stable",
                    "display_name": "Stable",
                    "is_terminal": False,
                    "is_stable": True,
                    "material_requirements": [],
                },
                {
                    "state_id": "noisy",
                    "display_name": "Noisy",
                    "is_terminal": False,
                    "is_stable": False,
                    "material_requirements": [],
                },
            ],
            "transition_list": [
                {
                    "from_state": "stable",
                    "to_state": "noisy",
                    "trigger_type": "environment_request.noise_level_rise",
                    "constraint_checks": [],
                    "effect_profile": "noise_rise",
                    "cooldown_ms": 0,
                }
            ],
            "entry_effects": ["noise_level_delta"],
            "exit_effects": [],
            "stable_state_tags": ["stable"],
        },
    }
    MATERIAL_TEMPLATES: dict[str, dict[str, object]] = {
        "wood": {
            "material_id": "wood",
            "flammability": "medium",
            "charring_rate": "medium",
            "moisture_absorption": "medium",
            "break_resistance": "medium",
        },
        "fabric": {
            "material_id": "fabric",
            "flammability": "high",
            "smoke_factor": "high",
            "moisture_absorption": "high",
            "visibility_occlusion_factor": "medium",
        },
        "metal": {
            "material_id": "metal",
            "heat_transfer_rate": "high",
            "break_resistance": "high",
            "burnable": False,
        },
        "glass": {
            "material_id": "glass",
            "break_threshold": "low",
            "visibility_transparency": "high",
            "burnable": False,
        },
    }

    def __init__(self, *, readable_records: dict[str, dict[str, object]] | None = None,
                 store: GameplayEventStore | None = None,
                 learning_disclosure_scopes: dict[tuple[str, str, str], str] | None = None) -> None:
        self._learning_disclosure_scopes = dict(learning_disclosure_scopes or {})
        for scope, world in self._learning_disclosure_scopes.items():
            if (not isinstance(scope, tuple) or len(scope) != 3
                    or any(not isinstance(part, str) or not part.strip() for part in (*scope, world))):
                raise ValueError("esm_learning_disclosure_scope_invalid")
        self._readable_records = {} if readable_records is None else readable_records
        self._environment_fields: dict[tuple[str, str], EnvironmentFieldState] = {}
        self._environment_targets: dict[tuple[str, str, str, str], EnvironmentTargetConstraints] = {}
        self._feasibility_templates = {
            change_type: FeasibilityResponse(
                response_id="template", proposal_ref="template", feasible=True, constraints=[],
                estimated_effect={
                    "temperature": "ambient", "humidity": "stable", "light_level": "normal",
                    "thermal_level": "neutral", "noise_level": "quiet", "smoke_density": "clear",
                    "visibility_level": "clear", **effects,
                },
                producer_ts=0, causation_id="template", correlation_id="template",
            )
            for change_type, effects in self.ENVIRONMENT_EFFECTS.items()
        }
        self._environment_lock = RLock()
        self._latest_environment_result: EnvironmentStateResult | None = None
        self._latest_state_machine_transition: StateMachineTransitionEvent | None = None
        self._latest_environment_request: ActionRequest | None = None
        self._latest_environment_resolution: ActionResolutionResult | ConstraintStateResult | None = None
        self._recent_environment_requests: list[ActionRequest] = []
        self._recent_environment_resolutions: list[ActionResolutionResult | ConstraintStateResult] = []
        self._recent_environment_results: list[EnvironmentStateResult] = []
        self._recent_state_machine_transitions: list[StateMachineTransitionEvent] = []
        self._registered_interaction_states: dict[tuple[str, str, str, str], str] = {}
        self._registered_interaction_revisions: dict[tuple[str, str, str, str], int] = {}
        self._registered_interaction_owners: dict[tuple[str, str, str, str], str] = {}
        self._canonical_interaction_settlements: dict[
            str, tuple[tuple[object, ...], ActionResolutionResult | ConstraintStateResult]
        ] = {}
        self._object_store = store
        self._object_lock = RLock()
        self._object_revisions: dict[str, int] = {}
        self._object_receipts: dict[str, tuple[str, ActionResolutionResult, AppendBatchResult]] = {}
        self._restore_object_settlements()

    _OBJECT_STREAM_PREFIX = "gameplay:esm:object:"
    _OBJECT_PRINCIPAL = "authority:esm:object"
    _OBJECT_EVENT = "gameplay.esm.object_settled"

    @staticmethod
    def _object_digest(value: object) -> str:
        return "sha256:" + hashlib.sha256(json.dumps(
            value, sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")).hexdigest()

    @classmethod
    def _object_stream(cls, scope: tuple[str, str, str, str]) -> str:
        return cls._OBJECT_STREAM_PREFIX + cls._object_digest(scope)[7:]

    def _restore_object_settlements(self) -> None:
        if self._object_store is None:
            return
        for stream in sorted(self._object_store.get_stream_heads()):
            if not stream.startswith(self._OBJECT_STREAM_PREFIX):
                continue
            for event in self._object_store.read_stream(
                stream, from_revision=self._object_revisions.get(stream, 0) + 1,
            ):
                tx = self._object_store.get_transaction(event.transaction_id)
                p = event.payload
                try:
                    request = ActionRequest.model_validate(p["request"])
                    scope = (request.room_id, request.scene_id, request.zone_id, request.target_object_id)
                    digest = self._object_digest(request.model_dump(mode="json"))
                    result = ActionResolutionResult.model_validate(p["result"])
                    receipt = self._object_store.get_by_idempotency(self._OBJECT_PRINCIPAL, request.idempotency_key)
                    rebuilt = build_multi_stream_atomic_event_batch(
                        command_id=event.command_id, principal_ref=self._OBJECT_PRINCIPAL,
                        expected_revisions={stream: event.stream_revision - 1},
                        event_specs={stream: ((self._OBJECT_EVENT, p),)},
                        event_visibility_policies={stream: ("authority_only",)},
                        idempotency_key=request.idempotency_key, causation_id=request.causation_id,
                        correlation_id=request.correlation_id,
                        read_stream_revisions=tx.read_stream_revisions if tx is not None else {},
                    )
                    rebuilt.events[0].stream_revision = event.stream_revision
                    rebuilt.events[0].global_sequence = event.global_sequence
                    if (tx != rebuilt or event != rebuilt.events[0] or not request.turn_id
                            or not request.idempotency_key or stream != self._object_stream(scope)
                            or event.stream_revision != self._object_revisions.get(stream, 0) + 1
                            or p["request_digest"] != digest
                            or result.settlement_status != "committed"
                            or result.settlement_id != event.transaction_id
                            or result.idempotency_key != request.idempotency_key
                            or result.turn_id != request.turn_id
                            or result.actor_id != request.actor_id
                            or result.target_object_id != request.target_object_id
                            or (result.room_id, result.scene_id, result.zone_id) != scope[:3]
                            or receipt is None or not receipt.committed
                            or receipt.transaction_id != event.transaction_id
                            or receipt.command_id != event.command_id
                            or receipt.committed_event_ids != [event.event_id]
                            or receipt.resulting_stream_revisions != {stream: event.stream_revision}
                            or receipt.global_sequence_range != (event.global_sequence, event.global_sequence)
                            or request.idempotency_key in self._object_receipts
                            or not isinstance(p["current_state"], str)):
                        raise ValueError("object receipt invalid")
                except (KeyError, TypeError, ValueError) as exc:
                    raise ValueError("esm_object_recovery_invalid") from exc
                self._registered_interaction_states[scope] = p["current_state"]
                self._object_revisions[stream] = event.stream_revision
                self._object_receipts[request.idempotency_key] = (digest, result, receipt)

    def find_object_settlement(self, event: InteractIntent, *, action_request: ActionRequest
                               ) -> tuple[ActionResolutionResult, AppendBatchResult] | None:
        """Recover only the original canonical request, before transient admission."""
        if self._object_store is None:
            raise ValueError("esm_object_store_required")
        expected = self.build_action_request(event)
        bound_fields = ("request_type", "room_id", "scene_id", "zone_id", "actor_id",
            "action_type", "action_profile", "target_object_id", "target_entity_refs",
            "turn_id", "idempotency_key", "payload")
        if (not event.turn_id or not event.execution_contract_ref
                or any(getattr(action_request, f) != getattr(expected, f) for f in bound_fields)):
            raise ValueError("interaction request does not match event")
        with self._object_lock:
            self._restore_object_settlements()
            prior = self._object_receipts.get(action_request.idempotency_key)
            if prior is None:
                return None
            if prior[0] != self._object_digest(action_request.model_dump(mode="json")):
                raise ValueError("esm_object_idempotency_conflict")
            return prior[1].model_copy(deep=True), prior[2].model_copy(deep=True)

    def settle_object_interaction(
        self, event: InteractIntent, *, action_request: ActionRequest,
        actor_position: tuple[float, float, float] | None,
        read_stream_revisions: dict[str, int] | None = None,
    ) -> tuple[ActionResolutionResult | ConstraintStateResult, AppendBatchResult | None]:
        """Commit object-only effects. The internal caller owns source admission.

        Supplied coordinates are not proof of arrival. Production callers must
        establish range provenance and execution authorization before this API.
        """
        if self._object_store is None:
            raise ValueError("esm_object_store_required")
        request = action_request.model_copy(deep=True)
        event = event.model_copy(deep=True)
        reads = dict(read_stream_revisions or {})
        if not all((request.turn_id, request.idempotency_key, request.room_id,
                    request.scene_id, request.zone_id, request.actor_id)):
            raise ValueError("esm_object_canonical_request_required")
        expected = self.build_action_request(event)
        bound_fields = ("request_type", "room_id", "scene_id", "zone_id", "actor_id",
            "action_type", "action_profile", "target_object_id", "target_entity_refs",
            "turn_id", "idempotency_key", "payload")
        if any(getattr(request, field) != getattr(expected, field) for field in bound_fields):
            raise ValueError("interaction request does not match event")
        digest = self._object_digest(request.model_dump(mode="json"))
        with self._object_lock:
            self._restore_object_settlements()
            prior = self._object_receipts.get(request.idempotency_key)
            if prior is not None:
                if prior[0] != digest:
                    raise ValueError("esm_object_idempotency_conflict")
                return prior[1].model_copy(deep=True), prior[2].model_copy(deep=True)
            if (not isinstance(actor_position, (tuple, list)) or len(actor_position) != 3
                    or any(type(x) not in (int, float) or not math.isfinite(x) for x in actor_position)):
                raise ValueError("esm_object_position_required")
            # Other policies require separate environment, body or physical owners.
            if ((event.target_object_id, event.interaction_type) not in {
                    ("obj_plaque", "inspect"), ("obj_worktable", "use"),
                    ("obj_worktable", "finish_use")}):
                raise ValueError("esm_object_only_route_required")
            policy = self.interaction_policy_for(
                event.target_object_id, event.interaction_type, room_id=event.room_id,
                scene_id=event.scene_id, zone_id=event.zone_id, actor_id=event.actor_id,
            )
            if (policy is None or policy.get("environment_transition", "none") != "none"
                    or policy.get("body_state_class") or policy.get("actor_scoped")):
                raise ValueError("esm_object_only_policy_required")
            staged = copy(self)
            staged._canonical_interaction_settlements = {}
            resolution = staged.resolve_interaction(event, action_request=request,
                actor_position=tuple(actor_position))
            if not isinstance(resolution, ActionResolutionResult) or resolution.resolution_status != "accepted":
                return resolution, None
            scope = (event.room_id, event.scene_id, event.zone_id, event.target_object_id)
            stream = self._object_stream(scope)
            revision = self._object_revisions.get(stream, 0)
            command_id = "esm-object:" + self._object_digest(request.idempotency_key)[7:]
            result = resolution.model_copy(update={
                "settlement_status": "committed", "settlement_id": f"transaction:{command_id}",
                "applied_state_changes": ["object_state_result"],
                "stable_state_summary": "registered object interaction committed",
            })
            payload = dict(request=request.model_dump(mode="json"), request_digest=digest,
                result=result.model_dump(mode="json"), current_state=str(policy["current_state"]))
            batch = build_multi_stream_atomic_event_batch(
                command_id=command_id, principal_ref=self._OBJECT_PRINCIPAL,
                expected_revisions={stream: revision}, event_specs={stream: ((self._OBJECT_EVENT, payload),)},
                event_visibility_policies={stream: ("authority_only",)},
                idempotency_key=request.idempotency_key, causation_id=request.causation_id,
                correlation_id=request.correlation_id, read_stream_revisions=reads,
            )
            receipt = self._object_store.append_batch(batch)
            if not receipt.committed:
                raise ValueError("esm_object_commit_failed")
            self._restore_object_settlements()
            settled = self._object_receipts[request.idempotency_key]
            return settled[1].model_copy(deep=True), settled[2].model_copy(deep=True)

    def publish_learning_disclosure(self, event: InteractIntent, *, world_ref: str,
                                    action_request: ActionRequest,
                                    receipt: AppendBatchResult | None) -> AppendBatchResult:
        """Disclose only one's own committed action; this never grants a skill."""
        if self._object_store is None or not isinstance(world_ref, str) or not world_ref.strip():
            raise ValueError("esm_learning_disclosure_source_invalid")
        with self._object_lock:
            original = self.find_object_settlement(event, action_request=action_request)
            if (original is None or receipt is None or receipt != original[1]
                    or not receipt.committed or original[0].resolution_status != "accepted"
                    or len(receipt.committed_event_ids) != 1):
                raise ValueError("esm_learning_disclosure_source_invalid")
            source = self._object_store.get_event(receipt.committed_event_ids[0])
            scope = (event.room_id, event.scene_id, event.zone_id)
            payload = dict(actor_id=event.actor_id, world_ref=world_ref,
                room_id=event.room_id, scene_id=event.scene_id, zone_id=event.zone_id,
                target_object_id=event.target_object_id, action=event.interaction_type,
                turn_id=event.turn_id, producer_ts=action_request.producer_ts, accepted=True,
                source_event_id=source.event_id, source_transaction_id=source.transaction_id,
                source_stream_id=source.stream_id, source_stream_revision=source.stream_revision)
            key = "esm-learning-disclosure:" + source.event_id
            stream = "gameplay:esm:learning:" + self._object_digest([world_ref, event.actor_id])[7:]
            prior = self._object_store.get_by_idempotency(self._OBJECT_PRINCIPAL, key)
            if prior is not None:
                if not prior.committed or len(prior.committed_event_ids) != 1:
                    raise ValueError("esm_learning_disclosure_receipt_invalid")
                saved = self._object_store.get_event(prior.committed_event_ids[0])
                if (saved.payload != payload or saved.stream_id != stream
                        or saved.event_type != self.LEARNING_DISCLOSURE_SCHEMA.event_type
                        or saved.schema_version != 1
                        or saved.visibility_policy != f"actor_private:{event.actor_id}"):
                    raise ValueError("esm_learning_disclosure_idempotency_conflict")
                transaction = self._object_store.get_transaction(prior.transaction_id)
                rebuilt = (build_multi_stream_atomic_event_batch(command_id=key,
                    principal_ref=self._OBJECT_PRINCIPAL,
                    expected_revisions={stream: saved.stream_revision - 1},
                    event_specs={stream: ((self.LEARNING_DISCLOSURE_SCHEMA.event_type, payload),)},
                    event_visibility_policies={stream: (f"actor_private:{event.actor_id}",)},
                    read_stream_revisions=transaction.read_stream_revisions,
                    idempotency_key=key, causation_id=source.event_id, correlation_id=source.correlation_id)
                    if transaction is not None else None)
                if rebuilt is not None:
                    rebuilt.events[0].stream_revision = saved.stream_revision
                    rebuilt.events[0].global_sequence = saved.global_sequence
                if (transaction is None or saved not in transaction.events
                        or transaction != rebuilt or saved != rebuilt.events[0]
                        or transaction.idempotency_record.principal_ref != self._OBJECT_PRINCIPAL
                        or transaction.idempotency_record.idempotency_key != key
                        or prior.transaction_id != saved.transaction_id
                        or prior.committed_event_ids != [saved.event_id]
                        or prior.resulting_stream_revisions != {stream: saved.stream_revision}
                        or prior.global_sequence_range != (saved.global_sequence, saved.global_sequence)):
                    raise ValueError("esm_learning_disclosure_receipt_invalid")
                return prior
            if self._learning_disclosure_scopes.get(scope) != world_ref:
                raise ValueError("esm_learning_disclosure_scope_invalid")
            return self._object_store.append_batch(build_multi_stream_atomic_event_batch(
                command_id=key, principal_ref=self._OBJECT_PRINCIPAL,
                expected_revisions={stream: self._object_store.get_stream_head(stream)},
                event_specs={stream: ((self.LEARNING_DISCLOSURE_SCHEMA.event_type, payload),)},
                event_visibility_policies={stream: (f"actor_private:{event.actor_id}",)},
                read_stream_revisions={source.stream_id: self._object_store.get_stream_head(source.stream_id)},
                idempotency_key=key, causation_id=source.event_id, correlation_id=source.correlation_id))

    def build_action_request(self, event: InteractIntent, *, source_system: str = "player_input_bridge") -> ActionRequest:
        request_id = f"interact:{event.producer_ts}:{event.target_object_id}"
        return ActionRequest(
            request_id=request_id,
            request_type="interact",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            actor_id=event.actor_id,
            action_type=event.intent_type,
            source={
                "layer": "L1",
                "system": source_system,
                "actor_id": event.actor_id,
            },
            target_entity_refs={
                "actor_ids": [],
                "object_ids": [event.target_object_id],
                "environment_ids": [],
            },
            action_profile=event.interaction_type,
            intent_strength="normal",
            constraints_hint={},
            producer_ts=event.producer_ts,
            causation_id=f"interact:{event.producer_ts}",
            correlation_id=f"interact:{event.producer_ts}",
            target_object_id=event.target_object_id,
            turn_id=event.turn_id,
            idempotency_key=event.execution_contract_ref,
            payload={
                "interaction_type": event.interaction_type,
                "turn_id": event.turn_id,
                "execution_contract_ref": event.execution_contract_ref,
                "episode_ref": event.episode_ref,
                "pre_capture_ref": event.pre_capture_ref,
            },
        )

    def build_environment_action_request(self, event: EnvironmentRequest) -> ActionRequest:
        target_environment_ids = event.target_entity_refs.get("environment_ids", [])
        target_environment_id = target_environment_ids[0] if target_environment_ids else ""
        return ActionRequest(
            request_id=event.request_id,
            request_type="environment_request",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            actor_id="",
            action_type="environment_request",
            source={
                "layer": str(event.source.get("layer", "L3") or "L3"),
                "system": str(event.source.get("system", "siming.orchestrator") or "siming.orchestrator"),
                "actor_id": str(event.source.get("actor_id", "") or ""),
                "object_id": str(event.source.get("object_id", "") or ""),
            },
            target_entity_refs={
                "actor_ids": list(event.target_entity_refs.get("actor_ids", [])),
                "object_ids": list(event.target_entity_refs.get("object_ids", [])),
                "environment_ids": list(target_environment_ids),
            },
            action_profile=event.requested_change_type,
            intent_strength=event.requested_strength,
            constraints_hint={
                "goal": event.goal,
                "reason_tag": event.reason_tag,
                "decision_ref": event.decision_ref,
                "candidate_ref": event.candidate_ref,
                "ttl": event.ttl,
            },
            producer_ts=event.producer_ts,
            causation_id=event.causation_id,
            correlation_id=event.correlation_id,
            target_environment_id=target_environment_id,
            payload={
                "goal": event.goal,
                "requested_change_type": event.requested_change_type,
                "requested_strength": event.requested_strength,
            },
        )

    def resolve_interaction(
        self,
        event: InteractIntent,
        *,
        is_in_range: bool | None = None,
        actor_position: tuple[float, float, float] | None = None,
        action_request: ActionRequest | None = None,
    ) -> ActionResolutionResult | ConstraintStateResult:
        request = action_request or self.build_action_request(event)
        if (request.actor_id, request.room_id, request.scene_id, request.zone_id,
                request.target_object_id, request.action_profile) != (
                event.actor_id, event.room_id, event.scene_id, event.zone_id,
                event.target_object_id, event.interaction_type):
            raise ValueError("interaction request does not match event")
        request_fingerprint = self._canonical_execution_fingerprint(request)
        if request_fingerprint is not None:
            existing = self._canonical_interaction_settlements.get(request.idempotency_key)
            if existing is not None:
                if existing[0] != request_fingerprint:
                    raise ValueError("canonical interaction idempotency conflict")
                return existing[1]
        policy = self.interaction_policy_for(
            event.target_object_id, event.interaction_type, room_id=event.room_id,
            scene_id=event.scene_id, zone_id=event.zone_id, actor_id=event.actor_id,
        )
        if policy is None:
            return self._with_execution_contract_pins(request, self.reject_unsupported_interaction(event))
        if not bool(policy.get("state_match", True)):
            return self._with_execution_contract_pins(request, self.reject_interaction_state(
                event, expected_state=str(policy.get("previous_state", "")),
                actual_state=self.interaction_state_for(
                    room_id=event.room_id, scene_id=event.scene_id, zone_id=event.zone_id,
                    target_object_id=event.target_object_id),
            ))
        if not bool(policy.get("owner_match", True)):
            return self._with_execution_contract_pins(request, self.reject_interaction_owner(
                event, expected_owner=(event.actor_id
                    if policy.get("owner_requirement") == "actor_is_owner" else "unclaimed"),
                actual_owner=self.interaction_owner_for(
                    room_id=event.room_id, scene_id=event.scene_id, zone_id=event.zone_id,
                    target_object_id=event.target_object_id),
            ))
        next_is_in_range = is_in_range if is_in_range is not None else self._is_in_range(event.target_object_id, actor_position)
        if not next_is_in_range:
            return self._with_execution_contract_pins(request, ConstraintStateResult(
                request_ref=request.request_id,
                result_id=f"constraint:{request.request_id}",
                room_id=event.room_id,
                scene_id=event.scene_id,
                zone_id=event.zone_id,
                actor_id=event.actor_id,
                source_type="player",
                entity_id=event.target_object_id,
                target_object_id=event.target_object_id,
                result_type="constraint_state_result",
                causation_id=request.causation_id,
                correlation_id=request.correlation_id,
                producer_ts=event.producer_ts + 1,
                constraint_type="distance_constraint",
                constraint_code="out_of_range",
                constraint_summary="target is too far away",
                blocking_entity_refs=[event.target_object_id],
                settlement_status="rejected",
            ))

        read_record = None
        if event.interaction_type == "read":
            read_record = self._readable_records.get(event.target_object_id)
            policy = self.interaction_policy_for(
                event.target_object_id, "read", room_id=event.room_id,
                scene_id=event.scene_id, zone_id=event.zone_id, actor_id=event.actor_id,
            )
            record_available = (
                policy is not None
                and self.interaction_state_for(
                    room_id=event.room_id, scene_id=event.scene_id,
                    zone_id=event.zone_id, target_object_id=event.target_object_id,
                ) != "removed_from_surface"
                and isinstance(read_record, dict)
                and isinstance(read_record.get("content"), str)
                and bool(read_record["content"])
                and isinstance(read_record.get("source_ref"), str)
                and bool(read_record["source_ref"])
                and event.actor_id in read_record.get("allowed_actor_ids", ())
            )
            if read_record is not None and not record_available:
                return self._with_execution_contract_pins(request, ConstraintStateResult(
                    request_ref=request.request_id,
                    result_id=f"constraint:{request.request_id}",
                    room_id=event.room_id, scene_id=event.scene_id, zone_id=event.zone_id,
                    actor_id=event.actor_id, source_type="player",
                    entity_id=event.target_object_id, target_object_id=event.target_object_id,
                    causation_id=request.causation_id, correlation_id=request.correlation_id,
                    producer_ts=event.producer_ts + 1,
                    constraint_type="record_access_constraint", constraint_code="record_unavailable",
                    constraint_summary="record is not available to this actor",
                    blocking_entity_refs=[event.target_object_id], settlement_status="rejected",
                ))

        return self._with_execution_contract_pins(request, ActionResolutionResult(
            request_ref=request.request_id,
            result_id=f"action_resolution:{request.request_id}",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            actor_id=event.actor_id,
            source_type="player",
            entity_id=event.target_object_id,
            target_object_id=event.target_object_id,
            result_type="action_resolution_result",
            causation_id=request.causation_id,
            correlation_id=request.correlation_id,
            producer_ts=event.producer_ts + 1,
            resolution_status="accepted",
            resolved_entities=[event.target_object_id],
            applied_state_changes=[
                "object_state_result",
                "body_state_result",
                "environment_state_result",
            ],
            stable_state_summary="interaction accepted",
            settlement_status="accepted",
            read_content=str(read_record["content"]) if read_record is not None else None,
            read_source_ref=str(read_record["source_ref"]) if read_record is not None else None,
        ))

    def _with_execution_contract_pins(
        self,
        request: ActionRequest,
        result: ActionResolutionResult | ConstraintStateResult,
    ) -> ActionResolutionResult | ConstraintStateResult:
        """Preserve canonical execution identity at the ESM settlement edge."""
        if not request.turn_id:
            return result
        prefix = "constraint" if isinstance(result, ConstraintStateResult) else "action_resolution"
        pinned = result.model_copy(update={
            "request_ref": request.request_id,
            "result_id": f"{prefix}:{request.request_id}",
            "causation_id": request.causation_id,
            "correlation_id": request.correlation_id,
            "turn_id": request.turn_id,
            "idempotency_key": request.idempotency_key,
            "expected_revision_vector": dict(request.expected_revision_vector),
            "expected_memory_revision_vector": dict(request.expected_memory_revision_vector),
            "expected_snapshot_revision": request.expected_snapshot_revision,
        })
        fingerprint = self._canonical_execution_fingerprint(request)
        if fingerprint is not None:
            self._canonical_interaction_settlements[request.idempotency_key] = (
                fingerprint,
                pinned,
            )
        return pinned

    @staticmethod
    def _canonical_execution_fingerprint(
        request: ActionRequest,
    ) -> tuple[object, ...] | None:
        if not request.turn_id or not request.idempotency_key:
            return None
        return (
            request.request_id,
            request.turn_id,
            request.actor_id,
            request.room_id,
            request.scene_id,
            request.zone_id,
            request.target_object_id,
            request.action_profile,
            request.causation_id,
            request.correlation_id,
            tuple(sorted(request.expected_revision_vector.items())),
            tuple(sorted(request.expected_memory_revision_vector.items())),
            request.expected_snapshot_revision,
        )

    def project_character_targets(self, snapshot) -> list[dict[str, object]]:
        """Read-only candidate eligibility; execution still rechecks the owner."""
        descriptors = []
        for target in sorted(set(snapshot.visible_target_refs)):
            interaction_types = ["inspect"]
            if target == "obj_worktable":
                interaction_types = ["use", "finish_use"]
            for interaction_type in interaction_types:
                policy = self.interaction_policy_for(
                    target, interaction_type, room_id=snapshot.room_id, scene_id=snapshot.scene_id,
                    zone_id=snapshot.zone_id, actor_id=snapshot.actor_id)
                if policy is None:
                    continue
                state = self.interaction_state_for(
                    room_id=snapshot.room_id, scene_id=snapshot.scene_id,
                    zone_id=snapshot.zone_id, target_object_id=target)
                owner = self.interaction_owner_for(
                    room_id=snapshot.room_id, scene_id=snapshot.scene_id,
                    zone_id=snapshot.zone_id, target_object_id=target)
                payload = dict(actor=snapshot.actor_id, room=snapshot.room_id, scene=snapshot.scene_id,
                               zone=snapshot.zone_id, target=target, interaction=interaction_type,
                               state=state, owner=owner,
                               policy={key: sorted(value) if isinstance(value, set) else value
                                       for key, value in policy.items()})
                digest = "sha256:" + hashlib.sha256(json.dumps(
                    payload, sort_keys=True, separators=(",", ":"),
                ).encode("utf-8")).hexdigest()
                available = bool(policy.get("state_match", True)) and bool(policy.get("owner_match", True))
                intent = {"inspect": "inspect_object", "use": "use_object", "finish_use": "finish_use"}[interaction_type]
                descriptors.append(dict(
                    target_ref=target, target_refs={"object": target}, supported_intents=[intent],
                    target_visibility="visible", owner_route="esm.interaction",
                    target_admission_digest=digest, source_refs=[f"esm:{interaction_type}:{target}:{digest}"],
                    required_conditions={"visibility": "satisfied", "range": "required"},
                    affordance_result={"status": "available" if available else "blocked",
                                       "reason": f"registered_{interaction_type}" if available else "owner_state_mismatch"},
                ))
        return descriptors

    def interaction_policy_for(
        self,
        target_object_id: str,
        interaction_type: str,
        *,
        room_id: str = "",
        scene_id: str = "",
        zone_id: str = "",
        actor_id: str = "",
    ) -> dict[str, object] | None:
        policy = self.INTERACTION_POLICIES.get(target_object_id)
        if policy is None:
            return None
        allowed_interactions = policy.get("allowed_interactions", set())
        if interaction_type not in allowed_interactions:
            return None
        if not bool(policy.get("stateful", False)):
            return policy
        transitions = policy.get("transitions", {})
        transition = transitions.get(interaction_type) if isinstance(transitions, dict) else None
        if not isinstance(transition, dict):
            return None
        initial_state = str(policy.get("initial_state", ""))
        actual_state = self.interaction_state_for(
            room_id=room_id,
            scene_id=scene_id,
            zone_id=zone_id,
            target_object_id=target_object_id,
            initial_state=initial_state,
        )
        resolved_policy = {key: value for key, value in policy.items() if key != "transitions"}
        resolved_policy.update(transition)
        resolved_policy["state_match"] = actual_state == str(transition["previous_state"])
        owner_requirement = str(transition.get("owner_requirement", ""))
        if owner_requirement:
            actual_owner = self.interaction_owner_for(
                room_id=room_id,
                scene_id=scene_id,
                zone_id=zone_id,
                target_object_id=target_object_id,
            )
            resolved_policy["owner_match"] = (
                actual_owner == ""
                if owner_requirement == "unclaimed"
                else bool(actor_id) and actual_owner == actor_id
                if owner_requirement == "actor_is_owner"
                else False
            )
        return resolved_policy

    def interaction_state_for(
        self,
        *,
        room_id: str,
        scene_id: str,
        zone_id: str,
        target_object_id: str,
        initial_state: str | None = None,
    ) -> str:
        policy = self.INTERACTION_POLICIES.get(target_object_id, {})
        fallback = initial_state if initial_state is not None else str(policy.get("initial_state", ""))
        return self._registered_interaction_states.get(
            (room_id, scene_id, zone_id, target_object_id),
            fallback,
        )

    def interaction_owner_for(
        self,
        *,
        room_id: str,
        scene_id: str,
        zone_id: str,
        target_object_id: str,
    ) -> str:
        return self._registered_interaction_owners.get(
            (room_id, scene_id, zone_id, target_object_id),
            "",
        )

    def commit_interaction_state(
        self,
        *,
        room_id: str,
        scene_id: str,
        zone_id: str,
        target_object_id: str,
        current_state: str,
        actor_id: str = "",
        interaction_type: str = "",
    ) -> int | None:
        if self._object_store is not None and target_object_id in {"obj_plaque", "obj_worktable"}:
            raise ValueError("esm_object_durable_settlement_required")
        policy = self.INTERACTION_POLICIES.get(target_object_id)
        if policy is None or not bool(policy.get("stateful", False)):
            return None
        state_key = (room_id, scene_id, zone_id, target_object_id)
        self._registered_interaction_states[state_key] = current_state
        revision = self._registered_interaction_revisions.get(state_key, 0) + 1
        self._registered_interaction_revisions[state_key] = revision
        if not bool(policy.get("actor_scoped", False)):
            return revision
        transitions = policy.get("transitions", {})
        transition = transitions.get(interaction_type) if isinstance(transitions, dict) else None
        owner_effect = str(transition.get("owner_effect", "")) if isinstance(transition, dict) else ""
        if owner_effect == "claim" and actor_id:
            self._registered_interaction_owners[state_key] = actor_id
        elif owner_effect == "release":
            self._registered_interaction_owners.pop(state_key, None)
        return revision

    def reject_unsupported_interaction(self, event: InteractIntent) -> ConstraintStateResult:
        request = self.build_action_request(event)
        object_known = event.target_object_id in self.INTERACTION_POLICIES
        return ConstraintStateResult(
            request_ref=request.request_id,
            result_id=f"constraint:{request.request_id}",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            actor_id=event.actor_id,
            source_type="player",
            entity_id=event.target_object_id,
            target_object_id=event.target_object_id,
            result_type="constraint_state_result",
            causation_id=f"interact:{event.producer_ts}",
            correlation_id=f"interact:{event.producer_ts}",
            producer_ts=event.producer_ts + 1,
            constraint_type="interaction_policy_constraint",
            constraint_code="unsupported_interaction" if object_known else "unsupported_object",
            constraint_summary=(
                "interaction is not allowed for this target"
                if object_known
                else "target is not registered by the authority interaction policy"
            ),
            blocking_entity_refs=[event.target_object_id],
            settlement_status="rejected",
        )

    def reject_interaction_state(
        self,
        event: InteractIntent,
        *,
        expected_state: str,
        actual_state: str,
    ) -> ConstraintStateResult:
        request = self.build_action_request(event)
        return ConstraintStateResult(
            request_ref=request.request_id,
            result_id=f"constraint:{request.request_id}",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            actor_id=event.actor_id,
            source_type="player",
            entity_id=event.target_object_id,
            target_object_id=event.target_object_id,
            result_type="constraint_state_result",
            causation_id=f"interact:{event.producer_ts}",
            correlation_id=f"interact:{event.producer_ts}",
            producer_ts=event.producer_ts + 1,
            constraint_type="interaction_state_constraint",
            constraint_code="invalid_interaction_state",
            constraint_summary=f"interaction requires {expected_state}; current state is {actual_state}",
            blocking_entity_refs=[event.target_object_id],
            settlement_status="rejected",
        )

    def reject_interaction_owner(
        self,
        event: InteractIntent,
        *,
        expected_owner: str,
        actual_owner: str,
    ) -> ConstraintStateResult:
        request = self.build_action_request(event)
        return ConstraintStateResult(
            request_ref=request.request_id,
            result_id=f"constraint:{request.request_id}",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            actor_id=event.actor_id,
            source_type="player",
            entity_id=event.target_object_id,
            target_object_id=event.target_object_id,
            result_type="constraint_state_result",
            causation_id=f"interact:{event.producer_ts}",
            correlation_id=f"interact:{event.producer_ts}",
            producer_ts=event.producer_ts + 1,
            constraint_type="interaction_owner_constraint",
            constraint_code="interaction_owner_mismatch",
            constraint_summary=f"interaction requires owner {expected_owner}; current owner is {actual_owner or 'none'}",
            blocking_entity_refs=[event.target_object_id],
            settlement_status="rejected",
        )

    def _is_in_range(self, target_object_id: str, actor_position: tuple[float, float, float] | None) -> bool:
        if actor_position is None:
            return True
        target_position = self.OBJECT_POSITIONS.get(target_object_id)
        if target_position is None:
            return True
        dx = actor_position[0] - target_position[0]
        dy = actor_position[1] - target_position[1]
        dz = actor_position[2] - target_position[2]
        return (dx * dx + dy * dy + dz * dz) ** 0.5 <= self.INTERACTION_RANGE

    def emit_environment_shift(
        self,
        room_id: str,
        target_environment_id: str,
        previous_state: str,
        current_state: str,
        *,
        machine_id: str = "light_source",
        scene_id: str = "scene_demo",
        zone_id: str = "zone_focus",
        actor_id: str = "",
        producer_ts: int = 1,
        request_ref: str | None = None,
        causation_id: str | None = None,
        correlation_id: str | None = None,
        settlement_id: str = "",
        interaction_attempt_id: str = "",
        grant_id: str = "",
    ) -> EnvironmentStateResult:
        field_state = self._update_environment_field(
            room_id=room_id,
            scene_id=scene_id,
            zone_id=zone_id,
            target_environment_id=target_environment_id,
            current_state=current_state,
            producer_ts=producer_ts,
        )
        result = EnvironmentStateResult(
            request_ref=request_ref or f"environment:{target_environment_id}:{producer_ts}",
            result_id=f"environment_result:{target_environment_id}:{producer_ts}",
            room_id=room_id,
            scene_id=scene_id,
            zone_id=zone_id,
            actor_id=actor_id,
            source_type="system",
            entity_id=target_environment_id,
            target_environment_id=target_environment_id,
            result_type="environment_state_result",
            machine_id=machine_id,
            causation_id=causation_id or f"env:{target_environment_id}:{current_state}",
            correlation_id=correlation_id or f"env:{target_environment_id}:{current_state}",
            producer_ts=producer_ts,
            previous_state=previous_state,
            current_state=current_state,
            change_summary=f"{target_environment_id} changed from {previous_state} to {current_state}",
            field_id=field_state.field_id,
            source_environment_id=field_state.source_environment_id,
            affected_zone_ids=[zone_id],
            field_delta_summary=["light_level", "noise_level", "thermal_level", "smoke_density", "visibility_level"],
            temperature=field_state.temperature,
            humidity=field_state.humidity,
            smoke_density=field_state.smoke_density,
            light_level=field_state.light_level,
            noise_level=field_state.noise_level,
            thermal_level=field_state.thermal_level,
            visibility_level=field_state.visibility_level,
            updated_at=field_state.updated_at,
            settlement_status="applied",
        )
        self._latest_environment_result = result
        self._push_history(self._recent_environment_results, result)
        return result

    def register_environment_target(self, room_id: str, scene_id: str, zone_id: str,
                                    target_environment_id: str, **constraints) -> None:
        scope = (room_id, scene_id, zone_id, target_environment_id)
        if any(not isinstance(part, str) or not part.strip() for part in scope):
            raise ValueError("invalid_environment_scope")
        value = EnvironmentTargetConstraints.model_validate({
            "compatible_change_types": sorted(self.SUPPORTED_ENVIRONMENT_CHANGE_TYPES), **constraints,
        })
        with self._environment_lock:
            self._environment_targets[scope] = value.model_copy(deep=True)

    def _environment_target(self, scope):
        return self._environment_targets.get(scope)

    def _environment_constraints(self, scope, change_type, producer_ts, *, require_target=True):
        if change_type not in self.SUPPORTED_ENVIRONMENT_CHANGE_TYPES:
            return ["unsupported_change_type"]
        target = self._environment_target(scope)
        if target is None:
            return ["unknown_environment_target"] if require_target else []
        constraints = []
        if producer_ts < target.cooldown_until_ts:
            constraints.append("cooldown_active")
        if change_type not in target.compatible_change_types:
            constraints.append("material_incompatible")
        if target.resource_available < target.resource_cost:
            constraints.append("resource_insufficient")
        if not target.spatial_allowed:
            constraints.append("spatial_blocked")
        return constraints

    def evaluate_proposal(self, proposal: EnvironmentProposal) -> FeasibilityResponse:
        """估算已验证提案的粗粒度效果。运行时约束由探测和正式结算读取。"""
        change_type = proposal.requested_change_type
        proposal_id = proposal.proposal_id
        if change_type not in self.SUPPORTED_ENVIRONMENT_CHANGE_TYPES:
            return FeasibilityResponse(
                response_id=f"feasibility:{proposal_id}",
                proposal_ref=proposal_id,
                feasible=False,
                constraints=["unsupported_change_type"],
                estimated_effect={},
                producer_ts=proposal.producer_ts + 1,
                causation_id=proposal_id,
                correlation_id=proposal.correlation_id,
            )
        response = self._feasibility_templates[change_type].__copy__()
        # The template and inbound proposal are already validated. Give each response its own containers.
        fields = vars(response)
        fields["response_id"] = f"feasibility:{proposal_id}"
        fields["proposal_ref"] = proposal_id
        fields["constraints"] = []
        fields["estimated_effect"] = fields["estimated_effect"].copy()
        fields["alternative_suggestions"] = []
        fields["producer_ts"] = proposal.producer_ts + 1
        fields["causation_id"] = proposal_id
        fields["correlation_id"] = proposal.correlation_id
        return response

    def probe_constraints(self, probe: ConstraintProbe, *, room_id: str, scene_id: str, zone_id: str) -> ProbeConstraintStateResult:
        kinds = ("cooldown", "material", "spatial", "resource") if probe.constraint_type == "all" else (probe.constraint_type,)
        with self._environment_lock:
            target = self._environment_target((room_id, scene_id, zone_id, probe.target_environment_id))
            remaining = max(0, target.cooldown_until_ts - probe.producer_ts) if target else 0
            states = {} if target is None else {
                "cooldown": {"remaining": remaining},
                "material": {"compatible_change_types": list(target.compatible_change_types)},
                "spatial": {"allowed": target.spatial_allowed},
                "resource": {"available": target.resource_available, "cost": target.resource_cost},
            }
        return ProbeConstraintStateResult(
            state_id=f"constraint_state:{probe.probe_id}", probe_ref=probe.probe_id,
            active_constraints={kind: states[kind] for kind in kinds} if target else {"target": {"exists": False}},
            cooldown_remaining=remaining, producer_ts=probe.producer_ts + 1,
            causation_id=probe.probe_id, correlation_id=probe.correlation_id,
        )

    def resolve_environment_request(
        self,
        event: EnvironmentRequest,
    ) -> tuple[ActionResolutionResult | ConstraintStateResult, EnvironmentStateResult | None]:
        with self._environment_lock:
            return self._resolve_environment_request(event)

    def execute_with_confirmation(self, request: EnvironmentRequest) -> tuple[ExecutionConfirmation, EnvironmentStateResult | None]:
        resolution, state = self.resolve_environment_request(request)
        return ExecutionConfirmation(
            confirmation_id=f"exec_confirm:{request.request_id}", request_ref=request.request_id,
            execution_state="confirmed" if state is not None else "aborted", rollback_token=None,
            producer_ts=resolution.producer_ts, causation_id=request.causation_id or request.request_id,
            correlation_id=request.correlation_id or request.request_id,
        ), state

    def _resolve_environment_request(self, event: EnvironmentRequest):
        request = self.build_environment_action_request(event)
        self._latest_environment_request = request
        self._push_history(self._recent_environment_requests, request)
        target_environment_ids = request.target_entity_refs.get("environment_ids", [])
        target_environment_id = target_environment_ids[0] if target_environment_ids else "env_default"
        scope = (event.room_id, event.scene_id, event.zone_id, target_environment_id)
        constraints = self._environment_constraints(scope, event.requested_change_type, event.producer_ts,
            require_target=bool(getattr(event, "proposal_ref", "")))
        if constraints:
            resolution = ConstraintStateResult(
                    request_ref=request.request_id,
                    result_id=f"constraint:{request.request_id}",
                    room_id=event.room_id,
                    scene_id=event.scene_id,
                    zone_id=event.zone_id,
                    actor_id="",
                    source_type="system",
                    entity_id=target_environment_id,
                    target_environment_id=target_environment_id,
                    result_type="constraint_state_result",
                    causation_id=event.causation_id,
                    correlation_id=event.correlation_id,
                    producer_ts=event.producer_ts + 1,
                    constraint_type="unsupported_environment_request",
                    constraint_code=constraints[0],
                    constraint_summary=", ".join(constraints),
                    blocking_entity_refs=[target_environment_id],
                    settlement_status="rejected",
            )
            self._latest_environment_resolution = resolution
            self._push_history(self._recent_environment_resolutions, resolution)
            return resolution, None
        resolved_state = "alerted"
        machine_id = "light_source"
        previous_state = "stable"
        if event.requested_change_type == "light_level_restore":
            resolved_state = "stable"
            machine_id = "light_source"
            previous_state = "alerted"
        elif event.requested_change_type == "thermal_level_rise":
            resolved_state = "heated"
            machine_id = "heat_source"
        elif event.requested_change_type == "smoke_density_rise":
            resolved_state = "smoke_rising"
            machine_id = "smoke_source"
        elif event.requested_change_type == "noise_level_rise":
            resolved_state = "noisy"
            machine_id = "noise_source"

        resolution = ActionResolutionResult(
            request_ref=request.request_id,
            result_id=f"action_resolution:{request.request_id}",
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            actor_id="",
            source_type="system",
            entity_id=target_environment_id,
            target_environment_id=target_environment_id,
            result_type="action_resolution_result",
            causation_id=event.causation_id,
            correlation_id=event.correlation_id,
            producer_ts=event.producer_ts + 1,
            resolution_status="accepted",
            resolved_entities=[target_environment_id],
            applied_state_changes=["environment_state_result"],
            stable_state_summary="environment_request accepted",
            settlement_status="accepted",
        )
        self._latest_environment_resolution = resolution
        self._push_history(self._recent_environment_resolutions, resolution)
        environment_result = self.emit_environment_shift(
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            actor_id="",
            target_environment_id=target_environment_id,
            previous_state=previous_state,
            current_state=resolved_state,
            machine_id=machine_id,
            producer_ts=resolution.producer_ts + 1,
            request_ref=request.request_id,
            causation_id=event.causation_id,
            correlation_id=event.correlation_id,
        )
        target = self._environment_target(scope)
        if target is not None and (target.cooldown_ms or target.resource_cost):
            self._environment_targets[scope] = target.model_copy(update={
                "resource_available": target.resource_available - target.resource_cost,
                "cooldown_until_ts": event.producer_ts + target.cooldown_ms,
            })
        return resolution, environment_result

    def emit_action_resolution_result(
        self,
        event: InteractIntent,
        interaction_result: ActionResolutionResult,
    ) -> ActionResolutionResult:
        return ActionResolutionResult(
            request_ref=interaction_result.request_ref,
            result_id=interaction_result.result_id,
            room_id=event.room_id,
            scene_id=event.scene_id,
            zone_id=event.zone_id,
            actor_id=event.actor_id,
            source_type="system",
            entity_id=event.target_object_id,
            target_object_id=event.target_object_id,
            causation_id=interaction_result.causation_id,
            correlation_id=interaction_result.correlation_id,
            producer_ts=interaction_result.producer_ts,
            settlement_status=interaction_result.settlement_status,
            resolution_status=interaction_result.resolution_status,
            resolved_entities=list(interaction_result.resolved_entities),
            applied_state_changes=list(interaction_result.applied_state_changes),
            stable_state_summary=interaction_result.stable_state_summary,
        )

    def emit_state_machine_transition(
        self,
        *,
        room_id: str,
        scene_id: str,
        zone_id: str,
        entity_id: str,
        machine_id: str,
        from_state: str,
        to_state: str,
        trigger_type: str,
        transition_reason: str,
        producer_ts: int,
        causation_id: str,
        correlation_id: str,
    ) -> StateMachineTransitionEvent:
        transition = StateMachineTransitionEvent(
            event_id=f"transition:{machine_id}:{entity_id}:{producer_ts}",
            room_id=room_id,
            scene_id=scene_id,
            zone_id=zone_id,
            entity_id=entity_id,
            machine_id=machine_id,
            from_state=from_state,
            to_state=to_state,
            trigger_type=trigger_type,
            transition_reason=transition_reason,
            producer_ts=producer_ts,
            causation_id=causation_id,
            correlation_id=correlation_id,
        )
        self._latest_state_machine_transition = transition
        self._push_history(self._recent_state_machine_transitions, transition)
        return transition

    def emit_object_state_result(
        self,
        *,
        room_id: str,
        scene_id: str,
        zone_id: str,
        actor_id: str,
        target_object_id: str,
        previous_state: str,
        current_state: str,
        machine_id: str = "visibility",
        producer_ts: int,
        request_ref: str | None = None,
        causation_id: str | None = None,
        correlation_id: str | None = None,
        settlement_id: str = "",
        interaction_attempt_id: str = "",
        grant_id: str = "",
        source_revision: int | None = None,
    ) -> ObjectStateResult:
        return ObjectStateResult(
            source_revision=source_revision,
            request_ref=request_ref or f"object:{target_object_id}:{producer_ts}",
            result_id=f"object_result:{target_object_id}:{producer_ts}",
            room_id=room_id,
            scene_id=scene_id,
            zone_id=zone_id,
            actor_id=actor_id,
            source_type="system",
            entity_id=target_object_id,
            target_object_id=target_object_id,
            machine_id=machine_id,
            causation_id=causation_id or f"object:{target_object_id}:{producer_ts}",
            correlation_id=correlation_id or f"object:{target_object_id}:{producer_ts}",
            producer_ts=producer_ts,
            previous_state=previous_state,
            current_state=current_state,
            change_summary=f"{target_object_id} changed from {previous_state} to {current_state}",
            settlement_status="applied",
            settlement_id=settlement_id,
            interaction_attempt_id=interaction_attempt_id,
            grant_id=grant_id,
        )

    def emit_body_state_result(
        self,
        *,
        room_id: str,
        scene_id: str,
        zone_id: str,
        actor_id: str,
        body_state_class: str,
        previous_state: str,
        current_state: str,
        producer_ts: int,
        request_ref: str | None = None,
        causation_id: str | None = None,
        correlation_id: str | None = None,
    ) -> BodyStateResult:
        return BodyStateResult(
            request_ref=request_ref or f"body:{actor_id}:{producer_ts}",
            result_id=f"body_result:{actor_id}:{producer_ts}",
            room_id=room_id,
            scene_id=scene_id,
            zone_id=zone_id,
            actor_id=actor_id,
            source_type="system",
            causation_id=causation_id or f"body:{actor_id}:{producer_ts}",
            correlation_id=correlation_id or f"body:{actor_id}:{producer_ts}",
            producer_ts=producer_ts,
            body_state_class=body_state_class,
            previous_state=previous_state,
            current_state=current_state,
            change_summary=f"{body_state_class} changed from {previous_state} to {current_state}",
            settlement_status="applied",
        )

    def get_environment_field(self, room_id: str, zone_id: str) -> EnvironmentFieldState:
        return self._environment_fields.get(
            (room_id, zone_id),
            EnvironmentFieldState(
                field_id=f"field:{room_id}:scene_demo:{zone_id}",
                room_id=room_id,
                zone_id=zone_id,
            ),
        )

    def get_state_machine_template(self, machine_id: str) -> dict[str, object]:
        return self.STATE_MACHINE_TEMPLATES[machine_id]

    def get_material_template(self, material_id: str) -> dict[str, object]:
        return self.MATERIAL_TEMPLATES[material_id]

    def get_repo_local_capabilities(self) -> dict[str, object]:
        return {
            "supported_settlement_classes": [
                "interaction_success",
                "interaction_rejection_by_constraint",
                "environment_state_shift",
            ],
            "supported_constraint_classes": [
                "distance_constraint",
                "unsupported_environment_request",
            ],
            "supported_environment_change_types": sorted(self.SUPPORTED_ENVIRONMENT_CHANGE_TYPES),
            "unsupported_environment_change_types": sorted(self.UNSUPPORTED_ENVIRONMENT_CHANGE_TYPES),
            "supported_environment_fields": [
                "light_level",
                "noise_level",
                "thermal_level",
                "smoke_density",
                "visibility_level",
            ],
            "environment_machine_ids": ["heat_source", "light_source", "noise_source", "smoke_source"],
            "environment_field_semantics": {
                "light_level": "real_but_coarse",
                "noise_level": "real_but_coarse",
                "thermal_level": "real_but_coarse",
                "smoke_density": "real_but_coarse",
                "visibility_level": "real_but_coarse",
            },
            "environment_request_policy": {
                "supported_change_type_behavior": "accept_and_emit_environment_state_result",
                "unsupported_change_type_behavior": "reject_constraint_state_result",
            },
            "environment_request_variant_policy": {
                "supported_families": [
                    "visibility_change",
                    "thermal_change",
                    "smoke_change",
                ],
                "unsupported_families": [
                    "humidity_change",
                    "integrity_change",
                    "material_change",
                ],
                "current_supported_change_types": sorted(self.SUPPORTED_ENVIRONMENT_CHANGE_TYPES),
            },
        }

    def get_repo_local_workbench_snapshot(
        self,
        *,
        room_id: str,
        scene_id: str,
        zone_id: str,
    ) -> dict[str, object]:
        field_state = self.get_environment_field(room_id, zone_id)
        capabilities = self.get_repo_local_capabilities()
        return {
            "room_id": room_id,
            "scene_id": scene_id,
            "zone_id": zone_id,
            "state_machine_template_ids": sorted(self.STATE_MACHINE_TEMPLATES.keys()),
            "material_template_ids": sorted(self.MATERIAL_TEMPLATES.keys()),
            "environment_machine_ids": capabilities["environment_machine_ids"],
            "supported_environment_change_types": capabilities["supported_environment_change_types"],
            "unsupported_environment_change_types": capabilities["unsupported_environment_change_types"],
            "current_environment_field": field_state.model_dump(),
            "latest_environment_request": self._latest_environment_request.model_dump() if self._latest_environment_request is not None else None,
            "latest_environment_resolution": self._latest_environment_resolution.model_dump() if self._latest_environment_resolution is not None else None,
            "latest_environment_result": self._latest_environment_result.model_dump() if self._latest_environment_result is not None else None,
            "latest_state_machine_transition": self._latest_state_machine_transition.model_dump() if self._latest_state_machine_transition is not None else None,
            "recent_environment_requests": [entry.model_dump() for entry in self._recent_environment_requests],
            "recent_environment_resolutions": [entry.model_dump() for entry in self._recent_environment_resolutions],
            "recent_environment_results": [entry.model_dump() for entry in self._recent_environment_results],
            "recent_state_machine_transitions": [entry.model_dump() for entry in self._recent_state_machine_transitions],
        }

    def propagate_environment_field_to_adjacent_zones(
        self,
        *,
        room_id: str,
        scene_id: str,
        source_zone_id: str,
        adjacent_zone_ids: list[str],
        producer_ts: int,
    ) -> dict[str, EnvironmentFieldState]:
        source = self.get_environment_field(room_id, source_zone_id)
        propagated: dict[str, EnvironmentFieldState] = {}
        for zone_id in adjacent_zone_ids:
            field = EnvironmentFieldState(
                field_id=f"field:{room_id}:{scene_id}:{zone_id}",
                room_id=room_id,
                scene_id=scene_id,
                zone_id=zone_id,
                temperature=source.temperature,
                thermal_level=self._propagate_thermal_level(source.thermal_level),
                humidity=source.humidity,
                smoke_density=self._propagate_smoke_density(source.smoke_density),
                light_level=source.light_level,
                noise_level=self._propagate_noise_level(source.noise_level),
                visibility_level=self._propagate_visibility_level(source.visibility_level),
                producer_ts=producer_ts,
                updated_at=producer_ts,
                source_environment_id=source.source_environment_id,
            )
            self._environment_fields[(room_id, zone_id)] = field
            propagated[zone_id] = field
        return propagated

    def _update_environment_field(
        self,
        *,
        room_id: str,
        scene_id: str,
        zone_id: str,
        target_environment_id: str,
        current_state: str,
        producer_ts: int,
    ) -> EnvironmentFieldState:
        temperature = "ambient"
        thermal_level = "neutral"
        humidity = "stable"
        smoke_density = "clear"
        light_level = "normal"
        noise_level = "quiet"
        visibility_level = "clear"
        change_type = {"alerted": "light_level_drop", "heated": "thermal_level_rise",
                       "smoke_rising": "smoke_density_rise", "noisy": "noise_level_rise"}.get(current_state)
        effect = self.ENVIRONMENT_EFFECTS.get(change_type, {})

        field_state = EnvironmentFieldState(
            field_id=f"field:{room_id}:{scene_id}:{zone_id}",
            room_id=room_id,
            scene_id=scene_id,
            zone_id=zone_id,
            temperature=temperature,
            thermal_level=effect.get("thermal_level", thermal_level),
            humidity=humidity,
            smoke_density=effect.get("smoke_density", smoke_density),
            light_level=effect.get("light_level", light_level),
            noise_level=effect.get("noise_level", noise_level),
            visibility_level=effect.get("visibility_level", visibility_level),
            producer_ts=producer_ts,
            updated_at=producer_ts,
            source_environment_id=target_environment_id,
        )
        self._environment_fields[(room_id, zone_id)] = field_state
        return field_state

    def _propagate_noise_level(self, level: str) -> str:
        if level == "elevated":
            return "moderate"
        return level

    def _propagate_smoke_density(self, density: str) -> str:
        if density == "light":
            return "trace"
        return density

    def _propagate_thermal_level(self, level: str) -> str:
        if level == "warm":
            return "mild_warm"
        return level

    def _propagate_visibility_level(self, level: str) -> str:
        if level == "reduced":
            return "soft_reduced"
        return level

    def _push_history(self, entries: list[object], entry: object) -> None:
        entries.append(entry)
        if len(entries) > self.WORKBENCH_HISTORY_LIMIT:
            del entries[0 : len(entries) - self.WORKBENCH_HISTORY_LIMIT]
