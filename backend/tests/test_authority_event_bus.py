import pytest
from pydantic import ValidationError

from app.models.authority_event import AuthorityEvent
from app.services.authority_event_bus import InMemoryAuthorityEventBus


def make_authority_event(**overrides: object) -> AuthorityEvent:
    payload = {
        "event_id": "evt:1",
        "event_type": "visual_fact_event",
        "producer_ts": 100,
        "room_id": "room_demo",
        "scene_id": "scene_demo",
        "zone_id": "zone_focus",
        "source": {"layer": "L1", "system": "visual_fact", "actor_id": "char_c"},
        "routing": {"audience_mode": "room", "routing_mode": "event_type", "target_ids": ["siming"]},
        "priority": "p2",
        "ttl": None,
        "durability": "replayable",
        "causation_id": "visual_fact:100",
        "correlation_id": "visual_fact:100",
        "payload": {"fact_type": "light_level_drop"},
    }
    payload.update(overrides)
    return AuthorityEvent.model_validate(payload)


def test_authority_event_rejects_forbidden_public_envelope_fields() -> None:
    with pytest.raises(ValidationError, match="forbidden authority envelope"):
        make_authority_event(world_ts=100)


def test_authority_event_rejects_sim_tick_ts_public_envelope_field() -> None:
    with pytest.raises(ValidationError, match="forbidden authority envelope"):
        make_authority_event(sim_tick_ts=301)


def test_in_memory_bus_publishes_deep_copies_to_subscribers_and_store() -> None:
    bus = InMemoryAuthorityEventBus()
    seen: list[AuthorityEvent] = []
    bus.subscribe("visual_fact_event", seen.append)
    event = make_authority_event()

    bus.publish(event)
    event.payload["fact_type"] = "mutated"
    seen[0].payload["fact_type"] = "mutated_again"

    stored = bus.list_events()
    assert len(seen) == 1
    assert len(stored) == 1
    assert stored[0].payload["fact_type"] == "light_level_drop"


def test_population_cadence_subscribers_receive_isolated_nested_payloads() -> None:
    bus = InMemoryAuthorityEventBus(history_limits={"population_cadence_event": 2})
    seen: list[tuple[str, object]] = []

    def mutate_first(event: AuthorityEvent) -> None:
        event.payload["population_projections"][0]["payload"]["fatigue"] = 1.0
        seen.append(("first", event.payload["population_projections"][0]["payload"]["fatigue"]))

    def observe_second(event: AuthorityEvent) -> None:
        seen.append(("second", event.payload["population_projections"][0]["payload"]["fatigue"]))

    bus.subscribe("population_cadence_event", mutate_first)
    bus.subscribe("population_cadence_event", observe_second)
    event = make_authority_event(
        event_type="population_cadence_event",
        durability="realtime",
        payload={
            "population_projections": [
                {"ref": "projection:one", "payload": {"fatigue": 0.2}}
            ]
        },
    )

    bus.publish(event)
    event.payload["population_projections"][0]["payload"]["fatigue"] = 0.9

    assert seen == [("first", 1.0), ("second", 0.2)]
    assert next(iter(bus._events.values())).payload == {}
    assert isinstance(next(iter(bus._serialized_events.values())), bytes)
    assert bus.list_events(include_realtime=True)[0].payload["population_projections"][0]["payload"]["fatigue"] == 0.2


def test_population_cadence_delivery_does_not_clone_the_full_model_tree(monkeypatch) -> None:
    bus = InMemoryAuthorityEventBus(history_limits={"population_cadence_event": 2})
    event = make_authority_event(
        event_type="population_cadence_event",
        durability="realtime",
        payload={"population_projections": [{"payload": {"actor_ref": "character:one"}}]},
    )
    bus.subscribe("population_cadence_event", lambda _event: None)
    original = AuthorityEvent.model_copy

    def reject_population_deepcopy(self, *, update=None, deep=False):
        if self.event_type == "population_cadence_event" and deep and self.payload:
            raise AssertionError("population_cadence_full_tree_clone")
        return original(self, update=update, deep=deep)

    monkeypatch.setattr(AuthorityEvent, "model_copy", reject_population_deepcopy)

    bus.publish(event)
    assert bus.list_events(include_realtime=True)[0].event_id == event.event_id


def test_bus_redelivers_exact_event_without_duplicating_history() -> None:
    bus = InMemoryAuthorityEventBus(history_limits={"population_cadence_event": 2})
    deliveries: list[str] = []
    bus.subscribe("population_cadence_event", lambda event: deliveries.append(event.event_id))
    event = make_authority_event(
        event_type="population_cadence_event",
        durability="realtime",
        payload={"population_projections": []},
    )

    bus.publish(event)
    bus.publish(event.model_copy(deep=True))

    assert deliveries == [event.event_id, event.event_id]
    assert [item.event_id for item in bus.list_events(include_realtime=True)] == [event.event_id]


def test_bus_rejects_same_event_id_with_changed_payload() -> None:
    bus = InMemoryAuthorityEventBus()
    event = make_authority_event(
        event_type="population_cadence_event",
        durability="realtime",
        payload={"population_projections": []},
    )
    bus.publish(event)

    with pytest.raises(ValueError, match="authority_event_id_conflict"):
        bus.publish(
            event.model_copy(
                update={"payload": {**event.payload, "fact_type": "changed"}},
                deep=True,
            )
        )


@pytest.mark.parametrize("changed_value", (True, 1.0))
def test_population_bus_rejects_json_type_changes_for_same_event_id(
    changed_value: object,
) -> None:
    bus = InMemoryAuthorityEventBus()
    event = make_authority_event(
        event_type="population_cadence_event",
        durability="realtime",
        payload={"value": 1},
    )
    bus.publish(event)

    with pytest.raises(ValueError, match="authority_event_id_conflict"):
        bus.publish(
            event.model_copy(update={"payload": {"value": changed_value}}, deep=True)
        )


def test_population_bus_redelivers_semantically_equal_payload_with_different_key_order() -> None:
    bus = InMemoryAuthorityEventBus()
    seen: list[AuthorityEvent] = []
    bus.subscribe("population_cadence_event", seen.append)
    event = make_authority_event(
        event_type="population_cadence_event",
        durability="realtime",
        payload={"population_projections": [], "window_end": 1},
    )
    reordered = event.model_copy(update={"payload": dict(reversed(tuple(event.payload.items())))})

    bus.publish(event)
    bus.publish(reordered)

    assert len(seen) == 2
    assert [item.event_id for item in bus.list_events(include_realtime=True)] == [event.event_id]


def test_bus_preserves_repeated_non_population_events() -> None:
    bus = InMemoryAuthorityEventBus()
    event = make_authority_event()

    bus.publish(event)
    bus.publish(event.model_copy(deep=True))

    assert [item.event_id for item in bus.list_events()] == [event.event_id, event.event_id]


def test_bounded_history_keeps_delivery_and_does_not_copy_payload_for_ledger(monkeypatch):
    bus = InMemoryAuthorityEventBus(history_limits={"visual_fact_event": 2})
    seen = []
    bus.subscribe("visual_fact_event", lambda event: seen.append(event.event_id))
    for index in range(5):
        bus.publish(make_authority_event(event_id=f"evt:{index}"))
    assert seen == [f"evt:{index}" for index in range(5)]
    assert [event.event_id for event in bus.list_events()] == ["evt:3", "evt:4"]
    monkeypatch.setattr(bus, "list_events", lambda **kwargs: pytest.fail("ledger copied event history"))
    ledger = bus.authority_recovery_ledger()
    assert ledger.event_ids == frozenset({"evt:3", "evt:4"})
    assert not ledger.is_complete_across_restart


def test_default_history_limit_bounds_unlisted_event_types() -> None:
    bus = InMemoryAuthorityEventBus(default_history_limit=3)
    for index in range(5):
        bus.publish(make_authority_event(event_id=f"evt:default:{index}"))

    assert [event.event_id for event in bus.list_events()] == [
        "evt:default:2",
        "evt:default:3",
        "evt:default:4",
    ]
    assert bus.authority_recovery_ledger().event_ids == frozenset(
        {"evt:default:2", "evt:default:3", "evt:default:4"}
    )


def test_cursor_returns_new_event_after_bounded_history_evicts_old_event() -> None:
    bus = InMemoryAuthorityEventBus(default_history_limit=2)
    bus.publish(make_authority_event(event_id="evt:cursor:1"))
    bus.publish(make_authority_event(event_id="evt:cursor:2"))
    cursor = bus.cursor()

    bus.publish(make_authority_event(event_id="evt:cursor:3"))

    assert [event.event_id for event in bus.list_events(after_cursor=cursor)] == [
        "evt:cursor:3"
    ]


def test_in_memory_bus_filters_events_by_room_and_type() -> None:
    bus = InMemoryAuthorityEventBus()
    bus.publish(make_authority_event(event_id="evt:1", room_id="room_demo", event_type="visual_fact_event"))
    bus.publish(make_authority_event(event_id="evt:2", room_id="room_other", event_type="visual_fact_event"))
    bus.publish(make_authority_event(event_id="evt:3", room_id="room_demo", event_type="esm_result_event"))

    filtered = bus.list_events(room_id="room_demo", event_type="visual_fact_event")

    assert [event.event_id for event in filtered] == ["evt:1"]


def test_bus_routes_targeted_events_by_consumer_identity() -> None:
    bus = InMemoryAuthorityEventBus()
    siming_seen: list[AuthorityEvent] = []
    projector_seen: list[AuthorityEvent] = []

    bus.subscribe("visual_fact_event", siming_seen.append, consumer_id="siming")
    bus.subscribe("visual_fact_event", projector_seen.append, consumer_id="frontend_projector")

    bus.publish(
        make_authority_event(
            event_id="evt:siming",
            routing={
                "audience_mode": "targeted",
                "routing_mode": "event_type",
                "target_ids": ["siming"],
            },
        )
    )

    assert [event.event_id for event in siming_seen] == ["evt:siming"]
    assert projector_seen == []


def test_room_audience_does_not_bypass_target_ids() -> None:
    bus = InMemoryAuthorityEventBus()
    siming_seen: list[AuthorityEvent] = []
    projector_seen: list[AuthorityEvent] = []

    bus.subscribe("visual_fact_event", siming_seen.append, consumer_id="siming")
    bus.subscribe("visual_fact_event", projector_seen.append, consumer_id="frontend_projector")

    bus.publish(
        make_authority_event(
            event_id="evt:room-targeted",
            room_id="room_demo",
            routing={
                "audience_mode": "room",
                "routing_mode": "event_type",
                "target_ids": ["siming"],
            },
        )
    )

    assert [event.event_id for event in siming_seen] == ["evt:room-targeted"]
    assert projector_seen == []


def test_realtime_event_delivers_but_is_not_in_current_replay() -> None:
    bus = InMemoryAuthorityEventBus()
    seen: list[AuthorityEvent] = []
    bus.subscribe("visual_fact_event", seen.append, consumer_id="siming")

    event = make_authority_event(
        event_id="evt:realtime",
        durability="realtime",
        routing={
            "audience_mode": "targeted",
            "routing_mode": "event_type",
            "target_ids": ["siming"],
        },
    )

    bus.publish(event)

    assert [item.event_id for item in seen] == ["evt:realtime"]
    assert bus.list_events(event_type="visual_fact_event", consumer_id="siming") == []
    assert [
        item.event_id
        for item in bus.list_events(
            event_type="visual_fact_event",
            consumer_id="siming",
            include_realtime=True,
        )
    ] == ["evt:realtime"]


def test_expired_ttl_event_is_excluded_from_current_replay() -> None:
    bus = InMemoryAuthorityEventBus(now_ts_provider=lambda: 6000)

    bus.publish(
        make_authority_event(
            event_id="evt:expired",
            producer_ts=100,
            ttl=500,
            routing={
                "audience_mode": "targeted",
                "routing_mode": "event_type",
                "target_ids": ["siming"],
            },
        )
    )

    assert bus.list_events(event_type="visual_fact_event", consumer_id="siming") == []
    assert [
        item.event_id
        for item in bus.list_events(
            event_type="visual_fact_event",
            consumer_id="siming",
            current_only=False,
        )
    ] == ["evt:expired"]


def test_in_memory_bus_recovery_ledger_is_explicitly_not_restart_complete() -> None:
    bus = InMemoryAuthorityEventBus()
    bus.publish(make_authority_event(event_id="evt:recovery"))

    ledger = bus.authority_recovery_ledger()

    assert ledger.event_ids == frozenset({"evt:recovery"})
    assert ledger.is_complete_across_restart is False


def test_subscription_exclusion_is_frozen_exact_and_before_materialization(monkeypatch):
    import app.services.authority_event_bus as module
    original = module.pickle.loads
    loads = []
    monkeypatch.setattr(module.pickle, 'loads', lambda value: (loads.append(1), original(value))[1])
    event = make_authority_event(event_type='population_cadence_event', durability='realtime')
    counts = []
    for excluded in (set(), {'population_cadence_event'}):
        bus = InMemoryAuthorityEventBus()
        delivered = []
        bus.subscribe(event.event_type, lambda value: delivered.append(('business', value.payload)))
        bus.subscribe('*', lambda value: delivered.append(('graph', value.payload)),
                      excluded_event_types=excluded)
        excluded.clear()
        loads.clear()
        bus.publish(event)
        counts.append(len(loads))
        assert delivered[0] == ('business', event.payload)
        assert len(delivered) == counts[-1]
        assert bus.list_events(include_realtime=True)[0] == event
        delivered.clear()
        suffix = event.model_copy(update={'event_id': 'suffix', 'event_type': event.event_type + '.future'})
        bus.publish(suffix)
        assert delivered == [('graph', event.payload)]
    assert counts == [2, 1]


def test_exclusion_preserves_other_routes_isolation_and_failure_retry():
    bus = InMemoryAuthorityEventBus()
    seen = []
    def first(event):
        seen.append('exact')
        event.payload['fact_type'] = 'changed'
    def last(event):
        seen.append(event.payload['fact_type'])
        if len(seen) == 2:
            raise RuntimeError('retry')
    bus.subscribe('visual_fact_event', first, consumer_id='siming')
    bus.subscribe('*', lambda event: pytest.fail('wrong route'), consumer_id='other',
                  excluded_event_types={'population_cadence_event'})
    bus.subscribe('*', last, excluded_event_types={'population_cadence_event'})
    event = make_authority_event()
    with pytest.raises(RuntimeError, match='retry'):
        bus.publish(event)
    bus.publish(event)
    assert seen == ['exact', 'light_level_drop', 'exact', 'light_level_drop']
    assert all(value.payload == event.payload for value in bus.list_events())


def test_publish_delivers_to_later_subscribers_before_raising_first_failure():
    bus = InMemoryAuthorityEventBus()
    deliveries = []
    error = ValueError("first subscriber failed")

    def fail_first(_event):
        deliveries.append("first")
        raise error

    bus.subscribe("visual_fact_event", fail_first)
    bus.subscribe("visual_fact_event", lambda _event: deliveries.append("second"))

    with pytest.raises(ValueError) as raised:
        bus.publish(make_authority_event())

    assert raised.value is error
    assert deliveries == ["first", "second"]


def test_publish_raises_first_failure_and_logs_later_failures(caplog):
    bus = InMemoryAuthorityEventBus()
    first_error = ValueError("first subscriber failed")
    later_error = RuntimeError("later subscriber failed")

    def fail(error):
        def consumer(_event):
            raise error
        return consumer

    bus.subscribe("visual_fact_event", fail(first_error))
    bus.subscribe("visual_fact_event", fail(later_error))

    with pytest.raises(ValueError) as raised:
        bus.publish(make_authority_event())

    assert raised.value is first_error
    assert any(
        record.exc_info is not None and record.exc_info[1] is later_error
        for record in caplog.records
    )
