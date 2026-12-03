from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote

from pydantic import ValidationError

from app.models.grant_audit_log import GrantAuditLog


DEFAULT_GRANT_AUDIT_PATH = Path(__file__).resolve().parents[2] / "data" / "audit"


class GrantAuditLogger:
    def __init__(self, storage_path: Path | str = DEFAULT_GRANT_AUDIT_PATH) -> None:
        self._path = Path(storage_path)
        self._path.mkdir(parents=True, exist_ok=True)

    def record(self, entry: GrantAuditLog) -> None:
        destination = self._file_path(entry.audit_id)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self._path, delete=False) as file:
            temporary = Path(file.name)
            file.write(entry.model_dump_json(indent=2))
        try:
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)

    def list_by_actor(self, actor_ref: str) -> list[GrantAuditLog]:
        return [entry for entry in self._entries() if entry.actor_ref == actor_ref]

    def list_by_grant_id(self, grant_id: str) -> list[GrantAuditLog]:
        return [entry for entry in self._entries()
                if entry.grant_id == grant_id or entry.related_grant_id == grant_id]

    def list_by_time_range(self, start_ts: int, end_ts: int) -> list[GrantAuditLog]:
        if start_ts > end_ts:
            raise ValueError("audit_time_range_invalid")
        return [entry for entry in self._entries() if start_ts <= entry.timestamp <= end_ts]

    def _entries(self) -> list[GrantAuditLog]:
        entries = []
        for path in self._path.glob("*.json"):
            try:
                entries.append(GrantAuditLog.model_validate_json(path.read_text(encoding="utf-8")))
            except (OSError, ValueError, ValidationError):
                continue
        return sorted(entries, key=lambda entry: (entry.timestamp, entry.audit_id))

    def _file_path(self, audit_id: str) -> Path:
        if not audit_id or audit_id in {".", ".."}:
            raise ValueError("audit_id_invalid")
        return self._path / f"{quote(audit_id, safe='-_.')}.json"


__all__ = ["GrantAuditLogger"]
