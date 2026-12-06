import logging
import math

from app.models.runtime_rule_schema import (
    RuleValueType,
    RuntimeRuleInstance,
    RuntimeRuleSchema,
)
from app.services.json_policy_store import JsonPolicyStore


logger = logging.getLogger(__name__)


class PolicyGate:
    def __init__(self, *, policy_store: JsonPolicyStore | None = None) -> None:
        self._schemas: dict[str, RuntimeRuleSchema] = {}
        self._history: dict[str, list[RuntimeRuleInstance]] = {}
        self._policy_store = policy_store
        if policy_store is not None:
            self._history.update(
                (rule_key, policy_store.load_instances(rule_key))
                for rule_key in policy_store.list_all_rule_keys()
            )

    def register_schema(self, schema: RuntimeRuleSchema) -> None:
        if schema.rule_key in self._schemas:
            logger.warning("policy_gate.schema_already_registered rule_key=%s", schema.rule_key)
            return
        if (
            schema.min_value is not None
            and schema.max_value is not None
            and schema.min_value > schema.max_value
        ):
            raise ValueError("schema_bounds_invalid")
        self._validate_value(schema, schema.default_value)
        self._schemas[schema.rule_key] = schema.model_copy(deep=True)
        self._history.setdefault(schema.rule_key, [])

    def set_rule(
        self,
        rule_key: str,
        value: object,
        effective_from: int,
        set_by: str,
        set_at: int,
        effective_until: int | None = None,
        reason: str | None = None,
    ) -> RuntimeRuleInstance:
        schema = self._schemas.get(rule_key)
        if schema is None:
            raise ValueError("schema_not_registered")
        if effective_until is not None and effective_until <= effective_from:
            raise ValueError("effective_window_invalid")
        self._validate_value(schema, value)
        instance = RuntimeRuleInstance(
            rule_key=rule_key,
            value=value,
            version=schema.version,
            effective_from=effective_from,
            effective_until=effective_until,
            set_by=set_by,
            set_at=set_at,
            reason=reason,
        )
        history = self._history[rule_key]
        history.append(instance)
        history.sort(key=lambda item: item.effective_from)
        if self._policy_store is not None:
            self._policy_store.save_instance(instance)
        return instance

    def get_rule(self, rule_key: str, at_world_ts: int) -> object:
        schema = self._schemas.get(rule_key)
        if schema is None:
            raise ValueError("schema_not_registered")
        for instance in reversed(self._history[rule_key]):
            if (
                instance.effective_from <= at_world_ts
                and (
                    instance.effective_until is None
                    or at_world_ts < instance.effective_until
                )
            ):
                return instance.value
        return schema.default_value

    def list_rule_history(self, rule_key: str) -> list[RuntimeRuleInstance]:
        if rule_key not in self._schemas:
            raise ValueError("schema_not_registered")
        return list(self._history[rule_key])

    @staticmethod
    def _validate_value(schema: RuntimeRuleSchema, value: object) -> None:
        expected_type = {
            RuleValueType.int: int,
            RuleValueType.float: float,
            RuleValueType.bool: bool,
            RuleValueType.string: str,
        }.get(schema.value_type)
        if expected_type is not None and type(value) is not expected_type:
            raise ValueError("value_type_mismatch")
        if schema.value_type == RuleValueType.enum and (
            schema.allowed_values is None or value not in schema.allowed_values
        ):
            raise ValueError("value_not_allowed")
        if schema.value_type in {RuleValueType.int, RuleValueType.float}:
            if type(value) is float and not math.isfinite(value):
                raise ValueError("value_out_of_bounds")
            if schema.min_value is not None and value < schema.min_value:
                raise ValueError("below_min")
            if schema.max_value is not None and value > schema.max_value:
                raise ValueError("above_max")
