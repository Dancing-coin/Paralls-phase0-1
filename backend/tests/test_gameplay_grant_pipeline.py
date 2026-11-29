import logging

import pytest

from app.models.gameplay_grant import GrantKind, GrantStatus
from app.services.gameplay_grant_pipeline import GameplayGrantPipeline
from app.services.quest_reward_handler import QuestRewardHandler


def grant(pipeline, *, version="1.0.0", expires_at=None):
    return pipeline.grant(
        holder_ref="actor:player",
        kind=GrantKind.ability,
        capability_ref="skill:fireball",
        version=version,
        granted_by="quest:main_01",
        granted_at=100,
        expires_at=expires_at,
        prerequisites=["item:spellbook"],
    )


def test_grant_new_capability_returns_active_instance():
    instance = grant(GameplayGrantPipeline())
    assert instance.status == GrantStatus.active
    assert instance.granted_by == "quest:main_01"
    assert instance.prerequisites == ["item:spellbook"]


def test_grant_same_version_is_idempotent():
    pipeline = GameplayGrantPipeline()
    assert grant(pipeline) is grant(pipeline)
    assert len(pipeline.query_active("actor:player")) == 1


def test_grant_higher_version_upgrades_and_revokes_old():
    pipeline = GameplayGrantPipeline()
    old = grant(pipeline)
    upgraded = pipeline.grant(
        holder_ref="actor:player", kind=GrantKind.ability,
        capability_ref="skill:fireball", version="1.1.0",
        granted_by="quest:upgrade", granted_at=200,
    )
    assert old.status == GrantStatus.revoked
    assert old.revoked_at == 200
    assert upgraded.status == GrantStatus.active
    assert pipeline.query_active("actor:player") == [upgraded]


def test_grant_lower_version_raises_error():
    pipeline = GameplayGrantPipeline()
    grant(pipeline, version="1.1.0")
    with pytest.raises(ValueError, match="version_downgrade"):
        grant(pipeline, version="1.0.0")


def test_revoke_changes_status_to_revoked():
    pipeline = GameplayGrantPipeline()
    instance = grant(pipeline)
    pipeline.revoke(instance.grant_id, 150)
    assert instance.status == GrantStatus.revoked
    assert instance.revoked_at == 150


def test_revoke_nonexistent_grant_logs_warning_not_raises(caplog):
    pipeline = GameplayGrantPipeline()
    with caplog.at_level(logging.WARNING):
        pipeline.revoke("missing", 150)
    assert "missing" in caplog.text


def test_check_expired_marks_expired_grants():
    pipeline = GameplayGrantPipeline()
    expired = grant(pipeline, expires_at=200)
    still_active = pipeline.grant(
        holder_ref="actor:player", kind=GrantKind.recipe,
        capability_ref="recipe:potion", version="1.0.0",
        granted_by="quest:main_01", granted_at=100, expires_at=201,
    )
    assert pipeline.check_expired(200) == [expired.grant_id]
    assert expired.status == GrantStatus.expired
    assert still_active.status == GrantStatus.active


def test_query_active_returns_only_active_grants():
    pipeline = GameplayGrantPipeline()
    first = grant(pipeline)
    pipeline.revoke(first.grant_id, 120)
    assert pipeline.query_active("actor:player") == []


def test_query_active_filters_by_kind():
    pipeline = GameplayGrantPipeline()
    ability = grant(pipeline)
    equipment = pipeline.grant(
        holder_ref="actor:player", kind=GrantKind.equipment,
        capability_ref="slot:weapon", version="1.0.0",
        granted_by="quest:main_01", granted_at=100,
    )
    assert pipeline.query_active("actor:player", GrantKind.ability) == [ability]
    assert pipeline.query_active("actor:player", GrantKind.equipment) == [equipment]


def test_version_comparison_handles_semver():
    pipeline = GameplayGrantPipeline()
    grant(pipeline, version="1.9.0")
    upgraded = grant(pipeline, version="1.10.0")
    assert upgraded.status == GrantStatus.active
    with pytest.raises(ValueError, match="version_downgrade"):
        grant(pipeline, version="1.2.0")


def test_version_comparison_uses_lexical_order_for_non_semver():
    pipeline = GameplayGrantPipeline()
    grant(pipeline, version="release-a")
    assert grant(pipeline, version="release-b").status == GrantStatus.active


def test_quest_completion_routes_rewards_through_grant_pipeline():
    pipeline = GameplayGrantPipeline()
    grant_ids = QuestRewardHandler(pipeline).handle_quest_completed(
        "main_01", "actor:player", 300
    )
    assert len(grant_ids) == 1
    rewarded = pipeline.query_active("actor:player")
    assert rewarded[0].grant_id == grant_ids[0]
    assert rewarded[0].granted_by == "quest:main_01"
