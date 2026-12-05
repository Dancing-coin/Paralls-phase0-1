from enum import Enum


class TargetType(str, Enum):
    actor = "actor"
    environment = "environment"
    visual_object = "visual_object"
    presentation_object = "presentation_object"


class TargetRegistry:
    def __init__(self) -> None:
        self._targets: dict[str, TargetType] = {}

    def register(self, target_ref: str, target_type: TargetType) -> None:
        self._targets[target_ref] = target_type

    def unregister(self, target_ref: str) -> None:
        self._targets.pop(target_ref, None)

    def exists(self, target_ref: str) -> bool:
        return target_ref in self._targets

    def get_type(self, target_ref: str) -> TargetType | None:
        return self._targets.get(target_ref)

    def get_zone_id(self, target_ref: str) -> str | None:
        # shortcut: zone 查询未接入，TargetRegistry 支持 zoned 后升级
        return None

    def list_by_type(self, target_type: TargetType) -> list[str]:
        return [
            target_ref
            for target_ref, registered_type in self._targets.items()
            if registered_type == target_type
        ]
