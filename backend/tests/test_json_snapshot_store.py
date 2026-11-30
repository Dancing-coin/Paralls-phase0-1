from app.models.siming_snapshot import SimingSnapshot
from app.services.json_snapshot_store import JsonSnapshotStore


def make_snapshot(snapshot_id: str, actor_ref: str = "actor:a") -> SimingSnapshot:
    return SimingSnapshot(
        snapshot_id=snapshot_id,
        actor_ref=actor_ref,
        revision=3,
        world_ts=120,
        fact_projections={"health": 80},
        created_at=121,
    )


def test_save_and_get_snapshot(tmp_path):
    store = JsonSnapshotStore(tmp_path)
    snapshot = make_snapshot("snapshot:1")

    store.save(snapshot)

    assert store.get("snapshot:1") == snapshot


def test_get_nonexistent_returns_none(tmp_path):
    assert JsonSnapshotStore(tmp_path).get("missing") is None


def test_list_by_actor_filters_correctly(tmp_path):
    store = JsonSnapshotStore(tmp_path)
    store.save(make_snapshot("snapshot:1", "actor:a"))
    store.save(make_snapshot("snapshot:2", "actor:b"))

    assert [snapshot.snapshot_id for snapshot in store.list_by_actor("actor:a")] == [
        "snapshot:1"
    ]


def test_delete_removes_file(tmp_path):
    store = JsonSnapshotStore(tmp_path)
    store.save(make_snapshot("snapshot:1"))

    store.delete("snapshot:1")

    assert store.get("snapshot:1") is None


def test_corrupted_file_skipped_in_list(tmp_path):
    store = JsonSnapshotStore(tmp_path)
    store.save(make_snapshot("snapshot:1"))
    (tmp_path / "broken.json").write_text("{broken", encoding="utf-8")

    assert [snapshot.snapshot_id for snapshot in store.list_by_actor("actor:a")] == [
        "snapshot:1"
    ]
