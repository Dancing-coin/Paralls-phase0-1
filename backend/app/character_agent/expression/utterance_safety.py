from __future__ import annotations

import re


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
    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(f"utterance_rejected:{reason_code}")


def utterance_rejection_reason(utterance: str) -> str | None:
    normalized = utterance.strip().casefold()
    if not normalized:
        return "empty_utterance"
    main_clause = normalized.strip(" \t\r\n。！？.!?；;")
    if main_clause in _INTERNAL_INTENTS:
        return f"internal_intent:{main_clause}"
    for marker in FORBIDDEN_UTTERANCE_MARKERS:
        if marker.casefold() in normalized:
            return f"forbidden_marker:{marker}"
    if _INTERNAL_CANDIDATE_REF.search(normalized):
        return "internal_candidate_reference"
    return None
