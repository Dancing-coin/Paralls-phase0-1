from pathlib import Path

import yaml

from app.character_agent.skills.catalog import create_runtime_skill_registry


def test_every_authored_skill_in_real_character_profiles_is_registered() -> None:
    profile_dir = Path(__file__).resolve().parents[2] / "assets" / "characters" / "profiles"
    registry = create_runtime_skill_registry()
    unresolved_by_profile: dict[str, list[str]] = {}

    for profile_path in sorted(profile_dir.glob("char_*.yaml")):
        profile = yaml.safe_load(profile_path.read_text(encoding="utf-8"))
        capability_layer = profile.get("capability_constraint_layer", {})
        skills = capability_layer.get("skills", []) if isinstance(capability_layer, dict) else []
        unresolved = []
        for skill_name in skills if isinstance(skills, list) else []:
            try:
                registry.canonical_skill_id(str(skill_name))
            except ValueError:
                unresolved.append(str(skill_name))
        if unresolved:
            unresolved_by_profile[profile_path.name] = unresolved

    assert unresolved_by_profile == {}
