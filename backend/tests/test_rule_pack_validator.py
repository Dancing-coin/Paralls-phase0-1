from pathlib import Path
import shutil
from textwrap import dedent

import pytest

from app.gameplay.fact_type_registry import REGISTERED_OWNER_IDS, RegistrationRejected
from app.gameplay.fact_type_registry import REGISTERED_FACT_TYPE_PRIMITIVES
from app.gameplay.rule_pack_validator import load_pack

PACK = Path(__file__).resolve().parents[2] / "packs/credential_reference"


def declared_kind_condition(inputs, params):
    return inputs["command@1"]["credential_kind"] in params["credential_kinds"]


HANDLERS = {"credential_command@1": declared_kind_condition}
FACILITY_PACK = Path(__file__).resolve().parents[2] / "packs/county_siege_facility"


@pytest.mark.parametrize(("original", "replacement"), [
    pytest.param('states: ["secured", "damaged", "broken"]', 'states: []', id="empty-states"),
    pytest.param('states: ["secured", "damaged", "broken"]', 'states: ["", "damaged", "broken"]', id="empty-state-name"),
    pytest.param('states: ["secured", "damaged", "broken"]', 'states: ["secured", "secured", "broken"]', id="duplicate-state"),
    pytest.param('terminal_states: ["broken"]', 'terminal_states: ["missing"]', id="unknown-terminal"),
    pytest.param('terminal_states: ["broken"]', 'terminal_states: ["broken", "broken"]', id="duplicate-terminal"),
    pytest.param('transitions:\n    - ["secured", "damaged"]', 'transitions:\n    - ["missing", "damaged"]', id="unknown-transition-source"),
    pytest.param('transitions:\n    - ["secured", "damaged"]', 'transitions:\n    - ["secured", "missing"]', id="unknown-transition-target"),
    pytest.param(
        '    - ["damaged", "broken"]',
        '    - ["damaged", "broken"]\n    - ["damaged", "broken"]',
        id="duplicate-transition",
    ),
])
def test_pack_rejects_machine_definition_with_inconsistent_state_graph(tmp_path, original, replacement):
    destination = shutil.copytree(FACILITY_PACK, tmp_path / "invalid-machine-definition")
    machine_def_path = destination / "machine_defs/gate_latch.yaml"
    machine_def = machine_def_path.read_text(encoding="utf-8")
    assert original in machine_def
    machine_def_path.write_text(machine_def.replace(original, replacement, 1), encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    matching = [violation for violation in error.value.violations
                if violation.code == "machine_definition_invalid"]
    assert [violation.target for violation in matching] == ["machine_def/gate_latch@1"]


@pytest.mark.parametrize(("original", "replacement"), [
    pytest.param(
        'transitions:\n    - ["secured", "damaged"]\n    - ["secured", "broken"]\n    - ["damaged", "broken"]',
        "transitions: []",
        id="empty-transition-table",
    ),
    pytest.param(
        '    - ["damaged", "broken"]',
        '    - ["damaged", "broken"]\n    - ["damaged", "damaged"]',
        id="self-transition",
    ),
])
def test_pack_preserves_valid_machine_transition_tables(tmp_path, original, replacement):
    destination = shutil.copytree(FACILITY_PACK, tmp_path / "valid-machine-definition")
    machine_def_path = destination / "machine_defs/gate_latch.yaml"
    machine_def = machine_def_path.read_text(encoding="utf-8")
    assert original in machine_def
    machine_def_path.write_text(machine_def.replace(original, replacement, 1), encoding="utf-8")

    loaded = load_pack(destination, handlers={})

    assert loaded.registry.machines["machine_def/gate_latch@1"]["states"] == (
        "secured", "damaged", "broken",
    )


def test_pack_accepts_explicit_machine_terminal_reentry(tmp_path):
    destination = shutil.copytree(FACILITY_PACK, tmp_path / "reentrant-machine-definition")
    machine_def_path = destination / "machine_defs/gate_latch.yaml"
    machine_def = machine_def_path.read_text(encoding="utf-8")
    machine_def = machine_def.replace(
        'terminal_states: ["broken"]',
        'terminal_states: ["broken"]\n  reentrant_terminal_states: ["broken"]',
        1,
    )
    machine_def = machine_def.replace(
        '    - ["damaged", "broken"]',
        '    - ["damaged", "broken"]\n    - ["broken", "secured"]',
        1,
    )
    machine_def_path.write_text(machine_def, encoding="utf-8")

    loaded = load_pack(destination, handlers={})

    assert loaded.registry.machines["machine_def/gate_latch@1"]["reentrant_terminal_states"] == ("broken",)


def test_pack_rejects_reentry_state_not_declared_terminal(tmp_path):
    destination = shutil.copytree(FACILITY_PACK, tmp_path / "invalid-reentrant-machine-definition")
    machine_def_path = destination / "machine_defs/gate_latch.yaml"
    machine_def = machine_def_path.read_text(encoding="utf-8")
    machine_def = machine_def.replace(
        'terminal_states: ["broken"]',
        'terminal_states: ["broken"]\n  reentrant_terminal_states: ["secured"]',
        1,
    )
    machine_def_path.write_text(machine_def, encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    assert any(
        violation.code == "machine_definition_invalid"
        and violation.target == "machine_def/gate_latch@1"
        for violation in error.value.violations
    )


def test_pack_rejects_terminal_exit_without_reentry_declaration(tmp_path):
    destination = shutil.copytree(FACILITY_PACK, tmp_path / "terminal-exit-without-reentry")
    machine_def_path = destination / "machine_defs/gate_latch.yaml"
    machine_def = machine_def_path.read_text(encoding="utf-8")
    machine_def = machine_def.replace(
        '    - ["damaged", "broken"]',
        '    - ["damaged", "broken"]\n    - ["broken", "secured"]',
        1,
    )
    machine_def_path.write_text(machine_def, encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    assert any(
        violation.code == "machine_definition_invalid"
        and violation.target == "machine_def/gate_latch@1"
        for violation in error.value.violations
    )


def test_registered_owner_ids_match_v2_short_names_and_legacy_credential():
    assert len(REGISTERED_OWNER_IDS) == 23
    assert "Credential" in REGISTERED_OWNER_IDS
    assert "Combat" not in REGISTERED_OWNER_IDS
    assert "Economy / Market" not in REGISTERED_OWNER_IDS


def test_fact_type_primitive_registry_has_exactly_six_code_registered_values():
    assert REGISTERED_FACT_TYPE_PRIMITIVES == {
        "pool", "machine", "holdings", "bond", "process", "place",
    }


def test_pack_load_is_repeatable_and_evaluates_registered_code():
    first = load_pack(PACK, handlers=HANDLERS)
    assert first.content_hash == load_pack(PACK, handlers=HANDLERS).content_hash
    assert first.registry.evaluate("credential_command@1", {"command@1": {"credential_kind": "deed"}})
    assert not first.registry.evaluate("credential_command@1", {"command@1": {"credential_kind": "unknown"}})
    assert first.legacy_rule["condition_revision"] == 1
    assert first.registry.facts["fact:credential:*:link"].resolution_order == 10


def test_pack_rejects_singleton_identity_with_non_global_scope(tmp_path):
    destination = shutil.copytree(PACK, tmp_path / "identity-scope-pack")
    fact_type_path = destination / "fact_types/credential_link.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    fact_type_path.write_text(fact_type.replace('identity: "entity_ref"', 'identity: "singleton"', 1), encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    matching = [violation for violation in error.value.violations
                if violation.code == "facttype_identity_scope_mismatch"]
    assert [violation.target for violation in matching] == ["fact:credential:*:link"]


def test_pack_rejects_entity_identity_with_global_scope(tmp_path):
    destination = shutil.copytree(PACK, tmp_path / "global-entity-scope-pack")
    fact_type_path = destination / "fact_types/credential_link.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    fact_type_path.write_text(fact_type.replace('"fact:credential:*:link"', '"fact:credential:global:link"', 1), encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    matching = [violation for violation in error.value.violations
                if violation.code == "facttype_identity_scope_mismatch"]
    assert [violation.target for violation in matching] == ["fact:credential:global:link"]


def test_pack_accepts_singleton_identity_with_global_scope(tmp_path):
    destination = shutil.copytree(PACK, tmp_path / "singleton-global-scope-pack")
    for path in destination.rglob("*.yaml"):
        contents = path.read_text(encoding="utf-8")
        contents = contents.replace("fact:credential:*:link", "fact:credential:global:link")
        contents = contents.replace('identity: "entity_ref"', 'identity: "singleton"')
        path.write_text(contents, encoding="utf-8")

    loaded = load_pack(destination, handlers=HANDLERS)

    assert loaded.registry.facts["fact:credential:global:link"].fact_type_id == "fact:credential:global:link"


@pytest.mark.parametrize(("identity_line", "replacement", "code"), [
    pytest.param('  identity: "entity_ref"\n', "", "facttype_identity_missing", id="missing"),
    pytest.param('  identity: "entity_ref"\n', '  identity: "unsupported"\n',
                 "facttype_identity_invalid", id="unknown"),
])
def test_pack_rejects_missing_or_unknown_fact_type_identity(tmp_path, identity_line, replacement, code):
    destination = shutil.copytree(PACK, tmp_path / "invalid-identity-pack")
    fact_type_path = destination / "fact_types/credential_link.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    assert identity_line in fact_type
    fact_type_path.write_text(fact_type.replace(identity_line, replacement, 1), encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    matching = [violation for violation in error.value.violations if violation.code == code]
    assert [violation.target for violation in matching] == ["fact:credential:*:link"]


@pytest.mark.parametrize("identity", ["collection_ref", "region_ref"])
def test_pack_accepts_non_singleton_fact_type_identities(tmp_path, identity):
    destination = shutil.copytree(PACK, tmp_path / f"{identity}-pack")
    fact_type_path = destination / "fact_types/credential_link.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    fact_type_path.write_text(fact_type.replace('identity: "entity_ref"', f'identity: "{identity}"', 1), encoding="utf-8")

    loaded = load_pack(destination, handlers=HANDLERS)

    assert loaded.registry.facts["fact:credential:*:link"].fact_type_id == "fact:credential:*:link"


def test_credential_fact_is_owned_by_ownership_without_writing_title_facts():
    loaded = load_pack(PACK, handlers=HANDLERS)

    fact = loaded.registry.facts["fact:credential:*:link"]
    model = loaded.registry.models["credential_command@1"]

    assert fact.owner_ref == "Ownership"
    assert model.owner_ref == "Ownership"
    assert model.writes_fact_types == ("fact:credential:*:link",)


def test_compiled_fact_retains_registered_event_schema_reference():
    loaded = load_pack(PACK, handlers=HANDLERS)

    assert loaded.registry.facts["fact:credential:*:link"].event_schema_ref == "credential_link_legacy_v1"


def test_compiled_fact_retains_declared_identity():
    loaded = load_pack(PACK, handlers=HANDLERS)

    assert loaded.registry.facts["fact:credential:*:link"].identity == "entity_ref"


def test_compiled_registry_indexes_facts_by_event_schema_reference():
    loaded = load_pack(PACK, handlers=HANDLERS)

    indexed = loaded.registry.facts_by_event_schema_ref["credential_link_legacy_v1"]

    assert tuple(fact.fact_type_id for fact in indexed) == ("fact:credential:*:link",)


def test_compiled_registry_resolves_event_type_to_all_exact_fact_type_candidates():
    loaded = load_pack(FACILITY_PACK, handlers={})

    candidates = loaded.registry.fact_types_for_event("gameplay.pool.adjusted", 1)

    assert tuple(fact.fact_type_id for fact in candidates) == (
        "fact:facility:gate-03:durability",
        "fact:facility:gate-03:integrity",
        "fact:facility:gate-03:latch-durability",
    )
    assert loaded.registry.fact_types_for_event("gameplay.pool.adjusted", 2) == ()


@pytest.mark.parametrize(
    ("case", "expected_delta", "expected_code"),
    [
        ("integer", "-20", None),
        ("fraction", "-20.5", None),
        ("mixed-scale", "-20", "pack_pool_scale_invalid"),
        ("delta-precision", "-20.5", "pack_pool_scale_invalid"),
        ("inherited-mixed-scale", "-20", "pack_pool_scale_invalid"),
    ],
)
def test_gate_impact_calculation_preserves_declared_pool_scale(tmp_path, case, expected_delta, expected_code):
    parent = shutil.copytree(FACILITY_PACK.parent / "county_siege_facility_1_0_1", tmp_path / "parent")
    profile = parent / "facility_gate_profiles/gate_03.yaml"
    profile.write_text(
        profile.read_text(encoding="utf-8").replace('"-20"', f'"{expected_delta}"'),
        encoding="utf-8",
    )
    if case == "fraction":
        for path in (parent / "pool_defs").glob("*.yaml"):
            path.write_text(path.read_text(encoding="utf-8").replace("decimals: 0", "decimals: 1"), encoding="utf-8")
    if case == "mixed-scale":
        path = parent / "pool_defs/gate_leaf_durability.yaml"
        path.write_text(path.read_text(encoding="utf-8").replace("decimals: 0", "decimals: 1"), encoding="utf-8")
    destination = parent
    parents = {}
    if case == "inherited-mixed-scale":
        destination = shutil.copytree(FACILITY_PACK.parent / "county_siege_facility_1_0_2", tmp_path / "child")
        manifest = destination / "pack.yaml"
        manifest.write_text(
            manifest.read_text(encoding="utf-8").replace("contents:\n", 'contents:\n  pool_defs: ["gate_leaf_durability"]\n'),
            encoding="utf-8",
        )
        (destination / "pool_defs").mkdir()
        path = destination / "pool_defs/gate_leaf_durability.yaml"
        path.write_text(
            (parent / "pool_defs/gate_leaf_durability.yaml").read_text(encoding="utf-8").replace("decimals: 0", "decimals: 1"),
            encoding="utf-8",
        )
        parents = {("county_siege_facility", "1.0.1"): parent}

    if expected_code is not None:
        with pytest.raises(RegistrationRejected, match=expected_code):
            load_pack(destination, handlers={}, parent_packs=parents)
    else:
        loaded = load_pack(destination, handlers={}, parent_packs=parents)
        assert loaded.facility_gate_profiles["gate-03"]["impact_deltas"] == {
            "impact_kind:battering-ram@1": expected_delta,
        }


def test_pack_loads_facility_gate_impact_content_separately_from_impact_routing(tmp_path):
    destination = shutil.copytree(FACILITY_PACK, tmp_path / "facility-gate-content")
    manifest_path = destination / "pack.yaml"
    manifest = manifest_path.read_text(encoding="utf-8")
    manifest_path.write_text(
        manifest.replace(
            '  pool_defs: ["gate_leaf_durability", "gate_latch_durability", "gate_integrity"]\n',
            '  pool_defs: ["gate_leaf_durability", "gate_latch_durability", "gate_integrity"]\n'
            '  facility_gate_profiles: ["gate_03"]\n',
            1,
        ),
        encoding="utf-8",
    )
    profile_path = destination / "facility_gate_profiles" / "gate_03.yaml"
    profile_path.parent.mkdir()
    profile_path.write_text(
        '"gate-03":\n'
        '  integrity_fact_type: "fact:facility:gate-03:integrity"\n'
        '  durability_fact_type: "fact:facility:gate-03:durability"\n'
        '  latch_durability_fact_type: "fact:facility:gate-03:latch-durability"\n'
        '  impact_deltas:\n'
        '    "impact_kind:battering-ram@1": "-20"\n',
        encoding="utf-8",
    )

    loaded = load_pack(destination, handlers={})

    assert loaded.facility_gate_profiles["gate-03"]["impact_deltas"] == {
        "impact_kind:battering-ram@1": "-20",
    }


@pytest.mark.parametrize(
    ("profile_change", "expected_code"),
    [
        (lambda profile: profile.replace(
            'fact:facility:gate-03:integrity', 'fact:facility:gate-04:integrity'
        ),
         "facility_gate_pool_reference_invalid"),
        (lambda profile: profile.replace('"-20"', '"0"'), "facility_gate_impact_invalid"),
        pytest.param(
            lambda profile: profile.replace('"-20"', '"-2e1"'),
            "facility_gate_impact_invalid",
            id="scientific-notation",
        ),
        pytest.param(
            lambda profile: profile.replace('"-20"', '"-2_0"'),
            "facility_gate_impact_invalid",
            id="digit-separator",
        ),
        pytest.param(
            lambda profile: profile.replace('"-20"', '" -20 "'),
            "facility_gate_impact_invalid",
            id="padded-delta",
        ),
        (lambda profile: profile.replace('impact_deltas:', 'unexpected: true\n  impact_deltas:'),
         "facility_gate_profile_invalid"),
    ],
)
def test_pack_rejects_invalid_facility_gate_content(tmp_path, profile_change, expected_code):
    destination = shutil.copytree(FACILITY_PACK, tmp_path / "invalid-facility-gate-content")
    manifest_path = destination / "pack.yaml"
    manifest = manifest_path.read_text(encoding="utf-8")
    manifest_path.write_text(
        manifest.replace(
            '  pool_defs: ["gate_leaf_durability", "gate_latch_durability", "gate_integrity"]\n',
            '  pool_defs: ["gate_leaf_durability", "gate_latch_durability", "gate_integrity"]\n'
            '  facility_gate_profiles: ["gate_03"]\n',
            1,
        ),
        encoding="utf-8",
    )
    profile_path = destination / "facility_gate_profiles" / "gate_03.yaml"
    profile_path.parent.mkdir()
    profile = (
        '"gate-03":\n'
        '  integrity_fact_type: "fact:facility:gate-03:integrity"\n'
        '  durability_fact_type: "fact:facility:gate-03:durability"\n'
        '  latch_durability_fact_type: "fact:facility:gate-03:latch-durability"\n'
        '  impact_deltas:\n'
        '    "impact_kind:battering-ram@1": "-20"\n'
    )
    profile_path.write_text(profile_change(profile), encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    assert expected_code in {violation.code for violation in error.value.violations}


def test_compiled_registry_resolves_legacy_credential_schema_alias():
    loaded = load_pack(PACK, handlers=HANDLERS)

    candidates = loaded.registry.fact_types_for_event("gameplay.credential.issued", 1)

    assert tuple(fact.fact_type_id for fact in candidates) == ("fact:credential:*:link",)


def test_compiled_registry_resolves_event_instance_from_fact_type_stream():
    loaded = load_pack(FACILITY_PACK, handlers={})

    resolved = loaded.registry.resolve_event_fact_type(
        event_type="gameplay.pool.adjusted",
        schema_version=1,
        stream_id="fact:facility:gate-03:integrity",
        payload={"fact_type": "fact:facility:gate-03:integrity"},
    )

    assert resolved.fact_type.fact_type_id == "fact:facility:gate-03:integrity"
    assert resolved.fact_type_ref == "fact:facility:gate-03:integrity"


def test_compiled_registry_resolves_template_fact_type_scope_from_stream():
    loaded = load_pack(PACK, handlers=HANDLERS)

    resolved = loaded.registry.resolve_event_fact_type(
        event_type="gameplay.credential.issued",
        schema_version=1,
        stream_id="fact:credential:credential-17:link",
        payload={},
    )

    assert resolved.fact_type.fact_type_id == "fact:credential:*:link"
    assert resolved.fact_type_ref == "fact:credential:credential-17:link"


def test_compiled_registry_rejects_fact_type_payload_conflicting_with_stream():
    loaded = load_pack(FACILITY_PACK, handlers={})

    resolved = loaded.registry.resolve_event_fact_type(
        event_type="gameplay.pool.adjusted",
        schema_version=1,
        stream_id="fact:facility:gate-03:integrity",
        payload={"fact_type": "fact:facility:gate-03:durability"},
    )

    assert resolved is None


def test_compiled_registry_rejects_null_fact_type_payload():
    loaded = load_pack(FACILITY_PACK, handlers={})

    resolved = loaded.registry.resolve_event_fact_type(
        event_type="gameplay.pool.adjusted",
        schema_version=1,
        stream_id="fact:facility:gate-03:integrity",
        payload={"fact_type": None},
    )

    assert resolved is None


def test_compiled_registry_does_not_infer_fact_type_from_legacy_domain_stream():
    loaded = load_pack(FACILITY_PACK, handlers={})

    resolved = loaded.registry.resolve_event_fact_type(
        event_type="gameplay.pool.adjusted",
        schema_version=1,
        stream_id="gameplay:facility:gate-03",
        payload={"fact_type": "fact:facility:gate-03:integrity"},
    )

    assert resolved is None


def test_facility_gate_pack_registers_pool_and_machine_fact_types():
    loaded = load_pack(FACILITY_PACK, handlers={})

    assert loaded.registry.facts["fact:facility:gate-03:durability"].primitive == "pool"
    assert loaded.registry.facts["fact:facility:gate-03:latch-durability"].primitive == "pool"
    assert loaded.registry.facts["fact:facility:gate-03:integrity"].primitive == "pool"
    assert loaded.registry.facts["fact:facility:gate-03:latch"].primitive == "machine"
    assert loaded.pool_defs["fact:facility:gate-03:integrity"]["initial"] == "100"


def test_pack_rejects_fact_type_with_unregistered_event_schema_ref(tmp_path):
    destination = shutil.copytree(PACK, tmp_path / "unknown-event-schema-pack")
    fact_type_path = destination / "fact_types/credential_link.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    fact_type_path.write_text(
        fact_type.replace('event_schema_ref: "credential_link_legacy_v1"',
                          'event_schema_ref: "unregistered_schema@v9"', 1),
        encoding="utf-8",
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    matching = [violation for violation in error.value.violations
                if violation.code == "facttype_schema_unknown"]
    assert len(matching) == 1
    assert matching[0].target == "fact:credential:*:link"


def test_pack_rejects_distribution_fact_without_refold_model(tmp_path):
    destination = shutil.copytree(FACILITY_PACK, tmp_path / "facility-pack")
    fact_type_path = destination / "fact_types/gate_integrity.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    fact_type_path.write_text(
        fact_type.replace('primitive: "pool"\n', 'primitive: "pool"\n  aggregation: "distribution"\n', 1),
        encoding="utf-8",
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    matching = [violation for violation in error.value.violations
                if violation.code == "facttype_refold_missing"]
    assert len(matching) == 1
    assert matching[0].target == "fact:facility:gate-03:integrity"


@pytest.mark.parametrize("fact_type_id", ["fact:credential:link", "fact:credential::link"])
def test_pack_rejects_fact_type_without_scope_using_scope_diagnostic(tmp_path, fact_type_id):
    destination = shutil.copytree(PACK, tmp_path / "scope-pack")
    fact_type_path = destination / "fact_types/credential_link.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    fact_type_path.write_text(
        fact_type.replace("fact:credential:*:link", fact_type_id, 1),
        encoding="utf-8",
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    matching = [violation for violation in error.value.violations
                if violation.code == "facttype_scope_missing"]
    assert [violation.target for violation in matching] == [fact_type_id]


@pytest.mark.parametrize("fact_type_id", [
    "fact:cred-ential:*:link",
    "fact:c:*:link",
    "fact:credential:*:l",
    "fact:credential:*:Link",
    "fact:credential:*:link!",
    f"fact:credential:{'x' * 108}:link",
])
def test_pack_rejects_fact_type_with_invalid_domain_or_name(tmp_path, fact_type_id):
    destination = shutil.copytree(PACK, tmp_path / "invalid-name-pack")
    fact_type_path = destination / "fact_types/credential_link.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    fact_type_path.write_text(
        fact_type.replace("fact:credential:*:link", fact_type_id, 1),
        encoding="utf-8",
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    matching = [violation for violation in error.value.violations
                if violation.code == "facttype_naming_invalid"]
    assert [violation.target for violation in matching] == [fact_type_id]


def test_pack_rejects_process_kind_on_non_process_fact_type(tmp_path):
    destination = shutil.copytree(FACILITY_PACK, tmp_path / "process-kind-pack")
    fact_type_path = destination / "fact_types/gate_latch.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    fact_type_path.write_text(
        fact_type.replace('  primitive: "machine"\n',
                          '  primitive: "machine"\n  process_kind: "temporal"\n', 1),
        encoding="utf-8",
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    matching = [violation for violation in error.value.violations
                if violation.code == "facttype_process_kind_invalid"]
    assert [violation.target for violation in matching] == ["fact:facility:gate-03:latch"]


def _temporal_effect_pack(tmp_path):
    destination = shutil.copytree(FACILITY_PACK, tmp_path / "temporal-effect-pack")
    manifest_path = destination / "pack.yaml"
    manifest = manifest_path.read_text(encoding="utf-8")
    manifest = manifest.replace(
        '  fact_types: ["gate_leaf_durability", "gate_latch_durability", "gate_latch", "gate_integrity"]\n',
        '  fact_types: ["gate_leaf_durability", "gate_latch_durability", "gate_latch", "gate_integrity", "bleeding_process"]\n',
    )
    manifest = manifest.replace(
        'contents:\n', 'contents:\n  temporal_effects: ["bleeding"]\n', 1,
    )
    manifest = manifest.replace(
        '  unrelated: []\n',
        '  unrelated: ["fact:production:world:bleeding_process"]\n',
    )
    manifest_path.write_text(manifest, encoding="utf-8")
    process_path = destination / "fact_types/bleeding_process.yaml"
    process_path.write_text(
        '"fact:production:world:bleeding_process":\n'
        '  primitive: "process"\n'
        '  process_kind: "temporal"\n'
        '  identity: "entity_ref"\n'
        '  owner_ref: "Production"\n'
        '  event_schema_ref: "gameplay.pool@1"\n'
        '  visibility:\n'
        '    class: "private"\n'
        '    learnable_by: ["role:production_authority"]\n'
        '    channel: "direct"\n'
        '    persistence: "permanent"\n'
        '  cadence: "event"\n'
        '  host: "paralls"\n'
        '  unknown_policy: "reject"\n',
        encoding="utf-8",
    )
    effect_path = destination / "temporal_effects/bleeding.yaml"
    effect_path.parent.mkdir()
    effect_path.write_text(
        '"bleeding":\n'
        '  process_fact_type_ref: "fact:production:world:bleeding_process"\n'
        '  pool_fact_type_ref: "fact:facility:gate-03:integrity"\n'
        '  tick_policy_ref: "tick:daily@1"\n'
        '  exit_condition_ref: "condition:bleeding_stopped@1"\n',
        encoding="utf-8",
    )
    return destination


def test_pack_loads_temporal_effect_declarations_and_resolves_fact_types(tmp_path):
    loaded = load_pack(_temporal_effect_pack(tmp_path), handlers={})

    assert loaded.temporal_effects["bleeding"]["process_fact_type_ref"] == (
        "fact:production:world:bleeding_process"
    )


def test_pack_rejects_temporal_effect_that_references_non_temporal_process(tmp_path):
    destination = _temporal_effect_pack(tmp_path)
    effect_path = destination / "temporal_effects/bleeding.yaml"
    effect = effect_path.read_text(encoding="utf-8")
    effect_path.write_text(
        effect.replace("fact:production:world:bleeding_process", "fact:facility:gate-03:latch"),
        encoding="utf-8",
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    assert "temporal_effect_process_facttype_invalid" in {
        violation.code for violation in error.value.violations
    }


def test_pack_rejects_malformed_temporal_effect_declaration(tmp_path):
    destination = _temporal_effect_pack(tmp_path)
    effect_path = destination / "temporal_effects/bleeding.yaml"
    effect = effect_path.read_text(encoding="utf-8")
    effect_path.write_text(
        effect.replace('tick_policy_ref: "tick:daily@1"', 'tick_policy_ref: ""'),
        encoding="utf-8",
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    assert "temporal_effect_reference_invalid" in {
        violation.code for violation in error.value.violations
    }


@pytest.mark.parametrize(("part", "cadence", "host", "error_code"), [
    pytest.param("integrity", '"step"', '"paralls"', "facttype_step_on_remote_host", id="step-paralls"),
    pytest.param("integrity", '"step"', '"population"', "facttype_step_on_remote_host", id="step-population"),
    pytest.param("integrity", '"step"', '"ue"', None, id="step-ue"),
    pytest.param("integrity", '"step"', '"either"', None, id="step-either"),
    pytest.param("latch", '"step"', '"ue"', "facttype_cadence_primitive_invalid", id="step-machine"),
    pytest.param("latch", '"window"', '"paralls"', None, id="window-machine"),
    pytest.param("integrity", '["event"]', '"paralls"', "facttype_cadence_invalid", id="invalid-cadence"),
    pytest.param("integrity", '"event"', '"remote"', "facttype_host_invalid", id="invalid-host"),
])
def test_fact_type_validates_declared_cadence_and_host(tmp_path, part, cadence, host, error_code):
    pack = shutil.copytree(FACILITY_PACK, tmp_path / "facility")
    path = pack / f"fact_types/gate_{part}.yaml"
    source = path.read_text(encoding="utf-8")
    updated = source.replace('cadence: "event"', f"cadence: {cadence}")
    updated = updated.replace('host: "paralls"', f"host: {host}")
    path.write_text(updated, encoding="utf-8")
    target = f"fact:facility:gate-03:{part}"
    if error_code is None:
        assert target in load_pack(pack, handlers={}).registry.facts
    else:
        with pytest.raises(RegistrationRejected, match=error_code) as error:
            load_pack(pack, handlers={})
        issue, = error.value.violations
        assert (issue.target, issue.file, issue.line) == (target, str(path), 1)


@pytest.mark.parametrize(("policy", "inherited", "accepted"), [
    pytest.param('"reject"', False, True, id="reject"),
    pytest.param('"propose"', False, True, id="propose"),
    pytest.param('"degrade"', True, True, id="degrade-inherited"),
    pytest.param('"zero"', False, False, id="default-zero"),
    pytest.param('0', True, False, id="numeric-inherited"),
    pytest.param('null', False, False, id="null"),
    pytest.param('["reject"]', False, False, id="list"),
])
def test_pack_validates_explicit_facttype_unknown_policy(tmp_path, policy, inherited, accepted):
    pack = shutil.copytree(PACK, tmp_path / "declared")
    path = pack / "fact_types/credential_link.yaml"
    source = path.read_text(encoding="utf-8")
    assert 'unknown_policy: "reject"' in source
    path.write_text(
        source.replace('unknown_policy: "reject"', f"unknown_policy: {policy}"),
        encoding="utf-8",
    )
    directory, parents = _write_overlay(tmp_path, pack) if inherited else (pack, None)
    target = "fact:credential:*:link"

    if accepted:
        assert target in load_pack(directory, handlers=HANDLERS, parent_packs=parents).registry.facts
    else:
        with pytest.raises(RegistrationRejected, match="facttype_unknown_policy_invalid") as error:
            load_pack(directory, handlers=HANDLERS, parent_packs=parents)
        issue, = error.value.violations
        assert (issue.target, Path(issue.file), issue.line) == (target, path, 1)


@pytest.mark.parametrize(("mode", "accepted"), [
    pytest.param('"typo"', False, id="unknown-mode"),
    pytest.param('["sum"]', False, id="list-mode"),
    pytest.param('"sum"', True, id="sum-control"),
])
def test_fact_type_declared_aggregation_mode(tmp_path, mode, accepted):
    pack = shutil.copytree(FACILITY_PACK, tmp_path / "facility")
    path = pack / "fact_types/gate_integrity.yaml"
    source = path.read_text(encoding="utf-8")
    assert source.count('primitive: "pool"\n') == 1
    path.write_text(
        source.replace('primitive: "pool"\n', f'primitive: "pool"\n  aggregation: {mode}\n'),
        encoding="utf-8",
    )
    target = "fact:facility:gate-03:integrity"
    if accepted:
        assert target in load_pack(pack, handlers={}).registry.facts
        return

    with pytest.raises(RegistrationRejected, match="facttype_aggregation_invalid") as result:
        load_pack(pack, handlers={})
    issue, = result.value.violations
    assert (issue.target, issue.file, issue.line) == (target, str(path), 1)

@pytest.mark.parametrize(("field", "value", "primitive"), [
    pytest.param("aggregation", '"sum"', "machine", id="aggregation"),
    pytest.param("refold_model_ref", '"resolver@1"', "machine", id="refold-model"),
    pytest.param("bond_types", '["title"]', "machine", id="bond-types"),
    pytest.param("place_kind", '"location"', "machine", id="place-kind"),
])
def test_pack_rejects_primitive_incompatible_fact_type_fields(
    tmp_path, field, value, primitive,
):
    destination = shutil.copytree(PACK, tmp_path / f"machine-{field}-pack")
    fact_type_path = destination / "fact_types/credential_link.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    fact_type_path.write_text(fact_type.replace(
        '  primitive: "machine"\n', f'  primitive: "{primitive}"\n  {field}: {value}\n', 1,
    ), encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    matching = [violation for violation in error.value.violations
                if violation.code == "facttype_field_primitive_invalid"]
    assert [violation.target for violation in matching] == ["fact:credential:*:link"]


@pytest.mark.parametrize("primitive", ["bond", "place"])
@pytest.mark.parametrize("declaration", ["missing", "wrong-type", "empty", "valid"])
def test_pack_validates_required_facttype_primitive_binding(tmp_path, primitive, declaration):
    from app.gameplay.m6_5_siege_runtime import (
        FACILITY_V1_0_1_PACK,
        FACILITY_V1_0_2_PACK,
        M6_5_OWNER_DOMAINS,
        M6_5_PACK,
        M6_5_RESOLVER_HANDLERS,
        OWNERSHIP_BOND_PACK,
        morale_refold_fact_outputs,
    )

    if primitive == "bond":
        base = OWNERSHIP_BOND_PACK
        fact_file = "fact_types/bonds.yaml"
        field = "bond_types"
        target = "fact:ownership:*:bonds"
        invalid_values = {"wrong-type": '"ownership"', "empty": "[]"}
        options = {"handlers": {}, "owner_domains": {"Ownership": "ownership"}}
    else:
        base = M6_5_PACK
        fact_file = "fact_types/gate_passability.yaml"
        field = "place_kind"
        target = "fact:place:gate-03:passability"
        invalid_values = {"wrong-type": '["passability"]', "empty": '""'}
        options = {
            "handlers": M6_5_RESOLVER_HANDLERS,
            "parent_packs": {
                ("county_siege_facility", "1.0.1"): FACILITY_V1_0_1_PACK,
                ("county_siege_facility", "1.0.2"): FACILITY_V1_0_2_PACK,
            },
            "owner_domains": M6_5_OWNER_DOMAINS,
            "command_fact_outputs": {
                "morale.refold": morale_refold_fact_outputs,
                "presence.reevaluate": {"place:gate-03:passability"},
            },
        }

    destination = shutil.copytree(base, tmp_path / "pack")
    path = destination / fact_file
    source = path.read_text(encoding="utf-8")
    if declaration == "valid":
        assert load_pack(destination, **options).registry.facts[target].primitive == primitive
        return

    original, = (line for line in source.splitlines(keepends=True) if line.startswith(f"  {field}: "))
    replacement = "" if declaration == "missing" else f"  {field}: {invalid_values[declaration]}\n"
    path.write_text(source.replace(original, replacement, 1), encoding="utf-8")
    with pytest.raises(RegistrationRejected, match=f"facttype_{field}_invalid") as rejected:
        load_pack(destination, **options)

    issue, = rejected.value.violations
    assert (issue.target, issue.file, issue.line) == (target, str(path), 1)


def test_pack_rejects_fact_type_without_primitive_using_missing_diagnostic(tmp_path):
    destination = shutil.copytree(PACK, tmp_path / "primitive-pack")
    fact_type_path = destination / "fact_types/credential_link.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    assert '  primitive: "machine"\n' in fact_type
    fact_type_path.write_text(fact_type.replace('  primitive: "machine"\n', "", 1), encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    matching = [violation for violation in error.value.violations
                if violation.code == "primitive_missing"]
    assert [violation.target for violation in matching] == ["fact:credential:*:link"]


@pytest.mark.parametrize("declaration_location", ["manifest", "contents"])
def test_pack_rejects_package_defined_primitives(tmp_path, declaration_location):
    destination = shutil.copytree(PACK, tmp_path / "custom-primitive-pack")
    manifest_path = destination / "pack.yaml"
    manifest = manifest_path.read_text(encoding="utf-8")
    if declaration_location == "manifest":
        manifest = manifest.replace("schema_version: 1\n", "schema_version: 1\nprimitives: [custom]\n", 1)
    else:
        manifest = manifest.replace("contents:\n", "contents:\n  primitives: [custom]\n", 1)
    manifest_path.write_text(manifest, encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    matching = [violation for violation in error.value.violations
                if violation.code == "pack_defines_primitive"]
    assert [violation.target for violation in matching] == ["primitives"]


def test_pack_rejects_unknown_fact_primitive_with_dedicated_diagnostic(tmp_path):
    destination = shutil.copytree(PACK, tmp_path / "unknown-primitive-pack")
    fact_type_path = destination / "fact_types/credential_link.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    fact_type_path.write_text(fact_type.replace('primitive: "machine"', 'primitive: "custom"', 1), encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    matching = [violation for violation in error.value.violations
                if violation.code == "primitive_unknown"]
    assert [violation.target for violation in matching] == ["fact:credential:*:link"]


_POOL_DECLARATION = dedent("""\
    stamina:
      description: "Stamina used during a movement window"
      decimals: 2
      bound_lower: "0"
      bound_upper: 100
      initial: "75.5"
      integration:
        mode: "rate"
        rate_per_tick: "-0.05"
      hysteresis:
        - state: "exhausted"
          enter_below: "20"
          exit_above: "30"
    """)


def _pack_with_pool(tmp_path, declaration):
    destination = shutil.copytree(PACK, tmp_path / "pool-pack")
    manifest = destination / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            'contents:\n', 'contents:\n  pool_defs: ["stamina"]\n'
        ),
        encoding="utf-8",
    )
    pool_defs = destination / "pool_defs"
    pool_defs.mkdir()
    (pool_defs / "stamina.yaml").write_text(declaration, encoding="utf-8")
    return destination


def test_pack_loads_immutable_pool_definitions(tmp_path):
    destination = _pack_with_pool(tmp_path, _POOL_DECLARATION)
    loaded = load_pack(destination, handlers=HANDLERS)
    assert loaded.content_hash == load_pack(destination, handlers=HANDLERS).content_hash
    stamina = loaded.pool_defs["stamina"]
    assert stamina["decimals"] == 2
    assert stamina["integration"]["rate_per_tick"] == "-0.05"
    assert stamina["hysteresis"][0]["state"] == "exhausted"
    with pytest.raises(TypeError):
        stamina["initial"] = "0"
    assert not load_pack(PACK, handlers=HANDLERS).pool_defs


@pytest.mark.parametrize(("old", "new", "code"), [
    ("  decimals: 2\n", "", "pack_pool_scale_invalid"),
    ("decimals: 2", "decimals: true", "pack_pool_scale_invalid"),
    ('initial: "75.5"', 'initial: "75.501"', "pack_pool_scale_invalid"),
    ('initial: "75.5"', 'initial: "7e1"', "pack_pool_number_invalid"),
    ('initial: "75.5"', 'initial: "101"', "pool_initial_out_of_bounds"),
    ('bound_lower: "0"', 'bound_lower: "110"', "pool_bounds_invalid"),
    ('mode: "rate"', 'mode: "none"', "pack_pool_integration_invalid"),
    ('exit_above: "30"', 'exit_above: "20"', "pool_threshold_invalid"),
])
def test_pack_rejects_invalid_pool_definition(tmp_path, old, new, code):
    destination = _pack_with_pool(tmp_path, _POOL_DECLARATION.replace(old, new))
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    matching = [violation for violation in error.value.violations if violation.code == code]
    assert [(v.target, Path(v.file).name, v.line) for v in matching] == [("stamina", "stamina.yaml", 1)]


_ENTITY_TYPE_DECLARATION = dedent("""\
    deed:
      slots:
        - fact_type_pattern: "fact:credential:*:link"
    """)


def _pack_with_entity_type(tmp_path, declaration):
    destination = shutil.copytree(PACK, tmp_path / "entity-pack")
    manifest = destination / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            'contents:\n', 'contents:\n  entity_types: ["deed"]\n'
        ),
        encoding="utf-8",
    )
    entity_types = destination / "entity_types"
    entity_types.mkdir()
    (entity_types / "deed.yaml").write_text(declaration, encoding="utf-8")
    return destination


def test_pack_loads_entity_type_slots_from_registered_facts(tmp_path):
    destination = _pack_with_entity_type(tmp_path, _ENTITY_TYPE_DECLARATION)
    loaded = load_pack(destination, handlers=HANDLERS)
    (slot,) = loaded.entity_types["deed"]["slots"]
    assert slot["fact_type_pattern"] in loaded.registry.facts
    with pytest.raises(TypeError):
        slot["fact_type_pattern"] = "fact:credential:*:missing"

    declaration = destination / "entity_types" / "deed.yaml"
    declaration.write_text(_ENTITY_TYPE_DECLARATION.replace("deed:", "record:"), encoding="utf-8")
    reloaded = load_pack(destination, handlers=HANDLERS)
    assert "record" in reloaded.entity_types
    assert loaded.content_hash != reloaded.content_hash
    assert not load_pack(PACK, handlers=HANDLERS).entity_types


@pytest.mark.parametrize(("declaration", "code"), [
    pytest.param("deed: {}", "pack_entity_slots_invalid", id="missing-slots"),
    pytest.param("deed: {slots: [{}]}", "pack_entity_slot_invalid", id="invalid-slot"),
    pytest.param(
        _ENTITY_TYPE_DECLARATION.replace(":link", ":missing"),
        "pack_entity_slot_fact_unknown", id="unknown-fact",
    ),
    pytest.param(
        _ENTITY_TYPE_DECLARATION + '    - fact_type_pattern: "fact:credential:*:link"\n',
        "pack_entity_slot_duplicate", id="duplicate-slot",
    ),
])
def test_pack_rejects_invalid_entity_type_slots(tmp_path, declaration, code):
    destination = _pack_with_entity_type(tmp_path, declaration)
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    matching = [violation for violation in error.value.violations if violation.code == code]
    assert [(v.target, Path(v.file).name, v.line) for v in matching] == [("deed", "deed.yaml", 1)]


_IMPACT_PROFILE_DECLARATION = dedent("""\
    "deed@1":
      target_entity_type: "deed"
      atomicity: "atomic"
      layers:
        - order: 10
          fact_type: "fact:credential:*:link"
          resolver: "credential_command@1"
    """)


def _pack_with_impact_profile(tmp_path, declaration):
    destination = _pack_with_entity_type(tmp_path, _ENTITY_TYPE_DECLARATION)
    manifest = destination / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            'contents:\n', 'contents:\n  impact_profiles: ["deed"]\n'
        ),
        encoding="utf-8",
    )
    profile_directory = destination / "impact_profiles"
    profile_directory.mkdir()
    (profile_directory / "deed.yaml").write_text(declaration, encoding="utf-8")
    return destination


def test_pack_loads_impact_profile_for_registered_slots(tmp_path):
    destination = _pack_with_impact_profile(tmp_path, _IMPACT_PROFILE_DECLARATION)
    loaded = load_pack(destination, handlers=HANDLERS)
    profile = loaded.impact_profiles["deed@1"]
    assert profile["target_entity_type"] in loaded.entity_types
    assert profile["layers"][0]["resolver"] in loaded.registry.models
    with pytest.raises(TypeError):
        profile["layers"][0]["order"] = 20
    assert not load_pack(PACK, handlers=HANDLERS).impact_profiles


def test_pack_rejects_resolver_with_declared_side_effects(tmp_path):
    destination = _pack_with_entity_type(tmp_path, _ENTITY_TYPE_DECLARATION)
    model_path = destination / "models" / "credential_command.yaml"
    model = model_path.read_text(encoding="utf-8")
    model_path.write_text(
        model.replace('  implementation: "code"',
                      '  implementation: "code"\n  effects: ["system_clock"]', 1),
        encoding="utf-8",
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    assert "resolver_not_pure" in {violation.code for violation in error.value.violations}


def test_pack_rejects_code_resolver_without_reviewed_capability_registration(tmp_path):
    destination = _pack_with_entity_type(tmp_path, _ENTITY_TYPE_DECLARATION)
    model_path = destination / "models" / "credential_command.yaml"
    model = model_path.read_text(encoding="utf-8").replace(
        '"credential_command@1":', '"unreviewed_credential_command@1":', 1,
    )
    model_path.write_text(model, encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={
            **HANDLERS,
            "unreviewed_credential_command@1": declared_kind_condition,
        })

    assert "resolver_not_pure" in {violation.code for violation in error.value.violations}


_PIPELINE_DECLARATION = dedent("""\
    deed_pipeline:
      profile_ref: "impact_profile/deed@1"
      atomic: true
      host_requirement: "single"
      steps:
        - fact_type_pattern: "fact:credential:*:link"
          resolver: "credential_command@1"
        - fact_type_pattern: "fact:credential:*:mark"
          resolver: "credential_command@1"
    """)


def _pack_with_pipeline(tmp_path, declaration, *, second_host="paralls", scopes=("*", "*")):
    profile = _IMPACT_PROFILE_DECLARATION.replace('"atomic"', '"obligation"') + (
        '    - order: 20\n'
        '      fact_type: "fact:credential:*:mark"\n'
        '      resolver: "credential_command@1"\n'
    )
    destination = _pack_with_impact_profile(tmp_path, profile)
    facts = destination / "fact_types" / "credential_link.yaml"
    original = facts.read_text(encoding="utf-8")
    facts.write_text(
        original + original.replace(":link", ":mark").replace('"paralls"', f'"{second_host}"'),
        encoding="utf-8",
    )
    manifest = destination / "pack.yaml"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace(
        'before: []', 'before: [["fact:credential:*:link", "fact:credential:*:mark"]]'
    ).replace('contents:\n', 'contents:\n  pipelines: ["deed"]\n'), encoding="utf-8")
    entity = destination / "entity_types" / "deed.yaml"
    entity.write_text(
        _ENTITY_TYPE_DECLARATION + '    - fact_type_pattern: "fact:credential:*:mark"\n',
        encoding="utf-8",
    )
    model = destination / "models" / "credential_command.yaml"
    model.write_text(model.read_text(encoding="utf-8").replace(
        '["fact:credential:*:link"]', '["fact:credential:*:link", "fact:credential:*:mark"]'
    ), encoding="utf-8")
    (destination / "pipelines").mkdir()
    pipeline = destination / "pipelines" / "deed.yaml"
    pipeline.write_text(declaration, encoding="utf-8")
    if scopes != ("*", "*"):
        for path in (manifest, facts, entity, model, destination / "impact_profiles" / "deed.yaml", pipeline):
            path.write_text(path.read_text(encoding="utf-8").replace(
                "fact:credential:*:link", f"fact:credential:{scopes[0]}:link",
            ).replace("fact:credential:*:mark", f"fact:credential:{scopes[1]}:mark"), encoding="utf-8")
    return destination


def test_pack_loads_ordered_atomic_pipeline_with_one_revision_vector(tmp_path):
    pack = load_pack(_pack_with_pipeline(tmp_path, _PIPELINE_DECLARATION), handlers=HANDLERS)
    pipeline = pack.pipelines["deed_pipeline"]
    assert pipeline.atomic
    assert pipeline.profile_ref == "impact_profile/deed@1"
    assert tuple(step.fact_type_pattern for step in pipeline.steps) == (
        "fact:credential:*:link", "fact:credential:*:mark",
    )
    revision_vector = {"stream:link": 3, "stream:mark": 2}
    bound = pipeline.bind_inputs(
        scopes=("deed:1", "deed:1"),
        revision_vectors=(revision_vector, {"stream:mark": 2, "stream:link": 3}),
    )
    revision_vector["stream:link"] = 4
    assert bound == {"stream:link": 3, "stream:mark": 2}
    with pytest.raises(TypeError):
        bound["stream:link"] = 4


@pytest.mark.parametrize(("scopes", "second", "code"), [
    pytest.param(("deed:1", "deed:2"), {"stream:link": 3}, "pipeline_cross_scope_atomic", id="cross-scope"),
    pytest.param(("deed:1", "deed:1"), {"stream:link": 4}, "pipeline_revision_vector_mismatch", id="stale-vector"),
    pytest.param(("deed:1", "deed:1"), {}, "pipeline_revision_vector_mismatch", id="missing-stream"),
])
def test_pipeline_rejects_cross_scope_batch_and_mismatched_vectors(tmp_path, scopes, second, code):
    pack = load_pack(_pack_with_pipeline(tmp_path, _PIPELINE_DECLARATION), handlers=HANDLERS)
    with pytest.raises(ValueError, match=code):
        pack.pipelines["deed_pipeline"].bind_inputs(
            scopes=scopes, revision_vectors=({"stream:link": 3}, second),
        )


def test_pack_rejects_atomic_pipeline_across_hosts(tmp_path):
    destination = _pack_with_pipeline(tmp_path, _PIPELINE_DECLARATION, second_host="ue")
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    assert [v.code for v in error.value.violations] == ["impact_atomic_cross_host"]


def test_pack_rejects_atomic_pipeline_with_distinct_declared_scopes(tmp_path):
    destination = _pack_with_pipeline(tmp_path, _PIPELINE_DECLARATION, scopes=("alpha", "beta"))
    with pytest.raises(RegistrationRejected, match="pipeline_cross_scope_atomic"):
        load_pack(destination, handlers=HANDLERS)


def test_pack_requires_recovery_for_obligation_pipeline_across_hosts(tmp_path):
    obligation = _PIPELINE_DECLARATION.replace('atomic: true\n  host_requirement: "single"', 'atomic: false')
    destination = _pack_with_pipeline(tmp_path, obligation, second_host="ue")
    with pytest.raises(RegistrationRejected, match="pipeline_recovery_action_invalid"):
        load_pack(destination, handlers=HANDLERS)
    (destination / "pipelines" / "deed.yaml").write_text(
        obligation.replace("  steps:", '  recovery_action: "reconcile"\n  steps:'), encoding="utf-8",
    )
    pipeline = load_pack(destination, handlers=HANDLERS).pipelines["deed_pipeline"]
    assert pipeline.atomic is False
    assert pipeline.recovery_action == "reconcile"
    inputs = {"stream:link": 3}
    assert pipeline.bind_inputs(scopes=("deed:1", "deed:2"), revision_vectors=(inputs, inputs)) == inputs


def test_pack_rejects_pipeline_steps_that_differ_from_impact_profile(tmp_path):
    declaration = _PIPELINE_DECLARATION.replace(
        'fact_type_pattern: "fact:credential:*:mark"', 'fact_type_pattern: "fact:credential:*:link"',
    )
    destination = _pack_with_pipeline(tmp_path, declaration)
    with pytest.raises(RegistrationRejected, match="pipeline_profile_steps_mismatch"):
        load_pack(destination, handlers=HANDLERS)


def test_pack_rejects_impact_profile_cycle_from_cross_layer_resolver_reads(tmp_path):
    destination = _pack_with_pipeline(tmp_path, _PIPELINE_DECLARATION)
    model_path = destination / "models" / "credential_command.yaml"
    model = model_path.read_text(encoding="utf-8")
    model_path.write_text(
        model.replace(
            '["fact:credential:*:link", "ownership.rights@1", "ownership.bonds@1", "inventory.actor@1", "command@1"]',
            '["fact:credential:*:link", "fact:credential:*:mark"]',
        ),
        encoding="utf-8",
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    assert "impact_profile_cycle" in {violation.code for violation in error.value.violations}


@pytest.mark.parametrize(("old", "new", "code"), [
    pytest.param(
        'target_entity_type: "deed"', 'target_entity_type: "record"',
        "impact_target_entity_unknown", id="unknown-entity",
    ),
    pytest.param(
        'fact:credential:*:link', 'fact:credential:*:missing',
        "impact_layer_facttype_unknown", id="unknown-fact",
    ),
    pytest.param(
        'resolver: "credential_command@1"', 'resolver: "missing@1"',
        "impact_layer_resolver_unknown", id="unknown-resolver",
    ),
    pytest.param(
        'atomicity: "atomic"', 'atomicity: "other"',
        "impact_atomicity_invalid", id="invalid-atomicity",
    ),
    pytest.param(
        'resolver: "credential_command@1"',
        'resolver: "credential_command@1"\n      owner_ref: "Credential"',
        "impact_layer_owner_mismatch", id="owner-override",
    ),
])
def test_pack_rejects_invalid_impact_profile(tmp_path, old, new, code):
    declaration = _IMPACT_PROFILE_DECLARATION.replace(old, new)
    destination = _pack_with_impact_profile(tmp_path, declaration)
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    matching = [violation for violation in error.value.violations if violation.code == code]
    assert [(v.target, Path(v.file).parent.name, v.line) for v in matching] == [
        ("deed@1", "impact_profiles", 1)
    ]


def test_pack_requires_obligation_when_impact_layers_cross_hosts(tmp_path):
    destination = _pack_with_impact_profile(tmp_path, _IMPACT_PROFILE_DECLARATION)
    fact_types = destination / "fact_types" / "credential_link.yaml"
    facts = fact_types.read_text(encoding="utf-8")
    fact_types.write_text(
        facts + facts.replace(":link", ":mark").replace('"paralls"', '"ue"'),
        encoding="utf-8",
    )
    manifest = destination / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            'before: []', 'before: [["fact:credential:*:link", "fact:credential:*:mark"]]'
        ),
        encoding="utf-8",
    )
    entity_file = destination / "entity_types" / "deed.yaml"
    entity_file.write_text(
        _ENTITY_TYPE_DECLARATION + '    - fact_type_pattern: "fact:credential:*:mark"\n',
        encoding="utf-8",
    )
    model_file = destination / "models" / "credential_command.yaml"
    model = model_file.read_text(encoding="utf-8")
    model_file.write_text(
        model.replace('["fact:credential:*:link"]', '["fact:credential:*:link", "fact:credential:*:mark"]'),
        encoding="utf-8",
    )
    declaration = _IMPACT_PROFILE_DECLARATION + (
        '    - order: 20\n'
        '      fact_type: "fact:credential:*:mark"\n'
        '      resolver: "credential_command@1"\n'
    )
    profile_file = destination / "impact_profiles" / "deed.yaml"
    profile_file.write_text(declaration, encoding="utf-8")
    with pytest.raises(RegistrationRejected, match="impact_atomic_cross_host"):
        load_pack(destination, handlers=HANDLERS)

    obligation = declaration.replace('"atomic"', '"obligation"')
    profile_file.write_text(obligation, encoding="utf-8")
    assert load_pack(destination, handlers=HANDLERS).impact_profiles["deed@1"]["atomicity"] == "obligation"

    profile_file.write_text(obligation.replace("order: 20", "order: 5"), encoding="utf-8")
    with pytest.raises(RegistrationRejected, match="impact_layer_conflicts_order"):
        load_pack(destination, handlers=HANDLERS)


_AGGREGATION_DECLARATION = dedent("""\
    "deed_refold@1":
      mode: "distribution"
      refold_model_ref: "credential_command@1"
      refold_triggers: ["split", "merge", "fidelity_change", "scope_change"]
    """)


def _pack_with_aggregation_model(tmp_path, declaration):
    destination = shutil.copytree(PACK, tmp_path / "aggregation-pack")
    manifest = destination / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            'contents:\n', 'contents:\n  aggregation_models: ["deed_refold"]\n'
        ),
        encoding="utf-8",
    )
    aggregation = destination / "aggregation_models"
    aggregation.mkdir()
    (aggregation / "deed_refold.yaml").write_text(declaration, encoding="utf-8")
    return destination


def test_pack_loads_aggregation_modes_and_registered_refold(tmp_path):
    declaration = _AGGREGATION_DECLARATION + (
        'quantity:\n  mode: "sum"\n'
        'queue:\n  mode: "ordered"\n'
        'independent:\n  mode: "none"\n'
    )
    destination = _pack_with_aggregation_model(tmp_path, declaration)
    loaded = load_pack(destination, handlers=HANDLERS)
    model = loaded.aggregation_models["deed_refold@1"]
    assert model["refold_model_ref"] in loaded.registry.models
    assert model["refold_triggers"] == ("split", "merge", "fidelity_change", "scope_change")
    assert loaded.aggregation_models["quantity"]["mode"] == "sum"
    assert loaded.aggregation_models["queue"]["mode"] == "ordered"
    assert loaded.aggregation_models["independent"]["mode"] == "none"
    with pytest.raises(TypeError):
        model["mode"] = "none"
    assert not load_pack(PACK, handlers=HANDLERS).aggregation_models


@pytest.mark.parametrize(("old", "new", "code"), [
    pytest.param('mode: "distribution"', 'mode: "unknown"', "pack_aggregation_mode_invalid", id="mode"),
    pytest.param('  refold_model_ref: "credential_command@1"\n', "", "pack_aggregation_refold_missing", id="missing-refold"),
    pytest.param('"credential_command@1"', '"missing@1"', "pack_aggregation_refold_unknown", id="unknown-refold"),
    pytest.param('"scope_change"', '"split"', "pack_aggregation_triggers_invalid", id="duplicate-trigger"),
    pytest.param('mode: "distribution"', 'mode: "sum"', "pack_aggregation_refold_unexpected", id="sum-refold"),
])
def test_pack_rejects_invalid_aggregation_model(tmp_path, old, new, code):
    destination = _pack_with_aggregation_model(tmp_path, _AGGREGATION_DECLARATION.replace(old, new))
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    matching = [violation for violation in error.value.violations if violation.code == code]
    assert [(v.target, Path(v.file).name, v.line) for v in matching] == [
        ("deed_refold@1", "deed_refold.yaml", 1)
    ]



_COST_BINDING_DECLARATION = dedent("""\
    "spirit_cost_abilities@1":
      applies_to: ["skill:charge", "skill:shout"]
      cost_model: "credential_command@1"
    """)


def _pack_with_cost_binding(tmp_path, declaration):
    destination = shutil.copytree(PACK, tmp_path / "binding-pack")
    manifest = destination / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            'contents:\n', 'contents:\n  bindings: ["spirit_cost"]\n'
        ),
        encoding="utf-8",
    )
    bindings = destination / "bindings"
    bindings.mkdir()
    (bindings / "spirit_cost.yaml").write_text(declaration, encoding="utf-8")
    return destination


def test_pack_loads_cost_model_binding(tmp_path):
    destination = _pack_with_cost_binding(tmp_path, _COST_BINDING_DECLARATION)
    loaded = load_pack(destination, handlers=HANDLERS)
    binding = loaded.bindings["spirit_cost_abilities@1"]
    assert binding["cost_model"] in loaded.registry.models
    assert binding["applies_to"] == ("skill:charge", "skill:shout")
    with pytest.raises(TypeError):
        binding["applies_to"] = ()
    assert not load_pack(PACK, handlers=HANDLERS).bindings


@pytest.mark.parametrize(("old", "new", "code"), [
    pytest.param('"credential_command@1"', '"unknown@1"', "pack_binding_model_unknown", id="unknown-model"),
    pytest.param('["skill:charge", "skill:shout"]', '[]', "pack_binding_targets_invalid", id="empty-targets"),
    pytest.param('"skill:charge"', '"charge"', "pack_binding_targets_invalid", id="unqualified-target"),
    pytest.param('"skill:shout"', '"skill:charge"', "pack_binding_targets_invalid", id="duplicate-target"),
])
def test_pack_rejects_invalid_cost_model_binding(tmp_path, old, new, code):
    destination = _pack_with_cost_binding(tmp_path, _COST_BINDING_DECLARATION.replace(old, new))
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    matching = [violation for violation in error.value.violations if violation.code == code]
    assert [(v.target, Path(v.file).name, v.line) for v in matching] == [
        ("spirit_cost_abilities@1", "spirit_cost.yaml", 1)
    ]



def _write_overlay(tmp_path, base, extra_contents="", parent_id="credential_reference"):
    child = tmp_path / "overlay"
    child.mkdir()
    (child / "pack.yaml").write_text(
        dedent(f"""\
        pack_id: "credential_overlay"
        pack_version: "2.0.0"
        schema_version: 1
        parent_pack:
          pack_id: "{parent_id}"
          pack_version: "1.0.0"
        """) + extra_contents,
        encoding="utf-8",
    )
    return child, {(parent_id, "1.0.0"): base}


@pytest.mark.parametrize("extra_ref", [
    pytest.param("", id="inherited-fact"),
    pytest.param(', "fact:credential:*:missing"', id="unknown-fact"),
])
def test_pack_overlay_resolve_order_names_registered_unrelated_facts(tmp_path, extra_ref):
    child, parents = _write_overlay(
        tmp_path, PACK, f'resolve_order:\n  unrelated: ["fact:credential:*:link"{extra_ref}]\n',
    )

    if not extra_ref:
        loaded = load_pack(child, handlers=HANDLERS, parent_packs=parents)
        assert loaded.registry.facts["fact:credential:*:link"].resolution_order == 10
        return

    with pytest.raises(RegistrationRejected) as error:
        load_pack(child, handlers=HANDLERS, parent_packs=parents)
    violation, = error.value.violations
    assert (violation.code, violation.target, Path(violation.file), violation.line) == (
        "facttype_resolution_order_unknown", "resolve_order", child / "pack.yaml", 7,
    )


@pytest.mark.parametrize("mode", ["direct", "overridden-parent", "text-control"])
def test_pack_entry_description_must_be_text(tmp_path, mode):
    parent = shutil.copytree(PACK, tmp_path / "parent")
    entry = parent / "models" / "credential_command.yaml"
    original = entry.read_text(encoding="utf-8")
    valid_description = '  description: "Credential evaluation."\n'
    if mode == "text-control":
        entry.write_text(original + valid_description, encoding="utf-8")
        assert "credential_command@1" in load_pack(parent, handlers=HANDLERS).registry.models
        return

    entry.write_text(original + '  description: ["Credential evaluation."]\n', encoding="utf-8")
    if mode == "overridden-parent":
        leaf, parents = _write_overlay(tmp_path, parent, 'contents:\n  models: ["credential_command"]\n')
        (leaf / "models").mkdir()
        (leaf / "models" / entry.name).write_text(
            original + valid_description, encoding="utf-8",
        )
    else:
        leaf, parents = parent, {}

    with pytest.raises(RegistrationRejected, match="pack_schema_invalid") as error:
        load_pack(leaf, handlers=HANDLERS, parent_packs=parents)
    violation, = error.value.violations
    assert (violation.target, Path(violation.file), violation.line) == ("credential_command@1", entry, 1)


def test_pack_accepts_registered_required_model(tmp_path):
    parent = shutil.copytree(PACK, tmp_path / "parent")
    manifest = parent / "pack.yaml"
    with manifest.open("a", encoding="utf-8") as file:
        file.write('\nrequires_models: ["credential_command@1"]\n')

    loaded = load_pack(parent, handlers=HANDLERS)

    assert loaded.registry.models["credential_command@1"].handler is declared_kind_condition


def test_pack_rejects_unknown_required_model(tmp_path):
    child, parents = _write_overlay(
        tmp_path, PACK, 'requires_models: ["missing_model@2"]\n',
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(child, handlers=HANDLERS, parent_packs=parents)

    violation, = error.value.violations
    assert violation.code == "pack_model_unknown"
    assert violation.target == "missing_model@2"
    assert Path(violation.file) == child / "pack.yaml"
    assert violation.line == 7


def test_pack_overlay_cannot_mask_unknown_parent_requirement(tmp_path):
    parent = shutil.copytree(PACK, tmp_path / "parent")
    manifest = parent / "pack.yaml"
    with manifest.open("a", encoding="utf-8") as file:
        file.write('\nrequires_models: ["missing_parent_model@1"]\n')
    child, parents = _write_overlay(
        tmp_path, parent, 'requires_models: ["credential_command@1"]\n',
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(child, handlers=HANDLERS, parent_packs=parents)

    violation, = error.value.violations
    assert violation.code == "pack_model_unknown"
    assert violation.target == "missing_parent_model@1"
    assert Path(violation.file) == manifest


def test_pack_rejects_malformed_required_models(tmp_path):
    child, parents = _write_overlay(
        tmp_path, PACK, 'requires_models: ["credential_command@1", 7]\n',
    )

    with pytest.raises(RegistrationRejected) as error:
        load_pack(child, handlers=HANDLERS, parent_packs=parents)

    violation, = error.value.violations
    assert violation.code == "pack_schema_invalid"
    assert violation.target == "requires_models"
    assert Path(violation.file) == child / "pack.yaml"


def test_pack_resolves_parent_entries_as_whole_values_and_pins_path(tmp_path):
    parent = _pack_with_pool(tmp_path, _POOL_DECLARATION)
    child, parents = _write_overlay(
        tmp_path, parent, 'contents:\n  pool_defs: ["overrides"]\n',
    )
    (child / "pool_defs").mkdir()
    (child / "pool_defs/overrides.yaml").write_text(
        _POOL_DECLARATION.replace('  description: "Stamina used during a movement window"\n', "")
        .replace('initial: "75.5"', 'initial: "65"')
        + _POOL_DECLARATION.replace("stamina:", "willpower:"),
        encoding="utf-8",
    )

    loaded = load_pack(child, handlers=HANDLERS, parent_packs=parents)
    original = load_pack(parent, handlers=HANDLERS)
    assert loaded.pool_defs["stamina"]["initial"] == "65"
    assert "description" not in loaded.pool_defs["stamina"]
    assert "willpower" in loaded.pool_defs
    assert "fact:credential:*:link" in loaded.registry.facts
    assert loaded.legacy_rule == original.legacy_rule
    assert [pin.pack_id for pin in loaded.resolved_packs] == ["credential_reference", "credential_overlay"]
    assert loaded.resolved_packs[0].content_hash == original.content_hash
    assert loaded.content_hash != original.content_hash
    assert load_pack(
        child, handlers=HANDLERS, parent_packs=parents, expected_content_hash=loaded.content_hash,
    ).content_hash == loaded.content_hash

    manifest = parent / "pack.yaml"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace(
        'condition_revision: 1', 'condition_revision: 2',
    ), encoding="utf-8")
    with pytest.raises(RegistrationRejected, match="pack_content_hash_mismatch"):
        load_pack(child, handlers=HANDLERS, parent_packs=parents, expected_content_hash=loaded.content_hash)


def _reference_data_schema_v2(tmp_path, invariant_refs):
    destination = shutil.copytree(FACILITY_PACK.parent / "reference_data", tmp_path / "schema-v2-pack")
    manifest = destination / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace("schema_version: 1", "schema_version: 2", 1),
        encoding="utf-8",
    )
    fact_type_path = destination / "fact_types/dataset_status.yaml"
    fact_type = fact_type_path.read_text(encoding="utf-8")
    start = fact_type.index("  invariant_refs:")
    end = fact_type.index("\n", start)
    rendered_refs = ", ".join(f'"{reference}"' for reference in invariant_refs)
    fact_type_path.write_text(
        fact_type[:start] + f"  invariant_refs: [{rendered_refs}]" + fact_type[end:],
        encoding="utf-8",
    )
    return destination


def test_pack_schema_v2_retains_and_resolves_fact_type_invariants(tmp_path):
    references = ["M1", "M2", "M3", "M4", "M5", "information.dataset_lifecycle@1"]
    destination = _reference_data_schema_v2(tmp_path, references)

    loaded = load_pack(destination, handlers={})

    fact = loaded.registry.facts["fact:information:*:dataset_status"]
    assert fact.invariant_refs == tuple(references)


def test_pack_schema_v2_rejects_incomplete_primitive_invariant_set(tmp_path):
    references = ["M1", "M2", "M4", "M5", "information.dataset_lifecycle@1"]
    destination = _reference_data_schema_v2(tmp_path, references)

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    assert "facttype_invariant_incomplete" in {violation.code for violation in error.value.violations}


def test_pack_schema_v2_rejects_unregistered_invariant_reference(tmp_path):
    references = ["M1", "M2", "M3", "M4", "M5", "information.dataset_lifecycle@1", "unknown@1"]
    destination = _reference_data_schema_v2(tmp_path, references)

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    assert "facttype_invariant_unknown" in {violation.code for violation in error.value.violations}


def test_pack_schema_v2_rejects_invariant_owned_by_another_owner(tmp_path):
    references = [
        "M1", "M2", "M3", "M4", "M5", "information.dataset_lifecycle@1",
        "inv_distinct_rights_coexist",
    ]
    destination = _reference_data_schema_v2(tmp_path, references)

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    assert "facttype_invariant_owner_mismatch" in {violation.code for violation in error.value.violations}


def test_pack_schema_v1_keeps_invariant_references_inert(tmp_path):
    loaded = load_pack(FACILITY_PACK.parent / "reference_data", handlers={})

    fact = loaded.registry.facts["fact:information:*:dataset_status"]
    assert fact.invariant_refs == ()


def test_pack_schema_v2_overlay_preserves_inherited_v1_fact_interpretation(tmp_path):
    parent = shutil.copytree(FACILITY_PACK.parent / "reference_data", tmp_path / "parent-v1")
    child = tmp_path / "child-v2"
    child.mkdir()
    (child / "pack.yaml").write_text(
        dedent("""\
        pack_id: "reference_data_extension"
        pack_version: "2.0.0"
        schema_version: 2
        parent_pack:
          pack_id: "reference_data"
          pack_version: "1.0.0"
        contents: {}
        """),
        encoding="utf-8",
    )

    loaded = load_pack(
        child,
        handlers={},
        parent_packs={("reference_data", "1.0.0"): parent},
    )

    fact = loaded.registry.facts["fact:information:*:dataset_status"]
    assert fact.invariant_refs == ()


def test_pack_does_not_inherit_missing_fields_in_overridden_entry(tmp_path):
    parent = _pack_with_pool(tmp_path, _POOL_DECLARATION)
    child, parents = _write_overlay(tmp_path, parent, 'contents:\n  pool_defs: ["stamina"]\n')
    (child / "pool_defs").mkdir()
    (child / "pool_defs/stamina.yaml").write_text(
        'stamina:\n  initial: "65"\n', encoding="utf-8",
    )
    with pytest.raises(RegistrationRejected, match="pack_pool_scale_invalid"):
        load_pack(child, handlers=HANDLERS, parent_packs=parents)


@pytest.mark.parametrize(("class_line", "code"), [
    pytest.param("", "facttype_visibility_missing", id="missing"),
    pytest.param('    class: "privtae"\n', "facttype_visibility_class_invalid", id="unknown"),
    pytest.param('    class: ["private"]\n', "facttype_visibility_class_invalid", id="list"),
])
@pytest.mark.parametrize("inherited", [False, True], ids=["direct", "parent"])
def test_pack_rejects_invalid_facttype_visibility_class(tmp_path, class_line, code, inherited):
    declared = shutil.copytree(PACK, tmp_path / "declared")
    fact_path = declared / "fact_types/credential_link.yaml"
    original = fact_path.read_text(encoding="utf-8")
    assert '    class: "private"\n' in original
    fact_path.write_text(original.replace('    class: "private"\n', class_line, 1), encoding="utf-8")
    directory, parents = _write_overlay(tmp_path, declared) if inherited else (declared, None)

    with pytest.raises(RegistrationRejected) as error:
        load_pack(directory, handlers=HANDLERS, parent_packs=parents)

    (violation,) = error.value.violations
    assert (violation.code, violation.target, violation.line) == (code, "fact:credential:*:link", 1)
    assert Path(violation.file) == fact_path


@pytest.mark.parametrize(("field", "value"), [
    pytest.param("channel", '"none"', id="none-with-learners"),
    pytest.param("class", '"public"', id="public-without-world"),
    pytest.param("class", '"debug_only"', id="debug-with-channel"),
    pytest.param("class", '"secret"', id="secret-direct"),
    pytest.param("delay", '{model_ref: "delay@1", params: {}}', id="direct-delay"),
])
@pytest.mark.parametrize("inherited", [False, True], ids=["direct", "parent"])
def test_pack_rejects_invalid_facttype_visibility_combination(tmp_path, field, value, inherited):
    declared = shutil.copytree(PACK, tmp_path / "declared")
    fact_path = declared / "fact_types/credential_link.yaml"
    original = fact_path.read_text(encoding="utf-8")
    if field == "delay":
        invalid = original.replace("  visibility:\n", f"  visibility:\n    delay: {value}\n")
    else:
        old = {"channel": '"direct"', "class": '"private"'}[field]
        invalid = original.replace(f"    {field}: {old}\n", f"    {field}: {value}\n")
    assert invalid != original
    fact_path.write_text(invalid, encoding="utf-8")
    directory, parents = _write_overlay(tmp_path, declared) if inherited else (declared, None)

    with pytest.raises(RegistrationRejected) as error:
        load_pack(directory, handlers=HANDLERS, parent_packs=parents)

    (violation,) = error.value.violations
    assert (violation.code, violation.target, violation.line) == (
        "facttype_visibility_combination_invalid", "fact:credential:*:link", 1,
    )
    assert Path(violation.file) == fact_path


@pytest.mark.parametrize(("field", "original_value", "declared_value"), [
    pytest.param("channel", '"direct"', '"diretc"', id="channel-unknown"),
    pytest.param("channel", '"direct"', '["direct"]', id="channel-list"),
    pytest.param("channel", '"direct"', "null", id="channel-null"),
    pytest.param("persistence", '"permanent"', '"forever"', id="persistence-unknown"),
    pytest.param("persistence", '"permanent"', '["permanent"]', id="persistence-list"),
    pytest.param("persistence", '"permanent"', "null", id="persistence-null"),
])
@pytest.mark.parametrize("inherited", [False, True], ids=["direct", "parent"])
def test_pack_rejects_invalid_facttype_visibility_enum(
    tmp_path, field, original_value, declared_value, inherited,
):
    declared = shutil.copytree(PACK, tmp_path / "declared")
    fact_path = declared / "fact_types/credential_link.yaml"
    original = fact_path.read_text(encoding="utf-8")
    old_line = f"    {field}: {original_value}\n"
    assert old_line in original
    fact_path.write_text(
        original.replace(old_line, f"    {field}: {declared_value}\n", 1), encoding="utf-8",
    )
    directory, parents = _write_overlay(tmp_path, declared) if inherited else (declared, None)

    with pytest.raises(RegistrationRejected) as error:
        load_pack(directory, handlers=HANDLERS, parent_packs=parents)

    (violation,) = error.value.violations
    assert (violation.code, violation.target, violation.line) == (
        f"facttype_visibility_{field}_invalid", "fact:credential:*:link", 1,
    )
    assert Path(violation.file) == fact_path


@pytest.mark.parametrize(("field", "declaration", "valid"), [
    pytest.param("delay", '"legacy"', False, id="delay-scalar"),
    pytest.param("delay", '{model_ref: 1, params: {}}', False, id="delay-invalid-ref"),
    pytest.param("delay", '{model_ref: "report_delay@1", params: []}', False, id="delay-invalid-params"),
    pytest.param("delay", '{model_ref: "report_delay@1"}', False, id="delay-missing-params"),
    pytest.param("delay", '{model_ref: "report_delay@1", params: {base_ticks: 5}}', True, id="delay-valid"),
    pytest.param("distortion", '"legacy"', False, id="distortion-scalar"),
    pytest.param("distortion", '{model_ref: "", params: {}}', False, id="distortion-invalid-ref"),
    pytest.param("distortion", '{model_ref: "report_distortion@1", params: []}', False, id="distortion-invalid-params"),
    pytest.param("distortion", '{model_ref: "report_distortion@1"}', False, id="distortion-missing-params"),
    pytest.param("distortion", '{model_ref: "report_distortion@1", params: {}}', True, id="distortion-valid"),
])
@pytest.mark.parametrize("inherited", [False, True], ids=["direct", "parent"])
def test_pack_validates_facttype_visibility_model_shape(tmp_path, field, declaration, valid, inherited):
    declared = shutil.copytree(PACK, tmp_path / "declared")
    fact_path = declared / "fact_types/credential_link.yaml"
    original = fact_path.read_text(encoding="utf-8")
    channel_line = '    channel: "direct"\n'
    assert channel_line in original
    fact_path.write_text(
        original.replace(channel_line, f'    channel: "report"\n    {field}: {declaration}\n', 1),
        encoding="utf-8",
    )
    directory, parents = _write_overlay(tmp_path, declared) if inherited else (declared, None)

    if valid:
        loaded = load_pack(directory, handlers=HANDLERS, parent_packs=parents)
        config = loaded.registry.facts["fact:credential:*:link"].visibility[field]
        assert config["model_ref"] == f"report_{field}@1"
        assert config["params"] == ({"base_ticks": 5} if field == "delay" else {})
        return

    with pytest.raises(RegistrationRejected) as error:
        load_pack(directory, handlers=HANDLERS, parent_packs=parents)

    (violation,) = error.value.violations
    assert (violation.code, violation.target, violation.line) == (
        f"facttype_visibility_{field}_invalid", "fact:credential:*:link", 1,
    )
    assert Path(violation.file) == fact_path


def test_pack_overlay_can_narrow_an_inherited_learner_set(tmp_path):
    parent = shutil.copytree(PACK, tmp_path / "parent")
    fact_path = Path("fact_types/credential_link.yaml")
    parent_fact = (parent / fact_path).read_text(encoding="utf-8")
    audience = '["role:credential_authority"]'
    (parent / fact_path).write_text(
        parent_fact.replace(audience, '["role:credential_authority", "role:reviewer"]'),
        encoding="utf-8",
    )
    child, parents = _write_overlay(tmp_path, parent, 'contents:\n  fact_types: ["credential_link"]\n')
    (child / "fact_types").mkdir()
    (child / fact_path).write_text(parent_fact, encoding="utf-8")

    loaded = load_pack(child, handlers=HANDLERS, parent_packs=parents)
    assert loaded.registry.facts["fact:credential:*:link"].visibility["learnable_by"] == (
        "role:credential_authority",
    )


@pytest.mark.parametrize("version", ["stable", "1.2", "01.2.3", "1.2.3-01"])
def test_pack_rejects_invalid_semantic_version(tmp_path, version):
    destination = shutil.copytree(PACK, tmp_path / "pack")
    manifest = destination / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            'pack_version: "1.0.0"', f'pack_version: "{version}"', 1,
        ),
        encoding="utf-8",
    )
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    (violation,) = error.value.violations
    assert (violation.code, violation.target, violation.line) == (
        "pack_schema_invalid", "pack_version", 2,
    )
    assert Path(violation.file) == manifest


def test_pack_rejects_invalid_parent_pin_version_before_lookup(tmp_path):
    child, _ = _write_overlay(tmp_path, PACK, "contents: {}\n")
    manifest = child / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            'pack_version: "1.0.0"', 'pack_version: "stable"', 1,
        ),
        encoding="utf-8",
    )
    with pytest.raises(RegistrationRejected) as error:
        load_pack(child, handlers=HANDLERS)
    (violation,) = error.value.violations
    assert (violation.code, violation.target, violation.line) == (
        "pack_parent_ref_invalid", "parent_pack", 4,
    )
    assert Path(violation.file) == manifest


def test_pack_preserves_prerelease_and_build_metadata_in_parent_pin(tmp_path):
    version = "1.0.0-rc.2+build.007"
    parent = shutil.copytree(PACK, tmp_path / "parent")
    child, _ = _write_overlay(tmp_path, parent, "contents: {}\n")
    for directory in (parent, child):
        manifest = directory / "pack.yaml"
        manifest.write_text(
            manifest.read_text(encoding="utf-8").replace(
                'pack_version: "1.0.0"', f'pack_version: "{version}"', 1,
            ),
            encoding="utf-8",
        )
    loaded = load_pack(
        child, handlers=HANDLERS, parent_packs={("credential_reference", version): parent},
    )
    assert tuple(pack.pack_version for pack in loaded.resolved_packs) == (version, "2.0.0")


def test_pack_rejects_unresolved_or_wrong_parent_pin(tmp_path):
    child, parents = _write_overlay(tmp_path, PACK, parent_id="wrong")
    with pytest.raises(RegistrationRejected, match="pack_parent_unknown"):
        load_pack(child, handlers=HANDLERS)
    with pytest.raises(RegistrationRejected, match="pack_parent_identity_mismatch"):
        load_pack(child, handlers=HANDLERS, parent_packs=parents)


@pytest.mark.parametrize("depth", [8, 9], ids=["at-limit", "over-limit"])
def test_pack_parent_chain_depth_limit(tmp_path, depth):
    packages = {}
    for level in range(depth + 1):
        pack_id = f"overlay_{level}"
        directory = tmp_path / pack_id
        directory.mkdir()
        parent = "null" if level == 0 else (
            f'{{pack_id: "overlay_{level - 1}", pack_version: "1.0.0"}}'
        )
        (directory / "pack.yaml").write_text(
            f'pack_id: "{pack_id}"\npack_version: "1.0.0"\nschema_version: 1\n'
            f'parent_pack: {parent}\ncontents: {{}}\nowners: []\n',
            encoding="utf-8",
        )
        packages[(pack_id, "1.0.0")] = directory

    if depth == 8:
        load_pack(directory, handlers={}, parent_packs=packages)
    else:
        with pytest.raises(RegistrationRejected) as error:
            load_pack(directory, handlers={}, parent_packs=packages)
        (violation,) = error.value.violations
        assert (violation.code, violation.target, violation.line) == (
            "pack_parent_depth_exceeded", "parent_pack", 4,
        )
        assert Path(violation.file) == tmp_path / "overlay_1" / "pack.yaml"


def test_pack_rejects_cycle_in_parent_chain(tmp_path):
    parent = shutil.copytree(PACK, tmp_path / "parent")
    child, parents = _write_overlay(tmp_path, parent)
    manifest = parent / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            "parent_pack: null",
            'parent_pack: {pack_id: "credential_overlay", pack_version: "2.0.0"}',
        ),
        encoding="utf-8",
    )
    with pytest.raises(RegistrationRejected, match="pack_cycle_in_parents"):
        load_pack(child, handlers=HANDLERS, parent_packs={**parents, ("credential_overlay", "2.0.0"): child})


@pytest.mark.parametrize(("old", "new", "code"), [
    pytest.param(
        '    class: "private"\n    learnable_by: ["role:credential_authority"]\n',
        '    class: "public"\n    learnable_by: ["world"]\n',
        "pack_overrides_visibility_requirement", id="visibility",
    ),
    pytest.param('owner_ref: "Ownership"', 'owner_ref: "Credential"',
                 "pack_overrides_fact_authority", id="owner"),
    pytest.param('unknown_policy: "reject"', 'unknown_policy: "degrade"',
                 "pack_overrides_unknown_policy", id="unknown-policy"),
])
def test_pack_overlay_rejects_changes_to_inherited_safety_contracts(tmp_path, old, new, code):
    child, parents = _write_overlay(tmp_path, PACK, 'contents:\n  fact_types: ["credential_link"]\n')
    (child / "fact_types").mkdir()
    base_fact = (PACK / "fact_types/credential_link.yaml").read_text(encoding="utf-8")
    assert old in base_fact
    (child / "fact_types/credential_link.yaml").write_text(base_fact.replace(old, new), encoding="utf-8")
    with pytest.raises(RegistrationRejected, match=code):
        load_pack(child, handlers=HANDLERS, parent_packs=parents)



_COMMAND_CATALOG_DECLARATION = dedent("""\
    ownership.record_deed:
      version: 1
      handled_by: "Ownership"
      payload_schema: "record_deed@v1"
      requires_authority: true
      idempotency_shape: "command_id"
    """)


def _pack_with_command_catalog(tmp_path, declaration):
    destination = shutil.copytree(PACK, tmp_path / "command-pack")
    manifest = destination / "pack.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            'contents:\n', 'contents:\n  command_catalog: ["deed"]\n'
        ),
        encoding="utf-8",
    )
    catalog = destination / "command_catalog"
    catalog.mkdir()
    (catalog / "deed.yaml").write_text(declaration, encoding="utf-8")
    return destination



@pytest.mark.parametrize(("section", "parent_entry", "child_entry", "forbidden"), [
    pytest.param(
        "play_patterns", 'deed: {writes: []}\n', 'deed: {}\n', True, id="play-pattern",
    ),
    pytest.param(
        "workflows",
        'deed:\n  writes: []\n  steps: [{id: "before", command: "ownership.record_deed"}]\n',
        'deed:\n  steps: [{id: "after", command: "ownership.record_deed"}]\n',
        True, id="workflow",
    ),
    pytest.param(
        "workflows",
        'deed:\n  steps: [{id: "before", command: "ownership.record_deed", writes: []}]\n',
        'deed:\n  steps: [{id: "after", command: "ownership.record_deed"}]\n',
        True, id="workflow-step",
    ),
    pytest.param(
        "workflows",
        'deed:\n  steps: [{id: "before", command: "ownership.record_deed"}]\n',
        'deed:\n  steps: [{id: "after", command: "ownership.record_deed"}]\n',
        False, id="valid-override",
    ),
])
def test_pack_overlay_cannot_mask_parent_writes(tmp_path, section, parent_entry, child_entry, forbidden):
    parent = _pack_with_command_catalog(tmp_path, _COMMAND_CATALOG_DECLARATION)
    manifest = parent / "pack.yaml"
    contents = f'  {section}: ["deeds"]\n'
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace("contents:\n", "contents:\n" + contents),
        encoding="utf-8",
    )
    child, parents = _write_overlay(tmp_path, parent, "contents:\n" + contents)

    parent_file = parent / section / "deeds.yaml"
    child_file = child / section / "deeds.yaml"
    for path, entry in ((parent_file, parent_entry), (child_file, child_entry)):
        path.parent.mkdir()
        path.write_text(entry, encoding="utf-8")

    kwargs = {"handlers": HANDLERS, "parent_packs": parents, "owner_domains": {"Ownership": "ownership"}}
    if not forbidden:
        loaded = load_pack(child, **kwargs)
        assert [step.step_id for step in loaded.workflows["deed"].steps] == ["after"]
        return

    with pytest.raises(RegistrationRejected) as error:
        load_pack(child, **kwargs)
    violation, = error.value.violations
    assert (violation.code, violation.target, Path(violation.file), violation.line) == (
        "pattern_declares_writes", "deed", parent_file, 1,
    )


@pytest.mark.parametrize("shape", [
    "command_id",
    "command_id + step",
    "principal_ref + idempotency_key",
    "effect_id + scheduled_world_tick",
])
def test_pack_loads_command_catalog_with_registered_domain_and_handler(tmp_path, shape):
    destination = _pack_with_command_catalog(
        tmp_path, _COMMAND_CATALOG_DECLARATION.replace('"command_id"', f'"{shape}"'),
    )
    loaded = load_pack(destination, handlers=HANDLERS, owner_domains={"Ownership": "ownership"})
    command = loaded.command_catalog["ownership.record_deed"]
    assert command["idempotency_shape"] == shape
    assert command["handled_by"] == "Ownership"
    with pytest.raises(TypeError):
        command["version"] = 2
    assert not load_pack(PACK, handlers=HANDLERS).command_catalog


@pytest.mark.parametrize(("old", "new", "code"), [
    pytest.param("ownership.record_deed", "inventory.record_deed", "pack_command_domain_unknown", id="domain"),
    pytest.param("ownership.record_deed", "record_deed", "pack_command_name_invalid", id="name"),
    pytest.param('"Ownership"', '"Credential"', "pack_command_owner_unknown", id="owner"),
    pytest.param('"Ownership"', '["Ownership"]', "pack_command_owner_unknown", id="multiple-owners"),
    pytest.param("version: 1", "version: true", "pack_command_version_invalid", id="version"),
    pytest.param('"record_deed@v1"', '""', "pack_command_payload_schema_invalid", id="schema"),
    pytest.param("requires_authority: true", "requires_authority: 1", "pack_command_authority_invalid", id="authority"),
    pytest.param('"command_id"', '"unknown_key"', "pack_command_idempotency_shape_invalid", id="idempotency"),
])
def test_pack_rejects_invalid_command_catalog_entry(tmp_path, old, new, code):
    destination = _pack_with_command_catalog(tmp_path, _COMMAND_CATALOG_DECLARATION.replace(old, new))
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS, owner_domains={"Ownership": "ownership"})
    assert [(Path(v.file).name, v.line) for v in error.value.violations if v.code == code] == [("deed.yaml", 1)]


def test_pack_cannot_declare_its_own_command_domain(tmp_path):
    destination = _pack_with_command_catalog(tmp_path, _COMMAND_CATALOG_DECLARATION)
    manifest = destination / "pack.yaml"
    with manifest.open("a", encoding="utf-8") as stream:
        stream.write('owner_domains: {Ownership: "ownership"}\n')
    with pytest.raises(RegistrationRejected, match="pack_command_domain_unknown"):
        load_pack(destination, handlers=HANDLERS)



def test_pack_overlay_cannot_drop_inherited_command_authority(tmp_path):
    parent = _pack_with_command_catalog(tmp_path, _COMMAND_CATALOG_DECLARATION)
    child, parents = _write_overlay(tmp_path, parent, 'contents:\n  command_catalog: ["deed"]\n')
    (child / "command_catalog").mkdir()
    (child / "command_catalog/deed.yaml").write_text(
        _COMMAND_CATALOG_DECLARATION.replace("requires_authority: true", "requires_authority: false"),
        encoding="utf-8",
    )
    with pytest.raises(RegistrationRejected, match="pack_overrides_command_authority"):
        load_pack(child, handlers=HANDLERS, parent_packs=parents, owner_domains={"Ownership": "ownership"})


def _copy_pack_for_owner(tmp_path, owner_id):
    destination = tmp_path / "owner-pack"
    shutil.copytree(PACK, destination)
    manifest_path = destination / "pack.yaml"
    manifest = manifest_path.read_text(encoding="utf-8").replace(
        '["Ownership"]', f'["{owner_id}"]'
    )
    manifest_path.write_text(manifest, encoding="utf-8")

    fact_path = destination / "fact_types/credential_link.yaml"
    fact = fact_path.read_text(encoding="utf-8").replace('"Ownership"', f'"{owner_id}"')
    fact_path.write_text(fact, encoding="utf-8")

    model_path = destination / "models/credential_command.yaml"
    model = model_path.read_text(encoding="utf-8").replace('"Ownership"', f'"{owner_id}"')
    model_path.write_text(model, encoding="utf-8")
    return destination


def test_legacy_credential_owner_pack_remains_loadable(tmp_path):
    destination = tmp_path / "legacy-credential-pack"
    shutil.copytree(PACK, destination)

    for relative_path in (
        "pack.yaml",
        "fact_types/credential_link.yaml",
        "models/credential_command.yaml",
    ):
        path = destination / relative_path
        path.write_text(
            path.read_text(encoding="utf-8").replace('"Ownership"', f'"{owner_id}"'),
            encoding="utf-8",
        )

    return destination


@pytest.mark.parametrize("owner_id", [
    "Body", "Equipment", "Inventory", "Ownership", "Production", "Morale",
    "Presence", "LifeState", "Survival", "Status", "Transport", "Population",
    "Command", "Organization", "Government", "Information", "Economy",
    "Social", "Politics", "Territory", "Objective", "Campaign",
])
def test_pack_can_reference_a_registered_owner(tmp_path, owner_id):
    loaded = load_pack(_copy_pack_for_owner(tmp_path, owner_id), handlers=HANDLERS)

    assert loaded.registry.facts["fact:credential:*:link"].owner_ref == owner_id
    assert loaded.registry.models["credential_command@1"].owner_ref == owner_id


def test_legacy_credential_owner_pack_remains_loadable(tmp_path):
    loaded = load_pack(_copy_pack_for_owner(tmp_path, "Credential"), handlers=HANDLERS)

    assert loaded.registry.facts["fact:credential:*:link"].owner_ref == "Credential"


@pytest.mark.parametrize("owner_id", [
    "UnknownOwner", "Combat", "Economy / Market", "Production / Facility", "ProductionFacility",
])
def test_pack_cannot_register_an_unknown_owner(tmp_path, owner_id):
    destination = _copy_pack_for_owner(tmp_path, owner_id)
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    assert "facttype_owner_unknown" in {violation.code for violation in error.value.violations}


@pytest.mark.parametrize("suffix,code", [
    ('"bad": 0.1\n', "pack_float_forbidden"),
    ('"bad": &shared {"value": 1}\n"alias": *shared\n', "pack_yaml_feature_forbidden"),
    ('"bad": !!str "value"\n', "pack_yaml_feature_forbidden"),
    ('"script": "execute"\n', "pack_contains_logic"),
])
def test_forbidden_yaml_never_returns_a_partially_loaded_pack(tmp_path, suffix, code):
    destination = tmp_path / "pack"
    shutil.copytree(PACK, destination)
    path = destination / "models/credential_command.yaml"
    path.write_text(path.read_text() + suffix, encoding="utf-8")
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    assert code in {v.code for v in error.value.violations}
    assert all(v.target and v.file and v.line >= 1 and v.hint for v in error.value.violations)


@pytest.mark.parametrize(("directive", "allowed"), [
    pytest.param("%YAML 1.1", False, id="yaml-1.1"),
    pytest.param("%TAG !pack! tag:paralls.local,2026:", False, id="custom-tag-directive"),
    pytest.param("%YAML 1.2", True, id="yaml-1.2"),
])
def test_pack_yaml_directives_follow_data_subset(tmp_path, directive, allowed):
    destination = shutil.copytree(PACK, tmp_path / "pack")
    path = destination / "pack.yaml"
    path.write_text(f"{directive}\n---\n" + path.read_text(encoding="utf-8"), encoding="utf-8")

    if allowed:
        original = load_pack(PACK, handlers=HANDLERS)
        assert load_pack(destination, handlers=HANDLERS).content_hash == original.content_hash
        return

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    matching = [violation for violation in error.value.violations if violation.code == "pack_yaml_feature_forbidden"]
    assert [(Path(violation.file), violation.line) for violation in matching] == [(path, 1)]


@pytest.mark.parametrize(("relative", "suffix", "target"), [
    pytest.param("pack.yaml", '"${HOME}/packs": "example"\n', "${HOME}/packs", id="top-level-key"),
    pytest.param(
        "models/credential_command.yaml", '    "${HOME}/packs": "example"\n',
        "credential_command@1", id="nested-key",
    ),
    pytest.param(
        "models/credential_command.yaml", '    asset_root: "${HOME}/packs"\n',
        "credential_command@1", id="value",
    ),
])
def test_pack_rejects_environment_placeholders(tmp_path, relative, suffix, target):
    destination = shutil.copytree(PACK, tmp_path / "pack")
    path = destination / relative
    original = path.read_text(encoding="utf-8")
    path.write_text(original + suffix, encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    (violation,) = error.value.violations
    assert (violation.code, violation.target, violation.line) == (
        "pack_contains_logic", target, original.count("\n") + 1,
    )
    assert Path(violation.file) == path


@pytest.mark.parametrize(("relative", "suffix", "target"), [
    pytest.param("pack.yaml", "if armor > 0: null\n", "if armor > 0", id="manifest-bare-key"),
    pytest.param(
        "models/credential_command.yaml", '    "if armor > 0": true\n',
        "credential_command@1", id="model-quoted-key",
    ),
])
def test_pack_rejects_conditional_mapping_keys(tmp_path, relative, suffix, target):
    destination = shutil.copytree(PACK, tmp_path / "pack")
    path = destination / relative
    original = path.read_text(encoding="utf-8")
    path.write_text(original + suffix, encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)

    (violation,) = error.value.violations
    assert (violation.code, violation.target, violation.line) == (
        "pack_contains_logic", target, original.count("\n") + 1,
    )
    assert Path(violation.file) == path


def test_pack_preserves_conditional_text_in_data_values(tmp_path):
    destination = shutil.copytree(PACK, tmp_path / "pack")
    manifest = destination / "pack.yaml"
    original = manifest.read_text(encoding="utf-8")
    manifest.write_text(original + 'description: "if armor > 0"\n', encoding="utf-8")
    path = destination / "models/credential_command.yaml"
    original = path.read_text(encoding="utf-8")
    path.write_text(
        original + '    if_eligible: true\n    "check if eligible": "if armor > 0"\n',
        encoding="utf-8",
    )

    loaded = load_pack(destination, handlers=HANDLERS)

    params = loaded.registry.models["credential_command@1"].params
    assert params["if_eligible"] is True
    assert params["check if eligible"] == "if armor > 0"


def test_independent_errors_are_reported_together_with_locations(tmp_path):
    destination = tmp_path / "pack"
    shutil.copytree(PACK, destination)
    path = destination / "models/credential_command.yaml"
    path.write_text(path.read_text() + '"bad": 0.1\n"script": "execute"\n', encoding="utf-8")
    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers=HANDLERS)
    codes = {v.code for v in error.value.violations}
    assert {"pack_float_forbidden", "pack_contains_logic"} <= codes


def test_undeclared_content_and_runtime_reload_are_rejected(tmp_path):
    destination = tmp_path / "pack"
    shutil.copytree(PACK, destination)
    (destination / "extra.yaml").write_text('"extra": 1\n', encoding="utf-8")
    with pytest.raises(RegistrationRejected, match="pack_content_undeclared"):
        load_pack(destination, handlers=HANDLERS)
    with pytest.raises(RegistrationRejected, match="pack_runtime_reload_forbidden"):
        load_pack(PACK, handlers=HANDLERS, running=True)
