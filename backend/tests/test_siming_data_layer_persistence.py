from app.models.siming_snapshot import SimingSnapshot
from app.services.json_snapshot_store import JsonSnapshotStore
from app.services.siming_data_layer import SimingDataLayer
from app.services.siming_snapshot_store import SimingSnapshotStore


def make_snapshot():
    return SimingSnapshot(
        snapshot_id="snapshot:restart:1", actor_ref="actor:1", revision=4,
        world_ts=40, fact_projections={"mind.test": {"value": 1}},
        snapshot_metadata={}, created_at=400,
    )


def test_load_from_json_snapshot_store(tmp_path):
    store = JsonSnapshotStore(tmp_path / "snapshots")
    snapshot = make_snapshot()
    store.save(snapshot)
    layer = SimingDataLayer(tmp_path / "siming.db", snapshot_store=store)
    try:
        assert layer.load_from_snapshot("actor:1", snapshot.snapshot_id) == snapshot.fact_projections
    finally:
        layer.close()


def test_catch_up_from_json_snapshot(tmp_path):
    store = JsonSnapshotStore(tmp_path / "snapshots")
    snapshot = make_snapshot()
    store.save(snapshot)
    layer = SimingDataLayer(tmp_path / "siming.db", snapshot_store=store)
    try:
        assert layer.catch_up_from_snapshot("actor:1", snapshot.snapshot_id, 4) == snapshot.fact_projections
    finally:
        layer.close()


def test_backward_compatible_without_injection(tmp_path):
    layer = SimingDataLayer(tmp_path / "siming.db")
    try:
        assert isinstance(layer._snapshot_store, SimingSnapshotStore)
    finally:
        layer.close()


def test_snapshot_survives_restart(tmp_path):
    store_path = tmp_path / "snapshots"
    snapshot = make_snapshot()
    first_store = JsonSnapshotStore(store_path)
    first_store.save(snapshot)
    first_layer = SimingDataLayer(tmp_path / "first.db", snapshot_store=first_store)
    first_layer.close()

    restarted = SimingDataLayer(
        tmp_path / "second.db", snapshot_store=JsonSnapshotStore(store_path)
    )
    try:
        assert restarted.load_from_snapshot("actor:1", snapshot.snapshot_id) == snapshot.fact_projections
    finally:
        restarted.close()
