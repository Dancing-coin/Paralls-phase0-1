from __future__ import annotations

import logging
from collections import OrderedDict
from collections.abc import Mapping, Sequence

from app.models.siming_influence_contract import (
    InfluenceKind,
    InfluenceReceipt,
    InfluenceRequest,
    InfluenceVerdict,
)
from app.services.target_registry import TargetRegistry

logger = logging.getLogger(__name__)

_ALLOWED_SOURCES: dict[InfluenceKind, frozenset[str]] = {
    kind: frozenset({"siming."}) for kind in InfluenceKind
}
_IDEMPOTENCY_CACHE_SIZE = 2048
_DEFAULT_ACL_RULES: dict[InfluenceKind, tuple[str, ...]] = {
    InfluenceKind.impulse: ("siming.catalyst", "siming.mental"),
    InfluenceKind.opportunity: ("siming.storyline", "siming.narrative"),
    InfluenceKind.fact_reveal: ("siming.storyline", "siming.fairness"),
    InfluenceKind.environment: ("siming.narrative_balance", "siming.environment"),
    InfluenceKind.visual: ("siming.presentation", "siming.visual"),
    InfluenceKind.presentation: ("siming.presentation",),
}


class InfluenceGate:
    """统一校验司命影响请求，并缓存回执以保证幂等。"""

    def __init__(
        self,
        *,
        target_registry: TargetRegistry | None = None,
        idempotency_cache_size: int = _IDEMPOTENCY_CACHE_SIZE,
        acl_rules: Mapping[InfluenceKind, Sequence[str]] | None = None,
    ) -> None:
        if idempotency_cache_size <= 0:
            raise ValueError("idempotency_cache_size_must_be_positive")
        self._seen: OrderedDict[str, InfluenceReceipt] = OrderedDict()
        self._cache_size = idempotency_cache_size
        self._target_registry = target_registry
        self._acl_rules = {
            kind: tuple(prefixes)
            for kind, prefixes in (acl_rules if acl_rules is not None else _DEFAULT_ACL_RULES).items()
        }

    def attach_target_registry(self, target_registry: TargetRegistry) -> None:
        self._target_registry = target_registry

    def check(
        self,
        request: InfluenceRequest,
        *,
        current_ts: int,
        known_target_refs: frozenset[str] | None = None,
    ) -> InfluenceReceipt:
        prior = self._seen.get(request.request_id)
        if prior is not None:
            self._seen.move_to_end(request.request_id)
            logger.warning("influence_gate.duplicate request_id=%s", request.request_id)
            return prior.model_copy(deep=True)

        allowed = _ALLOWED_SOURCES.get(request.kind, frozenset())
        if not any(request.source_system.startswith(prefix) for prefix in allowed):
            return self._reject(request, f"source_not_allowed:{request.source_system}")
        if request.contract_version != 1:
            return self._reject(request, f"unsupported_contract_version:{request.contract_version}")
        if not request.room_id:
            return self._reject(request, "room_id_empty")
        if request.authority_claim != "siming" and not (
            isinstance(request.authority_claim, str) and request.authority_claim.startswith("siming.")
        ):
            return self._reject(request, f"authority_claim_not_allowed:{request.authority_claim}")
        claim = request.authority_claim
        allowed_claims = self._acl_rules.get(request.kind)
        if allowed_claims is not None and not any(
            claim.startswith(prefix) for prefix in allowed_claims
        ):
            logger.warning(
                "influence_gate.unauthorized_claim kind=%s claim=%s allowed=%s",
                request.kind, claim, allowed_claims,
            )
            return self._reject(request, "unauthorized_authority_claim")
        if not request.initiator_id:
            return self._reject(request, "initiator_id_empty")
        if not request.causation_id or not request.correlation_id:
            return self._reject(request, "causation_or_correlation_id_empty")
        if not request.audience:
            return self._reject(request, "audience_empty")
        if request.issued_at > current_ts:
            return self._reject(request, f"issued_in_future:{request.issued_at}>{current_ts}")
        if request.expires_at is not None and current_ts >= request.expires_at:
            return self._reject(request, f"expired:{request.expires_at}<={current_ts}")
        if not request.target_refs:
            return self._reject(request, "target_refs_empty")

        if known_target_refs is not None:
            accepted = [ref for ref in request.target_refs if ref in known_target_refs]
            rejected: list[str] = [
                ref for ref in request.target_refs if ref not in known_target_refs
            ]
        elif self._target_registry is not None:
            accepted = [
                ref for ref in request.target_refs if self._target_registry.exists(ref)
            ]
            rejected = [
                ref for ref in request.target_refs if not self._target_registry.exists(ref)
            ]
        else:
            accepted = list(request.target_refs)
            rejected = []
        if not accepted:
            return self._reject(request, "all_targets_unknown")

        degraded = bool(rejected)
        receipt = InfluenceReceipt(
            request_id=request.request_id,
            verdict=InfluenceVerdict.degraded if degraded else InfluenceVerdict.accepted,
            accepted_target_refs=accepted,
            rejected_target_refs=rejected,
            reason=f"unknown_targets:{','.join(rejected)}" if degraded else None,
            executed_at=current_ts,
        )
        self._remember(request.request_id, receipt)
        logger.info("influence_gate.%s request_id=%s", receipt.verdict, request.request_id)
        return receipt

    def _reject(self, request: InfluenceRequest, reason: str) -> InfluenceReceipt:
        receipt = InfluenceReceipt(
            request_id=request.request_id,
            verdict=InfluenceVerdict.rejected,
            reason=reason,
        )
        self._remember(request.request_id, receipt)
        logger.warning(
            "influence_gate.rejected request_id=%s kind=%s reason=%s",
            request.request_id,
            request.kind,
            reason,
        )
        return receipt

    def _remember(self, request_id: str, receipt: InfluenceReceipt) -> None:
        self._seen[request_id] = receipt.model_copy(deep=True)
        self._seen.move_to_end(request_id)
        if len(self._seen) > self._cache_size:
            self._seen.popitem(last=False)


__all__ = ["InfluenceGate"]
