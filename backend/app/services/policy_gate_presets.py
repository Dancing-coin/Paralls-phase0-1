from app.models.runtime_rule_schema import RuleValueType, RuntimeRuleSchema
from app.services.policy_gate import PolicyGate


def register_core_schemas(gate: PolicyGate) -> None:
    schemas = (
        RuntimeRuleSchema(
            rule_key="body.health_regen_rate",
            value_type=RuleValueType.float,
            default_value=0.5,
            min_value=0.0,
            max_value=100.0,
            description="Health regeneration rate",
            unit="hp/tick",
        ),
        RuntimeRuleSchema(
            rule_key="combat.damage_multiplier",
            value_type=RuleValueType.float,
            default_value=1.0,
            min_value=0.1,
            max_value=10.0,
            description="Combat damage multiplier",
            unit="x",
        ),
        RuntimeRuleSchema(
            rule_key="loot.drop_chance",
            value_type=RuleValueType.float,
            default_value=0.3,
            min_value=0.0,
            max_value=1.0,
            description="Item drop probability",
            unit="%",
        ),
        RuntimeRuleSchema(
            rule_key="combat.friendly_fire_enabled",
            value_type=RuleValueType.bool,
            default_value=False,
            description="Whether friendly fire is enabled",
        ),
        RuntimeRuleSchema(
            rule_key="game.difficulty",
            value_type=RuleValueType.enum,
            default_value="normal",
            allowed_values=["easy", "normal", "hard", "nightmare"],
            description="Game difficulty",
        ),
    )
    for schema in schemas:
        gate.register_schema(schema)
