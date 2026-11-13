from pathlib import Path

import yaml

from app.character_agent.skills.catalog import create_runtime_skill_registry
from app.character_agent.skills.service import CharacterSkillService


def _char_c_profile() -> dict[str, object]:
    path = Path(__file__).resolve().parents[2] / "assets" / "characters" / "profiles" / "char_c.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_char_c_authored_skills_project_from_real_profile() -> None:
    service = CharacterSkillService(registry=create_runtime_skill_registry())
    states = service.initial_skill_states(actor_id="char_c", profile=_char_c_profile())

    assert [state.skill_id for state in states] == [
        "social probing",
        "improvisation",
        "attention shifting",
    ]


def test_char_c_authored_skills_allow_only_socially_scoped_action_families() -> None:
    service = CharacterSkillService(registry=create_runtime_skill_registry())
    states = service.initial_skill_states(actor_id="char_c", profile=_char_c_profile())

    snapshot = service.compile_stable_snapshot(actor_id="char_c", skill_states=states)

    assert snapshot.allowed_action_families == [
        "communication",
        "movement",
        "observation",
    ]
