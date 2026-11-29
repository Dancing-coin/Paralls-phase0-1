from collections import Counter

from pydantic import BaseModel, ConfigDict, Field


class NarrativeBalanceIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issue_type: str
    severity: float = Field(ge=0.0, le=1.0)
    reason: str
    suggestion: str


class NarrativeBalanceChecker:
    def check(self, storyline_history: list, window_size: int = 10) -> list[NarrativeBalanceIssue]:
        if window_size < 1:
            raise ValueError("window_size_invalid")
        window = storyline_history[-window_size:]
        issues: list[NarrativeBalanceIssue] = []
        types = [self._value(item, "obligation_type") or self._value(item, "marker_type") for item in window]
        types = [str(value) for value in types if value]
        conflict_types = {"conflict", "rising_conflict"}
        opportunity_types = {"opportunity", "open_opportunity"}
        conflict_count = sum(value in conflict_types for value in types)
        conflict_opportunity_count = sum(value in conflict_types | opportunity_types for value in types)
        conflict_ratio = conflict_count / conflict_opportunity_count if conflict_opportunity_count else 0.0
        if conflict_ratio > 0.8:
            issues.append(NarrativeBalanceIssue(issue_type="too_many_conflicts", severity=conflict_ratio, reason="冲突占比过高", suggestion="增加机会或揭示节奏"))
        elif conflict_ratio < 0.2:
            issues.append(NarrativeBalanceIssue(issue_type="lacking_conflicts", severity=0.6, reason="冲突占比过低", suggestion="考虑生成受控冲突"))
        if types:
            counts = Counter(types)
            most_common = counts.most_common(1)[0][1] / len(types)
            if most_common > 0.6:
                issues.append(NarrativeBalanceIssue(issue_type="repetitive_obligations", severity=most_common, reason="义务类型重复过多", suggestion="引入不同类型的叙事机会"))
        phases = [self._value(item, "active_phase") or self._value(item, "phase") for item in window]
        phase_changes = sum(left != right for left, right in zip(phases, phases[1:]) if left and right)
        if phase_changes > window_size * 0.5:
            issues.append(NarrativeBalanceIssue(issue_type="pacing_too_fast", severity=min(1.0, phase_changes / window_size), reason="情节阶段切换过快", suggestion="延长当前阶段并减少切换"))
        return issues

    @staticmethod
    def _value(item: object, key: str) -> object:
        if isinstance(item, dict):
            return item.get(key)
        return getattr(item, key, None)
