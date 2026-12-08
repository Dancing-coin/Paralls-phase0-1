from app.gameplay.daily_rhythm_runtime import DailyRhythmRuntime
from app.gameplay.event_store import GameplayEventStore
from app.population_continuity.daily_rhythm_projection import DailyRhythmProjection
from app.population_continuity.hot_state import PopulationHotState
from app.services.population_command_settlement import PopulationCommandSettlement

from test_population_command_settlement import (
    ACTOR, _accepted_impulse, _accepted_opportunity, _queue, _settlement,
)


def _hot(store):
    projection = DailyRhythmProjection(store)
    hot = PopulationHotState((ACTOR.removeprefix("character:"),), daily_rhythm_projection=projection)
    return projection, hot


def test_impulse_command_owner_event_refreshes_hot_fatigue():
    store = GameplayEventStore()
    daily = DailyRhythmRuntime(None, store=store)
    daily.initialize(ACTOR.removeprefix("character:"))
    projection, hot = _hot(store)
    command = _accepted_impulse(store, request_id="impulse:hot")
    outbox_id = _queue(store, command)

    result = PopulationCommandSettlement(
        store=store, activation_authority=None, survival_authority=_settlement(store).survival_authority,
        daily_rhythm=daily, hot_state=hot,
    ).process_pending()

    assert result == [(outbox_id, "delivered")]
    assert hot.read(ACTOR.removeprefix("character:"))["fatigue"] > 0.2


def test_opportunity_command_owner_event_refreshes_hot_need_pressure():
    store = GameplayEventStore()
    daily, command = _accepted_opportunity(store, request_id="opportunity:hot")
    _, hot = _hot(store)
    outbox_id = _queue(store, command)

    result = _settlement(store, daily_rhythm=daily)
    result.hot_state = hot
    assert result.process_pending() == [(outbox_id, "delivered")]
    assert hot.read(ACTOR.removeprefix("character:"))["need_pressure"] < 0.1


def test_stale_owner_projection_does_not_overwrite_newer_stream_state():
    store = GameplayEventStore()
    daily = DailyRhythmRuntime(None, store=store)
    actor_id = ACTOR.removeprefix("character:")
    daily.initialize(actor_id)
    projection, hot = _hot(store)
    daily.publish_state(actor_id, {"fatigue": 0.9}, tick=10, revision=1)
    older, = store.read_stream(f"daily-rhythm:{actor_id}", event_type="daily_rhythm.state_updated")
    daily.publish_state(actor_id, {"fatigue": 0.4}, tick=20, revision=2)
    newer, = store.read_stream(f"daily-rhythm:{actor_id}", event_type="daily_rhythm.state_updated")[1:]

    assert hot.update_from_owner_projection(newer)
    assert not hot.update_from_owner_projection(older)
    assert hot.read(actor_id)["fatigue"] == 0.4
