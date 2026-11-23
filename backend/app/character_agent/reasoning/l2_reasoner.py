from copy import deepcopy
from typing import Any, cast

from app.character_agent.gateway.context_builder import CharacterContextBuilder
from app.character_agent.models.cognition_delta import (
    CharacterBeliefDelta,
    CharacterDynamicStateDelta,
    CharacterHigherOrderDelta,
    CharacterSocialDelta,
)
from app.character_agent.models.goal_runtime import CharacterGoalHint
from app.character_agent.models.memory_record_bundle import CharacterMemoryRecordBundle
from app.character_agent.models.private_world_snapshot import CharacterPrivateWorldSnapshot
from app.character_agent.models.working_memory_state import CharacterWorkingMemoryState
from app.character_agent.profile.loader import CharacterProfileLoader
from app.character_agent.profile.registry import CharacterProfileRegistry
from app.models.character_agent_runtime import CharacterInterpretation
from app.models.character_perceived import CharacterPerceivedEvent
from app.models.self_body_perceived import SelfBodyPerceivedEvent
from app.character_agent.gateway.model_gateway import CharacterModelGateway
from app.character_agent.models.turn_context import CharacterTurnContext
from app.character_agent.models.mind_frame import CharacterMindFrame
from app.character_agent.services.character_semantic_recall import CharacterSemanticRecallService
from app.character_agent.cognition.capability_envelope import CapabilityEnvelope
from app.character_agent.cognition.cognition_policy import CognitionPolicy


class CharacterAgentL2Service:
    def __init__(
        self,
        gateway: CharacterModelGateway | None = None,
        profile_loader: CharacterProfileLoader | None = None,
        profile_registry: CharacterProfileRegistry | None = None,
        semantic_recall_service: CharacterSemanticRecallService | None = None,
    ) -> None:
        self._gateway = gateway or CharacterModelGateway()
        self._context_builder = CharacterContextBuilder()
        self._profile_registry = profile_registry
        self._profile_loader = profile_loader or CharacterProfileLoader()
        self._profile_cache: dict[str, dict[str, object]] = {}
        self._semantic_recall_service = semantic_recall_service

    def prepare_reasoning_request(
        self,
        *,
        snapshot: CharacterPrivateWorldSnapshot,
        event: CharacterPerceivedEvent | SelfBodyPerceivedEvent | dict[str, object],
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None = None,
        control_mode: str = "agent_full_auto",
        working_memory_state: dict[str, object] | CharacterWorkingMemoryState | None = None,
        current_goal_state: dict[str, object] | None = None,
        goal_state_history: list[dict[str, object]] | None = None,
        supervision_state: dict[str, object] | None = None,
        unresolved_tensions: list[dict[str, object]] | None = None,
        background_agenda_state: dict[str, object] | None = None,
        effective_profile: dict[str, object] | None = None,
        need_tension_state: dict[str, object] | None = None,
        turn_context: CharacterTurnContext | None = None,
        frame: CharacterMindFrame | None = None,
        capability_envelope: dict[str, object] | None = None,
        cognition_policy: dict[str, object] | None = None,
    ) -> dict[str, object]:
        context = self._reasoning_context(
            actor_id=snapshot.actor_id,
            snapshot=snapshot.model_dump(),
            event=event if isinstance(event, dict) else event.model_dump(),
            memory_bundle=memory_bundle,
            control_mode=control_mode,
            working_memory_state=working_memory_state,
            current_goal_state=current_goal_state,
            goal_state_history=goal_state_history,
            supervision_state=supervision_state,
            unresolved_tensions=unresolved_tensions,
            background_agenda_state=background_agenda_state,
            effective_profile=effective_profile,
            need_tension_state=need_tension_state,
        )
        if capability_envelope is not None or cognition_policy is not None:
            if capability_envelope is None or cognition_policy is None or turn_context is None:
                raise ValueError("cognition_contract_pair_required")
            envelope = CapabilityEnvelope.model_validate(capability_envelope)
            policy = CognitionPolicy.model_validate(cognition_policy)
            policy.validate_envelope(
                envelope, actor_id=snapshot.actor_id, turn_id=turn_context.turn_id,
                turn_actor_id=turn_context.actor_id, policy_revision=turn_context.policy_revision,
                source_event_ref=turn_context.source_event_ref,
            )
            context["capability_envelope"] = envelope.model_dump(mode="json")
            context["cognition_policy"] = policy.model_dump(mode="json")
            context["turn_id"] = turn_context.turn_id
        if self._semantic_recall_service is not None and turn_context is not None:
            semantic = self._semantic_recall_service.select(snapshot.actor_id, context, turn_context=turn_context)
            context["memory"] = semantic.memory
            context["memory_recall"] = semantic.metadata
            context["semantic_recall"] = semantic.metadata
            context["semantic_cards"] = [card.to_payload() for card in semantic.cards]
        if turn_context is not None:
            from app.character_agent.mind.frame_builder import CharacterMindFrameBuilder
            mind_frame = CharacterMindFrameBuilder().build_frame(
                actor_id=snapshot.actor_id, producer_ts=turn_context.producer_ts,
                trigger_event=context["event"], snapshot=context["snapshot"],
                effective_profile=context["effective_profile"], memory_bundle=context["memory"],
                need_tension_state=context["need_tension_state"],
                current_goal_state=context["current_goal_state"],
                goal_state_history=context["goal_state_history"],
                supervision_state=context["supervision_state"],
                unresolved_tensions=context["unresolved_tensions"],
            )
            refs = dict.fromkeys((
                *mind_frame.provenance.source_refs,
                turn_context.source_event_ref,
                *snapshot.recent_perception_source_lineage,
                *(ref for lineage in snapshot.visible_target_sources.values() for ref in lineage),
            ))
            mind_frame = mind_frame.model_copy(update={"provenance": mind_frame.provenance.model_copy(
                update={"source_refs": list(refs)})})
            bound_frame = mind_frame.bind_to_turn(turn_context)
            context["frame"] = bound_frame
            context["evidence_refs"] = list(bound_frame.provenance.source_refs)
            context["recipient_relevance_refs"] = {
                target: list(refs) for target, refs in snapshot.visible_target_sources.items()
            }
        return self._gateway.prepare_run_request(
            task_kind="l2_reasoning",
            context={**context, **({"frame": frame} if frame is not None else {})},
        )

    def map_reasoning_output(
        self,
        *,
        actor_id: str,
        output: dict[str, object],
    ) -> CharacterInterpretation:
        return CharacterInterpretation(
            actor_id=actor_id,
            interpreted_summary=str(output.get("interpreted_summary", "") or ""),
            interpretation_type=str(output.get("interpretation_type", "state_change") or "state_change"),
            salience_score=float(cast(Any, output.get("salience_score", 0.0) or 0.0)),
            ambiguity_level=str(output.get("ambiguity_level", "low") or "low"),
            risk_level=str(output.get("risk_level", "low") or "low"),
            opportunity_level=str(output.get("opportunity_level", "low") or "low"),
            attention_target=str(output.get("attention_target", "") or "") or None,
            inner_prompt_candidate=str(output.get("inner_prompt_candidate", "") or "") or None,
            belief_deltas=[
                CharacterBeliefDelta(
                    proposition_key=str(item.get("proposition_key", "") or ""),
                    proposition=str(item.get("proposition", "") or ""),
                    state=str(item.get("state", "suspected") or "suspected"),
                    confidence=float(item.get("confidence", 0.0) or 0.0),
                )
                for item in cast(list[object], output.get("belief_deltas", []))
                if isinstance(item, dict) and str(item.get("proposition_key", "") or "")
            ],
            social_deltas=[
                CharacterSocialDelta(
                    entity_id=str(item.get("entity_id", "") or ""),
                    trust_baseline=float(cast(Any, item.get("trust_baseline", 0.5) or 0.5)),
                    suspicion_baseline=float(cast(Any, item.get("suspicion_baseline", 0.0) or 0.0)),
                    intimacy=float(cast(Any, item.get("intimacy", 0.0) or 0.0)),
                    dependency=float(cast(Any, item.get("dependency", 0.0) or 0.0)),
                    unresolved_tension=float(cast(Any, item.get("unresolved_tension", 0.0) or 0.0)),
                    shared_secret_refs=[
                        str(ref)
                        for ref in cast(list[object], item.get("shared_secret_refs", []))
                        if str(ref)
                    ]
                    if isinstance(item.get("shared_secret_refs", []), list)
                    else [],
                )
                for item in cast(list[object], output.get("social_deltas", []))
                if isinstance(item, dict) and str(item.get("entity_id", "") or "")
            ],
            higher_order_deltas=[
                CharacterHigherOrderDelta(
                    subject_actor_id=str(item.get("subject_actor_id", "") or ""),
                    proposition_key=str(item.get("proposition_key", "") or ""),
                    meta_belief=str(item.get("meta_belief", "") or ""),
                    confidence=float(cast(Any, item.get("confidence", 0.0) or 0.0)),
                )
                for item in cast(list[object], output.get("higher_order_deltas", []))
                if isinstance(item, dict) and str(item.get("subject_actor_id", "") or "") and str(item.get("meta_belief", "") or "")
            ],
            dynamic_state_delta=CharacterDynamicStateDelta(
                **{
                    str(key): float(value)
                    for key, value in dict(cast(Any, output.get("dynamic_state_delta", {}))).items()
                    if isinstance(value, (int, float))
                }
            )
            if isinstance(output.get("dynamic_state_delta", {}), dict)
            else CharacterDynamicStateDelta(),
            goal_hints=[
                CharacterGoalHint(
                    goal=str(item.get("goal", "") or ""),
                    source=str(item.get("source", "") or "model"),
                    strength=float(cast(Any, item.get("strength", 0.5) or 0.5)),
                    evidence_tags=[
                        str(tag)
                        for tag in cast(list[object], item.get("evidence_tags", []))
                        if str(tag)
                    ]
                    if isinstance(item.get("evidence_tags", []), list)
                    else [],
                )
                for item in cast(list[object], output.get("goal_hints", []))
                if isinstance(item, dict) and str(item.get("goal", "") or "")
            ],
            share_info_draft=output.get("share_info_draft"),
            reasoning_trace_summary=str(output.get("reasoning_trace_summary", "") or "") or None,
            cognition_status=str(output.get("cognition_status", "model") or "model"),
            fallback_mode=str(output.get("fallback_mode", "") or "") or None,
        )

    def prepare_perceived_event(
        self,
        snapshot: CharacterPrivateWorldSnapshot,
        event: CharacterPerceivedEvent,
        *,
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None = None,
        control_mode: str = "agent_full_auto",
        working_memory_state: dict[str, object] | CharacterWorkingMemoryState | None = None,
        current_goal_state: dict[str, object] | None = None,
        goal_state_history: list[dict[str, object]] | None = None,
        supervision_state: dict[str, object] | None = None,
        unresolved_tensions: list[dict[str, object]] | None = None,
        background_agenda_state: dict[str, object] | None = None,
        effective_profile: dict[str, object] | None = None,
        need_tension_state: dict[str, object] | None = None,
        turn_context: CharacterTurnContext | None = None,
        capability_envelope: dict[str, object] | None = None,
        cognition_policy: dict[str, object] | None = None,
    ) -> bytes:
        request = self.prepare_reasoning_request(
            snapshot=snapshot,
            event=event,
            memory_bundle=memory_bundle,
            control_mode=control_mode,
            working_memory_state=working_memory_state,
            current_goal_state=current_goal_state,
            goal_state_history=goal_state_history,
            supervision_state=supervision_state,
            unresolved_tensions=unresolved_tensions,
            background_agenda_state=background_agenda_state,
            effective_profile=effective_profile,
            need_tension_state=need_tension_state,
            turn_context=turn_context,
            capability_envelope=capability_envelope,
            cognition_policy=cognition_policy,
        )
        return CharacterModelGateway.freeze_prepared_request(request)

    def interpret_perceived_event(
        self,
        snapshot: CharacterPrivateWorldSnapshot,
        event: CharacterPerceivedEvent,
        *,
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None = None,
        control_mode: str = "agent_full_auto",
        working_memory_state: dict[str, object] | CharacterWorkingMemoryState | None = None,
        current_goal_state: dict[str, object] | None = None,
        goal_state_history: list[dict[str, object]] | None = None,
        supervision_state: dict[str, object] | None = None,
        unresolved_tensions: list[dict[str, object]] | None = None,
        background_agenda_state: dict[str, object] | None = None,
        effective_profile: dict[str, object] | None = None,
        need_tension_state: dict[str, object] | None = None,
        turn_context: CharacterTurnContext | None = None,
    ) -> CharacterInterpretation:
        request_json = self.prepare_perceived_event(
            snapshot, event,
            memory_bundle=memory_bundle,
            control_mode=control_mode,
            working_memory_state=working_memory_state,
            current_goal_state=current_goal_state,
            goal_state_history=goal_state_history,
            supervision_state=supervision_state,
            unresolved_tensions=unresolved_tensions,
            background_agenda_state=background_agenda_state,
            effective_profile=effective_profile,
            need_tension_state=need_tension_state,
            turn_context=turn_context,
        )
        model_output = self._gateway.complete_prepared_request(request_json)
        return self.map_reasoning_output(actor_id=event.actor_id, output=model_output)

    def prepare_self_body_event(
        self,
        snapshot: CharacterPrivateWorldSnapshot,
        event: SelfBodyPerceivedEvent,
        *,
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None = None,
        control_mode: str = "agent_full_auto",
        working_memory_state: dict[str, object] | CharacterWorkingMemoryState | None = None,
        current_goal_state: dict[str, object] | None = None,
        goal_state_history: list[dict[str, object]] | None = None,
        supervision_state: dict[str, object] | None = None,
        unresolved_tensions: list[dict[str, object]] | None = None,
        background_agenda_state: dict[str, object] | None = None,
        turn_context: CharacterTurnContext | None = None,
        capability_envelope: dict[str, object] | None = None,
        cognition_policy: dict[str, object] | None = None,
    ) -> bytes:
        request = self.prepare_reasoning_request(
            snapshot=snapshot,
            event=event,
            memory_bundle=memory_bundle,
            control_mode=control_mode,
            working_memory_state=working_memory_state,
            current_goal_state=current_goal_state,
            goal_state_history=goal_state_history,
            supervision_state=supervision_state,
            unresolved_tensions=unresolved_tensions,
            background_agenda_state=background_agenda_state,
            turn_context=turn_context,
            capability_envelope=capability_envelope,
            cognition_policy=cognition_policy,
        )
        return CharacterModelGateway.freeze_prepared_request(request)

    def interpret_self_body_event(
        self,
        snapshot: CharacterPrivateWorldSnapshot,
        event: SelfBodyPerceivedEvent,
        *,
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None = None,
        control_mode: str = "agent_full_auto",
        working_memory_state: dict[str, object] | CharacterWorkingMemoryState | None = None,
        current_goal_state: dict[str, object] | None = None,
        goal_state_history: list[dict[str, object]] | None = None,
        supervision_state: dict[str, object] | None = None,
        unresolved_tensions: list[dict[str, object]] | None = None,
        background_agenda_state: dict[str, object] | None = None,
        turn_context: CharacterTurnContext | None = None,
    ) -> CharacterInterpretation:
        request_json = self.prepare_self_body_event(
            snapshot, event,
            memory_bundle=memory_bundle,
            control_mode=control_mode,
            working_memory_state=working_memory_state,
            current_goal_state=current_goal_state,
            goal_state_history=goal_state_history,
            supervision_state=supervision_state,
            unresolved_tensions=unresolved_tensions,
            background_agenda_state=background_agenda_state,
            turn_context=turn_context,
        )
        model_output = self._gateway.complete_prepared_request(request_json)
        return self.map_reasoning_output(actor_id=event.actor_id, output=model_output)

    def prepare_siming_output(
        self,
        snapshot: CharacterPrivateWorldSnapshot,
        payload: dict[str, object],
        *,
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None = None,
        control_mode: str = "agent_full_auto",
        working_memory_state: dict[str, object] | CharacterWorkingMemoryState | None = None,
        current_goal_state: dict[str, object] | None = None,
        goal_state_history: list[dict[str, object]] | None = None,
        supervision_state: dict[str, object] | None = None,
        unresolved_tensions: list[dict[str, object]] | None = None,
        background_agenda_state: dict[str, object] | None = None,
        turn_context: CharacterTurnContext | None = None,
        effective_profile: dict[str, object] | None = None,
        capability_envelope: dict[str, object] | None = None,
        cognition_policy: dict[str, object] | None = None,
    ) -> bytes:
        request = self.prepare_reasoning_request(
            snapshot=snapshot,
            event=payload,
            memory_bundle=memory_bundle,
            control_mode=control_mode,
            working_memory_state=working_memory_state,
            current_goal_state=current_goal_state,
            goal_state_history=goal_state_history,
            supervision_state=supervision_state,
            unresolved_tensions=unresolved_tensions,
            background_agenda_state=background_agenda_state,
            turn_context=turn_context,
            effective_profile=effective_profile,
            capability_envelope=capability_envelope,
            cognition_policy=cognition_policy,
        )
        return CharacterModelGateway.freeze_prepared_request(request)

    def interpret_siming_output(
        self,
        snapshot: CharacterPrivateWorldSnapshot,
        payload: dict[str, object],
        *,
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None = None,
        control_mode: str = "agent_full_auto",
        working_memory_state: dict[str, object] | CharacterWorkingMemoryState | None = None,
        current_goal_state: dict[str, object] | None = None,
        goal_state_history: list[dict[str, object]] | None = None,
        supervision_state: dict[str, object] | None = None,
        unresolved_tensions: list[dict[str, object]] | None = None,
        background_agenda_state: dict[str, object] | None = None,
        turn_context: CharacterTurnContext | None = None,
    ) -> CharacterInterpretation:
        request_json = self.prepare_siming_output(
            snapshot, payload,
            memory_bundle=memory_bundle,
            control_mode=control_mode,
            working_memory_state=working_memory_state,
            current_goal_state=current_goal_state,
            goal_state_history=goal_state_history,
            supervision_state=supervision_state,
            unresolved_tensions=unresolved_tensions,
            background_agenda_state=background_agenda_state,
            turn_context=turn_context,
        )
        model_output = self._gateway.complete_prepared_request(request_json)
        return self.map_reasoning_output(actor_id=snapshot.actor_id, output=model_output)

    def prepare_background_state(
        self,
        snapshot: CharacterPrivateWorldSnapshot,
        payload: dict[str, object],
        *,
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None = None,
        control_mode: str = "agent_full_auto",
        working_memory_state: dict[str, object] | CharacterWorkingMemoryState | None = None,
        current_goal_state: dict[str, object] | None = None,
        goal_state_history: list[dict[str, object]] | None = None,
        supervision_state: dict[str, object] | None = None,
        unresolved_tensions: list[dict[str, object]] | None = None,
        background_agenda_state: dict[str, object] | None = None,
        effective_profile: dict[str, object] | None = None,
        turn_context: CharacterTurnContext | None = None,
        capability_envelope: dict[str, object] | None = None,
        cognition_policy: dict[str, object] | None = None,
    ) -> bytes:
        request = self.prepare_reasoning_request(
            snapshot=snapshot,
            event=payload,
            memory_bundle=memory_bundle,
            control_mode=control_mode,
            working_memory_state=working_memory_state,
            current_goal_state=current_goal_state,
            goal_state_history=goal_state_history,
            supervision_state=supervision_state,
            unresolved_tensions=unresolved_tensions,
            background_agenda_state=background_agenda_state,
            effective_profile=effective_profile,
            turn_context=turn_context,
            capability_envelope=capability_envelope,
            cognition_policy=cognition_policy,
        )
        return CharacterModelGateway.freeze_prepared_request(request)

    def interpret_background_state(
        self,
        snapshot: CharacterPrivateWorldSnapshot,
        payload: dict[str, object],
        *,
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None = None,
        control_mode: str = "agent_full_auto",
        working_memory_state: dict[str, object] | CharacterWorkingMemoryState | None = None,
        current_goal_state: dict[str, object] | None = None,
        goal_state_history: list[dict[str, object]] | None = None,
        supervision_state: dict[str, object] | None = None,
        unresolved_tensions: list[dict[str, object]] | None = None,
        background_agenda_state: dict[str, object] | None = None,
    ) -> CharacterInterpretation:
        request_json = self.prepare_background_state(
            snapshot, payload,
            memory_bundle=memory_bundle,
            control_mode=control_mode,
            working_memory_state=working_memory_state,
            current_goal_state=current_goal_state,
            goal_state_history=goal_state_history,
            supervision_state=supervision_state,
            unresolved_tensions=unresolved_tensions,
            background_agenda_state=background_agenda_state,
        )
        model_output = self._gateway.complete_prepared_request(request_json)
        return self.map_reasoning_output(actor_id=snapshot.actor_id, output=model_output)

    def _reasoning_context(
        self,
        *,
        actor_id: str,
        snapshot: dict[str, object],
        event: dict[str, object],
        memory_bundle: dict[str, list[dict[str, object]]] | CharacterMemoryRecordBundle | None,
        control_mode: str,
        working_memory_state: dict[str, object] | CharacterWorkingMemoryState | None,
        current_goal_state: dict[str, object] | None,
        goal_state_history: list[dict[str, object]] | None,
        supervision_state: dict[str, object] | None,
        unresolved_tensions: list[dict[str, object]] | None,
        background_agenda_state: dict[str, object] | None,
        effective_profile: dict[str, object] | None = None,
        need_tension_state: dict[str, object] | None = None,
    ) -> dict[str, object]:
        authored_profile = self._profile_for_actor(actor_id)
        active_effective_profile = (
            deepcopy(effective_profile)
            if isinstance(effective_profile, dict)
            else deepcopy(authored_profile)
        )
        context = self._context_builder.build_context(
            actor_id=actor_id,
            snapshot=snapshot,
            memory_bundle=memory_bundle or {},
            control_mode=control_mode,
            working_memory_state=working_memory_state or {},
            profile=authored_profile,
        )
        context["effective_profile"] = active_effective_profile
        context["need_tension_state"] = deepcopy(need_tension_state or {})
        context["event"] = dict(event)
        context["current_goal_state"] = dict(current_goal_state or {})
        context["goal_state_history"] = [dict(item) for item in goal_state_history or [] if isinstance(item, dict)]
        context["supervision_state"] = dict(supervision_state or {})
        context["unresolved_tensions"] = [dict(item) for item in unresolved_tensions or [] if isinstance(item, dict)]
        context["background_agenda_state"] = dict(background_agenda_state or {})
        return context

    def _profile_for_actor(self, actor_id: str) -> dict[str, object]:
        cached_profile = self._profile_cache.get(actor_id)
        if cached_profile is not None:
            return deepcopy(cached_profile)

        if self._profile_registry is not None:
            profile = self._profile_registry.get(actor_id).model_dump(mode="json")
        else:
            profile = self._profile_loader.load(actor_id).model_dump(mode="json")
        self._profile_cache[actor_id] = deepcopy(profile)
        return deepcopy(profile)
