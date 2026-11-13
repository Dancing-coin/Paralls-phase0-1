from app.character_agent.skills.catalog import create_runtime_skill_registry
from app.character_agent.skills.service import CharacterSkillService


def _service() -> CharacterSkillService:
    return CharacterSkillService(registry=create_runtime_skill_registry())


def test_unresolved_profile_skills_returns_empty_for_resolved_names() -> None:
    service = _service()

    result = service.unresolved_profile_skills(
        profile={"capability_constraint_layer": {"skills": ["observation", "mediation"]}}
    )

    assert result == []


def test_unresolved_profile_skills_preserves_unknown_order_and_deduplicates() -> None:
    service = _service()

    result = service.unresolved_profile_skills(
        profile={
            "capability_constraint_layer": {
                "skills": ["observation", "custom skill", "another custom skill", "custom skill"]
            }
        }
    )

    assert result == ["custom skill", "another custom skill"]


def test_unresolved_profile_skills_ignores_missing_or_non_list_skill_data() -> None:
    service = _service()

    assert service.unresolved_profile_skills(profile={}) == []
    assert service.unresolved_profile_skills(
        profile={"capability_constraint_layer": {"skills": "unknown"}}
    ) == []
