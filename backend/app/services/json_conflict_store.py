from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class ConflictRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conflict_type: str
    actor_ref: str
    world_ts: int
    source: str
    recorded_at: float = Field(default=0.0)


DEFAULT_CONFLICT_PATH = Path("backend/data/conflicts")


class JsonConflictStore:
    def __init__(self, storage_path: Path | str = DEFAULT_CONFLICT_PATH) -> None:
        self._path = Path(storage_path)
        self._path.mkdir(parents=True, exist_ok=True)

    def save(self, event: dict) -> None:
        import time

        record = ConflictRecord(
            conflict_type=event["conflict_type"],
            actor_ref=event["actor_ref"],
            world_ts=event["world_ts"],
            source=event.get("source", "unknown"),
            recorded_at=time.time(),
        )
        filename = (
            f"{record.world_ts}-{quote(record.actor_ref, safe='-_.')}"
            f"-{quote(record.conflict_type, safe='-_.')}-{uuid4().hex}.json"
        )
        (self._path / filename).write_text(record.model_dump_json(indent=2), encoding="utf-8")

    def list_all(self) -> list[ConflictRecord]:
        records = []
        for file_path in sorted(self._path.glob("*.json")):
            try:
                records.append(
                    ConflictRecord.model_validate_json(file_path.read_text(encoding="utf-8"))
                )
            except (OSError, ValueError, ValidationError):
                continue
        return records

    def list_by_actor(self, actor_ref: str) -> list[ConflictRecord]:
        return [record for record in self.list_all() if record.actor_ref == actor_ref]
