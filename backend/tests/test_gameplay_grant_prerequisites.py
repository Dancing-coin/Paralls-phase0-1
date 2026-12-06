import logging

import pytest

from app.models.gameplay_grant import GameplayGrantInstance, GrantKind, GrantStatus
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


def test_activate_suspended_when_prerequisite_becomes_active(tmp_path):
    from app.services.grant_audit_logger import GrantAuditLogger
    from app.services.json_grant_store import JsonGrantStore

    store = JsonGrantStore(tmp_path / "grants")
    audit = GrantAuditLogger(tmp_path / "audit")
    pipeline = GameplayGrantPipeline(grant_store=store, audit_logger=audit)
    waiting = grant(pipeline, "skill:fireball", prerequisites=["access:skill:book"], suspend_if_unmet=True)
    grant(pipeline, "skill:book", kind=GrantKind.access)
    assert waiting.status == GrantStatus.active
    assert store.get(waiting.grant_id) == waiting
    assert {entry.operation for entry in audit.list_by_grant_id(waiting.grant_id)} == {"grant_suspended", "activate"}


def test_activate_suspended_filters_by_holder():
    pipeline = GameplayGrantPipeline()
    actor_a = grant(pipeline, "skill:a", holder_ref="actor:a", prerequisites=["access:book"], suspend_if_unmet=True)
    actor_b = grant(pipeline, "skill:b", holder_ref="actor:b", prerequisites=["access:book"], suspend_if_unmet=True)
    prerequisite = GameplayGrantInstance(holder_ref="actor:a", kind=GrantKind.access,
        capability_ref="book", granted_at=100, granted_by="quest:main")
    pipeline._grants[prerequisite.grant_id] = prerequisite

    assert pipeline.activate_suspended(holder_ref="actor:b", activated_at=0) == []
    assert pipeline.activate_suspended(holder_ref="actor:a", activated_at=0) == [actor_a.grant_id]
    prerequisite_b = GameplayGrantInstance(holder_ref="actor:b", kind=GrantKind.access,
        capability_ref="book", granted_at=100, granted_by="quest:main")
    pipeline._grants[prerequisite_b.grant_id] = prerequisite_b
    assert pipeline.activate_suspended(holder_ref="actor:b", activated_at=0) == [actor_b.grant_id]
    assert actor_a.granted_at == 0


def test_new_grant_activates_suspended_chain_regardless_of_pending_order():
    pipeline = GameplayGrantPipeline()
    waiting_c = grant(pipeline, "skill:c", prerequisites=["ability:skill:b"], suspend_if_unmet=True)
    waiting_b = grant(pipeline, "skill:b", prerequisites=["ability:skill:a"], suspend_if_unmet=True)

    grant(pipeline, "skill:a")

    assert waiting_b.status == GrantStatus.active
    assert waiting_c.status == GrantStatus.active


def test_activate_suspended_updates_time_zero_and_is_idempotent(tmp_path):
    from app.services.grant_audit_logger import GrantAuditLogger

    audit = GrantAuditLogger(tmp_path)
    pipeline = GameplayGrantPipeline(audit_logger=audit)
    waiting = grant(pipeline, "skill:b", prerequisites=["ability:skill:a"], suspend_if_unmet=True)
    grant(pipeline, "skill:a")
    assert waiting.granted_at == 100
    assert pipeline.activate_suspended(activated_at=0) == []
    assert waiting.granted_at == 100
    assert {entry.operation for entry in audit.list_by_grant_id(waiting.grant_id)} == {"grant_suspended", "activate"}


def test_query_suspended_returns_each_grant_and_current_unmet_prerequisites():
    pipeline = GameplayGrantPipeline()
    first = grant(pipeline, "skill:first", prerequisites=["access:book", "item:missing"], suspend_if_unmet=True)
    second = grant(pipeline, "recipe:tea", kind=GrantKind.recipe,
        prerequisites=["ability:skill:fireball"], suspend_if_unmet=True)
    results = pipeline.query_suspended("actor:a")
    assert [(instance, unmet) for instance, unmet in results] == [
        (first, ["access:book", "item:missing"]),
        (second, ["ability:skill:fireball"]),
    ]
    assert pipeline.query_suspended("actor:other") == []


def test_query_suspended_filters_by_kind():
    pipeline = GameplayGrantPipeline()
    ability = grant(pipeline, "skill:fireball", prerequisites=["access:book"], suspend_if_unmet=True)
    recipe = grant(pipeline, "recipe:tea", kind=GrantKind.recipe,
        prerequisites=["access:book"], suspend_if_unmet=True)
    assert pipeline.query_suspended("actor:a", kind=GrantKind.ability) == [(ability, ["access:book"])]
    assert pipeline.query_suspended("actor:a", kind=GrantKind.recipe) == [(recipe, ["access:book"])]
    assert pipeline.query_suspended("actor:a", kind=GrantKind.equipment) == []
