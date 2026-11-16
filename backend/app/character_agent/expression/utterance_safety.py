from __future__ import annotations

import re
import logging
from typing import Literal


STRONG_UTTERANCE_MARKERS = (
    "cognition_unavailable", "continuity_floor", "local_only_stub",
    "model cognition unavailable", "continuity floor", "reasoning_trace", "owner_route",
)
WEAK_UTTERANCE_MARKERS = (
    "diagnostic", "fallback", "truncated", "unknown", "none", "candidate",
)


FORBIDDEN_UTTERANCE_MARKERS = (
    "cognition_unavailable",
    "continuity_floor",
    "diagnostic",
    "fallback",
    "truncated",
    "unknown",
    "none",
    "model cognition unavailable",
    "continuity floor",
    "local_only_stub",
    "reasoning_trace",
    "candidate",
    "owner_route",
)

_INTERNAL_CANDIDATE_REF = re.compile(r"\b[a-z_]+:[a-z0-9_.-]+\b", re.IGNORECASE)
_INTERNAL_INTENTS = frozenset({
    "observe", "观察", "observe_target", "attention_shift", "self_protect",
    "speak_public", "speak_private", "share_info", "withhold", "approach",
    "follow_target", "inspect_object", "use_object",
    "withdraw", "seek_private_distance", "break_contact", "finish_use",
    "short_punch", "unarmed_punch", "sword_slash", "ask_probe", "pause", "defer", "stay_silent",
})


class UtteranceRejected(ValueError):
    speech_status = "no_speech"

    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(f"no_speech:utterance_rejected:{reason_code}")


def utterance_rejection_reason(
    utterance: str, *, policy: Literal["template", "free_text"] = "template",
) -> str | None:
    normalized = utterance.strip().casefold()
    if not normalized:
        return "empty_utterance"
    if policy == "free_text":
        for marker in STRONG_UTTERANCE_MARKERS:
            if marker in normalized:
                return f"forbidden_marker:{marker}"
        return None
    main_clause = normalized.strip(" \t\r\n。！？.!?；;")
    if main_clause in _INTERNAL_INTENTS:
        return f"internal_intent:{main_clause}"
    for marker in FORBIDDEN_UTTERANCE_MARKERS:
        if marker.casefold() in normalized:
            return f"forbidden_marker:{marker}"
    if _INTERNAL_CANDIDATE_REF.search(normalized):
        return "internal_candidate_reference"
    return None


def ensure_safe_utterance(
    utterance: str, *, actor_id: str,
    policy: Literal["template", "free_text"] = "free_text",
) -> None:
    """Reject before synthesis; log only the reason, never the rejected text."""
    reason = utterance_rejection_reason(utterance, policy=policy)
    if reason:
        logging.getLogger(__name__).warning(
            "character_utterance_rejected",
            extra={"reason_code": reason, "actor_id": actor_id, "speech_status": "no_speech"},
        )
        raise UtteranceRejected(reason)
