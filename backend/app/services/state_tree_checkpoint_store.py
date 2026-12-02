from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote

from app.models.state_tree_checkpoint import StateTreeCheckpoint


DEFAULT_CHECKPOINT_PATH = Path(__file__).resolve().parents[2] / "data" / "checkpoints"


class StateTreeCheckpointStore:
    def __init__(self, storage_path: Path | str = DEFAULT_CHECKPOINT_PATH) -> None:
        self._path = Path(storage_path)
        self._path.mkdir(parents=True, exist_ok=True)

    def save(self, checkpoint: StateTreeCheckpoint) -> None:
        destination = self._file_path(checkpoint.checkpoint_id)
        payload = checkpoint.model_dump_json(indent=2)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self._path, delete=False) as file:
            temporary = Path(file.name)
            file.write(payload)
        try:
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)

    def get(self, checkpoint_id: str) -> StateTreeCheckpoint | None:
        try:
            payload = self._file_path(checkpoint_id).read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        return StateTreeCheckpoint.model_validate_json(payload)

    def list_all(self) -> list[StateTreeCheckpoint]:
        checkpoints = []
        for path in self._path.glob("*.json"):
            try:
                checkpoints.append(StateTreeCheckpoint.model_validate_json(path.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                continue
        return sorted(checkpoints, key=lambda cp: (cp.world_ts, cp.created_at, cp.checkpoint_id))

    def list_by_actor(self, actor_ref: str, scene_id: str | None = None) -> list[StateTreeCheckpoint]:
        return [cp for cp in self.list_all() if cp.actor_ref == actor_ref
                and (scene_id is None or cp.scene_id == scene_id)]

    def get_latest(self, actor_ref: str, scene_id: str) -> StateTreeCheckpoint | None:
        checkpoints = self.list_by_actor(actor_ref, scene_id)
        return checkpoints[-1] if checkpoints else None

    def delete(self, checkpoint_id: str) -> None:
        self._file_path(checkpoint_id).unlink(missing_ok=True)

    def _file_path(self, checkpoint_id: str) -> Path:
        if not checkpoint_id or checkpoint_id in {".", ".."}:
            raise ValueError("checkpoint_id_invalid")
        return self._path / f"{quote(checkpoint_id, safe='-_.')}.json"
