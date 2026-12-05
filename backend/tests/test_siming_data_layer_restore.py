from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.models.fact_type import FactType, FactTypeRef
from app.models.recovery_strategy import RecoveryStrategy
from app.services.siming_data_layer import SimingDataLayer


ACTOR = "actor:1"
STATE = {FactType.DAILY_RHYTHM_FATIGUE_STATE.value: {"fatigue": 0.2}}


@pytest.fixture
def layer():
    return SimingDataLayer.__new__(SimingDataLayer)


@pytest.mark.parametrize(("strategy", "options", "method", "args"), [
    (RecoveryStrategy.replay,
     {"from_revision": 0, "to_revision": 3, "fact_types": [FactType.DAILY_RHYTHM_FATIGUE_STATE]},
     "replay_from_events", (0, 3, [FactType.DAILY_RHYTHM_FATIGUE_STATE])),
    (RecoveryStrategy.snapshot, {"snapshot_id": "snap:1"}, "load_from_snapshot", ("snap:1",)),
    (RecoveryStrategy.catch_up, {"snapshot_id": "snap:1", "to_revision": 3},
     "catch_up_from_snapshot", ("snap:1", 3)),
])
def test_restore_dispatches_to_existing_methods(layer, strategy, options, method, args):
    with patch.object(layer, method, return_value=STATE) as restore:
        assert layer.restore(ACTOR, strategy, **options) == STATE
    restore.assert_called_once_with(ACTOR, *args)


@pytest.mark.parametrize("checkpoint_id", [None, "checkpoint:1"])
def test_restore_catch_up_from_checkpoint(layer, checkpoint_id):
    events = []
    checkpoint = SimpleNamespace(scoped_state={"fact_projections": STATE})
    with patch.object(layer, "catch_up_from_checkpoint", return_value=checkpoint) as catch_up:
        assert layer.restore(ACTOR, RecoveryStrategy.catch_up, scene_id="scene:1",
                             checkpoint_id=checkpoint_id, incremental_events=events) == STATE
    catch_up.assert_called_once_with(ACTOR, "scene:1", checkpoint_id, events)


def test_checkpoint_without_fact_projections_returns_empty_state(layer):
    checkpoint = SimpleNamespace(scoped_state={"room_id": "room:1"})
    with patch.object(layer, "catch_up_from_checkpoint", return_value=checkpoint):
        assert layer.restore(ACTOR, RecoveryStrategy.catch_up, scene_id="scene:1") == {}


@pytest.mark.parametrize(("strategy", "options", "error"), [
    (RecoveryStrategy.replay, {"to_revision": 3}, "replay_requires_from_to_revision"),
    (RecoveryStrategy.snapshot, {}, "snapshot_requires_snapshot_id"),
    (RecoveryStrategy.catch_up, {"snapshot_id": "snap:1"}, "catch_up_requires_to_revision"),
    (RecoveryStrategy.catch_up, {"checkpoint_id": "checkpoint:1"}, "checkpoint_catch_up_requires_scene_id"),
    (RecoveryStrategy.catch_up, {}, "catch_up_requires_snapshot_id_or_checkpoint"),
    (RecoveryStrategy.replay, {"from_revision": 0, "to_revision": 3, "snapshot_id": "snap:1"},
     "replay_unexpected_parameters"),
    (RecoveryStrategy.snapshot, {"snapshot_id": "snap:1", "fact_types": []}, "snapshot_unexpected_parameters"),
    (RecoveryStrategy.catch_up, {"snapshot_id": "snap:1", "scene_id": "scene:1", "to_revision": 3},
     "snapshot_catch_up_unexpected_parameters"),
    (RecoveryStrategy.catch_up, {"scene_id": "scene:1", "to_revision": 3},
     "checkpoint_catch_up_unexpected_parameters"),
    ("unknown", {}, "unknown_strategy:unknown"),
])
def test_restore_rejects_missing_or_conflicting_parameters(layer, strategy, options, error):
    with pytest.raises(ValueError, match=f"^{error}$"):
        layer.restore(ACTOR, strategy, **options)


def test_restore_propagates_original_error(layer):
    failure = RuntimeError("store unavailable")
    with patch.object(layer, "load_from_snapshot", side_effect=failure):
        with pytest.raises(RuntimeError) as caught:
            layer.restore(ACTOR, RecoveryStrategy.snapshot, snapshot_id="snap:1")
    assert caught.value is failure


def test_validate_recovery_accepts_required_fact_type_keys(layer):
    fact_type = FactType.DAILY_RHYTHM_FATIGUE_STATE
    assert layer.validate_recovery(ACTOR, STATE, required_fact_types=[fact_type, fact_type.value]) == (True, [])


def test_validate_recovery_reports_missing_types_in_given_order(layer):
    reference = FactTypeRef("gameplay.example", "gameplay")
    assert layer.validate_recovery(ACTOR, STATE, required_fact_types=[reference, "other"]) == (
        False, ["missing_fact_types:gameplay.example,other"],
    )


def test_validate_recovery_reports_empty_state_and_missing_types(layer):
    assert layer.validate_recovery(ACTOR, {}, required_fact_types=["required"]) == (
        False, ["recovered_state_empty", "missing_fact_types:required"],
    )


def test_validate_recovery_stops_at_invalid_state_type(layer):
    assert layer.validate_recovery(ACTOR, [], required_fact_types=["required"]) == (
        False, ["recovered_state_not_dict"],
    )


def test_restore_warns_about_empty_state_without_raising(layer, caplog):
    with patch.object(layer, "load_from_snapshot", return_value={}):
        assert layer.restore(ACTOR, RecoveryStrategy.snapshot, snapshot_id="snap:1") == {}
    assert "recovered_state_empty" in caplog.text
    assert ACTOR in caplog.text
