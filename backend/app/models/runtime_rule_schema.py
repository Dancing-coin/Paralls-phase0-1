from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict


class RuleValueType(str, Enum):
    int = "int"
    float = "float"
    bool = "bool"
    string = "string"
    enum = "enum"


class RuntimeRuleSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_key: str
    value_type: RuleValueType
    default_value: Any
    min_value: float | None = None
    max_value: float | None = None
    allowed_values: list[Any] | None = None
    description: str
    unit: str | None = None
    version: str = "1.0.0"


class RuntimeRuleInstance(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_key: str
    value: Any
    version: str = "1.0.0"
    effective_from: int
    effective_until: int | None = None
    set_by: str
    set_at: int
    reason: str | None = None
