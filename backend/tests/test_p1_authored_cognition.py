from pathlib import Path
import hashlib
import yaml

from app.character_agent.profile.loader import CharacterProfileLoader


def test_authored_profiles_and_pins_match_approved_cognition():
    root = Path(__file__).resolve().parents[2]
    policy = yaml.safe_load((root / "backend/tests/fixtures/character_evaluation/four_role_preparation/development-policy.yaml").read_text(encoding="utf-8"))
    pins = {entry["path"]: entry["sha256"] for entry in policy["source_pins"]}
    expected = {
        "char_a": ("balanced", "deep", 8, 3, 2, "short", .68),
        "char_b": ("balanced", "deep", 6, 2, 1, "immediate", .55),
        "char_c": ("fast", "balanced", 8, 3, 2, "short", .50),
    }
    loader = CharacterProfileLoader(root / "assets/characters/profiles")
    for actor, values in expected.items():
        layer = loader.load(actor).cognitive_capability_layer
        assert layer is not None
        h, c = layer.hard_limits, layer.compute_defaults
        assert (c.preferred_effort, c.maximum_effort, h.max_context_items, h.max_active_hypotheses,
                h.max_reasoning_hops, h.planning_horizon, h.confidence_ceiling_without_evidence) == values
        assert h.max_candidate_intents == 3 and h.max_concurrent_goals == 2
        path = f"assets/characters/profiles/{actor}.yaml"
        assert hashlib.sha256((root / path).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == pins[path]
