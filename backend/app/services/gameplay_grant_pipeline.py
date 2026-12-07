import logging
from collections.abc import Callable
from typing import Protocol

from app.models.gameplay_grant import (
    GameplayGrantInstance,
    GrantKind,
    GrantStatus,
)
from app.models.grant_audit_log import GrantAuditLog
from app.services.grant_audit_logger import GrantAuditLogger
from app.services.json_grant_store import JsonGrantStore


logger = logging.getLogger(__name__)


class PrerequisiteValidator(Protocol):
    def validate(self, holder_ref: str, prerequisite: str) -> bool | None:
        """Return None when the validator does not recognize the format."""


class GameplayGrantPipeline:
    def __init__(
        self, *, grant_store: JsonGrantStore | None = None,
        audit_logger: GrantAuditLogger | None = None,
        prerequisite_validator: PrerequisiteValidator | None = None,
        activation_reader: Callable[[str], bool] | None = None,
    ) -> None:
        self._grants: dict[str, GameplayGrantInstance] = {}
        self._grant_store = grant_store
        self._audit_logger = audit_logger
        self._prerequisite_validator = prerequisite_validator
        self._activation_reader = activation_reader
        if grant_store is not None:
            self._grants.update(
                (grant.grant_id, grant) for grant in grant_store.list_all()
            )

    def grant(
        self,
        holder_ref: str,
        kind: GrantKind,
        capability_ref: str,
        version: str,
        granted_by: str,
        granted_at: int,
        expires_at: int | None = None,
        prerequisites: list[str] | None = None,
        reason: str | None = None,
        *,
        suspend_if_unmet: bool = False,
    ) -> GameplayGrantInstance:
        if not granted_by:
            raise ValueError("granted_by_required")
        if prerequisites:
            unmet = self._check_prerequisites(holder_ref, prerequisites)
            if unmet:
                if not suspend_if_unmet:
                    raise ValueError(f"prerequisites_unmet:{','.join(unmet)}")
                instance = GameplayGrantInstance(
                    holder_ref=holder_ref, kind=kind, capability_ref=capability_ref,
                    version=version, status=GrantStatus.suspended, granted_at=granted_at,
                    granted_by=granted_by, expires_at=expires_at, prerequisites=prerequisites,
                )
                self._grants[instance.grant_id] = instance
                cycle = self._detect_prerequisite_cycle(holder_ref)
                if cycle:
                    del self._grants[instance.grant_id]
                    raise ValueError(f"grant_prerequisite_cycle:{','.join(cycle)}")
                if self._grant_store is not None:
                    self._grant_store.save(instance)
                if self._audit_logger is not None:
                    self._record_audit(instance, "grant_suspended", granted_by, granted_at,
                        reason or f"prerequisites_unmet:{','.join(unmet)}")
                logger.info("gameplay_grant.suspended grant_id=%s holder_ref=%s unmet=%s",
                    instance.grant_id, holder_ref, ",".join(unmet))
                return instance

        existing = next(
            (
                grant
                for grant in self._grants.values()
                if grant.holder_ref == holder_ref
                and grant.kind == kind
                and grant.capability_ref == capability_ref
                and grant.status == GrantStatus.active
            ),
            None,
        )
        if existing is not None:
            comparison = self._compare_versions(version, existing.version)
            if comparison == 0:
                return existing
            if comparison < 0:
                self._record_audit(
                    existing, "downgrade", granted_by, granted_at,
                    reason or "version_downgrade", version=version,
                    previous_version=existing.version,
                )
                raise ValueError("version_downgrade")
            existing.status = GrantStatus.revoked
            existing.revoked_at = granted_at
            if self._grant_store is not None:
                self._grant_store.save(existing)

        instance = GameplayGrantInstance(
            holder_ref=holder_ref,
            kind=kind,
            capability_ref=capability_ref,
            version=version,
            granted_at=granted_at,
            granted_by=granted_by,
            expires_at=expires_at,
            prerequisites=prerequisites or [],
        )
        self._grants[instance.grant_id] = instance
        if self._grant_store is not None:
            self._grant_store.save(instance)
        if self._audit_logger is not None:
            self._record_audit(
                instance, "upgrade" if existing is not None else "grant",
                granted_by, granted_at,
                reason or ("version_upgrade" if existing is not None else "grant"),
                related_grant_id=existing.grant_id if existing is not None else None,
                previous_version=existing.version if existing is not None else None,
            )
        self.activate_suspended(holder_ref, granted_at)
        return instance

    def _check_prerequisites(self, holder_ref: str, prerequisites: list[str]) -> list[str]:
        unmet = []
        for prerequisite in prerequisites:
            if self._is_grant_id(prerequisite):
                grant = self._grants.get(prerequisite)
                if grant is None or grant.holder_ref != holder_ref or grant.status != GrantStatus.active:
                    unmet.append(prerequisite)
            elif prerequisite.startswith("activation:"):
                profile_ref = prerequisite.removeprefix("activation:")
                if not profile_ref or self._activation_reader is None or not self._activation_reader(profile_ref):
                    unmet.append(prerequisite)
            elif ":" in prerequisite:
                try:
                    kind_value, capability_ref = prerequisite.split(":", 1)
                    kind = GrantKind(kind_value)
                except ValueError:
                    unmet.append(prerequisite)
                else:
                    if not capability_ref or not any(
                        item.capability_ref == capability_ref
                        for item in self.query_active(holder_ref, kind)
                    ):
                        unmet.append(prerequisite)
            else:
                if self._prerequisite_validator is None:
                    unmet.append(prerequisite)
                elif self._prerequisite_validator.validate(holder_ref, prerequisite) is not True:
                    unmet.append(prerequisite)
        return unmet

    @staticmethod
    def _is_grant_id(value: str) -> bool:
        return len(value) == 32 and all(character in "0123456789abcdef" for character in value)

    def _detect_prerequisite_cycle(self, holder_ref: str) -> list[str]:
        suspended = {
            grant.grant_id: grant
            for grant in self._grants.values()
            if grant.holder_ref == holder_ref and grant.status == GrantStatus.suspended
        }
        visited: set[str] = set()
        path: list[str] = []
        positions: dict[str, int] = {}

        def dfs(grant_id: str) -> list[str]:
            if grant_id in positions:
                return path[positions[grant_id]:] + [grant_id]
            if grant_id in visited or grant_id not in suspended:
                return []
            positions[grant_id] = len(path)
            path.append(grant_id)
            for prerequisite in suspended[grant_id].prerequisites:
                if self._is_grant_id(prerequisite) and prerequisite in suspended:
                    cycle = dfs(prerequisite)
                    if cycle:
                        return cycle
            path.pop()
            del positions[grant_id]
            visited.add(grant_id)
            return []

        for grant_id in suspended:
            cycle = dfs(grant_id)
            if cycle:
                return cycle
        return []

    def activate_suspended(
        self, holder_ref: str | None = None, activated_at: int | None = None
    ) -> list[str]:
        activated = []
        while True:
            newly_activated = []
            for grant in self._grants.values():
                if grant.status != GrantStatus.suspended:
                    continue
                if holder_ref is not None and grant.holder_ref != holder_ref:
                    continue
                if self._check_prerequisites(grant.holder_ref, grant.prerequisites):
                    continue
                next_grant = grant.model_copy(update={"status": GrantStatus.active})
                if activated_at is not None:
                    next_grant.granted_at = activated_at
                if self._grant_store is not None:
                    self._grant_store.save(next_grant)
                grant.status = next_grant.status
                grant.granted_at = next_grant.granted_at
                if self._audit_logger is not None:
                    self._record_audit(grant, "activate", grant.granted_by,
                        activated_at if activated_at is not None else grant.granted_at,
                        "prerequisites_met")
                logger.info("gameplay_grant.activated grant_id=%s holder_ref=%s",
                    grant.grant_id, grant.holder_ref)
                newly_activated.append(grant.grant_id)
            activated.extend(newly_activated)
            if not newly_activated:
                return activated

    def query_suspended(
        self, holder_ref: str, *, kind: GrantKind | None = None
    ) -> list[tuple[GameplayGrantInstance, list[str]]]:
        return [
            (grant, self._check_prerequisites(holder_ref, grant.prerequisites))
            for grant in self._grants.values()
            if grant.holder_ref == holder_ref
            and grant.status == GrantStatus.suspended
            and (kind is None or grant.kind == kind)
        ]

    def recheck_activation_prerequisite(self, profile_ref: str | None = None) -> None:
        prerequisite = f"activation:{profile_ref}" if profile_ref is not None else None
        holders = {
            grant.holder_ref for grant in self._grants.values()
            if grant.status == GrantStatus.suspended and any(
                item == prerequisite if prerequisite is not None else item.startswith("activation:")
                for item in grant.prerequisites
            )
        }
        for holder_ref in sorted(holders):
            self.activate_suspended(holder_ref)

    def revoke(
        self, grant_id: str, revoked_at: int, *, revoked_by: str | None = None,
        reason: str | None = None,
    ) -> None:
        grant = self._grants.get(grant_id)
        if grant is None or grant.status != GrantStatus.active:
            logger.warning("gameplay_grant.revoke_ignored grant_id=%s", grant_id)
            return
        if self._audit_logger is not None and not revoked_by:
            raise ValueError("revoked_by_required")
        grant.status = GrantStatus.revoked
        grant.revoked_at = revoked_at
        if self._grant_store is not None:
            self._grant_store.save(grant)
        if self._audit_logger is not None:
            self._record_audit(grant, "revoke", revoked_by, revoked_at, reason or "revoked")

    def _record_audit(
        self, grant: GameplayGrantInstance, operation: str, operator_ref: str,
        timestamp: int, reason: str, *, related_grant_id: str | None = None,
        version: str | None = None, previous_version: str | None = None,
    ) -> None:
        if self._audit_logger is None:
            return
        self._audit_logger.record(GrantAuditLog(
            operation=operation, grant_id=grant.grant_id,
            related_grant_id=related_grant_id, actor_ref=grant.holder_ref,
            operator_ref=operator_ref, timestamp=timestamp, reason=reason,
            kind=grant.kind, capability_ref=grant.capability_ref,
            version=version or grant.version, previous_version=previous_version,
        ))

    def check_expired(self, current_ts: int) -> list[str]:
        expired = []
        for grant in self._grants.values():
            if (
                grant.status == GrantStatus.active
                and grant.expires_at is not None
                and grant.expires_at <= current_ts
            ):
                grant.status = GrantStatus.expired
                expired.append(grant.grant_id)
                if self._grant_store is not None:
                    self._grant_store.save(grant)
        return expired

    def query_active(
        self, holder_ref: str, kind: GrantKind | None = None
    ) -> list[GameplayGrantInstance]:
        return [
            grant
            for grant in self._grants.values()
            if grant.holder_ref == holder_ref
            and grant.status == GrantStatus.active
            and (kind is None or grant.kind == kind)
        ]

    @staticmethod
    def _compare_versions(left: str, right: str) -> int:
        def semver(version: str) -> tuple[int, int, int] | None:
            parts = version.split(".")
            if len(parts) != 3 or not all(part.isdigit() for part in parts):
                return None
            return tuple(map(int, parts))

        left_semver = semver(left)
        right_semver = semver(right)
        if left_semver is None or right_semver is None:
            left_value, right_value = left, right
        else:
            left_value, right_value = left_semver, right_semver
        return (left_value > right_value) - (left_value < right_value)
