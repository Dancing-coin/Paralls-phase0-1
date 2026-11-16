from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
import string

import yaml

from app.character_agent.expression.utterance_safety import (
    utterance_rejection_reason,
)


UTTERANCE_TEMPLATE_PATH = (
    Path(__file__).resolve().parents[4]
    / "assets"
    / "dialogue"
    / "utterance_templates.example.yaml"
)
_TEMPLATE_FIELDS = {
    "template_id", "intent", "language", "body", "required_facts", "status"
}


@dataclass(frozen=True, slots=True)
class UtteranceComposition:
    utterance: str | None
    template_id: str | None
    reason_code: str | None = None


def _load_templates() -> tuple[dict[str, object], ...]:
    with UTTERANCE_TEMPLATE_PATH.open("r", encoding="utf-8") as handle:
        document = yaml.safe_load(handle)
    if not isinstance(document, dict) or document.get("contract") != "utterance_templates.v1":
        raise ValueError("utterance template contract must be utterance_templates.v1")
    templates = document.get("templates")
    if not isinstance(templates, list) or len(templates) > 8:
        raise ValueError("utterance template registry must contain at most 8 templates")
    validated: list[dict[str, object]] = []
    for template in templates:
        if not isinstance(template, dict) or set(template) != _TEMPLATE_FIELDS:
            raise ValueError("utterance template fields do not match utterance_templates.v1")
        required_facts = template["required_facts"]
        body = template["body"]
        if (
            not isinstance(template["template_id"], str)
            or not isinstance(template["intent"], str)
            or template["language"] != "zh"
            or not isinstance(body, str)
            or not isinstance(required_facts, list)
            or any(not isinstance(field, str) or not field.isidentifier() for field in required_facts)
            or template["status"] != "example"
        ):
            raise ValueError("utterance template values or fact names are invalid")
        parsed = tuple(string.Formatter().parse(body))
        if any(
            field_name is not None and (not field_name.isidentifier() or format_spec or conversion)
            for _, field_name, format_spec, conversion in parsed
        ):
            raise ValueError("utterance template must insert plain fact fields")
        placeholders = {field_name for _, field_name, _, _ in parsed if field_name is not None}
        if not placeholders.issubset(set(required_facts)):
            raise ValueError("utterance template references an undeclared fact")
        validated.append(template)
    return tuple(validated)


def compose_utterance(
    *,
    intent: str,
    target: str | None = None,
    perceived_facts: Mapping[str, object] | None = None,
    expression_style: Mapping[str, object] | None = None,
) -> UtteranceComposition:
    facts = perceived_facts or {}
    if intent in {"speak_private", "share_info", "withhold"} and not target:
        return UtteranceComposition(None, None, "target_unavailable")
    templates = [item for item in _load_templates() if item["intent"] == intent]
    if not templates:
        return UtteranceComposition(None, None, "no_template_for_intent")

    available: list[dict[str, object]] = []
    had_missing_facts = False
    for template in templates:
        required = template["required_facts"]
        if all(isinstance(facts.get(name), str) and str(facts[name]).strip() for name in required):
            available.append(template)
        elif required:
            had_missing_facts = True
    if not available:
        reason = "required_facts_unavailable" if had_missing_facts else "no_usable_template"
        return UtteranceComposition(None, None, reason)

    most_specific = max(len(item["required_facts"]) for item in available)
    candidates = [item for item in available if len(item["required_facts"]) == most_specific]
    style = expression_style or {}
    preferred_id = str(style.get("preferred_template_id", "") or "")
    if not preferred_id:
        register = str(style.get("register", "neutral") or "neutral")
        preferred_id = f"{intent}_{register}"
    template = next((item for item in candidates if item["template_id"] == preferred_id), candidates[0])
    body = str(template["body"])
    values = {name: str(facts[name]).strip() for name in template["required_facts"]}
    utterance = body.format_map(values)
    rejection = utterance_rejection_reason(utterance)
    if rejection:
        return UtteranceComposition(None, None, rejection)
    return UtteranceComposition(utterance, str(template["template_id"]))
