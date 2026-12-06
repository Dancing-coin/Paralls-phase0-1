import pytest

from app.models.gameplay_grant import GameplayGrantInstance, GrantKind, GrantStatus
from app.services.gameplay_grant_pipeline import GameplayGrantPipeline


HOLDER_REF = "actor:a"
GRANTED_BY = "quest:main"
GRANTED_AT = 100


def add_suspended_grant(pipeline, grant_id, prerequisites):
    grant = GameplayGrantInstance(
        grant_id=grant_id,
        holder_ref=HOLDER_REF,
        kind=GrantKind.ability,
        capability_ref=f"skill:{grant_id[:4]}",
        status=GrantStatus.suspended,
        granted_at=GRANTED_AT,
        granted_by=GRANTED_BY,
        prerequisites=prerequisites,
    )
    pipeline._grants[grant_id] = grant


def grant(pipeline, capability_ref, prerequisites):
    return pipeline.grant(
        holder_ref=HOLDER_REF,
        kind=GrantKind.ability,
        capability_ref=capability_ref,
        version="1.0.0",
        granted_by=GRANTED_BY,
        granted_at=GRANTED_AT,
        prerequisites=prerequisites,
        suspend_if_unmet=True,
    )


@pytest.mark.parametrize(
    ("grant_ids", "dependencies"),
    [
        (("a" * 32, "b" * 32), {"b" * 32: ("a" * 32,)}),
        (
            ("a" * 32, "b" * 32, "c" * 32),
            {"b" * 32: ("c" * 32,), "c" * 32: ("a" * 32,)},
        ),
    ],
)
def test_suspended_grant_cycle_raises_and_rolls_back_new_grant(
    monkeypatch, grant_ids, dependencies
):
    import app.models.gameplay_grant as grant_models

    generated_ids = iter(grant_ids)

    class GeneratedId:
        def __init__(self, value):
            self.hex = value

    monkeypatch.setattr(
        grant_models, "uuid4", lambda: GeneratedId(next(generated_ids))
    )
    pipeline = GameplayGrantPipeline()
    for grant_id, prerequisites in dependencies.items():
        add_suspended_grant(pipeline, grant_id, list(prerequisites))

    new_grant_id = grant_ids[0]
    dependency_id = grant_ids[1]
    with pytest.raises(ValueError, match="^grant_prerequisite_cycle:"):
        grant(pipeline, "skill:new", [dependency_id])

    assert new_grant_id not in pipeline._grants


def test_suspended_grant_with_active_dependency_is_not_a_cycle():
    pipeline = GameplayGrantPipeline()
    active_grant = GameplayGrantInstance(
        grant_id="a" * 32,
        holder_ref=HOLDER_REF,
        kind=GrantKind.ability,
        capability_ref="skill:active",
        status=GrantStatus.active,
        granted_at=GRANTED_AT,
        granted_by=GRANTED_BY,
    )
    pipeline._grants[active_grant.grant_id] = active_grant

    result = grant(pipeline, "skill:new", [active_grant.grant_id])

    assert result.status == GrantStatus.active
