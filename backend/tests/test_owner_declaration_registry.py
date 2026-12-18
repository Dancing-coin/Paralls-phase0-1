from dataclasses import FrozenInstanceError, replace
from pathlib import Path
import shutil

import pytest

from app.gameplay import fact_type_registry
from app.gameplay import rule_pack_validator
from app.gameplay.fact_type_registry import RegistrationRejected
from app.gameplay.m6_5_siege_runtime import (
    FACILITY_PACK,
    FACILITY_V1_0_1_PACK,
    FACILITY_V1_0_2_PACK,
    M6_5_PACK,
    M6_5_RESOLVER_HANDLERS,
    MORALE_OWNER_DOMAINS,
)
from app.gameplay.rule_pack_validator import load_pack
from app.gameplay.credential_reference_chain import load_credential_pack


def test_credential_pack_activates_registered_ownership_native_subdomain():
    pack_dir = Path(__file__).resolve().parents[2] / "packs/credential_reference"
    pack = load_credential_pack(pack_dir)

    assert hasattr(fact_type_registry, "OwnerNativeSubdomain")
    assert hasattr(fact_type_registry, "REGISTERED_OWNER_NATIVE_SUBDOMAINS")
    declaration = pack.registry.owner_native_subdomains[("Ownership", "credential_reference")]
    assert declaration.owner_id == "Ownership"
    assert declaration.domain == "credential_reference"
    assert declaration.resolvers == ("credential_command@1",)
    assert declaration.writes == ("fact:credential:*:link",)
    assert pack.registry.models["credential_command@1"].owner_ref == "Ownership"


@pytest.mark.parametrize(
    ("rewrite", "expected_code"),
    [
        ("resolver_ref", "owner_native_subdomain_resolver_missing"),
        ("resolver_owner", "owner_native_subdomain_resolver_owner_mismatch"),
    ],
)
def test_credential_native_subdomain_rejects_unregistered_resolver_contract(
    tmp_path, rewrite, expected_code
):
    source = Path(__file__).resolve().parents[2] / "packs/credential_reference"
    pack_dir = tmp_path / "credential_reference"
    shutil.copytree(source, pack_dir)
    model_path = pack_dir / "models/credential_command.yaml"
    model = model_path.read_text(encoding="utf-8")
    if rewrite == "resolver_ref":
        model = model.replace('"credential_command@1":', '"renamed_command@1":', 1)
    else:
        model = model.replace('owner_ref: "Ownership"', 'owner_ref: "Credential"')
    model_path.write_text(model, encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_credential_pack(pack_dir)

    assert expected_code in {violation.code for violation in error.value.violations}


def test_credential_native_subdomain_rejects_resolver_output_outside_registered_write_set(monkeypatch):
    key = ("Ownership", "credential_reference")
    declaration = fact_type_registry.REGISTERED_OWNER_NATIVE_SUBDOMAINS[key]
    narrowed = replace(declaration, writes=("fact:credential:issued:link",))
    registrations = {key: narrowed}
    monkeypatch.setattr(fact_type_registry, "REGISTERED_OWNER_NATIVE_SUBDOMAINS", registrations)
    monkeypatch.setattr(rule_pack_validator, "REGISTERED_OWNER_NATIVE_SUBDOMAINS", registrations)
    pack_dir = Path(__file__).resolve().parents[2] / "packs/credential_reference"

    with pytest.raises(RegistrationRejected) as error:
        load_credential_pack(pack_dir)

    assert "owner_native_subdomain_resolver_write_mismatch" in {
        violation.code for violation in error.value.violations
    }




def test_facility_impact_activates_production_native_subdomain():
    pack = load_pack(
        M6_5_PACK,
        handlers=M6_5_RESOLVER_HANDLERS,
        parent_packs={
            ("county_siege_facility", "1.0.1"): FACILITY_V1_0_1_PACK,
            ("county_siege_facility", "1.0.2"): FACILITY_V1_0_2_PACK,
        },
        owner_domains={**MORALE_OWNER_DOMAINS, "Production": "facility_impact"},
        command_fact_outputs={
            "morale.refold": {"fact:unit:garrison-east:morale"},
            "presence.reevaluate": {"place:gate-03:passability"},
        },
    )

    declaration = pack.registry.owner_native_subdomains[("Production", "facility_impact")]
    assert declaration.resolvers == ("facility_gate_impact@1",)
    assert declaration.writes == ("fact:facility:gate-03:*",)
    assert pack.registry.models["facility_gate_impact@1"].owner_ref == "Production"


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
        parent_packs={
            ("county_siege_facility", "1.0.1"): FACILITY_V1_0_1_PACK,
            ("county_siege_facility", "1.0.2"): FACILITY_V1_0_2_PACK,
        },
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


def test_information_owner_declaration_records_approved_resolvers_and_invariants():
    declaration = fact_type_registry.REGISTERED_OWNER_DECLARATIONS["Information"]

    assert declaration.kind == "native"
    assert declaration.domain == "information"
    assert declaration.writes == (
        "fact:information:siege:report",
        "fact:information:siege:report_knowledge",
        "fact:information:*:dataset_status",
    )
    assert declaration.invariants == (
        "information.report_source_pinned@1",
        "information.knowledge_after_delivery@1",
        "information.dataset_lifecycle@1",
    )
    assert declaration.commands == (
        "information.publish_siege_report",
        "information.update_knowledge",
        "information.register_dataset",
        "information.correct_dataset",
        "information.revoke_dataset",
    )
    assert declaration.resolvers == (
        "information_report_publication@1",
        "information_knowledge_update@1",
        "information_dataset_lifecycle@1",
    )


def test_information_v2_pack_composes_reference_data_owner_closure():
    packs_dir = Path(__file__).resolve().parents[2] / "packs"
    information_pack = load_pack(
        packs_dir / "county_siege_information_2_0_0",
        handlers=M6_5_RESOLVER_HANDLERS,
        parent_packs={
            ("reference_data", "1.0.0"): packs_dir / "reference_data",
        },
        owner_domains={"Information": "information"},
        command_fact_outputs={
            "information.update_knowledge": {"fact:information:siege:report_knowledge"},
        },
    )

    declaration = information_pack.registry.owner_declarations["Information"]
    assert set(information_pack.command_catalog) >= set(declaration.commands)
    assert set(information_pack.registry.facts) >= {
        "fact:information:siege:report",
        "fact:information:siege:report_knowledge",
        "fact:information:*:dataset_status",
    }
    assert set(information_pack.registry.models) >= set(declaration.resolvers)
    result = information_pack.registry.evaluate("information_dataset_lifecycle@1", {
        "operation": "dataset_corrected",
        "current_status": "revoked",
        "has_idempotency_record": False,
    })
    assert result == {"error_code": "reference_dataset_correction_unavailable"}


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
