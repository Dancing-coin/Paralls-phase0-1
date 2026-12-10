from __future__ import annotations

from collections.abc import Mapping
import re
from typing import Callable, Protocol, Sequence

from pydantic import TypeAdapter

from app.character_agent.models.simulation_seed import CharacterContinuityCommand, CharacterContinuityReceipt
from app.models.authority_event import AuthorityEvent
from app.population_continuity.batch import PopulationOwnerBoundIntent, PopulationPlanner
from app.population_continuity.domain_projection_sources import production_receipt_population_projections
from app.population_continuity.hot_state import HOT_FIELDS
from app.population_continuity.models import PopulationWorldPlan
from app.population_continuity.social_input import FrozenSocialPlanningInput
from app.population_continuity.source_inputs import HouseholdScheduleInput, OrganizationScheduleInput
from app.population_continuity.models import BatchIntentCandidate
from app.population_continuity.seed_planner import CharacterSeedPlanner
from app.population_continuity.siming_contracts import (
    PopulationB0BatchStats,
    PopulationB0ContinuousDelta,
    PopulationBatchReport,
    PopulationCadenceInput,
    PopulationCognitionStats,
    PopulationCycleResult,
    PopulationOwnerBatchResult,
    PopulationOwnerReceipt,
    PopulationProjection,
    PopulationReadSet,
    register_b0_delta_fields_from_population_state,
    _validate_b0_delta_extension_fields,
)
from app.population_continuity.decision_surface import PopulationCapabilityCatalog, PopulationCapabilityDescriptor, PopulationDecision, PopulationDecisionPlanner, PopulationDecisionPolicy
from app.population_continuity.driver_arbitration import DriverArbitrator
from app.population_continuity.fair_focus import FairFocusQueue
from app.population_continuity.prepared_frame import native_method, take_population_frame, unadjusted_population_event


class PopulationOwnerExecutor(Protocol):
    def submit(self, intent: BatchIntentCandidate, *, read_set: PopulationReadSet) -> PopulationOwnerReceipt: ...


class CharacterContinuityPort(Protocol):
    def apply_command(self, command: CharacterContinuityCommand) -> CharacterContinuityReceipt: ...

    def current_revision(self, actor_ref: str) -> int: ...


ReadSetBuilder = Callable[[AuthorityEvent, PopulationCadenceInput], PopulationReadSet]
_CHARACTER_REF_PATTERN = re.compile(r"character:[a-z0-9_.@-]+")
_POPULATION_PROJECTIONS_ADAPTER = TypeAdapter(tuple[PopulationProjection, ...])
_NATIVE_PROJECTION_ADAPTER = _POPULATION_PROJECTIONS_ADAPTER
_NATIVE_PROJECTION_VALIDATOR = _POPULATION_PROJECTIONS_ADAPTER.validator
_NATIVE_VALIDATE_PROJECTIONS = TypeAdapter.validate_python


def default_population_read_set_builder(event: AuthorityEvent, cadence: PopulationCadenceInput) -> PopulationReadSet:
    """Build the scoped projection envelope and the fixed bakery owner context."""
    projections = tuple()
    native_validation = False
    raw = event.payload.get("population_projections")
    if raw is None:
        raw = [event.payload[key] for key in ("world_mode_projection", "organization_projection", "household_projection", "social_projection", "public_projection") if isinstance(event.payload.get(key), dict)]
    if isinstance(raw, (list, tuple)):
        adapter = _POPULATION_PROJECTIONS_ADAPTER
        validate = adapter.validate_python
        native_validation = (adapter is _NATIVE_PROJECTION_ADAPTER
            and native_method(adapter, "validate_python", _NATIVE_VALIDATE_PROJECTIONS)
            and adapter.validator is _NATIVE_PROJECTION_VALIDATOR)
        projections = validate(
            tuple(item for item in raw if isinstance(item, dict))
        )
    owner_receipt_value = event.payload.get("population_owner_receipt")
    organization_projection = event.payload.get("organization_projection")
    if isinstance(owner_receipt_value, dict) and isinstance(organization_projection, dict):
        from app.population_continuity.siming_contracts import PopulationOwnerReceipt

        try:
            owner_receipt = PopulationOwnerReceipt.model_validate(owner_receipt_value)
            projections = production_receipt_population_projections(
                owner_receipt=owner_receipt,
                organization_projection=organization_projection,
                scope=cadence.report_scope,
            )
        except (TypeError, ValueError):
            projections = ()
    def named_value(name: str, *aliases: str) -> object:
        value = event.payload.get(name)
        if value is None:
            for projection in projections:
                if projection.ref in aliases:
                    value = projection.payload
                    break
        if isinstance(value, dict) and isinstance(value.get("payload"), dict):
            value = value["payload"]
        return value

    plan_value = event.payload.get("population_world_plan") or event.payload.get("world_plan")
    if plan_value is None:
        for projection in projections:
            if projection.ref in {"world_mode", "world-mode", "world_mode_projection"}:
                plan_value = projection.payload.get("population_world_plan") or projection.payload.get("world_plan") or projection.payload.get("plan")
                break
    pending_value = event.payload.get("activation_pending_projection") or event.payload.get("activation_pending_context")
    if isinstance(plan_value, dict) and isinstance(plan_value.get("payload"), dict):
        plan_value = plan_value["payload"]
    if isinstance(pending_value, dict) and isinstance(pending_value.get("payload"), dict):
        pending_value = pending_value["payload"]
    if isinstance(plan_value, dict) and isinstance(pending_value, dict):
        try:
            plan = PopulationWorldPlan.model_validate(plan_value)
            pending_candidates = ((pending_value,) if "change_ref" in pending_value else tuple(
                item for item in pending_value.values() if isinstance(item, dict)
            ))
            pending_rows = tuple(
                row for row in pending_candidates
                if isinstance(row, dict)
                and row.get("kind") == "schedule_gated_supply"
                and row.get("status") == "released"
                and row.get("plan_digest") == PopulationPlanner.schedule_pending_digest(plan)
            )
            def source_value(name: str) -> object:
                value = named_value(name, name.removesuffix("_projection"))
                input_name = name.removesuffix("_projection") + "_input"
                if isinstance(value, dict) and isinstance(value.get(input_name), dict):
                    value = value[input_name]
                return value
            source_values = {
                "social_input": FrozenSocialPlanningInput.model_validate(source_value("social_projection")),
                "household_input": HouseholdScheduleInput.model_validate(source_value("household_projection")),
                "organization_input": OrganizationScheduleInput.model_validate(source_value("organization_projection")),
            }
            if len(pending_rows) == 1:
                pending = pending_rows[0]
                for index, projection in enumerate(projections):
                    payload = projection.payload
                    if str(payload.get("candidate_kind") or payload.get("kind") or payload.get("behavior_kind") or "") != "schedule_gated_supply":
                        continue
                    actor_ref = str(payload.get("actor_ref") or payload.get("profile_ref") or "")
                    candidate = plan.candidates[0]
                    if (
                        candidate.profile_ref != actor_ref
                        or pending.get("profile_ref") != actor_ref
                        or pending.get("world_ref") != plan.world_ref
                        or pending.get("lock_ref") not in plan.activation_lock_refs
                        or any(value.recipient_ref != actor_ref for value in source_values.values())
                    ):
                        continue
                    context = {
                        "plan": plan.model_dump(mode="json"),
                        "pending_change_ref": pending.get("change_ref"),
                        **{key: value.model_dump(mode="json") for key, value in source_values.items()},
                    }
                    projections = projections[:index] + (
                        projection.model_copy(update={"payload": {**payload, "schedule_gated_supply_owner_context": context}}, deep=True),
                    ) + projections[index + 1:]
                    break
        except (KeyError, TypeError, ValueError):
            pass
    temporal_pins = event.payload.get("temporal_pins")
    if temporal_pins is not None and not isinstance(temporal_pins, dict):
        raise ValueError("population_temporal_pins_invalid")
    frame = take_population_frame(event)
    if frame is not None and native_validation and unadjusted_population_event(event):
        return frame.read_set(cadence, projections, temporal_pins=temporal_pins)
    return PopulationReadSet.from_inputs(cadence, projections, temporal_pins=temporal_pins)


class PopulationSimulationCapability:
    _ADMITTED_SCOPES = frozenset({"organization:summary", "public", "actor:self"})
    _V1_SELECTOR = "selector:cohort-bakery:v1"
    _V1_RULESET = "rules:cohort-bakery:v1"
    _V1_ACTORS = ("character:char_a", "character:char_b", "character:char_c")

    def __init__(self, *, planner: PopulationPlanner | None = None, seed_planner: CharacterSeedPlanner | None = None, owner_executor: PopulationOwnerExecutor | None = None, continuity_port: CharacterContinuityPort | None = None, decision_planner: PopulationDecisionPlanner | None = None, owner_executors: Mapping[str, PopulationOwnerExecutor] | None = None, driver_arbitrator: DriverArbitrator | None = None, focus_queue: FairFocusQueue | None = None) -> None:
        self._planner = planner or PopulationPlanner()
        self._seed_planner = seed_planner or CharacterSeedPlanner()
        self._owner_executor = owner_executor
        self._continuity_port = continuity_port
        self._decision_planner = decision_planner or PopulationDecisionPlanner()
        self._owner_executors = dict(owner_executors or {})
        # Optional on purpose: existing callers construct this service without
        # scheduling state, and adding required state would be a breaking change
        # for a capability that is still bounded.
        self._driver_arbitrator = driver_arbitrator
        self._focus_queue = focus_queue
        self._last_b0_stats: PopulationB0BatchStats | None = None

    def _claim_driver(
        self,
        *,
        subject_ref: str,
        dimension: str,
        window_start: int,
        window_end: int,
        scope_ref: str,
    ) -> bool:
        """Ask the arbitrator for this window before settling an owner effect.

        Returns ``True`` when no arbitrator is configured, preserving the previous
        behaviour for callers that have not opted into driver arbitration.
        """
        if self._driver_arbitrator is None:
            return True
        from app.population_continuity.driver_arbitration import DriverClaim

        decision = self._driver_arbitrator.request(
            DriverClaim(
                subject_ref=subject_ref,
                dimension=dimension,
                driver_ref="driver:population_capability",
                window_start=window_start,
                window_end=window_end,
                scope_ref=scope_ref,
            )
        )
        return decision.granted

    @property
    def last_b0_stats(self) -> PopulationB0BatchStats | None:
        return self._last_b0_stats.model_copy(deep=True) if self._last_b0_stats else None

    @classmethod
    def default_decision_policy(cls, cadence: PopulationCadenceInput) -> PopulationDecisionPolicy:
        return PopulationDecisionPolicy(
            policy_revision=cadence.policy_revision,
            default_fidelity_tier="B1",
            budget=cadence.budget,
            # 时钟追赶窗口数不应限制同一窗口的领域候选；角色额度由 selector 统一约束。
            max_candidates=cadence.budget,
        )

    @classmethod
    def default_capabilities(
        cls, cadence: PopulationCadenceInput
    ) -> tuple[PopulationCapabilityDescriptor, ...]:
        return PopulationCapabilityCatalog.default(cadence.policy_revision)

    def run_default_decision_cycle(
        self, cadence_input: PopulationCadenceInput, read_set: PopulationReadSet
    ) -> PopulationCycleResult:
        return self.run_decision_cycle(
            cadence_input,
            read_set,
            self.default_decision_policy(cadence_input),
            self.default_capabilities(cadence_input),
        )

    def build_b0_continuous_deltas(
        self, cadence_input: PopulationCadenceInput, read_set: PopulationReadSet
    ) -> tuple[PopulationB0ContinuousDelta, ...]:
        """生成有界连续状态增量，不触发候选、记忆或 Owner 写入。"""
        if read_set.cadence != cadence_input:
            raise ValueError("stale_read_set")
        self._last_b0_stats = None
        deltas: list[PopulationB0ContinuousDelta] = []
        due_count = 0
        rejected_count = 0
        actor_refs: set[str] = set()
        validated_template: PopulationB0ContinuousDelta | None = None
        for projection in sorted(read_set.projections, key=lambda item: item.ref):
            payload = projection.payload
            if payload.get("fidelity_tier") != "B0":
                continue
            actor_ref = payload.get("actor_ref")
            state_deltas = payload.get("state_deltas", {})
            if not isinstance(actor_ref, str) or not actor_ref.startswith("character:"):
                raise ValueError("b0_actor_ref_invalid")
            if not isinstance(state_deltas, dict):
                raise ValueError("b0_state_invalid")
            if actor_ref in actor_refs:
                raise ValueError("b0_actor_duplicate")
            actor_refs.add(actor_ref)
            if projection.scope != "public" or payload.get("scope") != "public":
                raise ValueError("b0_scope_invalid")
            if any(key in payload for key in ("memory_candidates", "llm_request", "full_profile")):
                raise ValueError("b0_deep_state_forbidden")
            source_vector = dict(projection.revision_vector)
            if (
                not source_vector
                or source_vector != dict(cadence_input.base_revision_vector)
                or payload.get("source_revision_vector") != source_vector
            ):
                raise ValueError("b0_source_revision_mismatch")
            raw_from_tick = payload.get("from_tick")
            raw_to_tick = payload.get("to_tick")
            raw_cursor = payload.get("simulation_tick_cursor")
            raw_revision = payload.get("actor_revision")
            if (
                not isinstance(raw_from_tick, int)
                or isinstance(raw_from_tick, bool)
                or not isinstance(raw_to_tick, int)
                or isinstance(raw_to_tick, bool)
                or not isinstance(raw_cursor, int)
                or isinstance(raw_cursor, bool)
                or (
                    raw_from_tick != cadence_input.window_start
                    and raw_from_tick != 0
                )
                or raw_to_tick != cadence_input.window_end
                or raw_cursor != cadence_input.window_end
            ):
                raise ValueError("b0_window_invalid")
            if (
                not isinstance(raw_revision, int)
                or isinstance(raw_revision, bool)
                or raw_revision < 0
            ):
                raise ValueError("b0_actor_revision_invalid")
            due_refs = payload.get("due_obligation_refs", ())
            if (
                not isinstance(due_refs, (list, tuple))
                or any(not isinstance(item, str) or not item for item in due_refs)
            ):
                raise ValueError("b0_due_obligation_invalid")
            presentation_seed = payload.get("presentation_seed", {})
            if not isinstance(presentation_seed, dict):
                raise ValueError("b0_presentation_seed_invalid")
            canonical_idempotency_key = f"b0:{cadence_input.cadence_id}:{actor_ref}"
            if payload.get("idempotency_key") != canonical_idempotency_key:
                raise ValueError("b0_idempotency_invalid")
            population_state = payload.get("population_state", {})
            if not isinstance(population_state, Mapping):
                raise ValueError("b0_state_schema_invalid")
            population_state_schema = payload.get("population_state_schema", {})
            if not isinstance(population_state_schema, Mapping):
                raise ValueError("b0_state_schema_invalid")
            register_b0_delta_fields_from_population_state(population_state, population_state_schema)
            _validate_b0_delta_extension_fields(state_deltas)
            for key, value in state_deltas.items():
                if key in {"last_update_tick", "next_due_tick"} and (
                    not isinstance(value, int) or isinstance(value, bool) or value < 0
                ):
                    raise ValueError("b0_state_value_invalid")
                if key in {"fatigue", "need_pressure", "starvation_credit"} and (
                    not isinstance(value, (int, float))
                    or isinstance(value, bool)
                    or not 0.0 <= float(value) <= 1.0
                ):
                    raise ValueError("b0_state_value_invalid")
                if key == "activity_phase" and value not in {
                    "morning", "afternoon", "evening", "night", "rest", "routine", "routine_work", "leisure"
                }:
                    raise ValueError("b0_state_value_invalid")
            delta_values = {
                "actor_ref": actor_ref,
                "fidelity_tier": "B0",
                "from_tick": raw_from_tick,
                "to_tick": raw_to_tick,
                "simulation_tick_cursor": raw_cursor,
                "actor_revision": raw_revision,
                "state_deltas": dict(state_deltas),
                "presentation_seed": dict(presentation_seed),
                "due_obligation_refs": tuple(due_refs),
                "source_revision_vector": source_vector,
                "scope": "public",
                "idempotency_key": canonical_idempotency_key,
            }
            if validated_template is None:
                delta = PopulationB0ContinuousDelta(**delta_values)
                validated_template = delta
            else:
                delta = validated_template.model_copy(update=delta_values)
            due_count += len(delta.due_obligation_refs)
            deltas.append(delta)
        self._last_b0_stats = PopulationB0BatchStats(
            cadence_id=cadence_input.cadence_id,
            read_set_digest=read_set.read_set_digest,
            actor_count=len(deltas),
            due_count=due_count,
            deferred_count=max(0, due_count - cadence_input.catch_up_limit),
            rejected_count=rejected_count,
        )
        return tuple(deltas)

    def run_receipt_pinned_decision_cycle(
        self,
        cadence_input: PopulationCadenceInput,
        read_set: PopulationReadSet,
        owner_receipt: PopulationOwnerReceipt,
    ) -> PopulationCycleResult:
        """Continue a batch only from one committed Organization receipt."""
        if (
            owner_receipt.owner_ref != "actor_gameplay.organization_domain"
            or owner_receipt.event_family
            != "gameplay.organization.production_work_contribution_accepted"
            or not owner_receipt.committed
            or (
                owner_receipt.zero_write
                and owner_receipt.idempotency_status != "duplicate_replayed"
            )
            or not owner_receipt.revision_vector
            or dict(owner_receipt.revision_vector) != cadence_input.base_revision_vector
        ):
            return self._requeue(
                f"population-decision:{cadence_input.cadence_id}:requeue",
                read_set,
                "owner_rejected",
            )
        return self._run_decision_cycle(
            cadence_input,
            read_set,
            self.default_decision_policy(cadence_input),
            self.default_capabilities(cadence_input),
            accepted_owner_receipt_refs=(owner_receipt.receipt_ref,),
        )

    @staticmethod
    def is_v1_fixture(read_set: PopulationReadSet) -> bool:
        return PopulationSimulationCapability._looks_like_v1_cohort(read_set)

    def run_decision_cycle(
        self,
        cadence_input: PopulationCadenceInput,
        read_set: PopulationReadSet,
        policy: PopulationDecisionPolicy,
        capabilities: tuple[PopulationCapabilityDescriptor, ...],
    ) -> PopulationCycleResult:
        if read_set.cadence != cadence_input:
            return self._run_decision_cycle(
                cadence_input, read_set, policy, capabilities
            )
        try:
            b0_results = self.build_b0_continuous_deltas(cadence_input, read_set)
        except ValueError as exc:
            reason = str(exc)
            if hasattr(exc, "errors"):
                errors = exc.errors()
                if errors:
                    message = str(errors[0].get("ctx", {}).get("error", ""))
                    reason = message or str(errors[0].get("msg", reason))
            requeue = self._requeue(
                f"population-decision:{cadence_input.cadence_id}:requeue",
                read_set,
                reason,
            )
            return requeue.model_copy(
                update={
                    "cognition_stats": PopulationCognitionStats(
                        requeue_reasons=(reason,)
                    )
                }
            )
        decision_projections = tuple(
            projection
            for projection in read_set.projections
            if projection.payload.get("fidelity_tier") != "B0"
            and self._expensive_projection_admitted(
                projection, policy.default_fidelity_tier
            )
        )
        admitted_projection_refs = {
            projection.ref for projection in decision_projections
        }
        excluded_expensive_count = sum(
            1
            for projection in read_set.projections
            if projection.payload.get("fidelity_tier") != "B0"
            and projection.ref not in admitted_projection_refs
        )
        decision_read_set = PopulationReadSet.from_inputs(
            cadence_input, decision_projections, temporal_pins=read_set.temporal_pins
        )
        result = self._run_decision_cycle(
            cadence_input, decision_read_set, policy, capabilities
        )
        decision = result.decision
        selected = tuple(decision.selected_candidates) if decision else ()
        deferred = tuple(decision.deferred_candidates) if decision else ()
        report = result.report.model_copy(
            update={"read_set_digest": read_set.read_set_digest}, deep=True
        )
        reasons = tuple(
            reason
            for reason in (
                result.reason,
                "expensive_candidate_not_admitted" if excluded_expensive_count else "",
            )
            if reason
        )
        return result.model_copy(
            update={
                "report": report,
                "b0_results": b0_results,
                "cognition_stats": PopulationCognitionStats(
                    b0_advanced=len(b0_results),
                    quiet_actors=len(b0_results),
                    active_actors=len({candidate.actor_ref for candidate in selected}),
                    deep_selected=len(selected),
                    deep_deferred=len(deferred) + excluded_expensive_count,
                    requeue_reasons=reasons,
                ),
            },
        )

    @staticmethod
    def _expensive_projection_admitted(
        projection: object, default_fidelity_tier: str
    ) -> bool:
        payload = projection.payload
        explicit_fidelity = payload.get("fidelity_tier")
        fidelity = explicit_fidelity or default_fidelity_tier
        if fidelity == "B3":
            # 仅个人连续性通道可携带锁凭据；真实锁在调用 Core 前再次核验。
            return (payload.get("candidate_kind") == "routine_work" and payload.get("due") is True
                    and type(payload.get("activation_lock_ref")) is str
                    and bool(payload["activation_lock_ref"])
                    and type(payload.get("activation_lock_revision")) is int
                    and payload["activation_lock_revision"] >= 0)
        if fidelity not in {"B1", "B2"}:
            return False
        # 旧 read-set 未声明 tier 时仅沿用既有 B1/B2 policy；新生产投影必须显式授权。
        if explicit_fidelity is None:
            return True
        status = str(
            payload.get("status")
            or payload.get("due_status")
            or payload.get("obligation_status")
            or ""
        )
        due = (
            payload.get("due") is True
            or status in {"due", "overdue"}
            or str(payload.get("candidate_kind", "")).endswith("_due")
        )
        activation = (
            bool(payload.get("activation_receipt_ref"))
            and payload.get("activation_status") in {"released", "committed"}
        )
        return due or activation

    def _run_decision_cycle(
        self,
        cadence_input: PopulationCadenceInput,
        read_set: PopulationReadSet,
        policy: PopulationDecisionPolicy,
        capabilities: tuple[PopulationCapabilityDescriptor, ...],
        *,
        accepted_owner_receipt_refs: Sequence[str] = (),
    ) -> PopulationCycleResult:
        """Evaluate and settle a generic decision through existing authority paths."""
        if read_set.cadence != cadence_input:
            return self._requeue(f"population-batch:{cadence_input.cadence_id}:requeue", read_set, "stale_read_set")
        # Only descriptors that claim to be the governed catalog's own entries are
        # held to the strict owner-contract standard.  Callers may legitimately
        # supply narrower descriptors (tests, adapters) that never settle an owner
        # fact; validating those against the catalog would reject valid work.
        governed = {
            item.capability_id
            for item in PopulationCapabilityCatalog.default(cadence_input.policy_revision)
        }
        for descriptor in capabilities:
            if descriptor.capability_id not in governed:
                continue
            try:
                descriptor.require_owner_contract()
            except ValueError:
                return self._requeue(
                    f"population-batch:{cadence_input.cadence_id}:requeue",
                    read_set,
                    "capability_owner_contract_invalid",
                )
        candidates = self._decision_planner.evaluate(read_set, capabilities, policy)
        candidates = self._decision_planner.filter_registered(candidates, capabilities)
        decision = self._decision_planner.select(
            candidates,
            policy,
            focus_queue=self._focus_queue,
        ).model_copy(
            update={"read_set_digest": read_set.read_set_digest}
        )
        selected_refs = {
            projection_ref
            for candidate in decision.selected_candidates
            for projection_ref in candidate.source_projection_refs
        }
        selected_projections = tuple(
            projection for projection in read_set.projections if projection.ref in selected_refs
        )
        if not selected_projections:
            report = PopulationBatchReport(
                batch_ref=f"population-decision:{cadence_input.cadence_id}",
                selected_count=0,
                budget_used=decision.budget_used,
                budget_remaining=decision.budget_remaining,
                read_set_digest=read_set.read_set_digest,
                result_digest=decision.result_digest,
            )
            return PopulationCycleResult(
                status="accepted",
                batch_ref=report.batch_ref,
                report=report,
                decision=decision,
                production_append_count=0,
            )
        for candidate in decision.selected_candidates:
            projection = next(
                (item for item in read_set.projections if item.ref in candidate.source_projection_refs),
                None,
            )
            descriptor = next(
                (item for item in capabilities if candidate.behavior_kind in item.accepted_behavior_kinds),
                None,
            )
            if projection is not None and descriptor is not None:
                requested_owner = projection.payload.get("owner_ref") or projection.payload.get("target_owner")
                if requested_owner is not None and str(requested_owner) != descriptor.target_owner:
                    return self._requeue(
                        f"population-decision:{cadence_input.cadence_id}:requeue",
                        read_set,
                        "capability_owner_override_denied",
                    )
        unknown_selected = tuple(
            candidate
            for candidate in decision.selected_candidates
            if candidate.behavior_kind not in PopulationPlanner.ADMITTED_BEHAVIORS
        )
        settled_owner_receipt_refs = {
            str(candidate_source.payload.get("source_owner_receipt_ref"))
            for candidate_source in selected_projections
            if candidate_source.payload.get("source_owner_receipt_ref")
        }
        if not settled_owner_receipt_refs.issubset(accepted_owner_receipt_refs):
            return self._requeue(
                f"population-decision:{cadence_input.cadence_id}:requeue",
                read_set,
                "unverified_owner_receipt",
            )
        generic_owner_candidates = tuple(
            candidate
            for candidate in decision.selected_candidates
            if "owner_bound_intent" in candidate.allowed_outputs
            and candidate.behavior_kind != "schedule_gated_supply"
            and not any(
                item.payload.get("source_owner_receipt_ref")
                for item in selected_projections
                if item.ref in candidate.source_projection_refs
            )
        )
        if generic_owner_candidates:
            intent_rows: list[
                tuple[object, object, PopulationOwnerExecutor | None, BatchIntentCandidate]
            ] = []
            for candidate in generic_owner_candidates:
                projection = next(item for item in read_set.projections if item.ref in candidate.source_projection_refs)
                executor = self._owner_executors.get(candidate.capability_id)
                payload = dict(projection.payload.get("owner_payload") or projection.payload)
                intent = BatchIntentCandidate(
                    intent_ref=candidate.candidate_ref,
                    profile_ref=candidate.actor_ref,
                    intent_kind=str(payload.get("intent_kind") or candidate.behavior_kind),
                    payload=payload,
                    expected_revisions=dict(candidate.source_revision_vector),
                    policy_revision=policy.policy_revision,
                    package_revision=candidate.capability_id,
                    idempotency_key=candidate.idempotency_key,
                    correlation_id=cadence_input.cadence_id,
                    source_ref=candidate.source_projection_refs[0],
                    privacy_scope=projection.scope,
                )
                intent_rows.append((candidate, projection, executor, intent))
            receipt_by_intent: dict[str, PopulationOwnerReceipt] = {}
            append_count = 0
            groups: dict[tuple[object, ...], list[tuple[PopulationOwnerExecutor, BatchIntentCandidate]]] = {}
            for candidate, projection, executor, intent in intent_rows:
                if executor is None:
                    receipt_by_intent[intent.intent_ref] = PopulationOwnerReceipt(
                        receipt_ref=f"requeue:{intent.intent_ref}",
                        owner_ref=str(getattr(candidate, "target_owner", "population:owner")),
                        event_family=str(getattr(candidate, "behavior_kind", "population.owner")),
                        committed=False,
                        revision_vector={},
                        zero_write=True,
                        idempotency_status="rejected",
                        settlement_status="requeue",
                        reason="capability_owner_adapter_missing",
                    )
                    continue
                descriptor = next(
                    item for item in capabilities
                    if candidate.behavior_kind in item.accepted_behavior_kinds
                )
                group_key = (
                    candidate.capability_id,
                    descriptor.target_owner,
                    projection.scope,
                    policy.policy_revision,
                    cadence_input.ruleset_revision,
                    tuple(sorted(cadence_input.base_revision_vector.items())),
                )
                groups.setdefault(group_key, []).append((executor, intent))
            for rows in groups.values():
                executor = rows[0][0]
                intents = tuple(row[1] for row in rows)
                submit_batch = getattr(executor, "submit_batch", None)
                if len(intents) > 1 and callable(submit_batch):
                    batch_result = submit_batch(intents, read_set=read_set)
                    if not isinstance(batch_result, PopulationOwnerBatchResult):
                        raise TypeError("population_owner_batch_result_invalid")
                    if len(batch_result.receipts) != len(intents):
                        raise ValueError("population_owner_batch_receipts_incomplete")
                    append_count += batch_result.append_count
                    receipt_by_intent.update(
                        (intent.intent_ref, receipt)
                        for intent, receipt in zip(
                            intents, batch_result.receipts, strict=True
                        )
                    )
                    continue
                for intent in intents:
                    receipt = executor.submit(intent, read_set=read_set)
                    receipt_by_intent[intent.intent_ref] = receipt
                    append_count += int(receipt.committed and not receipt.zero_write)
            receipts = [
                receipt_by_intent[intent.intent_ref]
                for _, _, _, intent in intent_rows
            ]
            if any(
                not receipt.committed
                or (receipt.zero_write and receipt.idempotency_status != "duplicate_replayed")
                for receipt in receipts
            ):
                return PopulationCycleResult(
                    status="requeue",
                    batch_ref=f"population-decision:{cadence_input.cadence_id}",
                    report=PopulationBatchReport(
                        batch_ref=f"population-decision:{cadence_input.cadence_id}",
                        owner_intent_count=len(generic_owner_candidates),
                        budget_used=decision.budget_used,
                        budget_remaining=decision.budget_remaining,
                        read_set_digest=read_set.read_set_digest,
                        result_digest=decision.result_digest,
                    ),
                    decision=decision,
                    owner_receipts=tuple(receipts),
                    reason="owner_rejected",
                    production_append_count=append_count,
                )
            if self._continuity_port is not None and any(
                candidate.behavior_kind in {
                    "organization_production_work_contribution",
                    "inventory_output_custody",
                }
                for candidate in generic_owner_candidates
            ):
                receipt_by_projection = {
                    candidate.source_projection_refs[0]: receipt.receipt_ref
                    for candidate, receipt in zip(generic_owner_candidates, receipts)
                    if receipt.committed
                }
                settled_projections = tuple(
                    projection.model_copy(
                        update={
                            "payload": {
                                **projection.payload,
                                "source_owner_receipt_ref": receipt_by_projection[projection.ref],
                                "source_owner_receipt_refs": (receipt_by_projection[projection.ref],),
                            }
                        },
                        deep=True,
                    )
                    if projection.ref in receipt_by_projection
                    else projection
                    for projection in selected_projections
                )
                selected_read_set = PopulationReadSet.from_inputs(
                    cadence_input, settled_projections, temporal_pins=read_set.temporal_pins
                )
                core_refs = {
                    candidate.actor_ref
                    for candidate in decision.selected_candidates
                    if "character_core_command" in candidate.allowed_outputs
                    and candidate.actor_ref.startswith("character:")
                }
                settled = tuple(receipt.receipt_ref for receipt in receipts)
                settled_result = self._run_cycle_impl(
                    cadence_input,
                    selected_read_set,
                    allowed_character_core_refs=core_refs,
                    accepted_owner_receipt_refs=settled,
                )
                return settled_result.model_copy(
                    update={
                        "decision": decision,
                        "owner_receipts": tuple(receipts),
                        "production_append_count": append_count,
                    }
                )
            return PopulationCycleResult(
                status="accepted",
                batch_ref=f"population-decision:{cadence_input.cadence_id}",
                report=PopulationBatchReport(
                    batch_ref=f"population-decision:{cadence_input.cadence_id}",
                    selected_cohort_refs=tuple(candidate.actor_ref for candidate in decision.selected_candidates),
                    owner_intent_count=len(generic_owner_candidates),
                    owner_committed_count=sum(
                        1
                        for receipt in receipts
                        if receipt.committed
                        and (
                            not receipt.zero_write
                            or receipt.idempotency_status == "duplicate_replayed"
                        )
                    ),
                    budget_used=decision.budget_used,
                    budget_remaining=decision.budget_remaining,
                    read_set_digest=read_set.read_set_digest,
                    result_digest=decision.result_digest,
                ),
                decision=decision,
                owner_receipts=tuple(receipts),
                production_append_count=append_count,
            )
        if unknown_selected:
            if any(
                output in {"owner_bound_intent", "character_core_command"}
                for candidate in unknown_selected
                for output in candidate.allowed_outputs
            ):
                return self._requeue(
                    f"population-decision:{cadence_input.cadence_id}:requeue",
                    read_set,
                    "capability_output_unsupported",
                )
            if len(unknown_selected) != len(decision.selected_candidates):
                return self._requeue(
                    f"population-decision:{cadence_input.cadence_id}:requeue",
                    read_set,
                    "mixed_generic_output_unsupported",
                )
            presentation = {
                candidate.actor_ref: {
                    "actor_ref": candidate.actor_ref,
                    "behavior_kind": candidate.behavior_kind,
                    "fidelity_tier": candidate.fidelity_tier,
                    "source_projection_refs": list(candidate.source_projection_refs),
                }
                for candidate in unknown_selected
                if "presentation_seed" in candidate.allowed_outputs
            }
            activations = tuple(
                candidate.source_projection_refs[0]
                for candidate in unknown_selected
                if "activation_candidate" in candidate.allowed_outputs and candidate.source_projection_refs
            )
            report = PopulationBatchReport(
                batch_ref=f"population-decision:{cadence_input.cadence_id}",
                selected_cohort_refs=tuple(candidate.actor_ref for candidate in unknown_selected),
                presentation_seeds=presentation,
                activation_candidates=activations,
                selected_count=len(unknown_selected),
                presentation_seed_count=len(presentation),
                activation_candidate_count=len(activations),
                budget_used=decision.budget_used,
                budget_remaining=decision.budget_remaining,
                read_set_digest=read_set.read_set_digest,
                result_digest=decision.result_digest,
            )
            return PopulationCycleResult(
                status="accepted",
                batch_ref=report.batch_ref,
                report=report,
                decision=decision,
                production_append_count=0,
            )
        selected_read_set = PopulationReadSet.from_inputs(
            cadence_input, selected_projections, temporal_pins=read_set.temporal_pins
        )
        allowed_core_refs = {
            candidate.actor_ref
            for candidate in decision.selected_candidates
            if "character_core_command" in candidate.allowed_outputs
        }
        result = self._run_cycle_impl(
            cadence_input,
            selected_read_set,
            allowed_character_core_refs=allowed_core_refs,
            accepted_owner_receipt_refs=tuple(sorted(settled_owner_receipt_refs)),
        )
        return result.model_copy(update={"decision": decision})

    def replan_from_receipts(
        self,
        previous_decision: PopulationDecision | None,
        receipts: Sequence[PopulationOwnerReceipt],
        next_read_set: PopulationReadSet,
        policy: PopulationDecisionPolicy,
        capabilities: tuple[PopulationCapabilityDescriptor, ...],
    ) -> PopulationCycleResult:
        """Re-evaluate only after prior Owner receipts have reached a terminal success."""
        if any(
            not receipt.committed
            or (receipt.zero_write and receipt.idempotency_status != "duplicate_replayed")
            for receipt in receipts
        ):
            return self._requeue(
                f"population-decision:{next_read_set.cadence.cadence_id}:requeue",
                next_read_set,
                "owner_rejected",
            )
        production_receipts = tuple(
            receipt
            for receipt in receipts
            if receipt.event_family == "gameplay.organization.production_work_contribution_accepted"
        )
        if production_receipts:
            receipts_by_ref = {receipt.receipt_ref: receipt for receipt in production_receipts}
            receipt_vector: dict[str, int] = {}
            for receipt in production_receipts:
                for stream, revision in receipt.revision_vector.items():
                    if stream in receipt_vector and receipt_vector[stream] != revision:
                        return self._requeue(
                            f"population-decision:{next_read_set.cadence.cadence_id}:requeue",
                            next_read_set,
                            "stale_read_set",
                        )
                    receipt_vector[stream] = revision
            if (
                any(receipt.owner_ref != "actor_gameplay.organization_domain" for receipt in production_receipts)
                or next_read_set.cadence.base_revision_vector != receipt_vector
                or receipt_vector.get(next_read_set.cadence.cadence_source_ref)
                != next_read_set.cadence.cadence_source_revision
                or any(
                    projection.revision_vector != receipt_vector
                    or projection.payload.get("source_owner_receipt_ref") not in receipts_by_ref
                    or projection.revision_vector != receipts_by_ref[projection.payload["source_owner_receipt_ref"]].revision_vector
                    or projection.payload.get("source_domain") != "production"
                    or projection.payload.get("candidate_kind") != "organization_production_work_contribution"
                    for projection in next_read_set.projections
                )
            ):
                return self._requeue(
                    f"population-decision:{next_read_set.cadence.cadence_id}:requeue",
                    next_read_set,
                    "stale_read_set",
                )
        if previous_decision is None:
            return self._requeue(
                f"population-decision:{next_read_set.cadence.cadence_id}:requeue",
                next_read_set,
                "previous_decision_missing",
            )
        return self._run_decision_cycle(
            next_read_set.cadence,
            next_read_set,
            policy,
            capabilities,
            accepted_owner_receipt_refs=tuple(receipt.receipt_ref for receipt in production_receipts),
        )

    def run_cycle(self, cadence_input: PopulationCadenceInput, read_set: PopulationReadSet) -> PopulationCycleResult:
        """Run the legacy population path, delegating closed cohorts to V1."""
        if self._looks_like_v1_cohort(read_set):
            return self.run_cohort_cycle(cadence_input, read_set)
        return self._run_cycle_impl(cadence_input, read_set)

    def run_cohort_cycle(self, cadence_input: PopulationCadenceInput, read_set: PopulationReadSet) -> PopulationCycleResult:
        """Run one Siming-governed three-actor cohort window."""
        if not self._looks_like_v1_cohort(read_set):
            return self._run_cycle_impl(cadence_input, read_set)
        reason = self._v1_admission_reason(read_set)
        if reason:
            return self._requeue(
                f"population-batch:{cadence_input.cadence_id}:requeue",
                read_set,
                reason,
            )
        return self._run_cycle_impl(cadence_input, read_set, cohort=True)

    def _run_cycle_impl(
        self,
        cadence_input: PopulationCadenceInput,
        read_set: PopulationReadSet,
        *,
        cohort: bool = False,
        allowed_character_core_refs: set[str] | None = None,
        accepted_owner_receipt_refs: Sequence[str] = (),
    ) -> PopulationCycleResult:
        batch_ref = f"population-batch:{cadence_input.cadence_id}:requeue"
        if not self._scope_admitted(cadence_input.report_scope):
            return self._requeue(batch_ref, read_set, "projection_scope_denied")
        # Validate the whole governed catalog once per cycle instead of relying on
        # whichever descriptors a caller happens to pass: a misconfigured
        # owner-bound capability must not stay invisible until it is requested.
        try:
            PopulationCapabilityCatalog.validate_owner_contracts(cadence_input.policy_revision)
        except ValueError:
            return self._requeue(batch_ref, read_set, "capability_owner_contract_invalid")
        if read_set.cadence != cadence_input:
            return self._requeue(batch_ref, read_set, "stale_read_set")
        try:
            canonical = PopulationReadSet.from_inputs(
                cadence_input, read_set.projections, temporal_pins=read_set.temporal_pins
            )
        except Exception:
            return self._requeue(batch_ref, read_set, "stale_read_set")
        if (
            canonical.read_set_digest != read_set.read_set_digest
            or any(
                not projection.revision_vector
                or any(
                    cadence_input.base_revision_vector.get(stream_id) != revision
                    for stream_id, revision in projection.revision_vector.items()
                )
                for projection in read_set.projections
            )
        ):
            return self._requeue(batch_ref, read_set, "stale_read_set")
        if any(not self._projection_scope_admitted(projection, cadence_input) for projection in read_set.projections):
            return self._requeue(batch_ref, read_set, "projection_scope_denied")
        if self._continuity_port is not None and not callable(
            getattr(self._continuity_port, "current_revision", None)
        ):
            return self._requeue(batch_ref, read_set, "continuity_revision_reader_missing")

        report = (
            self._planner.plan_three_actor_cohort(read_set)
            if cohort
            else self._planner.plan_population_cycle(read_set)
        )
        if any(getattr(item, "reason", "") == "stale_read_set" for item in report.rejected_candidates):
            return PopulationCycleResult(status="requeue", batch_ref=report.batch_ref, report=report, reason="stale_read_set", production_append_count=0)
        actor_revisions: dict[str, int] = {}
        if self._continuity_port is not None:
            try:
                actor_revisions = {
                    actor_ref: self._current_revision(actor_ref)
                    for actor_ref in self._planned_actor_refs(read_set)
                }
                for actor_ref in actor_revisions:
                    self._continuity_lock_credentials(actor_ref, read_set)
            except Exception:
                return self._requeue(
                    report.batch_ref,
                    read_set,
                    "continuity_revision_reader_invalid",
                )
            lock_reader = getattr(self._continuity_port, "activation_lock_is_active", None)
            if callable(lock_reader):
                try:
                    write_actor_refs: set[str] = set()
                    for bound in report.owner_bound_intents:
                        if isinstance(bound, PopulationOwnerBoundIntent):
                            write_actor_refs.add(bound.actor_ref)
                        elif isinstance(bound, dict) and bound.get("actor_ref"):
                            write_actor_refs.add(str(bound["actor_ref"]))
                    for value in report.presentation_seeds.values():
                        if isinstance(value, dict) and value.get("actor_ref"):
                            write_actor_refs.add(str(value["actor_ref"]))
                    for actor_ref in sorted(write_actor_refs):
                        if not actor_ref.startswith("character:") or not lock_reader(actor_ref):
                            continue
                        credential_reader = getattr(self._continuity_port, "active_lock", None)
                        lock = credential_reader(actor_ref) if callable(credential_reader) else None
                        own_projections = tuple(projection for projection in read_set.projections
                            if projection.payload.get("actor_ref") == actor_ref)
                        if lock is None or not own_projections or any(
                            projection.payload.get("fidelity_tier") == "B0"
                            or projection.payload.get("activation_lock_ref") != lock.lock_ref
                            or type(projection.payload.get("activation_lock_revision")) is not int
                            or projection.payload.get("activation_lock_revision") != lock.held_revision
                            for projection in own_projections
                        ):
                            return self._requeue(report.batch_ref, read_set, "activation_lock_pending")
                except Exception:
                    return self._requeue(
                        report.batch_ref,
                        read_set,
                        "activation_lock_state_unavailable",
                    )
        owner_receipts: list[PopulationOwnerReceipt] = []
        owner_refs: list[str] = list(accepted_owner_receipt_refs)
        owner_receipt_associations: dict[str, str] = {}
        for bound in report.owner_bound_intents:
            if isinstance(bound, dict):
                bound = PopulationOwnerBoundIntent(
                    candidate_ref=str(bound.get("candidate_ref", "")), actor_ref=str(bound.get("actor_ref", "")),
                    intent_kind=str(bound.get("intent_kind", "")), scope=str(bound.get("scope", "")),
                    payload=dict(bound.get("payload") or {}), source_revision_vector=dict(bound.get("source_revision_vector") or {}),
                    temporal_pins=dict(bound.get("temporal_pins") or {}),
                )
            if not isinstance(bound, PopulationOwnerBoundIntent) or (
                bound.intent_kind != "schedule_gated_supply"
                and not (
                    bound.intent_kind
                    in {
                        "inventory_output_custody",
                        "organization_production_work_contribution",
                    }
                    and str(bound.payload.get("source_owner_receipt_ref") or "") in accepted_owner_receipt_refs
                )
                and not (cohort and bound.intent_kind == "supply" and bound.actor_ref == "character:char_a")
            ):
                continue
            settled_receipt_ref = str(bound.payload.get("source_owner_receipt_ref") or "")
            if settled_receipt_ref in accepted_owner_receipt_refs:
                owner_receipt_associations[bound.candidate_ref] = settled_receipt_ref
                continue
            if self._owner_executor is None:
                continue
            if not self._claim_driver(
                subject_ref=bound.actor_ref,
                dimension="resource",
                window_start=read_set.cadence.window_start,
                window_end=read_set.cadence.window_end,
                scope_ref=read_set.cadence.world_ref,
            ):
                # Another runtime is already advancing this actor's resources for
                # this window; settling anyway would double-drive the same state.
                continue
            intent = BatchIntentCandidate(
                intent_ref=f"{bound.candidate_ref}:supply", profile_ref=bound.actor_ref, intent_kind="supply",
                payload=dict(bound.payload), expected_revisions=dict(bound.source_revision_vector), policy_revision=read_set.cadence.policy_revision,
                package_revision="package:population:v1", idempotency_key=f"{bound.candidate_ref}:supply", correlation_id=read_set.cadence.cadence_id,
                source_ref="population:siming", privacy_scope=bound.scope,
            )
            receipt = self._owner_executor.submit(intent, read_set=read_set)
            owner_receipts.append(receipt)
            if receipt.committed and (
                not receipt.zero_write
                or receipt.idempotency_status == "duplicate_replayed"
            ):
                owner_refs.append(receipt.receipt_ref)
                owner_receipt_associations[bound.candidate_ref] = receipt.receipt_ref

        try:
            seeds = self._seed_planner.derive(
                read_set,
                owner_refs,
                owner_receipt_associations=owner_receipt_associations,
            )
        except ValueError as exc:
            return self._requeue(
                report.batch_ref,
                read_set,
                str(exc) or "seed_module_schema_invalid",
            )
        b0_actor_refs = {
            str(projection.payload.get("actor_ref", ""))
            for projection in read_set.projections
            if projection.payload.get("fidelity_tier") == "B0"
        }
        if cohort:
            selected_refs = set(report.selected_cohort_refs)
            seeds = tuple(
                seed.model_copy(update={"memory_candidates": ()}) if seed.actor_ref == "character:char_b" else seed
                for seed in seeds
                if any(seed.seed_id.endswith(f":{projection_ref}") for projection_ref in selected_refs)
                and seed.actor_ref in {"character:char_a", "character:char_b"}
            )
        continuity_receipts: list[CharacterContinuityReceipt] = []
        next_actor_revisions = dict(actor_revisions)
        continuity_failure_status = ""
        continuity_failure_reason = ""
        if self._continuity_port is not None and not (
            cohort and report.owner_bound_intents and len(owner_refs) < len(report.owner_bound_intents)
        ):
            for seed in seeds:
                if not seed.actor_ref.startswith("character:"):
                    continue
                if seed.actor_ref in b0_actor_refs:
                    continue
                if allowed_character_core_refs is not None and seed.actor_ref not in allowed_character_core_refs:
                    continue
                if seed.owner_effect_status in {"owner_settlement_required", "rejected"}:
                    continue
                command = CharacterContinuityCommand(
                    command_id=f"continuity:{seed.seed_id}", actor_ref=seed.actor_ref,
                    source_owner_receipt_refs=seed.source_owner_receipt_refs,
                    expected_character_revision=next_actor_revisions[seed.actor_ref],
                    from_tick=seed.from_tick,
                    to_tick=seed.to_tick,
                    simulation_tick_cursor=seed.to_tick,
                    source_revision_vector=dict(seed.source_revision_vector),
                    state_delta={
                        **dict(seed.state_deltas),
                        "presentation_seed": dict(seed.presentation_seed),
                        "activation_hints": list(seed.activation_hints),
                    },
                    module_deltas=tuple(seed.module_deltas),
                    memory_candidate_refs=tuple(item.candidate_id for item in seed.memory_candidates),
                    exposure_evidence={
                        "source_event_refs": list(seed.source_event_refs),
                        "memory_candidates": [item.model_dump(mode="json") for item in seed.memory_candidates],
                        "visibility_scope": seed.visibility_scope,
                        "privacy_disposition": "actor_private",
                        **(
                            {"exposure_basis": seed.memory_candidates[0].exposure_basis}
                            if seed.memory_candidates
                            else {}
                        ),
                    },
                    policy_revision="policy:character-continuity:v1",
                    idempotency_key=seed.idempotency_key, world_effect_required=seed.owner_effect_status == "settled",
                    **self._continuity_lock_credentials(seed.actor_ref, read_set),
                )
                receipt = self._continuity_port.apply_command(command)
                continuity_receipts.append(receipt)
                if receipt.status in {"committed", "idempotent_replay"}:
                    next_actor_revisions[seed.actor_ref] = max(
                        next_actor_revisions[seed.actor_ref],
                        receipt.character_revision_after,
                    )
                    continue
                continuity_failure_status = (
                    "rejected" if receipt.status == "rejected" else "requeue"
                )
                continuity_failure_reason = f"character_continuity_{receipt.status}"
                break

        status = "accepted"
        if report.owner_bound_intents and (self._owner_executor is None or len(owner_refs) < len(report.owner_bound_intents)):
            status = "owner_settlement_required"
        if continuity_failure_status:
            status = continuity_failure_status
        report = report.model_copy(update={
            "owner_committed_count": sum(1 for item in owner_receipts if item.committed and not item.zero_write),
            "continuity_committed_count": sum(1 for item in continuity_receipts if item.status in {"committed", "idempotent_replay"}),
            "continuity_requeue_count": sum(1 for item in continuity_receipts if item.status in {"requeued", "rejected"}),
        })
        if cohort:
            audits = ({
                "cohort_ref": report.cohort_ref,
                "window": cadence_input.cadence_id.rsplit(":", 1)[-1],
                "classification": {
                    "selected": report.selected_count,
                    "unprocessed": report.unprocessed_count,
                    "rejected": len(report.rejected_candidates),
                    "presentation_seed_count": report.presentation_seed_count,
                    "activation_candidate_count": report.activation_candidate_count,
                },
                "owner": {"submitted": len(owner_receipts), "committed": report.owner_committed_count},
                "continuity": {"submitted": len(continuity_receipts), "committed": report.continuity_committed_count, "requeue": report.continuity_requeue_count},
                "read_set_digest": report.read_set_digest,
                "result_digest": report.result_digest,
            },)
        else:
            audits = ()
        return PopulationCycleResult(status=status, batch_ref=report.batch_ref, report=report, seed_candidates=seeds, owner_receipts=tuple(owner_receipts), continuity_receipts=tuple(continuity_receipts), audits=audits, reason=continuity_failure_reason, production_append_count=sum(1 for item in owner_receipts if item.committed and not item.zero_write))

    @staticmethod
    def _continuity_lock_credentials(actor_ref: str, read_set: PopulationReadSet) -> dict[str, object]:
        # 只传递当前角色投影的成对凭据；原 Core 在实际接纳点再次核验。
        own = tuple(projection for projection in read_set.projections
            if projection.payload.get("actor_ref") == actor_ref)
        pairs = tuple((projection.payload.get("activation_lock_ref"),
                       projection.payload.get("activation_lock_revision")) for projection in own)
        if not pairs or all(pair == (None, None) for pair in pairs):
            return {}
        if any(pair != pairs[0] for pair in pairs):
            raise ValueError("continuity_lock_credentials_conflict")
        lock_ref, revision = pairs[0]
        if not isinstance(lock_ref, str) or not lock_ref or type(revision) is not int or revision < 0:
            raise ValueError("continuity_lock_credentials_invalid")
        return {"activation_lock_ref": lock_ref, "activation_lock_revision": revision}

    @staticmethod
    def _is_v1_cohort(read_set: PopulationReadSet) -> bool:
        return PopulationSimulationCapability._v1_admission_reason(read_set) == ""

    @staticmethod
    def _looks_like_v1_cohort(read_set: PopulationReadSet) -> bool:
        cadence = read_set.cadence
        return cadence.cadence_id.startswith("cadence:cohort:") or (
            cadence.selector_revision == PopulationSimulationCapability._V1_SELECTOR
            or cadence.ruleset_revision == PopulationSimulationCapability._V1_RULESET
        )

    @staticmethod
    def _v1_admission_reason(read_set: PopulationReadSet) -> str:
        cadence = read_set.cadence
        parts = cadence.cadence_id.split(":")
        if (
            len(parts) != 4
            or parts[:3] != ["cadence", "cohort", "bakery"]
            or parts[3] not in {"W0", "W1"}
            or cadence.selector_revision != PopulationSimulationCapability._V1_SELECTOR
            or cadence.ruleset_revision != PopulationSimulationCapability._V1_RULESET
            or cadence.policy_revision != cadence.world_mode_revision
        ):
            return "stale_read_set"
        if cadence.report_scope != "organization:summary" or len(read_set.projections) != 3:
            return "cohort_input_invalid"
        window = parts[3]
        expected_kinds = {
            "character:char_a": "schedule_gated_supply",
            "character:char_b": "routine_work",
            "character:char_c": "relationship_negotiation",
        }
        actors: dict[str, str] = {}
        for projection in read_set.projections:
            payload = projection.payload
            aliases = {
                str(payload.get(key)).strip()
                for key in ("actor_ref", "profile_ref", "character_ref")
                if payload.get(key) not in (None, "")
            }
            if len(aliases) != 1:
                return "cohort_input_invalid"
            actor = next(iter(aliases))
            kind = str(payload.get("candidate_kind") or payload.get("kind") or payload.get("behavior_kind") or "")
            expected_ref = f"projection:{actor.removeprefix('character:')}:{window}"
            if (
                actor not in expected_kinds
                or actor in actors
                or projection.ref != expected_ref
                or kind != expected_kinds[actor]
                or projection.scope not in {"organization:summary", "public"}
            ):
                return "cohort_input_invalid"
            actors[actor] = kind
        return "" if tuple(sorted(actors)) == tuple(sorted(expected_kinds)) else "cohort_input_invalid"

    def _current_revision(self, actor_ref: str) -> int:
        reader = getattr(self._continuity_port, "current_revision", None)
        if not callable(reader):
            raise ValueError("continuity_revision_reader_missing")
        revision = reader(actor_ref)
        if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
            raise ValueError("continuity_revision_reader_invalid")
        return revision

    @staticmethod
    def _planned_actor_refs(read_set: PopulationReadSet) -> tuple[str, ...]:
        actors = {
            str(
                projection.payload.get("actor_ref")
                or projection.payload.get("profile_ref")
                or projection.payload.get("character_ref")
                or ""
            )
            for projection in read_set.projections
            if str(
                projection.payload.get("candidate_kind")
                or projection.payload.get("kind")
                or projection.payload.get("behavior_kind")
                or ""
            )
            in CharacterSeedPlanner.ADMITTED_BEHAVIORS
        }
        return tuple(sorted(actor for actor in actors if actor.startswith("character:")))

    @staticmethod
    def _projection_scope_admitted(projection, cadence: PopulationCadenceInput) -> bool:
        if not PopulationSimulationCapability._scope_admitted(cadence.report_scope):
            return False
        if projection.scope not in {cadence.report_scope, "public", "actor:self"}:
            return False
        if not PopulationSimulationCapability._scope_admitted(projection.scope):
            return False
        if PopulationSimulationCapability._forbidden_scope_marker(projection.ref):
            return False
        payload = projection.payload
        actor_ref = payload.get("actor_ref") or payload.get("profile_ref") or payload.get("character_ref")
        actor_text = str(actor_ref or "").strip().lower()
        social_owner_only = (
            projection.scope == "public"
            and payload.get("source_domain") == "social"
            and payload.get("candidate_kind") == "social_population_signal"
            and payload.get("capability_id") == "population:social-population-signal:v1"
            and actor_text.startswith("signal:")
        )
        if (
            actor_ref is not None
            and not actor_text.startswith("character:")
            and payload.get("source_domain") != "inventory"
            and not social_owner_only
        ):
            return False
        return PopulationSimulationCapability._payload_scope_admitted(
            payload,
            actor_ref=actor_text,
        )

    @staticmethod
    def _payload_scope_admitted(
        value: object,
        *,
        actor_ref: str,
    ) -> bool:
        if isinstance(value, Mapping):
            for key, nested in value.items():
                normalized_key = str(key).strip().lower()
                if normalized_key == "private" and (
                    nested is True
                    or str(nested).strip().lower()
                    in {"true", "private", "actor_private"}
                ):
                    return False
                if "branch" in normalized_key and nested not in (None, "", False):
                    return False
                if normalized_key == "actor_scope" and nested != "actor:self":
                    return False
                if not PopulationSimulationCapability._payload_scope_admitted(
                    nested,
                    actor_ref=actor_ref,
                ):
                    return False
            return True
        if isinstance(value, (list, tuple, set, frozenset)):
            return all(
                PopulationSimulationCapability._payload_scope_admitted(
                    item,
                    actor_ref=actor_ref,
                )
                for item in value
            )
        if not isinstance(value, str):
            return True
        normalized = value.strip().lower()
        if PopulationSimulationCapability._forbidden_scope_marker(normalized):
            return False
        if actor_ref and any(
            referenced_actor != actor_ref
            for referenced_actor in _CHARACTER_REF_PATTERN.findall(normalized)
        ):
            return False
        return True

    @staticmethod
    def _forbidden_scope_marker(value: object) -> bool:
        if not isinstance(value, str):
            return False
        normalized = value.strip().lower()
        return (
            normalized == "private"
            or "actor_private" in normalized
            or "private:" in normalized
            or "branch:" in normalized
        )

    @staticmethod
    def _scope_admitted(scope: object) -> bool:
        if not isinstance(scope, str):
            return False
        normalized = scope.strip().lower()
        return normalized in PopulationSimulationCapability._ADMITTED_SCOPES

    @staticmethod
    def _requeue(batch_ref: str, read_set: PopulationReadSet, reason: str) -> PopulationCycleResult:
        report = PopulationBatchReport(batch_ref=batch_ref, read_set_digest=read_set.read_set_digest, result_digest="sha256:requeue", budget_used=0, budget_remaining=read_set.cadence.budget, unprocessed_cohort_refs=tuple(item.ref for item in read_set.projections))
        return PopulationCycleResult(status="requeue", batch_ref=batch_ref, report=report, reason=reason, production_append_count=0)


__all__ = ["PopulationSimulationCapability", "PopulationOwnerExecutor", "CharacterContinuityPort", "ReadSetBuilder", "default_population_read_set_builder"]
