from __future__ import annotations

from dataclasses import dataclass

from app.models.authority_event import AuthorityEvent


@dataclass(frozen=True)
class LineageIssue:
    """谱系问题。"""

    issue_type: str
    event_id: str
    details: str


class EventLineageValidator:
    """只读校验调用方提供的权威事件历史。"""

    def validate(self, events: list[AuthorityEvent]) -> list[LineageIssue]:
        issues = []
        event_ids = {event.event_id for event in events}
        for event in events:
            if event.causation_id and event.causation_id not in event_ids:
                issues.append(LineageIssue(
                    "orphan", event.event_id, f"causation_id={event.causation_id} not found",
                ))

        owner_versions: dict[str, int] = {}
        for event in sorted(events, key=lambda event: event.producer_ts):
            actor_ref = event.payload.get("actor_ref")
            current_version = event.payload.get("owner_revision")
            if not isinstance(actor_ref, str) or not actor_ref or type(current_version) is not int:
                continue
            last_version = owner_versions.get(actor_ref)
            if last_version is not None:
                if current_version <= last_version:
                    issues.append(LineageIssue(
                        "version_rollback", event.event_id,
                        f"actor={actor_ref} version {current_version} <= {last_version}",
                    ))
                elif current_version > last_version + 1:
                    issues.append(LineageIssue(
                        "version_skip", event.event_id,
                        f"actor={actor_ref} version jumped from {last_version} to {current_version}",
                    ))
            owner_versions[actor_ref] = current_version
        return issues
