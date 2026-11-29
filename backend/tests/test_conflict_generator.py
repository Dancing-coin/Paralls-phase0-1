from app.services.conflict_generator import ConflictGenerator


def test_generate_conflict_returns_event_when_no_existing_conflict():
    event = ConflictGenerator(random_seed=1).generate_conflict("actor:one", {}, 100)
    assert event["actor_ref"] == "actor:one"
    assert event["world_ts"] == 100
    assert event["conflict_type"] in {"hostile_unit_spawn", "resource_shortage", "political_pressure"}


def test_generate_conflict_skips_when_conflict_exists():
    assert ConflictGenerator(random_seed=1).generate_conflict("actor:one", {"active_conflicts": ["conflict:1"]}, 100) is None


def test_generate_conflict_types_are_randomized():
    types = {ConflictGenerator(random_seed=seed).generate_conflict("actor:one", {}, seed)["conflict_type"] for seed in range(20)}
    assert len(types) >= 2
