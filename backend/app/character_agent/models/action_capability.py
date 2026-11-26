from __future__ import annotations

import math
from collections.abc import Mapping
from types import MappingProxyType
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    field_serializer,
    field_validator,
    model_validator,
)


class ActionContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


def _freeze_json(value: JsonValue) -> JsonValue:
    if isinstance(value, Mapping):
        return MappingProxyType(
            {str(key): _freeze_json(nested) for key, nested in value.items()}
        )  # type: ignore[return-value]
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json(nested) for nested in value)  # type: ignore[return-value]
    return value


def _thaw_json(value: object) -> object:
    if isinstance(value, Mapping):
        return {str(key): _thaw_json(nested) for key, nested in value.items()}
    if isinstance(value, (list, tuple)):
        return [_thaw_json(nested) for nested in value]
    return value


class ActionParameterDefinition(ActionContractModel):
    value_type: Literal["boolean", "integer", "number", "string", "enum"]
    required: bool = False
    unit: str | None = None
    minimum: int | float | None = None
    maximum: int | float | None = None
    allowed_values: tuple[JsonValue, ...] = ()

    @field_validator("allowed_values", mode="before")
    @classmethod
    def parse_allowed_values(cls, value: object) -> object:
        return tuple(_freeze_json(item) for item in value) if isinstance(value, list) else value

    @field_serializer("allowed_values")
    def serialize_allowed_values(self, value: tuple[JsonValue, ...]):
        return [_thaw_json(item) for item in value]

    @model_validator(mode="after")
    def validate_definition(self) -> "ActionParameterDefinition":
        if (self.minimum is not None and self.maximum is not None
                and self.minimum > self.maximum):
            raise ValueError("action_parameter_range_invalid")
        if self.value_type == "enum" and not self.allowed_values:
            raise ValueError("action_parameter_enum_values_required")
        if self.value_type != "enum" and self.allowed_values:
            raise ValueError("action_parameter_enum_type_mismatch")
        if self.value_type not in {"integer", "number"} and (
                self.minimum is not None or self.maximum is not None):
            raise ValueError("action_parameter_numeric_range_type_mismatch")
        return self


class ActionCapability(ActionContractModel):
    capability_ref: str = Field(min_length=1)
    semantic_action_id: str = Field(min_length=1)
    action_family: str = Field(min_length=1)
    version: str = Field(min_length=1)
    capability_revision: str = Field(min_length=1)
    activation_mode: Literal["active", "passive"]
    effect_class: Literal["presentation_only", "gameplay"]
    trigger_conditions: tuple[str, ...] = ()
    state_conditions: tuple[str, ...] = ()
    target_refs: tuple[str, ...] = ()
    requires_target: bool = False
    availability: Literal["available", "unavailable", "unknown"]
    availability_reason: str
    realization_status: Literal["ready", "missing", "unsupported", "unknown"]
    realization_ref: str | None = None
    claims: tuple[str, ...] = ()
    parameters: Mapping[str, ActionParameterDefinition] = Field(default_factory=dict)

    @field_validator(
        "trigger_conditions", "state_conditions", "target_refs", "claims", mode="before"
    )
    @classmethod
    def parse_string_arrays(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @field_validator("parameters")
    @classmethod
    def freeze_parameters(cls, value: Mapping[str, ActionParameterDefinition]):
        return MappingProxyType(dict(value))

    @field_serializer("parameters")
    def serialize_parameters(self, value: Mapping[str, ActionParameterDefinition]):
        return {key: definition.model_dump(mode="json") for key, definition in value.items()}

    @model_validator(mode="after")
    def validate_availability(self) -> "ActionCapability":
        if len(set(self.target_refs)) != len(self.target_refs):
            raise ValueError("action_capability_targets_duplicate")
        if len(set(self.claims)) != len(self.claims):
            raise ValueError("action_capability_claims_duplicate")
        if self.availability == "available" and self.availability_reason:
            raise ValueError("available_action_capability_has_rejection_reason")
        if self.availability != "available" and not self.availability_reason:
            raise ValueError("unavailable_action_capability_reason_required")
        if self.realization_status == "ready" and not self.realization_ref:
            raise ValueError("action_realization_ref_required")
        if self.realization_status != "ready" and self.realization_ref is not None:
            raise ValueError("unavailable_action_realization_ref_forbidden")
        if self.activation_mode == "passive" and not self.trigger_conditions:
            raise ValueError("passive_action_trigger_required")
        if self.effect_class == "presentation_only" and self.claims:
            raise ValueError("presentation_only_action_claims_forbidden")
        return self


class ActionCapabilityProjection(ActionContractModel):
    actor_id: str = Field(min_length=1)
    runtime_id: str = Field(min_length=1)
    revision: str = Field(min_length=1)
    expires_at: int = Field(ge=0)
    max_composite_steps: int = Field(ge=1)
    composition_operators: tuple[str, ...]
    conflicting_claim_pairs: tuple[tuple[str, str], ...] = ()
    capabilities: tuple[ActionCapability, ...]

    @field_validator("composition_operators", "capabilities", mode="before")
    @classmethod
    def parse_projection_arrays(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @field_validator("conflicting_claim_pairs", mode="before")
    @classmethod
    def parse_conflicting_claim_pairs(cls, value: object) -> object:
        if isinstance(value, list):
            return tuple(tuple(pair) if isinstance(pair, list) else pair for pair in value)
        return value

    @model_validator(mode="after")
    def validate_projection(self) -> "ActionCapabilityProjection":
        refs = [item.capability_ref for item in self.capabilities]
        if len(refs) != len(set(refs)):
            raise ValueError("action_capability_ref_duplicate")
        if (not self.composition_operators
                or len(set(self.composition_operators)) != len(self.composition_operators)
                or any(not item for item in self.composition_operators)):
            raise ValueError("action_composition_operators_invalid")
        for pair in self.conflicting_claim_pairs:
            if (len(pair) != 2 or not pair[0] or not pair[1] or pair[0] == pair[1]):
                raise ValueError("action_claim_conflict_pair_invalid")
        return self

    @property
    def available_capabilities(self) -> tuple[ActionCapability, ...]:
        return tuple(
            capability for capability in self.capabilities
            if capability.capability_revision == self.revision
            and capability.availability == "available"
            and capability.realization_status == "ready"
        )


class CompositeActionStep(ActionContractModel):
    step_id: str = Field(min_length=1)
    capability_ref: str = Field(min_length=1)
    capability_revision: str = Field(min_length=1)
    target_refs: tuple[str, ...] = ()
    parameters: Mapping[str, JsonValue] = Field(default_factory=dict)
    fallback_step_id: str | None = None

    @field_validator("target_refs", mode="before")
    @classmethod
    def parse_target_refs(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @field_validator("parameters")
    @classmethod
    def freeze_parameters(cls, value: Mapping[str, JsonValue]):
        return MappingProxyType({key: _freeze_json(item) for key, item in value.items()})

    @field_serializer("parameters")
    def serialize_parameters(self, value: Mapping[str, JsonValue]):
        return _thaw_json(value)


class CompositeActionEdge(ActionContractModel):
    source_step_id: str = Field(min_length=1)
    target_step_id: str = Field(min_length=1)
    operator: str = Field(min_length=1)


class CompositeActionPlan(ActionContractModel):
    plan_id: str = Field(min_length=1)
    actor_id: str = Field(min_length=1)
    runtime_id: str = Field(min_length=1)
    capability_revision: str = Field(min_length=1)
    expires_at: int = Field(ge=0)
    cancellable_until: int = Field(ge=0)
    cancel_generation: int = Field(ge=0)
    cancelled: bool = False
    steps: tuple[CompositeActionStep, ...]
    edges: tuple[CompositeActionEdge, ...] = ()

    @field_validator("steps", "edges", mode="before")
    @classmethod
    def parse_plan_arrays(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @model_validator(mode="after")
    def validate_plan_shape(self) -> "CompositeActionPlan":
        if self.cancellable_until > self.expires_at:
            raise ValueError("composite_action_cancel_window_invalid")
        step_ids = [step.step_id for step in self.steps]
        if not step_ids or len(step_ids) != len(set(step_ids)):
            raise ValueError("composite_action_step_ids_invalid")
        known = set(step_ids)
        for step in self.steps:
            if step.fallback_step_id is not None and (
                    step.fallback_step_id not in known or step.fallback_step_id == step.step_id):
                raise ValueError("composite_action_fallback_invalid")
        fallback_by_step = {
            step.step_id: step.fallback_step_id
            for step in self.steps
            if step.fallback_step_id is not None
        }
        for start in fallback_by_step:
            seen: set[str] = set()
            current = start
            while current in fallback_by_step:
                if current in seen:
                    raise ValueError("composite_action_fallback_cycle")
                seen.add(current)
                current = fallback_by_step[current]
        edge_pairs: set[frozenset[str]] = set()
        for edge in self.edges:
            pair = frozenset((edge.source_step_id, edge.target_step_id))
            if (edge.source_step_id not in known or edge.target_step_id not in known
                    or edge.source_step_id == edge.target_step_id):
                raise ValueError("composite_action_edge_invalid")
            if pair in edge_pairs:
                raise ValueError("composite_action_edge_conflict")
            edge_pairs.add(pair)
        return self


class CompositeActionValidation(ActionContractModel):
    accepted: bool
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    selected_fallback_step_id: str | None = None

    @field_validator("errors", "warnings", mode="before")
    @classmethod
    def parse_validation_arrays(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value


def _validate_parameter_value(name: str, definition: ActionParameterDefinition, value: object) -> str | None:
    if definition.value_type == "boolean" and type(value) is not bool:
        return f"action_parameter_type_invalid:{name}"
    if definition.value_type == "integer" and type(value) is not int:
        return f"action_parameter_type_invalid:{name}"
    if definition.value_type == "number" and (
            isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(float(value))):
        return f"action_parameter_type_invalid:{name}"
    if definition.value_type == "string" and not isinstance(value, str):
        return f"action_parameter_type_invalid:{name}"
    if definition.value_type == "enum" and not any(
            type(value) is type(candidate) and value == candidate
            for candidate in definition.allowed_values):
        return f"action_parameter_value_invalid:{name}"
    if definition.value_type in {"integer", "number"}:
        if definition.minimum is not None and value < definition.minimum:
            return f"action_parameter_out_of_range:{name}"
        if definition.maximum is not None and value > definition.maximum:
            return f"action_parameter_out_of_range:{name}"
    return None


def _claims_conflict(
    left: tuple[str, ...],
    right: tuple[str, ...],
    projection: ActionCapabilityProjection,
) -> bool:
    conflicts = {frozenset(pair) for pair in projection.conflicting_claim_pairs}
    return any(a == b or frozenset((a, b)) in conflicts for a in left for b in right)


def _occupied_claim_errors(
    step: CompositeActionStep,
    projection: ActionCapabilityProjection,
    occupied_claims: tuple[str, ...],
) -> list[str]:
    if not occupied_claims:
        return []
    capability = next((item for item in projection.capabilities if item.capability_ref == step.capability_ref), None)
    if capability is not None and _claims_conflict(capability.claims, occupied_claims, projection):
        return [f"composite_step_claim_occupied:{step.step_id}"]
    return []

def _validate_step(step: CompositeActionStep, projection: ActionCapabilityProjection) -> list[str]:
    capabilities = {item.capability_ref: item for item in projection.capabilities}
    capability = capabilities.get(step.capability_ref)
    if capability is None:
        return [f"action_capability_missing:{step.step_id}"]
    errors = []
    if capability.availability != "available" or capability.realization_status != "ready":
        errors.append(f"action_capability_unavailable:{step.step_id}")
    if capability.activation_mode == "passive":
        errors.append(f"action_capability_passive_not_invocable:{step.step_id}")
    if (step.capability_revision != projection.revision
            or capability.capability_revision != projection.revision):
        errors.append(f"action_capability_revision_stale:{step.step_id}")
    if capability.requires_target and not step.target_refs:
        errors.append(f"action_target_required:{step.step_id}")
    if len(set(step.target_refs)) != len(step.target_refs):
        errors.append(f"action_target_duplicate:{step.step_id}")
    if any(target not in capability.target_refs for target in step.target_refs):
        errors.append(f"action_target_unavailable:{step.step_id}")
    for name in step.parameters.keys() - capability.parameters.keys():
        errors.append(f"action_parameter_unregistered:{step.step_id}:{name}")
    for name, definition in capability.parameters.items():
        if name not in step.parameters:
            if definition.required:
                errors.append(f"action_parameter_required:{step.step_id}:{name}")
            continue
        error = _validate_parameter_value(name, definition, step.parameters[name])
        if error is not None:
            errors.append(f"{error.split(':', 1)[0]}:{step.step_id}:{name}")
    return errors


def _sequential_ancestors(
    step_ids: set[str], edges: tuple[CompositeActionEdge, ...],
) -> dict[str, set[str]] | None:
    dependencies = {step_id: set() for step_id in step_ids}
    dependents = {step_id: set() for step_id in step_ids}
    for edge in edges:
        if edge.operator == "then":
            dependencies[edge.target_step_id].add(edge.source_step_id)
            dependents[edge.source_step_id].add(edge.target_step_id)
    ready = [step_id for step_id, parents in dependencies.items() if not parents]
    ancestors = {step_id: set() for step_id in step_ids}
    visited = 0
    while ready:
        step_id = ready.pop()
        visited += 1
        for target in dependents[step_id]:
            ancestors[target].add(step_id)
            ancestors[target].update(ancestors[step_id])
            dependencies[target].remove(step_id)
            if not dependencies[target]:
                ready.append(target)
    return ancestors if visited == len(step_ids) else None


def _plan_scope_errors(
    plan: CompositeActionPlan,
    projection: ActionCapabilityProjection,
    *,
    now: int,
    cancellation_generation: int,
) -> list[str]:
    errors: list[str] = []
    if plan.actor_id != projection.actor_id:
        errors.append("composite_action_actor_mismatch")
    if plan.runtime_id != projection.runtime_id:
        errors.append("composite_action_runtime_mismatch")
    if plan.capability_revision != projection.revision:
        errors.append("composite_action_capability_revision_stale")
    if now >= plan.expires_at or now >= projection.expires_at:
        errors.append("composite_action_expired")
    if plan.cancelled or plan.cancel_generation != cancellation_generation:
        errors.append("composite_action_cancelled")
    if len(plan.steps) > projection.max_composite_steps:
        errors.append("composite_action_step_limit_exceeded")
    return errors


def _composition_errors(
    plan: CompositeActionPlan, projection: ActionCapabilityProjection,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    step_ids = {step.step_id for step in plan.steps}
    ancestors = _sequential_ancestors(step_ids, plan.edges)
    for edge in plan.edges:
        if edge.operator not in projection.composition_operators:
            errors.append(f"composite_action_operator_unregistered:{edge.operator}")
            continue
        if edge.operator not in {"then", "parallel"}:
            errors.append(f"composite_action_operator_unsupported:{edge.operator}")
            continue
        if edge.operator == "parallel":
            if ancestors is not None and (
                edge.source_step_id in ancestors[edge.target_step_id]
                or edge.target_step_id in ancestors[edge.source_step_id]
            ):
                errors.append(
                    f"composite_action_parallel_dependency_conflict:{edge.source_step_id}:{edge.target_step_id}"
                )
                continue
            steps = {step.step_id: step for step in plan.steps}
            capability_by_ref = {item.capability_ref: item for item in projection.capabilities}
            left = capability_by_ref.get(steps[edge.source_step_id].capability_ref)
            right = capability_by_ref.get(steps[edge.target_step_id].capability_ref)
            if left is None or right is None:
                continue
            if _claims_conflict(left.claims, right.claims, projection):
                errors.append(f"composite_action_parallel_claim_conflict:{edge.source_step_id}:{edge.target_step_id}")
            elif left.claims or right.claims:
                warnings.append(
                    f"parallel_claims_require_runtime_check:{edge.source_step_id}:{edge.target_step_id}"
                )
    if ancestors is None:
        errors.append("composite_action_dependency_cycle")
    return errors, warnings


def validate_composite_action_plan(
    plan: CompositeActionPlan,
    projection: ActionCapabilityProjection,
    *,
    now: int,
    cancellation_generation: int,
) -> CompositeActionValidation:
    errors = _plan_scope_errors(
        plan, projection, now=now, cancellation_generation=cancellation_generation,
    )
    for step in plan.steps:
        errors.extend(_validate_step(step, projection))
    composition_errors, warnings = _composition_errors(plan, projection)
    errors.extend(composition_errors)
    return CompositeActionValidation(
        accepted=not errors, errors=tuple(errors), warnings=tuple(warnings),
    )


def _completed_step_errors(
    plan: CompositeActionPlan, known_steps: set[str], completed_step_ids: tuple[str, ...],
) -> list[str]:
    completed = set(completed_step_ids)
    errors = []
    if not completed.issubset(known_steps):
        errors.append("composite_step_completion_unknown")
    missing_predecessors = {
        edge.target_step_id for edge in plan.edges
        if edge.operator == "then" and edge.target_step_id in completed
        and edge.source_step_id not in completed
    }
    errors.extend(f"composite_step_completion_dependency_missing:{step_id}"
                  for step_id in sorted(missing_predecessors))
    return errors


def _step_dependencies_met(
    plan: CompositeActionPlan, step_id: str, completed_step_ids: tuple[str, ...],
) -> bool:
    return all(
        edge.source_step_id in completed_step_ids for edge in plan.edges
        if edge.operator == "then" and edge.target_step_id == step_id
    )


def _parallel_start_errors(
    plan: CompositeActionPlan, step_id: str, active_step_ids: tuple[str, ...],
) -> list[str]:
    parallel_steps = {
        edge.target_step_id if edge.source_step_id == step_id else edge.source_step_id
        for edge in plan.edges
        if edge.operator == "parallel" and step_id in (edge.source_step_id, edge.target_step_id)
    }
    return [
        f"composite_step_parallel_not_declared:{step_id}:{active_step_id}"
        for active_step_id in active_step_ids if active_step_id not in parallel_steps
    ]


def validate_composite_step_start(
    plan: CompositeActionPlan,
    projection: ActionCapabilityProjection,
    *,
    step_id: str,
    completed_step_ids: tuple[str, ...],
    active_step_ids: tuple[str, ...] = (),
    occupied_claims: tuple[str, ...] = (),
    now: int,
    cancellation_generation: int,
) -> CompositeActionValidation:
    result = validate_composite_action_plan(
        plan, projection, now=now, cancellation_generation=cancellation_generation,
    )
    errors = list(result.errors)
    steps = {step.step_id: step for step in plan.steps}
    if step_id not in steps:
        errors.append(f"composite_step_missing:{step_id}")
    elif step_id in completed_step_ids:
        errors.append(f"composite_step_already_completed:{step_id}")
    errors.extend(_completed_step_errors(plan, set(steps), completed_step_ids))
    if not _step_dependencies_met(plan, step_id, completed_step_ids):
        errors.append(f"composite_step_dependencies_pending:{step_id}")
    if step_id in steps:
        errors.extend(_parallel_start_errors(plan, step_id, active_step_ids))
        errors.extend(_occupied_claim_errors(steps[step_id], projection, occupied_claims))
    return CompositeActionValidation(
        accepted=not errors,
        errors=tuple(errors),
        warnings=result.warnings,
    )


def resolve_composite_action_fallback(
    plan: CompositeActionPlan,
    projection: ActionCapabilityProjection,
    *,
    failed_step_id: str,
    now: int,
    cancellation_generation: int,
    completed_step_ids: tuple[str, ...] = (),
    active_step_ids: tuple[str, ...] = (),
    occupied_claims: tuple[str, ...] = (),
) -> CompositeActionValidation:
    errors = _plan_scope_errors(
        plan, projection, now=now, cancellation_generation=cancellation_generation,
    )
    composition_errors, warnings = _composition_errors(plan, projection)
    errors.extend(composition_errors)
    steps = {step.step_id: step for step in plan.steps}
    failed_step = steps.get(failed_step_id)
    if failed_step is None:
        errors.append(f"composite_step_missing:{failed_step_id}")
        fallback_id = None
    else:
        if failed_step_id in completed_step_ids or failed_step_id in active_step_ids:
            errors.append(f"composite_step_outcome_conflict:{failed_step_id}")
        if not _step_dependencies_met(plan, failed_step_id, completed_step_ids):
            errors.append(f"composite_step_dependencies_pending:{failed_step_id}")
        fallback_id = failed_step.fallback_step_id
        if fallback_id is None:
            errors.append(f"composite_fallback_not_declared:{failed_step_id}")
    if fallback_id is not None:
        errors.extend(_completed_step_errors(plan, set(steps), completed_step_ids))
        if fallback_id in completed_step_ids:
            errors.append(f"composite_fallback_already_completed:{fallback_id}")
        if not _step_dependencies_met(plan, fallback_id, completed_step_ids):
            errors.append(f"composite_fallback_dependencies_pending:{fallback_id}")
        errors.extend(_validate_step(steps[fallback_id], projection))
        errors.extend(_parallel_start_errors(plan, fallback_id, active_step_ids))
        errors.extend(_occupied_claim_errors(steps[fallback_id], projection, occupied_claims))
    return CompositeActionValidation(
        accepted=not errors,
        errors=tuple(errors),
        warnings=tuple(warnings),
        selected_fallback_step_id=fallback_id if not errors else None,
    )


def cancel_composite_action_plan(
    plan: CompositeActionPlan,
    *,
    now: int,
    cancellation_generation: int,
) -> CompositeActionPlan:
    if plan.cancelled:
        raise ValueError("composite_action_cancelled")
    if cancellation_generation != plan.cancel_generation:
        raise ValueError("composite_action_cancel_generation_stale")
    if now >= plan.expires_at:
        raise ValueError("composite_action_expired")
    if now >= plan.cancellable_until:
        raise ValueError("composite_action_cancel_window_closed")
    return plan.model_copy(update={"cancel_generation": cancellation_generation + 1, "cancelled": True})


__all__ = [
    "ActionCapability",
    "ActionCapabilityProjection",
    "ActionParameterDefinition",
    "CompositeActionEdge",
    "CompositeActionPlan",
    "CompositeActionStep",
    "CompositeActionValidation",
    "cancel_composite_action_plan",
    "resolve_composite_action_fallback",
    "validate_composite_action_plan",
    "validate_composite_step_start",
]
