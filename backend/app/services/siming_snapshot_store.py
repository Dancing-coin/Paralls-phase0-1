from app.models.siming_snapshot import SimingSnapshot


class SimingSnapshotStore:
    """进程内 Siming 投影快照存储。"""

    def __init__(self) -> None:
        self._snapshots: dict[str, SimingSnapshot] = {}

    def save(self, snapshot: SimingSnapshot) -> None:
        self._snapshots[snapshot.snapshot_id] = snapshot.model_copy(deep=True)

    def get(self, snapshot_id: str) -> SimingSnapshot | None:
        snapshot = self._snapshots.get(snapshot_id)
        return snapshot.model_copy(deep=True) if snapshot is not None else None

    def list_by_actor(self, actor_ref: str) -> list[SimingSnapshot]:
        return [
            snapshot.model_copy(deep=True)
            for snapshot in self._snapshots.values()
            if snapshot.actor_ref == actor_ref
        ]

    def delete(self, snapshot_id: str) -> None:
        self._snapshots.pop(snapshot_id, None)


__all__ = ["SimingSnapshotStore"]
