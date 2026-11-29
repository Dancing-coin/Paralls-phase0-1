import json
from collections.abc import Callable, Iterator, Mapping
from copy import deepcopy
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from app.character_agent.gateway.context_builder import CharacterContextBuilder
from app.character_agent.gateway.laya_provider import LayaSystemOneProvider
from app.character_agent.gateway.memory_recall import CharacterMemoryRecallPolicy, MemoryRecallResult, MissingRequiredMemoryEvidence
from app.character_agent.gateway.model_provider import CharacterModelProvider
from app.character_agent.gateway.model_router import CharacterModelRouter
from app.character_agent.gateway.output_validator import CharacterStructuredOutputValidator
from app.character_agent.gateway.prompt_policy import CharacterPromptPolicy
from app.character_agent.gateway.goal_proposal import validate_proposal_request
from app.character_agent.models.deep_cognition import (
    DEEP_COGNITION_CONTRACT,
    DeepCognitionJob,
    DeepModelCallEvidence,
)
from app.character_agent.models.typed_cognition import TYPED_LAYA_PROPOSALS, TYPED_LAYA_REQUESTS


@dataclass(frozen=True)
class CharacterPreparedCompletion:
    output: dict[str, object]
    actual_model_ref: str | None


class CharacterModelGateway:
    def __init__(
        self,
        *,
        provider: CharacterModelProvider | None = None,
        prompt_policy: CharacterPromptPolicy | None = None,
        validator: CharacterStructuredOutputValidator | None = None,
        router: CharacterModelRouter | None = None,
        context_builder: CharacterContextBuilder | None = None,
    ) -> None:
        self._provider = provider or CharacterModelProvider()
        self._prompt_policy = prompt_policy or CharacterPromptPolicy()
        self._validator = validator or CharacterStructuredOutputValidator()
        self._router = router or CharacterModelRouter()
        self._context_builder = context_builder or CharacterContextBuilder()
        self._memory_recall = CharacterMemoryRecallPolicy()

    def prepare_run_request(
        self,
        *,
        task_kind: str,
        context: dict[str, object],
        route_override: str | None = None,
        prepared_recall: MemoryRecallResult | None = None,
        output_contract: str | None = None,
    ) -> dict[str, object]:
        if task_kind in TYPED_LAYA_REQUESTS:
            route = self._router.resolve_route(route_override)
            if route["provider_kind"] != "laya" or output_contract is not None:
                raise ValueError("typed cognition requires the dedicated Laya route")
            typed_context = TYPED_LAYA_REQUESTS[task_kind].model_validate(context)
            return {"task_kind": task_kind, "route": route, "context": typed_context.model_dump(mode="json")}
        if output_contract is not None:
            if output_contract == DEEP_COGNITION_CONTRACT:
                job = DeepCognitionJob.model_validate_json(json.dumps(context.get("job")))
                return self._prepare_deep_cognition_request(job, context)
            request = {
                "task_kind": task_kind, "output_contract": output_contract,
                "route": self._router.resolve_route(route_override), "context": context,
            }
            proposal = validate_proposal_request(request)
            request["context"] = proposal.model_dump(mode="json")
            request["prompt"] = self._prompt_policy.build_goal_proposal_prompt(request["context"])
            request["policy"] = self._prompt_policy.build_policy(task_kind=task_kind, route=request["route"])
            return request
        frame = context.get("frame")
        if frame is not None:
            from app.character_agent.models.mind_frame import CharacterMindFrame
            if not isinstance(frame, CharacterMindFrame) or not frame.frame_digest or not frame.turn_id:
                raise ValueError("gateway requires a frozen mind frame")
            evidence_refs = context.get("evidence_refs", [])
            if not isinstance(evidence_refs, list) or any(
                str(ref) not in set(frame.source_refs) for ref in evidence_refs
            ):
                raise ValueError("gateway evidence refs are outside frozen frame")
        route = self._router.resolve_route(route_override)
        recall = prepared_recall if prepared_recall is not None else self._memory_recall.select(
            dict(context.get("memory", {}) or {}),
            context=context,
        )
        if recall.metadata.get("missing_required_refs"):
            raise MissingRequiredMemoryEvidence(list(recall.metadata["missing_required_refs"]))
        prepared_context = self._context_builder.build_context(
            actor_id=str(context.get("actor_id", "") or ""),
            snapshot=context.get("snapshot", {}) or {},
            memory_bundle=recall.memory,
            control_mode=str(context.get("control_mode", "") or ""),
            working_memory_state=context.get("working_memory_state") if context.get("working_memory_state") is not None else None,
            profile=context.get("profile") if context.get("profile") is not None else None,
        )
        for key, value in context.items():
            if key in {"actor_id", "snapshot", "memory", "control_mode", "working_memory_state"}:
                continue
            prepared_context[key] = value
        prepared_context["memory_recall"] = recall.metadata
        return {
            "task_kind": task_kind,
            "route": route,
            "context": prepared_context,
            "prompt": self._prompt_policy.build_prompt(
                task_kind=task_kind,
                context={
                    **context,
                    "snapshot": prepared_context["snapshot"],
                    "memory": prepared_context["memory"],
                    "memory_recall": recall.metadata,
                    "working_memory_state": prepared_context.get("working_memory_state", context.get("working_memory_state")),
                },
                route=route,
            ),
            "policy": self._prompt_policy.build_policy(task_kind=task_kind, route=route),
        }

    def prepare_deep_cognition_request(
        self,
        job: DeepCognitionJob,
        *,
        model_role: str,
        round_history: tuple[dict[str, object], ...],
    ) -> dict[str, object]:
        context = json.loads(job.frozen_context_json)
        context.update({
            "actor_id": job.actor_id,
            "evidence_refs": list(job.source_refs),
            "job": job.model_dump(mode="json"),
            "round_id": f"{job.job_id}:round:{len(round_history)}",
            "model_role": model_role,
            "round_history": list(round_history),
        })
        return self._prepare_deep_cognition_request(job, context)

    def _prepare_deep_cognition_request(
        self, job: DeepCognitionJob, context: dict[str, object],
    ) -> dict[str, object]:
        role = context.get("model_role")
        round_history = context.get("round_history", [])
        if not isinstance(round_history, list):
            raise ValueError("deep cognition round history is invalid")
        configuration = job.ordinary_model if role == "ordinary" else job.deep_model if role == "deep" else None
        if configuration is None:
            raise ValueError("deep cognition model role is required")
        context["model_configuration"] = configuration.model_dump(mode="json")
        if (configuration.provider_kind == "deepseek"
                and job.deep_model.model_ref == "deepseek-v4-pro"):
            context["deepseek_v4_compact"] = True
        route = {"route_mode": "deep_cognition", "provider_kind": configuration.provider_kind}
        request = {
            "task_kind": "l3_planning",
            "output_contract": DEEP_COGNITION_CONTRACT,
            "route": route,
            "context": context,
            "prompt": self._prompt_policy.build_deep_cognition_prompt(context),
            "policy": self._prompt_policy.build_policy(task_kind="l3_planning", route=route),
        }
        used_output_tokens = 0
        for round_item in round_history:
            evidence = round_item.get("model_evidence")
            tokens = evidence.get("usage_output_tokens") if isinstance(evidence, dict) else None
            if type(tokens) is not int or tokens < 0:
                raise ValueError("deep cognition output usage unavailable")
            used_output_tokens += tokens
        remaining_output_tokens = job.budget.max_output_tokens - used_output_tokens
        if remaining_output_tokens <= 0:
            raise ValueError("deep cognition output budget exhausted")
        if context.get("deepseek_v4_compact") is True and role == "deep":
            request["policy"]["max_tokens"] = remaining_output_tokens
        else:
            request["policy"]["max_tokens"] = min(
                int(request["policy"]["max_tokens"]), remaining_output_tokens,
            )
        validate_proposal_request(request)
        return request

    @staticmethod
    def freeze_prepared_request(request: dict[str, object]) -> bytes:
        """只冻结请求数据；Pydantic 值使用既有 JSON 合同。"""
        def model_json(value: object) -> object:
            if isinstance(value, BaseModel):
                return jsonable(value.model_dump(mode="python", warnings=False))
            if isinstance(value, Mapping):
                return jsonable(dict(value))
            if isinstance(value, (list, tuple)):
                return jsonable(value)
            raise TypeError("character request contains a non-JSON value")

        def jsonable(value: object) -> object:
            if isinstance(value, dict):
                return {str(key): jsonable(item) for key, item in value.items()}
            if isinstance(value, (list, tuple)):
                return [jsonable(item) for item in value]
            return value

        try:
            return json.dumps(request, ensure_ascii=False, allow_nan=False, default=model_json).encode("utf-8")
        except (TypeError, ValueError):
            raise ValueError("character prepared request must contain JSON data") from None

    @staticmethod
    def _restore_prepared_request(request_json: bytes) -> dict[str, object]:
        if not isinstance(request_json, bytes):
            raise ValueError("character prepared request must be UTF-8 JSON bytes")

        def reject_constant(_value: str) -> object:
            raise ValueError("non-JSON numeric constant")

        try:
            request = json.loads(request_json.decode("utf-8"), parse_constant=reject_constant)
        except (ValueError, UnicodeError):
            raise ValueError("character prepared request must be UTF-8 JSON bytes") from None
        if not isinstance(request, dict):
            raise ValueError("character prepared request must be an object")
        task_kind = request.get("task_kind")
        if not isinstance(task_kind, str) or task_kind not in {
            "l2_reasoning", "l3_planning", "dialogue_generation", *TYPED_LAYA_REQUESTS,
        }:
            raise ValueError("character prepared request has an unsupported task kind")
        if not isinstance(request.get("context"), dict):
            raise ValueError("character prepared request must contain a context object")
        validate_proposal_request(request)
        return request

    def complete_prepared_request(self, request_json: bytes) -> dict[str, object]:
        """Provider 阶段仅还原隔离输入、调用模型并校验输出。"""
        request = self._restore_prepared_request(request_json)
        task_kind = request["task_kind"]
        if task_kind in TYPED_LAYA_REQUESTS:
            if request.get("route") != {"route_mode": "laya_systemone", "provider_kind": "laya"}:
                raise ValueError("typed cognition requires the dedicated Laya route")
            expected_context = deepcopy(request["context"])
            output = self._provider.complete(request)
            if (not isinstance(output, dict) or output.get("task_kind") != task_kind
                    or output.get("request") != expected_context
                    or output.get("provider_revision") != LayaSystemOneProvider.PROVIDER_REVISION):
                raise ValueError("typed cognition completion provenance mismatch")
            try:
                proposal = TYPED_LAYA_PROPOSALS[task_kind].model_validate(output)
            except ValidationError as exc:
                raise ValueError("typed cognition completion invalid") from exc
            return proposal.model_dump(mode="json")
        output = self._provider.complete(request)
        context = request.get("context", {})
        if (request.get("output_contract") == DEEP_COGNITION_CONTRACT
                and context.get("deepseek_v4_compact") is True and isinstance(output, dict)):
            proposal = output.get("proposal")
            if isinstance(proposal, dict):
                job = context["job"]
                identity = {key: context[key] for key in ("actor_id", "round_id", "model_role")}
                identity["job_id"] = job["job_id"]
                if any(output.get(key) != value for key, value in identity.items()):
                    raise ValueError("deep cognition result does not match its frozen request")
                bindings = {
                    key: job[key]
                    for key in ("job_id", "actor_id", "source_refs", "base_read_set", "read_set_digest")
                }
                output = dict(output, proposal={**bindings, **proposal})
        cognition_policy = context.get("cognition_policy") if isinstance(context, dict) else None
        frozen_candidates = context.get("frozen_candidates", []) if isinstance(context, dict) else []
        frozen_labels = [
            str(item.get("wire_label", "") or "")
            for item in frozen_candidates
            if isinstance(item, dict) and str(item.get("wire_label", "") or "")
        ] if isinstance(frozen_candidates, list) and frozen_candidates else None
        validated = self._validator.validate(
            task_kind=task_kind,
            output=output,
            cognition_policy=cognition_policy if isinstance(cognition_policy, dict) else None,
            expected_candidate_labels=frozen_labels,
            expected_candidate_digest=(
                str(context.get("candidate_digest", "") or "")
                if isinstance(context, dict) else None
            ),
            output_contract=request.get("output_contract"),
            allowed_evidence_refs=context.get("evidence_refs", []),
            request_context=context,
        )
        if request.get("output_contract") != DEEP_COGNITION_CONTRACT:
            return validated
        evidence = self._provider.last_call_evidence
        if (evidence is None or not evidence.transport_succeeded or evidence.fallback_used):
            raise ValueError("deep cognition provider evidence unavailable")
        configuration = context["model_configuration"]
        call_evidence = DeepModelCallEvidence(
            role=context["model_role"],
            requested_provider_kind=configuration["provider_kind"],
            requested_model_ref=configuration["model_ref"],
            requested_reasoning_effort=configuration["reasoning_effort"],
            call_provider_kind=evidence.provider_kind,
            submitted_model_ref=evidence.model_name,
            transport_succeeded=evidence.transport_succeeded,
            actual_model_ref=evidence.actual_model_ref,
            usage_output_tokens=evidence.usage_output_tokens,
            usage_reasoning_tokens=evidence.usage_reasoning_tokens,
        )
        return {"turn": validated, "model_evidence": call_evidence.model_dump(mode="json")}

    def complete_prepared_request_with_evidence(self, request_json: bytes) -> CharacterPreparedCompletion:
        output = self.complete_prepared_request(request_json)
        evidence = getattr(self._provider, "last_call_evidence", None)
        model_ref = getattr(evidence, "actual_model_ref", None)
        if (evidence is None or not evidence.transport_succeeded or evidence.fallback_used
                or not isinstance(model_ref, str) or not model_ref.strip()):
            model_ref = None
        else:
            model_ref = model_ref.strip()
        return CharacterPreparedCompletion(output=output, actual_model_ref=model_ref)

    def run_task(
        self,
        *,
        task_kind: str,
        context: dict[str, object],
        route_override: str | None = None,
        prepared_recall: MemoryRecallResult | None = None,
    ) -> dict[str, object]:
        request = self.prepare_run_request(
            task_kind=task_kind,
            context=context,
            route_override=route_override,
            prepared_recall=prepared_recall,
        )
        return self.complete_prepared_request(self.freeze_prepared_request(request))

    def stream_dialogue_task(
        self,
        *,
        context: dict[str, object],
        route_override: str | None = None,
        cancelled,
    ):
        """准备对话请求，再输出增量及校验后的最终结果。"""
        request = self.prepare_run_request(
            task_kind="dialogue_generation",
            context=context,
            route_override=route_override,
        )
        yield from self.stream_prepared_request(self.freeze_prepared_request(request), cancelled=cancelled)

    def stream_prepared_request(
        self, request_json: bytes, *, cancelled: Callable[[], bool],
    ) -> Iterator[dict[str, object]]:
        request = self._restore_prepared_request(request_json)
        if request["task_kind"] != "dialogue_generation":
            raise ValueError("character prepared stream requires a dialogue task")
        if cancelled():
            yield {"event": "cancelled"}
            return
        for provider_event in self._provider.stream_dialogue(request, cancelled=cancelled):
            event_type = str(provider_event.get("event", "") or "")
            if event_type == "cancelled" or cancelled():
                yield {"event": "cancelled"}
                return
            if event_type == "delta":
                delta = str(provider_event.get("delta", "") or "")
                if delta:
                    yield {"event": "delta", "delta": delta}
                continue
            if event_type != "completed":
                raise ValueError("character dialogue stream emitted an unsupported event")
            output = provider_event.get("output", {})
            if not isinstance(output, dict):
                raise ValueError("character dialogue stream completed without an output object")
            yield {
                "event": "completed",
                "output": self._validator.validate(
                    task_kind="dialogue_generation",
                    output=output,
                    cognition_policy=(
                        request.get("context", {}).get("cognition_policy")
                        if isinstance(request.get("context", {}), dict)
                        and isinstance(request.get("context", {}).get("cognition_policy"), dict)
                        else None
                    ),
                ),
                "fallback_used": bool(provider_event.get("fallback_used", False)),
            }
            return
        raise ValueError("character dialogue stream ended without a completed output")
