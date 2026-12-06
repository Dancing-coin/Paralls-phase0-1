import pytest

from app.models.gameplay_grant import GrantKind, GrantStatus
from app.services.gameplay_grant_pipeline import GameplayGrantPipeline


class StubValidator:
    def __init__(self, result):
        self.result = result

    def validate(self, holder_ref, prerequisite):
        return self.result


def grant(pipeline, *, prerequisites):
    return pipeline.grant(
        holder_ref="actor:a",
        kind=GrantKind.ability,
        capability_ref="skill:fireball",
        version="1.0.0",
        granted_by="quest:main",
        granted_at=100,
        prerequisites=prerequisites,
        suspend_if_unmet=True,
    )


def test_custom_prerequisite_validator_true_satisfies_prerequisite():
    pipeline = GameplayGrantPipeline(prerequisite_validator=StubValidator(True))

    result = grant(pipeline, prerequisites=["quest_complete"])

    assert result.status == GrantStatus.active


def test_custom_prerequisite_validator_false_marks_prerequisite_unmet():
    pipeline = GameplayGrantPipeline(prerequisite_validator=StubValidator(False))

    assert pipeline._check_prerequisites("actor:a", ["quest_complete"]) == [
        "quest_complete"
    ]


def test_custom_prerequisite_validator_none_falls_back_to_unmet():
    pipeline = GameplayGrantPipeline(prerequisite_validator=StubValidator(None))

    assert pipeline._check_prerequisites("actor:a", ["quest_complete"]) == [
        "quest_complete"
    ]


def test_custom_prerequisite_without_validator_remains_unmet():
    pipeline = GameplayGrantPipeline()

    assert pipeline._check_prerequisites("actor:a", ["quest_complete"]) == [
        "quest_complete"
    ]


def test_custom_prerequisite_validator_errors_propagate():
    class BrokenValidator:
        def validate(self, holder_ref, prerequisite):
            raise RuntimeError("validator_failed")

    pipeline = GameplayGrantPipeline(prerequisite_validator=BrokenValidator())

    with pytest.raises(RuntimeError, match="validator_failed"):
        grant(pipeline, prerequisites=["quest_complete"])
