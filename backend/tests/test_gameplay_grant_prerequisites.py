import logging

import pytest

from app.models.gameplay_grant import GrantKind, GrantStatus
from app.services.gameplay_grant_pipeline import GameplayGrantPipeline


def grant(pipeline, capability_ref, *, holder_ref="actor:a", kind=GrantKind.ability,
          prerequisites=None, suspend_if_unmet=False, granted_at=100):
    return pipeline.grant(
        holder_ref=holder_ref,
        kind=kind,
        capability_ref=capability_ref,
        version="1.0.0",
        granted_by="quest:main",
        granted_at=granted_at,
        prerequisites=prerequisites,
        suspend_if_unmet=suspend_if_unmet,
    )


def test_kind_capability_prerequisite_allows_grant():
    pipeline = GameplayGrantPipeline()
    prerequisite = grant(pipeline, "skill:book", kind=GrantKind.access)
    result = grant(pipeline, "skill:fireball", prerequisites=["access:skill:book"])
    assert prerequisite.status == result.status == GrantStatus.active


def test_active_grant_id_prerequisite_allows_grant():
    pipeline = GameplayGrantPipeline()
    prerequisite = grant(pipeline, "skill:book")
    result = grant(pipeline, "skill:fireball", prerequisites=[prerequisite.grant_id])
    assert result.status == GrantStatus.active


def test_unmet_prerequisite_rejects_before_writing_or_auditing(tmp_path):
    from app.services.grant_audit_logger import GrantAuditLogger

    audit = GrantAuditLogger(tmp_path)
    pipeline = GameplayGrantPipeline(audit_logger=audit)
    with pytest.raises(ValueError, match=r"^prerequisites_unmet:access:skill:book$"):
        grant(pipeline, "skill:fireball", prerequisites=["access:skill:book"])
    assert pipeline.query_active("actor:a") == []
    assert audit.list_by_actor("actor:a") == []


def test_unmet_prerequisite_can_be_persisted_as_suspended(tmp_path):
    from app.services.grant_audit_logger import GrantAuditLogger
    from app.services.json_grant_store import JsonGrantStore

    store = JsonGrantStore(tmp_path / "grants")
    audit = GrantAuditLogger(tmp_path / "audit")
    pipeline = GameplayGrantPipeline(grant_store=store, audit_logger=audit)
    suspended = grant(pipeline, "skill:fireball", prerequisites=["access:skill:book"], suspend_if_unmet=True)
    assert suspended.status == GrantStatus.suspended
    assert store.get(suspended.grant_id) == suspended
    entry = audit.list_by_grant_id(suspended.grant_id)[0]
    assert entry.operation == "grant_suspended"
    assert entry.reason == "prerequisites_unmet:access:skill:book"


@pytest.mark.parametrize("prerequisite", ["item:spellbook", "not a grant prerequisite", "bad:kind:capability"])
def test_unsupported_or_malformed_prerequisite_is_unmet(prerequisite):
    pipeline = GameplayGrantPipeline()
    with pytest.raises(ValueError, match="prerequisites_unmet"):
        grant(pipeline, "skill:fireball", prerequisites=[prerequisite])


def test_foreign_holder_grant_id_does_not_satisfy_prerequisite():
    pipeline = GameplayGrantPipeline()
    prerequisite = grant(pipeline, "skill:book", holder_ref="actor:b")
    with pytest.raises(ValueError, match="prerequisites_unmet"):
        grant(pipeline, "skill:fireball", holder_ref="actor:a", prerequisites=[prerequisite.grant_id])


def test_existing_grants_without_prerequisites_keep_working():
    instance = grant(GameplayGrantPipeline(), "skill:fireball")
    assert instance.status == GrantStatus.active
    assert instance.prerequisites == []
