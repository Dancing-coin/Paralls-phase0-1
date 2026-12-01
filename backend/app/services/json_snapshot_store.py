from pathlib import Path
from urllib.parse import quote

from pydantic import ValidationError

from app.models.siming_snapshot import SimingSnapshot


DEFAULT_SNAPSHOT_PATH = Path("backend/data/snapshots")


class JsonSnapshotStore:
    def __init__(self, storage_path: Path = DEFAULT_SNAPSHOT_PATH) -> None:
        self._path = Path(storage_path)
        self._path.mkdir(parents=True, exist_ok=True)

    def save(self, snapshot: SimingSnapshot) -> None:
        self._file_path(snapshot.snapshot_id).write_text(
            snapshot.model_dump_json(indent=2), encoding="utf-8"
        )

    def get(self, snapshot_id: str) -> SimingSnapshot | None:
        file_path = self._file_path(snapshot_id)
        if not file_path.exists():
            return None
        return SimingSnapshot.model_validate_json(file_path.read_text(encoding="utf-8"))

    def list_by_actor(self, actor_ref: str) -> list[SimingSnapshot]:
        snapshots = []
        for file_path in sorted(self._path.glob("*.json")):
            try:
                snapshot = SimingSnapshot.model_validate_json(
                    file_path.read_text(encoding="utf-8")
                )
            except (OSError, ValueError, ValidationError):
                continue
            if snapshot.actor_ref == actor_ref:
                snapshots.append(snapshot)
        return snapshots

    def delete(self, snapshot_id: str) -> None:
        self._file_path(snapshot_id).unlink(missing_ok=True)

    def count(self) -> int:
        return sum(path.is_file() for path in self._path.glob("*.json"))

    def _file_path(self, snapshot_id: str) -> Path:
        if not snapshot_id or snapshot_id in {".", ".."}:
            raise ValueError("snapshot_id_invalid")
        return self._path / f"{quote(snapshot_id, safe='-_.')}.json"


__all__ = ["JsonSnapshotStore"]
