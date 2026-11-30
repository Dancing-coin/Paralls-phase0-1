import logging

from app.models.gameplay_grant import (
    GameplayGrantInstance,
    GrantKind,
    GrantStatus,
)
from app.services.json_grant_store import JsonGrantStore


logger = logging.getLogger(__name__)


class GameplayGrantPipeline:
    def __init__(self, *, grant_store: JsonGrantStore | None = None) -> None:
        self._grants: dict[str, GameplayGrantInstance] = {}
        self._grant_store = grant_store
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
    ) -> GameplayGrantInstance:
        if not granted_by:
            raise ValueError("granted_by_required")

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
                raise ValueError("version_downgrade")
            self.revoke(existing.grant_id, granted_at)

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
        return instance

    def revoke(self, grant_id: str, revoked_at: int) -> None:
        grant = self._grants.get(grant_id)
        if grant is None or grant.status != GrantStatus.active:
            logger.warning("gameplay_grant.revoke_ignored grant_id=%s", grant_id)
            return
        grant.status = GrantStatus.revoked
        grant.revoked_at = revoked_at
        if self._grant_store is not None:
            self._grant_store.save(grant)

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
