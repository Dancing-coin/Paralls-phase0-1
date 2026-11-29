from app.contracts.owner_fact_query import OwnerProjection
from app.models.fact_type import FactType
from app.models.siming_snapshot import SimingSnapshot
from app.services.siming_data_layer import SimingDataLayer
from app.services.siming_snapshot_store import SimingSnapshotStore


class FakeOwnerFactQuery:
    def __init__(self, projections):
        self.projections = projections
        self.calls = []

    def query_facts(self, fact_types, *, actor_refs=None, at_revision=None, **kwargs):
        self.calls.append((tuple(fact_types), tuple(actor_refs or ()), at_revision))
        return [
            projection for projection in self.projections
            if projection.actor_ref in (actor_refs or ())
            and projection.fact_type in fact_types
            and projection.revision <= at_revision
        ]

    def get_owner_for_fact_type(self, fact_type):
        raise NotImplementedError

    def subscribe(self, fact_types, callback, *, audience="siming_internal"):
        raise NotImplementedError


def make_projection(revision, fact_type=FactType.DAILY_RHYTHM_FATIGUE_STATE, value=0.2):
    return OwnerProjection(
        fact_type=fact_type,
        actor_ref="actor:1",
        revision=revision,
        source_owner="daily_rhythm_runtime",
        source_event_ref=f"event:{revision}",
        event_type=fact_type.value,
        captured_at=revision,
        freshness="stale",
        payload={"fatigue": value},
    )


def make_snapshot(snapshot_id="snapshot:1", actor_ref="actor:1", revision=1, projections=None):
    return SimingSnapshot(
        snapshot_id=snapshot_id,
        actor_ref=actor_ref,
        revision=revision,
        world_ts=100,
        fact_projections=projections or {FactType.DAILY_RHYTHM_FATIGUE_STATE.value: {"fatigue": 0.2}},
        snapshot_metadata={},
        created_at=1000,
    )


def test_replay_from_events_returns_projected_state(tmp_path):
    query = FakeOwnerFactQuery([make_projection(2, value=0.7)])
    layer = SimingDataLayer(tmp_path / "siming.db", owner_fact_query=query)
    try:
        result = layer.replay_from_events("actor:1", 1, 2)
        assert result == {FactType.DAILY_RHYTHM_FATIGUE_STATE.value: {"fatigue": 0.7}}
        assert query.calls[0][2] == 2
    finally:
        layer.close()


def test_replay_with_empty_range_returns_empty_dict(tmp_path):
    query = FakeOwnerFactQuery([make_projection(2)])
    layer = SimingDataLayer(tmp_path / "siming.db", owner_fact_query=query)
    try:
        assert layer.replay_from_events("actor:1", 3, 2) == {}
    finally:
        layer.close()


def test_load_from_snapshot_returns_snapshot_projections(tmp_path):
    store = SimingSnapshotStore()
    snapshot = make_snapshot()
    store.save(snapshot)
    layer = SimingDataLayer(tmp_path / "siming.db", snapshot_store=store)
    try:
        assert layer.load_from_snapshot("actor:1", snapshot.snapshot_id) == snapshot.fact_projections
    finally:
        layer.close()


def test_load_from_snapshot_raises_on_missing_snapshot(tmp_path):
    layer = SimingDataLayer(tmp_path / "siming.db")
    try:
        try:
            layer.load_from_snapshot("actor:1", "missing")
        except ValueError as error:
            assert str(error) == "siming_snapshot_not_found:missing"
        else:
            raise AssertionError("missing snapshot must raise")
    finally:
        layer.close()


def test_load_from_snapshot_raises_on_actor_ref_mismatch(tmp_path):
    store = SimingSnapshotStore()
    store.save(make_snapshot(actor_ref="actor:other"))
    layer = SimingDataLayer(tmp_path / "siming.db", snapshot_store=store)
    try:
        try:
            layer.load_from_snapshot("actor:1", "snapshot:1")
        except ValueError as error:
            assert str(error) == "siming_snapshot_actor_mismatch"
        else:
            raise AssertionError("actor mismatch must raise")
    finally:
        layer.close()


def test_catch_up_from_snapshot_combines_snapshot_and_delta(tmp_path):
    query = FakeOwnerFactQuery([make_projection(3, value=0.8)])
    store = SimingSnapshotStore()
    store.save(make_snapshot())
    layer = SimingDataLayer(tmp_path / "siming.db", snapshot_store=store, owner_fact_query=query)
    try:
        assert layer.catch_up_from_snapshot("actor:1", "snapshot:1", 3) == {
            FactType.DAILY_RHYTHM_FATIGUE_STATE.value: {"fatigue": 0.8}
        }
        assert query.calls[0][2] == 3
    finally:
        layer.close()


def test_catch_up_raises_when_snapshot_ahead_of_target(tmp_path):
    store = SimingSnapshotStore()
    store.save(make_snapshot(revision=4))
    layer = SimingDataLayer(tmp_path / "siming.db", snapshot_store=store)
    try:
        try:
            layer.catch_up_from_snapshot("actor:1", "snapshot:1", 3)
        except ValueError as error:
            assert str(error) == "siming_snapshot_ahead_of_target"
        else:
            raise AssertionError("snapshot ahead of target must raise")
    finally:
        layer.close()


def test_catch_up_no_delta_when_snapshot_at_target(tmp_path):
    query = FakeOwnerFactQuery([])
    store = SimingSnapshotStore()
    store.save(make_snapshot(revision=3))
    layer = SimingDataLayer(tmp_path / "siming.db", snapshot_store=store, owner_fact_query=query)
    try:
        assert layer.catch_up_from_snapshot("actor:1", "snapshot:1", 3) == make_snapshot().fact_projections
        assert query.calls == []
    finally:
        layer.close()


def test_replay_rejects_missing_owner_fact_query(tmp_path):
    layer = SimingDataLayer(tmp_path / "siming.db")
    try:
        try:
            layer.replay_from_events("actor:1", 1, 2)
        except ValueError as error:
            assert str(error) == "siming_owner_fact_query_required"
        else:
            raise AssertionError("missing event query must raise")
    finally:
        layer.close()


def test_replay_only_includes_projections_in_requested_range(tmp_path):
    query = FakeOwnerFactQuery([make_projection(1, value=0.2), make_projection(3, value=0.8)])
    layer = SimingDataLayer(tmp_path / "siming.db", owner_fact_query=query)
    try:
        assert layer.replay_from_events("actor:1", 2, 3) == {
            FactType.DAILY_RHYTHM_FATIGUE_STATE.value: {"fatigue": 0.8}
        }
    finally:
        layer.close()


def test_snapshot_store_lists_and_deletes_by_snapshot_id():
    store = SimingSnapshotStore()
    first = make_snapshot()
    second = make_snapshot(snapshot_id="snapshot:2", actor_ref="actor:2")
    store.save(first)
    store.save(second)
    assert store.list_by_actor("actor:1") == [first]
    store.delete(first.snapshot_id)
    assert store.get(first.snapshot_id) is None
    assert store.list_by_actor("actor:2") == [second]
