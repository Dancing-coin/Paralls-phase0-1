from __future__ import annotations

import hashlib
import json

from app.gameplay.daily_rhythm_runtime import DailyRhythmRuntime
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.information_runtime import InformationAuthority
from app.gameplay.inventory_runtime import InventoryAuthorityService
from app.gameplay.semantic_effects import EffectApplication, ResistanceProfile
from app.gameplay.semantic_registry import SemanticRegistry
from app.gameplay.shared_contracts import GameplayCommandEnvelope
from app.gameplay.survival_runtime import SurvivalAuthority
from app.population_continuity.activation import ProfileActivationAuthority
from app.population_continuity.batch import ContinuityMergeAuthority
from app.population_continuity.models import (
    BatchIntentCandidate,
    ActivationProposal,
    PopulationWorldPlan,
)
from app.population_continuity.social_input import FrozenSocialPlanningInput
from app.population_continuity.source_inputs import HouseholdScheduleInput, OrganizationScheduleInput
from app.population_continuity.siming_contracts import (
    PopulationCadenceInput,
    PopulationProjection,
    PopulationReadSet,
)
from app.population_continuity.inventory_owner_adapter import InventoryOutputCustodyOwnerExecutor


class PopulationCommandSettlement:
    """Owner-side consumer for persisted population and Siming command requests."""

    def __init__(
        self,
        *,
        store: GameplayEventStore,
        activation_authority: ProfileActivationAuthority | None,
        survival_authority: SurvivalAuthority,
        daily_rhythm: DailyRhythmRuntime,
        continuity_merger: ContinuityMergeAuthority | None = None,
        inventory_authority: InventoryAuthorityService | None = None,
        world_runtime=None,
        hot_state=None,
    ) -> None:
        self.store = store
        self.information_authority = InformationAuthority(store=store)
        self.activation_authority = activation_authority
        self.survival_authority = survival_authority
        self.daily_rhythm = daily_rhythm
        self.continuity_merger = continuity_merger
        self.inventory_authority = inventory_authority
        self.world_runtime = world_runtime
        self.hot_state = hot_state or getattr(world_runtime, "population_hot_state", None)

    def process_pending(
        self, *, limit: int | None = None, current_tick: int | None = None,
    ) -> list[tuple[str, str]]:
        if limit is not None and limit < 0:
            raise ValueError("command_settlement_limit_invalid")
        if current_tick is not None and (type(current_tick) is not int or current_tick < 0):
            raise ValueError("command_settlement_tick_invalid")
        entries = self.store.list_outbox(include_delivered=False, topic="command", limit=limit)
        results = []
        for entry in entries:
            try:
                command = GameplayCommandEnvelope.model_validate(entry.payload_projection["command"])
                expires_at = command.payload.get("expires_at")
                if command.command_type == "survival.apply_impulse" and type(expires_at) is int:
                    observed_tick = current_tick if current_tick is not None else int(command.submitted_at)
                    if observed_tick >= expires_at:
                        self.store.mark_outbox_delivered(entry.outbox_id)
                        results.append((entry.outbox_id, "expired"))
                        continue
                owner_events = self._settle(command)
                if owner_events is None:
                    error = f"owner_not_registered:{command.command_type}"
                    self.store.mark_outbox_retryable(entry.outbox_id, error)
                    results.append((entry.outbox_id, "retryable:owner_not_registered"))
                    continue
                if self.hot_state is not None:
                    for event in owner_events:
                        if (event.stream_id.startswith("daily-rhythm:")
                                or event.stream_id.startswith("gameplay:survival:")):
                            self.hot_state.update_from_owner_projection(event)
                self.store.mark_outbox_delivered(entry.outbox_id)
                results.append((entry.outbox_id, "delivered"))
            except Exception as error:
                self.store.mark_outbox_retryable(entry.outbox_id, str(error))
                error_code = str(error).split(":", 1)[0]
                results.append((entry.outbox_id, f"retryable:{error_code}"))
        return results

    def _settle(self, command: GameplayCommandEnvelope):
        if command.command_type == "population.activate_character":
            return self._settle_activation(command)
        if command.command_type == "population.schedule_intent":
            return self._settle_population_intent(command)
        if command.command_type == "survival.apply_impulse":
            return self._settle_impulse(command)
        if command.command_type == "morale.apply_opportunity":
            event = self.daily_rhythm.apply_opportunity_command(command)
            return (event,)
        if command.command_type == "information.reveal_fact":
            return (self.information_authority.reveal_fact(command),)
        return None

    def _settle_activation(self, command: GameplayCommandEnvelope):
        authority = self.activation_authority
        if authority is None or command.actor_ref is None or command.project_ref is None:
            raise ValueError("activation_authority_unavailable")
        stream_id = f"population:{command.project_ref}"
        expected = command.expected_revisions.get(stream_id)
        if expected is None:
            raise ValueError("activation_revision_pin_missing")
        scope = str(command.payload.get("scope") or "")
        grant = next((
            item for item in authority.grants
            if item.profile_ref == command.actor_ref
            and item.world_ref == command.project_ref
            and scope in item.scope_grant
        ), None)
        if grant is None:
            raise ValueError("activation_grant_missing")
        receipt = authority.commit(ActivationProposal(
            proposal_id=command.command_id,
            profile_ref=command.actor_ref,
            world_ref=command.project_ref,
            package_revision=grant.package_revision,
            policy_revision=grant.policy_revision,
            activation_reason=str(command.payload["reason"]),
            scope_grant=grant.scope_grant,
            cadence_class="simulation",
            expected_revisions=dict(command.expected_revisions),
            idempotency_key=command.idempotency_key,
            correlation_id=command.correlation_id,
            source_ref=command.principal_ref,
            causation_id=command.causation_id,
        ))
        if not receipt.committed:
            raise ValueError(receipt.stop_reason or "activation_rejected")
        return tuple(self.store.get_event(event_id) for event_id in receipt.committed_event_ids)

    def _settle_impulse(self, command: GameplayCommandEnvelope):
        actor_ref = command.actor_ref
        if actor_ref is None:
            raise ValueError("survival_target_missing")
        expires_at = command.payload.get("expires_at")
        if type(expires_at) is not int:
            raise ValueError("survival_state_expiry_missing")
        intensity = command.payload.get("effective_intensity")
        if isinstance(intensity, bool) or not isinstance(intensity, (int, float)) or not 0.0 < intensity <= 1.0:
            raise ValueError("survival_impulse_intensity_invalid")
        stream_id = f"gameplay:survival:{actor_ref}"
        owner_command = command.model_copy(update={
            "principal_ref": SurvivalAuthority._PRINCIPAL,
            "source_ref": f"proposal:semantic:catalyst:{command.idempotency_key}",
        })
        effect_ref = "effect:fatigue_exposure"
        definition = SemanticRegistry.require_closed_state_owner_contract(
            effect_ref=effect_ref, state_ref="state:fatigued",
        ).definition
        result = self.survival_authority.apply_effect_state(
            command=owner_command,
            application=EffectApplication(
                effect_ref=effect_ref,
                target_component_ref=actor_ref,
                magnitude=max(1, round(float(intensity) * 100)),
                stack_key=f"catalyst:{command.idempotency_key}",
                expires_at_tick=expires_at,
                causal_chain_id=command.causation_id,
            ),
            resistance=ResistanceProfile(
                effect_ref=effect_ref, source_ref=command.source_ref,
                modifier_basis_points=0, revision=0,
            ),
            definition=definition,
            source_evidence_refs=tuple(
                str(item) for item in command.payload.get("stimulus", {}).get("evidence_refs", ())
            ),
            provenance_payload={
                "source_command_id": command.command_id,
                "command_expected_revisions": dict(command.expected_revisions),
            },
        )
        if not result.committed:
            raise ValueError(result.failure.error_code if result.failure else "survival_impulse_rejected")
        return tuple(self.store.get_event(event_id) for event_id in result.committed_event_ids)

    def _settle_population_intent(self, command: GameplayCommandEnvelope):
        intent_kind = command.payload.get("intent_kind")
        if intent_kind == "inventory_output_custody":
            return self._settle_inventory_output_custody(command)
        if intent_kind != "schedule_gated_supply":
            raise ValueError("population_intent_unsupported")
        if self.continuity_merger is None:
            raise ValueError("schedule_gated_supply_owner_unavailable")
        intent_payload = command.payload.get("intent_payload")
        if not isinstance(intent_payload, dict):
            raise ValueError("schedule_gated_supply_context_invalid")
        context = intent_payload.get("schedule_gated_supply_owner_context")
        if not isinstance(context, dict):
            raise ValueError("schedule_gated_supply_context_invalid")
        try:
            plan = PopulationWorldPlan.model_validate(context["plan"])
            social_input = FrozenSocialPlanningInput.model_validate(context["social_input"])
            household_input = HouseholdScheduleInput.model_validate(context["household_input"])
            organization_input = OrganizationScheduleInput.model_validate(context["organization_input"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("schedule_gated_supply_context_invalid")
        candidate = plan.candidates[0]
        if (candidate.intent_kind != "supply" or candidate.profile_ref != command.actor_ref
                or plan.world_ref != command.project_ref):
            raise ValueError("schedule_gated_supply_target_mismatch")
        request_digest = hashlib.sha256(json.dumps(
            command.model_dump(mode="json"), sort_keys=True, separators=(",", ":"),
        ).encode()).hexdigest()
        receipt = self.continuity_merger.merge_schedule_gated_supply(
            plan=plan, social_input=social_input, household_input=household_input,
            organization_input=organization_input, owner_request_digest=f"sha256:{request_digest}",
            command=command,
        )
        if not receipt.committed:
            raise ValueError(receipt.stop_reason or "schedule_gated_supply_rejected")
        return tuple(self.store.get_event(event_id) for event_id in receipt.committed_event_ids)

    def _settle_inventory_output_custody(self, command: GameplayCommandEnvelope):
        if self.inventory_authority is None or command.actor_ref is None or command.project_ref is None:
            raise ValueError("inventory_output_authority_unavailable")
        try:
            cadence = PopulationCadenceInput.model_validate(command.payload["cadence"])
            intent_payload = command.payload["intent_payload"]
            candidate_ref = str(command.payload["candidate_ref"])
            scope = str(command.payload["scope"])
            temporal_pins = command.payload["temporal_pins"]
            if (not isinstance(intent_payload, dict) or not isinstance(temporal_pins, dict)
                    or cadence.world_ref != command.project_ref or not candidate_ref or not scope):
                raise ValueError("population_inventory_context_invalid")
            projection = PopulationProjection(
                ref=candidate_ref, scope=scope,
                revision_vector=dict(command.expected_revisions), payload=intent_payload,
            )
            read_set = PopulationReadSet.from_inputs(cadence, (projection,), temporal_pins=temporal_pins)
            intent = BatchIntentCandidate(
                intent_ref=command.command_id, profile_ref=command.actor_ref,
                intent_kind="inventory_output_custody", payload=intent_payload,
                expected_revisions=dict(command.expected_revisions),
                policy_revision=cadence.policy_revision,
                package_revision=InventoryOutputCustodyOwnerExecutor.CAPABILITY_ID,
                idempotency_key=command.idempotency_key,
                correlation_id=command.correlation_id, source_ref=candidate_ref,
                privacy_scope=scope,
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("population_inventory_context_invalid") from exc
        receipt = InventoryOutputCustodyOwnerExecutor(authority=self.inventory_authority).submit(
            intent, read_set=read_set,
        )
        if not receipt.committed:
            raise ValueError(receipt.reason or "inventory_output_custody_rejected")
        return (self.store.get_event(receipt.receipt_ref),)
