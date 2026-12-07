import hashlib
import logging
import math
import os
from collections.abc import Callable, Mapping

from app.gameplay.event_store import GameplayEventStore
from app.models.environment_proposal import EnvironmentProposal
from app.services.siming_proposal_tracker import SimingProposalTracker
from app.models.authority_event import (
    AuthorityEvent,
    AuthorityEventRouting,
    AuthorityEventSource,
)
from app.models.siming_catalyst import validate_siming_authority_event
from app.models.siming_event import SimingOutput
from app.models.mental_catalyst_contract import (
    CatalystKind,
    CatalystReceipt,
    MentalCatalystRequest,
    MentalCatalystResponse,
)
from app.services.mental_catalyst_processor import MentalCatalystProcessor
from app.models.siming_influence_contract import (
    InfluenceKind,
    InfluenceReceipt,
    InfluenceRequest,
    InfluenceVerdict,
)
from app.contracts.owner_fact_query import OwnerFactQuery
from app.services.authority_event_bus import AuthorityEventBusPort
from app.services.siming_influence_gate import InfluenceGate
from app.services.siming_health_monitor import SimingHealthMonitor


logger = logging.getLogger(__name__)

_DEFAULT_AUTHORITY_CLAIMS: dict[InfluenceKind, str] = {
    InfluenceKind.environment: "siming.environment",
    InfluenceKind.visual: "siming.visual",
    InfluenceKind.presentation: "siming.presentation",
    InfluenceKind.impulse: "siming.catalyst",
    InfluenceKind.opportunity: "siming.narrative",
    InfluenceKind.fact_reveal: "siming.storyline",
}


class SimingEventProducer:
    def __init__(
        self,
        bus: AuthorityEventBusPort | None = None,
        *,
        authority_event_bus: AuthorityEventBusPort | None = None,
        proposal_tracker: SimingProposalTracker | None = None,
        influence_gate: InfluenceGate | None = None,
        resistance_resolver: Callable[[str], float] | None = None,
        owner_query: OwnerFactQuery | None = None,
        health_monitor: SimingHealthMonitor | None = None,
        catalyst_command_store: GameplayEventStore | None = None,
    ) -> None:
        self._bus = bus or authority_event_bus
        if self._bus is None:
            raise ValueError("SimingEventProducer requires an authority event bus")
        self.proposal_tracker = proposal_tracker or SimingProposalTracker()
        self._influence_gate = influence_gate or InfluenceGate()
        self._catalyst_processor = MentalCatalystProcessor(command_store=catalyst_command_store)
        self._resistance_resolver = resistance_resolver
        self._owner_query = owner_query
        self.health_monitor = health_monitor
        self._influence_receipts: list[tuple[AuthorityEvent, InfluenceReceipt]] = []
        self._known_actor_refs: frozenset[str] | None = None
        self._prepared_catalyst_event_ids: set[str] = set()

    def publish_outputs(self, outputs: list[SimingOutput]) -> list[AuthorityEvent]:
        return self.publish_events(self.materialize_outputs(outputs))

    def materialize_outputs(self, outputs: list[SimingOutput]) -> list[AuthorityEvent]:
        self._influence_receipts = []
        events: list[AuthorityEvent] = []
        for output in outputs:
            event = (self._proposal_event(output) if output.selected_path == "environment_change_path"
                and output.output_type == "dispatch_intent" and not output.payload.get("proposal_ref")
                and self._use_proposal_protocol() else self._to_authority_event(output))
            gated = self._gate_event(event)
            if gated is not None:
                if gated.event_type in {
                    "siming.impulse", "siming.opportunity", "siming.fact_reveal",
                }:
                    self._prepared_catalyst_event_ids.add(gated.event_id)
                events.append(gated)
        return events

    def publish_events(self, events: list[AuthorityEvent]) -> list[AuthorityEvent]:
        published_events: list[AuthorityEvent] = []
        for event in events:
            prepared = event.event_id in self._prepared_catalyst_event_ids
            self._prepared_catalyst_event_ids.discard(event.event_id)
            event = self._gate_event(event, process_catalyst=not prepared)
            if event is None:
                continue
            if event.event_type == "siming.environment_proposal":
                proposal = EnvironmentProposal.model_validate(event.payload)
                if not self.proposal_tracker.register_proposal(proposal.proposal_id, event):
                    continue
            self._stage_catalyst_command(event)
            self._bus.publish(event)
            if self.health_monitor is not None:
                self.health_monitor.record_event_produced()
            published_events.append(event)
        return published_events

    def _gate_event(
        self, event: AuthorityEvent, *, process_catalyst: bool = True
    ) -> AuthorityEvent | None:
        validate_siming_authority_event(event)
        if process_catalyst:
            event = self._process_catalyst(event)
            if event is None:
                return None
        validate_siming_authority_event(event)
        kinds = {
            "siming.environment_request": InfluenceKind.environment,
            "siming.environment_proposal": InfluenceKind.environment,
            "siming.visual_observability_request": InfluenceKind.visual,
            "siming.presentation_highlight_request": InfluenceKind.presentation,
            "siming.impulse": InfluenceKind.impulse,
            "siming.opportunity": InfluenceKind.opportunity,
            "siming.fact_reveal": InfluenceKind.fact_reveal,
        }
        kind = kinds.get(event.event_type)
        if kind is None:
            return event
        payload = event.payload
        if kind == InfluenceKind.environment:
            targets = [str(payload.get("target_environment_id", "") or "").strip()]
        elif kind == InfluenceKind.visual:
            targets = [str(payload.get("established_fact_id", "") or "").strip()]
        elif kind == InfluenceKind.presentation:
            targets = [str(payload.get(key, "") or "").strip()
                       for key in ("target_actor_id", "target_object_id")]
            targets = [target for target in targets if target]
        else:
            targets = [str(payload.get("target_actor_id", "") or "").strip()]
        targets = [target for target in targets if target]
        version = payload.get("contract_version", 1)
        request = InfluenceRequest(
            request_id=event.event_id,
            contract_version=version,
            kind=kind,
            room_id=event.room_id,
            source_system=event.source.system,
            initiator_id=event.source.actor_id or event.source.system,
            causation_id=event.causation_id,
            correlation_id=event.correlation_id,
            target_refs=targets,
            audience=event.routing.audience_mode,
            issued_at=event.producer_ts,
            expires_at=event.producer_ts + event.ttl if event.ttl is not None else None,
            payload=dict(payload),
            authority_claim=payload.get("authority_claim", _DEFAULT_AUTHORITY_CLAIMS[kind]),
            allowed_zones=payload.get("allowed_zones"),
            max_target_count=payload.get("max_target_count"),
        )
        known_targets = self._known_actor_refs if kind in {
            InfluenceKind.impulse, InfluenceKind.opportunity, InfluenceKind.fact_reveal,
        } else None
        receipt = self._influence_gate.check(
            request, current_ts=event.producer_ts, known_target_refs=known_targets
        )
        self._influence_receipts.append((event, receipt))
        if receipt.verdict == InfluenceVerdict.rejected:
            if process_catalyst and kind in {InfluenceKind.impulse, InfluenceKind.opportunity, InfluenceKind.fact_reveal}:
                self._catalyst_processor.discard_prepared_catalyst(payload["request_id"])
            return None
        if receipt.verdict == InfluenceVerdict.degraded:
            kept = [target for target in event.routing.target_ids
                    if target in receipt.accepted_target_refs or target == "frontend_projector"]
            return event.model_copy(update={
                "routing": event.routing.model_copy(update={"target_ids": kept})
            })
        return event

    def _process_catalyst(self, event: AuthorityEvent) -> AuthorityEvent | None:
        kind = {
            "siming.impulse": CatalystKind.impulse,
            "siming.opportunity": CatalystKind.opportunity,
            "siming.fact_reveal": CatalystKind.fact_reveal,
        }.get(event.event_type)
        if kind is None:
            return event
        payload = dict(event.payload)
        target_ref = str(payload.get("target_actor_id", "") or "").strip()
        if not target_ref:
            raise ValueError("catalyst_target_required")
        issued_at = event.producer_ts
        expires_at = payload.get("expires_at")
        if expires_at is None and event.ttl is not None:
            expires_at = issued_at + event.ttl
        request = MentalCatalystRequest(
            request_id=f"catalyst:{event.event_id}",
            kind=kind,
            target_ref=target_ref,
            intensity=payload.get("intensity", 0.5),
            issued_at=issued_at,
            expires_at=expires_at,
            source_ref=event.source.system,
            reason=str(payload.get("reason") or payload.get("reason_scope") or "siming_catalyst"),
            payload=payload,
        )
        response = self._catalyst_processor.process(
            request, self._get_resistance(target_ref, issued_at), issued_at, stage_command=False
        )
        if self.health_monitor is not None:
            self.health_monitor.record_catalyst_receipt(response.receipt.value)
        if response.receipt == CatalystReceipt.immune:
            logger.info(
                "catalyst.immune request_id=%s reason=%s",
                request.request_id,
                response.reason,
            )
            return None
        payload.update({
            "request_id": request.request_id,
            "receipt": response.receipt.value,
            "intensity": response.effective_intensity,
            "effective_intensity": response.effective_intensity,
        })
        return event.model_copy(update={"payload": payload})

    def _stage_catalyst_command(self, event: AuthorityEvent) -> None:
        if (event.event_type in {"siming.impulse", "siming.opportunity", "siming.fact_reveal"}
                and event.payload.get("receipt") == CatalystReceipt.accepted.value):
            request_id = event.payload["request_id"]
            self._catalyst_processor.stage_accepted_command(request_id)
            self._catalyst_processor.discard_prepared_catalyst(request_id)

    def prepared_catalyst(self, event: AuthorityEvent) -> dict | None:
        if event.event_id not in self._prepared_catalyst_event_ids:
            return None
        return self._catalyst_processor.prepared_catalyst(event.payload["request_id"])

    def restore_prepared_catalyst(self, event: AuthorityEvent, payload: dict) -> None:
        request = MentalCatalystRequest.model_validate(payload["request"])
        receipt = MentalCatalystResponse.model_validate(payload["receipt"])
        if request.request_id != receipt.request_id or request.request_id != event.payload["request_id"]:
            raise ValueError("prepared_catalyst_request_mismatch")
        self._catalyst_processor.restore_prepared_catalyst(request, receipt)
        self._prepared_catalyst_event_ids.add(event.event_id)

    def _get_resistance(self, actor_ref: str, world_ts: int) -> float:
        """读取角色意志力作为催化剂抵抗力，失败时使用 0.3。"""
        if self._owner_query is None:
            if self._resistance_resolver is not None:
                try:
                    return self._clamp_resistance(self._resistance_resolver(actor_ref))
                except Exception as exc:
                    logger.warning(
                        "catalyst.resistance_query_failed actor=%s error=%s fallback=0.3",
                        actor_ref, exc,
                    )
            logger.warning(
                "catalyst.resistance_query_unavailable actor=%s world_ts=%s fallback=0.3",
                actor_ref, world_ts,
            )
            return 0.3
        try:
            facts = self._owner_query.query_facts(
                fact_types=["mind.willpower"], actor_refs=[actor_ref]
            )
            value = self._willpower_value(facts)
            if value is not None:
                return self._clamp_resistance(value)
            raise ValueError("mind.willpower_missing")
        except Exception as exc:
            logger.warning(
                "catalyst.resistance_query_failed actor=%s error=%s fallback=0.3",
                actor_ref, exc,
            )
            return 0.3

    @staticmethod
    def _willpower_value(facts: object) -> object | None:
        if isinstance(facts, Mapping):
            return facts.get("mind.willpower")
        for fact in facts if isinstance(facts, (list, tuple)) else ():
            payload = getattr(fact, "payload", fact)
            if isinstance(payload, Mapping):
                for key in ("mind.willpower", "willpower", "value"):
                    if key in payload:
                        return payload[key]
        return None

    @staticmethod
    def _clamp_resistance(value: object) -> float:
        if isinstance(value, bool):
            raise ValueError("mind.willpower_invalid")
        resistance = float(value)
        if not math.isfinite(resistance):
            raise ValueError("mind.willpower_invalid")
        return max(0.0, min(1.0, resistance))

    def drain_influence_receipts(self) -> list[tuple[AuthorityEvent, InfluenceReceipt]]:
        receipts, self._influence_receipts = self._influence_receipts, []
        return receipts

    def emit_environment_proposal(self, output: SimingOutput) -> AuthorityEvent:
        event = self._proposal_event(output)
        self.publish_events([event])
        return event

    @staticmethod
    def _use_proposal_protocol() -> bool:
        return os.getenv("SIMING_USE_PROPOSAL_PROTOCOL", "true").lower() == "true"

    def emit_environment_intervention(self, output: SimingOutput, *, use_proposal: bool | None = None) -> AuthorityEvent:
        if use_proposal is None:
            use_proposal = self._use_proposal_protocol()
        if use_proposal:
            return self.emit_environment_proposal(output)
        event = self._to_authority_event(output)
        validate_siming_authority_event(event)
        self.publish_events([event])
        return event

    def _proposal_event(self, output: SimingOutput) -> AuthorityEvent:
        event = self._to_authority_event(output)
        validate_siming_authority_event(event)
        if output.selected_path != "environment_change_path":
            raise ValueError("environment_proposal_requires_environment_path")
        payload = output.payload
        proposal_id = "proposal:" + hashlib.sha256(event.model_dump_json().encode()).hexdigest()
        proposal = EnvironmentProposal(
            proposal_id=proposal_id, candidate_ref=payload.get("candidate_ref", ""),
            decision_ref=payload.get("decision_ref", ""), room_id=output.room_id,
            scene_id=output.scene_id, zone_id=output.zone_id,
            target_environment_id=payload.get("target_environment_id", ""),
            goal=payload.get("goal") or "environment_change",
            requested_change_type=payload.get("requested_change_type") or "light_level_drop",
            requested_strength=payload.get("requested_strength") or "medium",
            constraints_known=payload.get("constraints_known", []), fallback_options=payload.get("fallback_options", []),
            producer_ts=output.producer_ts, causation_id=output.causation_id, correlation_id=output.correlation_id,
        )
        return event.model_copy(update={"event_id": f"siming.environment_proposal:{proposal_id}",
            "event_type": "siming.environment_proposal", "payload": proposal.model_dump(mode="json")})

    def publish_siming_event(
        self,
        *,
        event_type: str,
        room_id: str,
        scene_id: str,
        zone_id: str,
        target_ids: list[str],
        payload: dict[str, object],
        producer_ts: int = 0,
        priority: str = "p1",
        ttl: int | None = None,
        durability: str = "replayable",
        causation_id: str = "siming:manual",
        correlation_id: str = "siming:manual",
    ) -> AuthorityEvent | None:
        event = AuthorityEvent(
            event_id=f"{event_type}:{producer_ts}:{causation_id}",
            event_type=event_type,
            producer_ts=producer_ts,
            room_id=room_id,
            scene_id=scene_id,
            zone_id=zone_id,
            source=AuthorityEventSource(
                layer="L2", system="siming.dispatcher", actor_id=None
            ),
            routing=AuthorityEventRouting(
                audience_mode="targeted",
                routing_mode="event_type",
                target_ids=target_ids,
            ),
            priority=priority,  # type: ignore[arg-type]
            ttl=ttl,
            durability=durability,  # type: ignore[arg-type]
            causation_id=causation_id,
            correlation_id=correlation_id,
            payload=dict(payload),
        )
        validate_siming_authority_event(event)
        event = self._process_catalyst(event)
        if event is None:
            return None
        validate_siming_authority_event(event)
        self._stage_catalyst_command(event)
        self._bus.publish(event)
        if self.health_monitor is not None:
            self.health_monitor.record_event_produced()
        return event

    def _to_authority_event(self, output: SimingOutput) -> AuthorityEvent:
        event_type = self._event_type_for(output)
        if (
            event_type == "siming.visual_observability_request"
            and not output.payload.get("established_fact_id")
        ):
            raise ValueError(
                "visual observability requests require established_fact_id"
            )
        if output.selected_path == "character_input_path":
            target_actor_id = str(
                output.payload.get("target_actor_id", "") or ""
            ).strip()
            if target_actor_id == "":
                raise ValueError("character_input_path requires target_actor_id")
        forbidden_event_type = output.payload.get("event_type")
        if forbidden_event_type == "siming.dispatch_requested":
            raise ValueError("forbidden Siming event family: siming.dispatch_requested")
        if "physical_success" in output.payload:
            raise ValueError("Siming outputs must not claim physical_success")

        return AuthorityEvent(
            event_id=f"siming:{output.output_type}:{output.producer_ts}:{output.causation_id}",
            event_type=event_type,
            producer_ts=output.producer_ts,
            room_id=output.room_id,
            scene_id=output.scene_id,
            zone_id=output.zone_id,
            source=AuthorityEventSource(
                layer="L2", system=self._source_system_for(output), actor_id=None
            ),
            routing=AuthorityEventRouting(
                audience_mode="targeted"
                if output.selected_path not in (None, "no_action")
                else "audit",
                routing_mode="event_type",
                target_ids=self._target_ids_for(output),
            ),
            priority=output.priority,  # type: ignore[arg-type]
            ttl=output.ttl,
            durability=output.durability,  # type: ignore[arg-type]
            causation_id=output.causation_id,
            correlation_id=output.correlation_id,
            payload=dict(output.payload),
        )

    def _event_type_for(self, output: SimingOutput) -> str:
        if output.output_type == "fairness_snapshot":
            return "siming.fairness_snapshot"
        if output.output_type == "intervention_candidate":
            return "siming.intervention_candidate"
        if output.output_type == "intervention_decision":
            return "siming.intervention_decision"
        if output.output_type == "staging_request":
            return "siming.staging_request"
        if output.output_type == "audit_record":
            return "siming.audit_recorded"
        if output.output_type == "no_action" or output.selected_path == "no_action":
            return "siming.no_action_recorded"
        if output.selected_path == "visual_fact_path":
            return "siming.visual_observability_request"
        if output.selected_path == "l3_highlight_path":
            return "siming.presentation_highlight_request"
        # 正式请求与旧快速通道共用；提案在 materialize_outputs 中包装。
        if output.selected_path == "environment_change_path":
            return "siming.environment_request"
        if (
            output.selected_path == "character_input_path"
            and output.intervention_band == "impulse"
        ):
            return "siming.impulse"
        if (
            output.selected_path == "character_input_path"
            and output.intervention_band == "opportunity"
        ):
            return "siming.opportunity"
        if (
            output.selected_path == "character_input_path"
            and output.intervention_band == "fact_reveal"
        ):
            return "siming.fact_reveal"
        raise ValueError(
            f"unsupported Siming output mapping: {output.output_type}/{output.selected_path}/{output.intervention_band}"
        )

    def _source_system_for(self, output: SimingOutput) -> str:
        if (
            output.output_type == "intervention_candidate"
            and output.causation_id.endswith(":narrative-conflict")
            and output.payload.get("suggested_event_type") in {
                "environment.hostile_unit_spawned",
                "environment.resource_shortage",
                "environment.political_pressure",
            }
        ):
            return "siming.narrative_balance"
        if output.output_type in {
            "fairness_snapshot",
            "intervention_candidate",
            "intervention_decision",
        }:
            return "siming.orchestrator"
        return "siming.dispatcher"

    def _target_ids_for(self, output: SimingOutput) -> list[str]:
        if output.selected_path == "environment_change_path":
            return ["esm"]
        if output.selected_path == "visual_fact_path":
            return ["frontend_projector"]
        if output.selected_path == "l3_highlight_path":
            return ["frontend_projector"]
        if output.selected_path == "character_input_path":
            return [
                str(output.payload.get("target_actor_id", "") or "").strip(),
                "frontend_projector",
            ]
        return ["audit"]
