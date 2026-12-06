import hashlib
from pathlib import Path
from urllib.parse import quote, unquote

from pydantic import ValidationError

from app.models.runtime_rule_schema import RuntimeRuleInstance


DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[2] / "data" / "policies"


class JsonPolicyStore:
    def __init__(self, storage_path: Path | str = DEFAULT_POLICY_PATH) -> None:
        self._path = Path(storage_path)
        self._path.mkdir(parents=True, exist_ok=True)

    def save_instance(self, instance: RuntimeRuleInstance) -> None:
        rule_dir = self._path / self._escape_key(instance.rule_key)
        rule_dir.mkdir(parents=True, exist_ok=True)
        payload = instance.model_dump_json(indent=2)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        (rule_dir / f"{instance.set_at}-{digest}.json").write_text(payload, encoding="utf-8")

    def load_instances(self, rule_key: str) -> list[RuntimeRuleInstance]:
        rule_dir = self._path / self._escape_key(rule_key)
        if not rule_dir.exists():
            return []
        instances = []
        for file_path in sorted(rule_dir.glob("*.json")):
            try:
                instances.append(RuntimeRuleInstance.model_validate_json(file_path.read_text(encoding="utf-8")))
            except (OSError, ValueError, ValidationError):
                continue
        return sorted(instances, key=lambda item: item.effective_from)

    def list_all_rule_keys(self) -> list[str]:
        return sorted(self._unescape_key(path.name) for path in self._path.iterdir() if path.is_dir())

    @staticmethod
    def _escape_key(rule_key: str) -> str:
        return f"k-{quote(rule_key, safe='')}"

    @staticmethod
    def _unescape_key(escaped: str) -> str:
        return unquote(escaped.removeprefix("k-"))
