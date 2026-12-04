from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from app.gameplay import fact_type_registry
from app.gameplay.fact_type_registry import RegistrationRejected
from app.gameplay.m6_5_siege_runtime import (
    FACILITY_PACK,
    FACILITY_V1_0_1_PACK,
    M6_5_PACK,
    M6_5_RESOLVER_HANDLERS,
    MORALE_OWNER_DOMAINS,
)
from app.gameplay.rule_pack_validator import load_pack


def _compile_declarations(declarations, owners, command_catalog=None, facts=None):
    facts = facts or {}
    return fact_type_registry.FactTypeRegistry.compile(
        facts=facts,
        models={},
        machines={},
        owners=owners,
        resolve_order={"before": [], "unrelated": list(facts)},
        handlers={},
        owner_declarations=declarations,
        active_owner_ids=owners,
        command_catalog=command_catalog or {},
    )


def test_morale_native_owner_declaration_compiles_with_its_package():
    pack = load_pack(
        M6_5_PACK,
        handlers=M6_5_RESOLVER_HANDLERS,
        parent_packs={("county_siege_facility", "1.0.1"): FACILITY_V1_0_1_PACK},
        owner_domains=MORALE_OWNER_DOMAINS,
        command_fact_outputs={
            "morale.refold": {"fact:unit:garrison-east:morale"},
            "presence.reevaluate": {"fact:place:gate-03:passability"},
        },
    )

    assert hasattr(pack.registry, "owner_declarations")
    declaration = pack.registry.owner_declarations["Morale"]

    assert declaration.kind == "native"
    assert declaration.domain == "morale"
    assert declaration.writes == ("fact:unit:*:morale",)
    assert declaration.commands == ("morale.refold",)
    assert declaration.resolvers == ("morale_refold@1",)
    assert declaration.reads == (
        "fact:organization:*:roster",
        "fact:character:*:lifestate",
    )
    assert declaration.default_scope == "garrison"
    assert declaration.host == "paralls"
    with pytest.raises(TypeError):
        pack.registry.owner_declarations["Morale"] = declaration
    with pytest.raises(FrozenInstanceError):
        declaration.host = "ue"


@pytest.mark.parametrize(
    ("changes", "expected_code"),
    [
        ({"kind": "unknown"}, "owner_kind_invalid"),
        ({"resolvers": ()}, "owner_native_resolver_missing"),
        ({"kind": "stewarded"}, "owner_stewarded_resolver_invalid"),
        ({"writes": ("fact:unit:garrison-*:morale",)}, "owner_fact_pattern_invalid"),
        ({"invariants": ()}, "owner_no_invariants"),
        ({"writes": ["fact:unit:*:morale"]}, "owner_declaration_field_invalid"),
    ],
)
def test_owner_declaration_rejects_invalid_classification_or_patterns(changes, expected_code):
    assert hasattr(fact_type_registry, "OwnerDeclaration")
    assert hasattr(fact_type_registry, "REGISTERED_OWNER_DECLARATIONS")
    declaration = replace(fact_type_registry.REGISTERED_OWNER_DECLARATIONS["Morale"], **changes)

    with pytest.raises(RegistrationRejected) as error:
        _compile_declarations({"Morale": declaration}, ("Morale",))

    assert expected_code in {violation.code for violation in error.value.violations}


def test_owner_declaration_rejects_write_patterns_that_overlap_its_denies():
    morale = fact_type_registry.REGISTERED_OWNER_DECLARATIONS["Morale"]
    declaration = replace(morale, writes=("fact:organization:*:roster",))

    with pytest.raises(RegistrationRejected) as error:
        _compile_declarations({"Morale": declaration}, ("Morale",))

    assert "owner_writes_denied" in {violation.code for violation in error.value.violations}


def test_owner_declaration_rejects_overlapping_registered_write_patterns():
    assert hasattr(fact_type_registry, "REGISTERED_OWNER_DECLARATIONS")
    morale = fact_type_registry.REGISTERED_OWNER_DECLARATIONS["Morale"]
    presence = replace(
        morale,
        owner_id="Presence",
        domain="presence",
        writes=morale.writes,
        resolvers=("presence_assessment@1",),
    )

    with pytest.raises(RegistrationRejected) as error:
        _compile_declarations(
        {"Morale": morale, "Presence": presence},
            ("Morale", "Presence"),
        )

    assert "owner_overlaps_owner" in {violation.code for violation in error.value.violations}


def test_owner_declaration_requires_each_owned_command_to_be_declared():
    declaration = fact_type_registry.REGISTERED_OWNER_DECLARATIONS["Morale"]

    with pytest.raises(RegistrationRejected) as error:
        _compile_declarations(
            {"Morale": declaration},
            ("Morale",),
            command_catalog={"morale.audit": {"handled_by": "Morale"}},
        )

    assert "owner_command_undeclared" in {violation.code for violation in error.value.violations}


def test_owner_declaration_rejects_command_assigned_to_another_owner():
    declaration = fact_type_registry.REGISTERED_OWNER_DECLARATIONS["Morale"]

    with pytest.raises(RegistrationRejected) as error:
        _compile_declarations(
            {"Morale": declaration},
            ("Morale", "Presence"),
            command_catalog={"morale.refold": {"handled_by": "Presence"}},
        )

    assert "owner_command_owner_mismatch" in {violation.code for violation in error.value.violations}


def test_owner_declaration_rejects_declared_command_missing_from_active_package():
    declaration = fact_type_registry.REGISTERED_OWNER_DECLARATIONS["Morale"]

    with pytest.raises(RegistrationRejected) as error:
        _compile_declarations({"Morale": declaration}, ("Morale",))

    assert "owner_command_missing" in {violation.code for violation in error.value.violations}


def test_owner_declaration_rejects_a_write_set_that_misses_its_fact_type():
    morale = fact_type_registry.REGISTERED_OWNER_DECLARATIONS["Morale"]
    declaration = replace(morale, writes=("fact:unit:*:discipline",))

    with pytest.raises(RegistrationRejected) as error:
        _compile_declarations(
            {"Morale": declaration},
            ("Morale",),
            facts={
                "fact:unit:garrison-east:morale": {
                    "owner_ref": "Morale",
                    "primitive": "holdings",
                    "identity": "entity_ref",
                    "visibility": {"class": "public"},
                },
            },
        )

    codes = {violation.code for violation in error.value.violations}
    assert "owner_fact_write_missing" in codes


def test_owner_declaration_cannot_cover_another_owners_fact_type():
    morale = fact_type_registry.REGISTERED_OWNER_DECLARATIONS["Morale"]
    declaration = replace(morale, writes=("fact:character:*:*",))

    with pytest.raises(RegistrationRejected) as error:
        _compile_declarations(
            {"Morale": declaration},
            ("Morale", "LifeState"),
            facts={
                "fact:character:soldier-07:lifestate": {
                    "owner_ref": "LifeState",
                    "primitive": "machine",
                    "identity": "entity_ref",
                    "visibility": {"class": "public"},
                },
            },
        )

    assert "owner_fact_owner_mismatch" in {violation.code for violation in error.value.violations}


def test_existing_package_without_owner_declaration_remains_loadable():
    pack_dir = Path(__file__).resolve().parents[2] / "packs/credential_reference"
    pack = load_pack(
        pack_dir,
        handlers={"credential_command@1": lambda inputs, params: True},
    )

    assert hasattr(pack.registry, "owner_declarations")
    assert pack.pack_id == "credential_reference"
    assert "Credential" not in pack.registry.owner_declarations
