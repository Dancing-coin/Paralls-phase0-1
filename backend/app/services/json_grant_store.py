from pathlib import Path
from urllib.parse import quote

from pydantic import ValidationError

from app.models.gameplay_grant import GameplayGrantInstance


DEFAULT_GRANT_PATH = Path("backend/data/grants")


class JsonGrantStore:
    def __init__(self, storage_path: Path = DEFAULT_GRANT_PATH) -> None:
        self._path = Path(storage_path)
        self._path.mkdir(parents=True, exist_ok=True)

    def save(self, grant: GameplayGrantInstance) -> None:
        self._file_path(grant.grant_id).write_text(
            grant.model_dump_json(indent=2), encoding="utf-8"
        )

    def get(self, grant_id: str) -> GameplayGrantInstance | None:
        file_path = self._file_path(grant_id)
        if not file_path.exists():
            return None
        return GameplayGrantInstance.model_validate_json(
            file_path.read_text(encoding="utf-8")
        )

    def list_by_holder(self, holder_ref: str) -> list[GameplayGrantInstance]:
        return [grant for grant in self.list_all() if grant.holder_ref == holder_ref]

    def list_all(self) -> list[GameplayGrantInstance]:
        grants = []
        for file_path in sorted(self._path.glob("*.json")):
            try:
                grants.append(
                    GameplayGrantInstance.model_validate_json(
                        file_path.read_text(encoding="utf-8")
                    )
                )
            except (OSError, ValueError, ValidationError):
                continue
        return grants

    def delete(self, grant_id: str) -> None:
        self._file_path(grant_id).unlink(missing_ok=True)

    def _file_path(self, grant_id: str) -> Path:
        if not grant_id or grant_id in {".", ".."}:
            raise ValueError("grant_id_invalid")
        safe_id = grant_id.replace(":", "_")
        return self._path / f"{quote(safe_id, safe='-_.')}.json"


__all__ = ["JsonGrantStore"]
