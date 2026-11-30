from app.models.gameplay_grant import GrantKind, GrantStatus
from app.services.gameplay_grant_pipeline import GameplayGrantPipeline
from app.services.json_grant_store import JsonGrantStore


def make_pipeline(store: JsonGrantStore) -> GameplayGrantPipeline:
    return GameplayGrantPipeline(grant_store=store)


def grant(pipeline: GameplayGrantPipeline, *, grant_id: str | None = None, expires_at=None):
    instance = pipeline.grant(
        holder_ref="actor:a",
        kind=GrantKind.ability,
        capability_ref="skill:fireball",
        version="1.0.0",
        granted_by="quest:main",
        granted_at=100,
        expires_at=expires_at,
    )
    if grant_id is not None:
        instance.grant_id = grant_id
    return instance


def test_save_and_get_grant(tmp_path):
    store = JsonGrantStore(tmp_path)
    instance = grant(GameplayGrantPipeline())

    store.save(instance)

    assert store.get(instance.grant_id) == instance


def test_get_nonexistent_returns_none(tmp_path):
    assert JsonGrantStore(tmp_path).get("missing") is None


def test_list_by_holder_filters_correctly(tmp_path):
    store = JsonGrantStore(tmp_path)
    first = grant(GameplayGrantPipeline())
    second = grant(GameplayGrantPipeline())
    second.holder_ref = "actor:b"
    store.save(first)
    store.save(second)

    assert store.list_by_holder("actor:a") == [first]


def test_delete_removes_file(tmp_path):
    store = JsonGrantStore(tmp_path)
    instance = grant(GameplayGrantPipeline())
    store.save(instance)

    store.delete(instance.grant_id)

    assert store.get(instance.grant_id) is None


def test_corrupted_file_skipped_in_list(tmp_path):
    store = JsonGrantStore(tmp_path)
    instance = grant(GameplayGrantPipeline())
    store.save(instance)
    (tmp_path / "broken.json").write_text("{broken", encoding="utf-8")

    assert store.list_by_holder("actor:a") == [instance]


def test_colon_in_grant_id_is_safe_for_filename(tmp_path):
    store = JsonGrantStore(tmp_path)
    instance = grant(GameplayGrantPipeline(), grant_id="grant:ability:fireball")

    store.save(instance)

    assert (tmp_path / "grant_ability_fireball.json").exists()
    assert store.get(instance.grant_id) == instance


def test_pipeline_loads_grants_after_restart(tmp_path):
    store = JsonGrantStore(tmp_path)
    instance = grant(make_pipeline(store))

    restored = make_pipeline(JsonGrantStore(tmp_path))

    assert restored.query_active("actor:a") == [instance]


def test_pipeline_persists_revoke_and_expiration(tmp_path):
    store = JsonGrantStore(tmp_path)
    pipeline = make_pipeline(store)
    revoked = grant(pipeline)
    expiring = pipeline.grant(
        holder_ref="actor:a",
        kind=GrantKind.recipe,
        capability_ref="recipe:tea",
        version="1.0.0",
        granted_by="quest:main",
        granted_at=100,
        expires_at=150,
    )

    pipeline.revoke(revoked.grant_id, 120)
    assert pipeline.check_expired(150) == [expiring.grant_id]

    restored = make_pipeline(JsonGrantStore(tmp_path))

    assert restored._grants[revoked.grant_id].status == GrantStatus.revoked
    assert restored._grants[expiring.grant_id].status == GrantStatus.expired
