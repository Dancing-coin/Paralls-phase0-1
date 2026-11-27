import pytest

from app.contracts.owner_registry import OWNER_REGISTRY
from app.gameplay.construction_production_runtime import ConstructionProductionAuthority
from app.gameplay.econ1_economy_runtime import EconomyAuthority
from app.gameplay.organization_government_runtime import GovernmentAuthority, OrganizationAuthority
from app.gameplay.survival_runtime import SurvivalAuthority


def test_owner_principals_resolve_from_owner_registry():
    assert ConstructionProductionAuthority._PRINCIPAL == OWNER_REGISTRY.get("construction_production").principal_ref
    assert EconomyAuthority._PRINCIPAL == OWNER_REGISTRY.get("economy").principal_ref
    assert GovernmentAuthority._PRINCIPAL == OWNER_REGISTRY.get("government").principal_ref
    assert OrganizationAuthority._PRINCIPAL == OWNER_REGISTRY.get("organization").principal_ref
    assert SurvivalAuthority._PRINCIPAL == OWNER_REGISTRY.get("survival").principal_ref


def test_owner_registry_rejects_undeclared_owner():
    with pytest.raises(ValueError, match="owner_declaration_unknown:future_owner"):
        OWNER_REGISTRY.get("future_owner")


def test_all_fact_types_have_owner_in_registry():
    from app.models.fact_type import FACT_TYPE_TO_OWNER, FactType

    for fact_type in FactType:
        owner_id = FACT_TYPE_TO_OWNER[fact_type]
        assert OWNER_REGISTRY.get(owner_id).owner_ref == owner_id


def test_core_gameplay_fact_types_match_published_events():
    from app.models.fact_type import FACT_TYPE_TO_OWNER, FactType

    assert FactType.BODY_INJURY_APPLIED.value == "gameplay.body.injury_applied"
    assert FactType.LIFESTATE_STATUS.value == "gameplay.character.life_state_changed"
    assert FactType.SURVIVAL_NEED_TICK.value == "gameplay.survival.need_tick"
    assert FACT_TYPE_TO_OWNER[FactType.BODY_INJURY_APPLIED] == "body"
    assert FACT_TYPE_TO_OWNER[FactType.LIFESTATE_STATUS] == "lifestate"
    assert FACT_TYPE_TO_OWNER[FactType.SURVIVAL_NEED_TICK] == "survival"


def test_registered_owners_without_fact_type_are_explicit():
    from app.models.fact_type import FACT_TYPE_TO_OWNER

    owners_without_fact_type = set(OWNER_REGISTRY._declarations) - set(FACT_TYPE_TO_OWNER.values())
    assert owners_without_fact_type == {
        # 这些领域通过事件模式注册 FactTypeRef，未进入 FactType 枚举映射。
        "construction_production", "ecology", "economy", "government", "inventory",
        "organization", "ownership", "presence", "resource_scene",
        # 角色激活与存活期限使用各自的运行时权限声明。
        "activation_survival_expiry", "profile_activation",
        # 这些注册名用于权限或运行时装配，当前没有同名事实类型映射。
        # 领域事件可能以其他域名注册，例如生命状态事件归入 character。
        "ability", "action_consequence", "action_window", "adventure_basic_mirror",
        "bakery_reference", "civilization_capability", "contract", "credential",
        "debt", "ecology_platform", "econ1_economy", "economy_platform", "economy_runtime",
        "equipment", "frost_farm", "gift", "government_treasury", "inventory_platform",
        "land_right", "life_state", "modifier", "organization_government",
        "organization_government_social_platform", "patch", "reference_data", "resource_body",
        "soul", "soul_effect", "soul_fact",
    }
