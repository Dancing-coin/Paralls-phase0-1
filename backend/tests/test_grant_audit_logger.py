import pytest

from app.models.gameplay_grant import GrantKind
from app.models.grant_audit_log import GrantAuditLog
from app.services.gameplay_grant_pipeline import GameplayGrantPipeline
from app.services.grant_audit_logger import GrantAuditLogger


def make_audit(operation="grant", **overrides):
    values = {
        "operation": operation,
        "grant_id": "grant:1",
        "actor_ref": "actor:a",
        "operator_ref": "quest:main",
        "timestamp": 100,
        "reason": "quest_reward",
        "kind": GrantKind.ability,
        "capability_ref": "skill:fireball",
        "version": "1.0.0",
    }
    values.update(overrides)
    return GrantAuditLog(**values)


def test_audit_log_persists_and_queries_by_actor(tmp_path):
    logger = GrantAuditLogger(tmp_path)
    logger.record(make_audit())
    restored = GrantAuditLogger(tmp_path)
    assert restored.list_by_actor("actor:a")[0].operator_ref == "quest:main"


def test_audit_log_queries_by_grant_lifecycle(tmp_path):
    logger = GrantAuditLogger(tmp_path)
    logger.record(make_audit())
    logger.record(make_audit("upgrade", grant_id="grant:2", related_grant_id="grant:1", timestamp=200))
    assert [item.operation for item in logger.list_by_grant_id("grant:1")] == ["grant", "upgrade"]


def test_audit_log_queries_inclusive_time_range(tmp_path):
    logger = GrantAuditLogger(tmp_path)
    logger.record(make_audit(timestamp=100))
    logger.record(make_audit(timestamp=200, grant_id="grant:2"))
    logger.record(make_audit(timestamp=300, grant_id="grant:3"))
    assert [item.timestamp for item in logger.list_by_time_range(100, 200)] == [100, 200]


def test_audit_log_requires_operator():
    try:
        make_audit(operator_ref="")
    except ValueError:
        return
    raise AssertionError("empty operator_ref must be rejected")


def test_pipeline_audits_grant_and_revoke(tmp_path):
    audit = GrantAuditLogger(tmp_path)
    pipeline = GameplayGrantPipeline(audit_logger=audit)
    grant = pipeline.grant("actor:a", GrantKind.ability, "skill:fireball", "1.0.0", "admin:1", 100)
    pipeline.revoke(grant.grant_id, 200, revoked_by="admin:2", reason="revoked_by_owner")
    assert [item.operation for item in audit.list_by_grant_id(grant.grant_id)] == ["grant", "revoke"]


def test_audited_revoke_requires_operator(tmp_path):
    audit = GrantAuditLogger(tmp_path)
    pipeline = GameplayGrantPipeline(audit_logger=audit)
    grant = pipeline.grant("actor:a", GrantKind.ability, "skill:fireball", "1.0.0", "admin:1", 100)
    with pytest.raises(ValueError, match="revoked_by_required"):
        pipeline.revoke(grant.grant_id, 200)
    assert grant.status.value == "active"


def test_pipeline_audits_upgrade_and_rejected_downgrade(tmp_path):
    audit = GrantAuditLogger(tmp_path)
    pipeline = GameplayGrantPipeline(audit_logger=audit)
    old = pipeline.grant("actor:a", GrantKind.ability, "skill:fireball", "1.0.0", "admin:1", 100)
    newer = pipeline.grant("actor:a", GrantKind.ability, "skill:fireball", "2.0.0", "admin:2", 200)
    assert [item.operation for item in audit.list_by_grant_id(old.grant_id)] == ["grant", "upgrade"]
    try:
        pipeline.grant("actor:a", GrantKind.ability, "skill:fireball", "1.5.0", "admin:3", 300)
    except ValueError as error:
        assert str(error) == "version_downgrade"
    else:
        raise AssertionError("downgrade must be rejected")
    attempt = audit.list_by_grant_id(newer.grant_id)[-1]
    assert attempt.operation == "downgrade"
    assert attempt.operator_ref == "admin:3"

