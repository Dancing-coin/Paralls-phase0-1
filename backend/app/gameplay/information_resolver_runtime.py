"""Pure Information Owner Resolver functions used by Pack models and runtimes."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def resolve_report_publication(inputs: Mapping[str, Any], params: Mapping[str, Any]):
    return {"fact_type": params["fact_type"], **dict(inputs)}


def resolve_knowledge_update(inputs: Mapping[str, Any], _params: Mapping[str, Any]):
    return dict(inputs)


def resolve_dataset_lifecycle(inputs: Mapping[str, Any], _params: Mapping[str, Any]):
    operation = inputs["operation"]
    current_status = inputs["current_status"]
    has_idempotency_record = inputs["has_idempotency_record"]

    if not has_idempotency_record and operation == "dataset_registered" and current_status is not None:
        return {"error_code": "reference_dataset_already_registered"}
    if (not has_idempotency_record and operation == "dataset_corrected"
            and current_status in (None, "revoked")):
        return {"error_code": "reference_dataset_correction_unavailable"}
    if (not has_idempotency_record and operation == "dataset_revoked"
            and current_status is None):
        return {"error_code": "reference_dataset_unknown"}
    return {"error_code": None}


INFORMATION_RESOLVER_HANDLERS = {
    "information_report_publication@1": resolve_report_publication,
    "information_knowledge_update@1": resolve_knowledge_update,
    "information_dataset_lifecycle@1": resolve_dataset_lifecycle,
}
