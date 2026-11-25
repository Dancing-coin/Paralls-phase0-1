from app.character_agent.services.cognitive_task_registry import (
    COGNITIVE_TASK_CONSUMERS,
    CognitiveTaskCostRegistration,
    CognitiveTaskCostRegistry,
)


def test_registered_task_classes_have_named_consumers_and_authored_costs() -> None:
    registry = CognitiveTaskCostRegistry.character_defaults()

    assert set(registry.task_classes) == set(COGNITIVE_TASK_CONSUMERS)
    assert all(item.consumer for item in registry.registrations)
    assert {item.task_class: item.base_cost for item in registry.registrations} == {
        "laya_choice": 1.0,
        "l2_full": 2.0,
        "score": 0.5,
        "noul": 1.0,
        "active_perception_analysis": 1.0,
        "ordinary_reasoning": 1.0,
        "deep_reasoning": 3.0,
        "dialogue_generation": 0.5,
    }
    assert all(item.capacity_demand is None for item in registry.registrations)


def test_unknown_task_class_is_not_registered_as_free() -> None:
    registry = CognitiveTaskCostRegistry.character_defaults()

    assert registry.get("unregistered_task") is None


def test_automatic_and_committed_action_work_has_no_conscious_reservation_class() -> None:
    registry = CognitiveTaskCostRegistry.character_defaults()

    assert registry.get("body_instinct") is None
    assert registry.get("collision_response") is None
    assert registry.get("hit_reaction") is None
    assert registry.get("local_damage_resolution") is None
    assert registry.get("committed_action_tick") is None
    assert registry.get("template_catchphrase") is None
    assert registry.get("score") is not None
    assert registry.get("noul") is not None


def test_registration_rejects_unknown_consumer_or_implicit_zero_cost() -> None:
    try:
        registration = CognitiveTaskCostRegistration(
            task_class="new_task",
            consumer="",
            base_cost=0,
            capacity_demand=None,
        )
        CognitiveTaskCostRegistry((registration,))
    except ValueError:
        pass
    else:
        raise AssertionError("invalid cost registration was accepted")
