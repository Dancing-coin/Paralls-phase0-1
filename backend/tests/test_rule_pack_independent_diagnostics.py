from pathlib import Path
import shutil

import pytest

from app.gameplay.fact_type_registry import RegistrationRejected
from app.gameplay.rule_pack_validator import load_pack


PACK = Path(__file__).resolve().parents[2] / "packs/credential_reference"


def unevaluated_handler(inputs, params):
    raise AssertionError("pack validation must not execute a Resolver")


@pytest.mark.parametrize("outer", ["schema", "hash"])
@pytest.mark.parametrize("inner", ["identity", "handler"])
def test_registry_errors_survive_independent_pack_rejection(tmp_path, outer, inner):
    destination = shutil.copytree(PACK, tmp_path / "pack")
    fact_path = destination / "fact_types/credential_link.yaml"
    contents = fact_path.read_text(encoding="utf-8")
    kwargs = {}
    if outer == "schema":
        contents = contents.replace('"credential_link_legacy_v1"', '"unregistered_schema@v9"')
        outer_code = "facttype_schema_unknown"
    else:
        kwargs["expected_content_hash"] = "0" * 64
        outer_code = "pack_content_hash_mismatch"
    handlers = {"credential_command@1": unevaluated_handler}
    if inner == "identity":
        contents = contents.replace('  identity: "entity_ref"\n', "")
        inner_code = "facttype_identity_missing"
        target = "fact:credential:*:link"
        source = fact_path
    else:
        handlers = {}
        inner_code = "resolver_implementation_unknown"
        target = "credential_command@1"
        source = destination / "models/credential_command.yaml"
    fact_path.write_text(contents, encoding="utf-8")

    snapshots = []
    for _ in range(2):
        with pytest.raises(RegistrationRejected) as error:
            load_pack(destination, handlers=handlers, **kwargs)
        violations = error.value.violations
        assert {outer_code, inner_code} <= {v.code for v in violations}
        matching = [v for v in violations if (v.code, v.target) == (inner_code, target)]
        assert len(matching) == 1
        assert Path(matching[0].file) == source
        assert matching[0].line == 1
        assert matching[0].hint
        snapshots.append(violations)
    assert snapshots[0] == snapshots[1]


def test_valid_registry_does_not_override_pack_rejection_or_evaluate_handler(tmp_path):
    destination = shutil.copytree(PACK, tmp_path / "pack")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={"credential_command@1": unevaluated_handler},
                  expected_content_hash="0" * 64)

    assert [v.code for v in error.value.violations] == ["pack_content_hash_mismatch"]


def test_invalid_source_shape_stops_before_registry_dependencies(tmp_path):
    destination = shutil.copytree(PACK, tmp_path / "pack")
    path = destination / "fact_types/credential_link.yaml"
    path.write_text('"fact:credential:*:link": "invalid shape"\n', encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={})

    assert {v.code for v in error.value.violations} == {"pack_schema_invalid"}


@pytest.mark.parametrize("schema_ref", ["[]", "{}"])
def test_unhashable_schema_reference_keeps_structured_rejection(tmp_path, schema_ref):
    destination = shutil.copytree(PACK, tmp_path / "pack")
    path = destination / "fact_types/credential_link.yaml"
    contents = path.read_text(encoding="utf-8")
    path.write_text(contents.replace('"credential_link_legacy_v1"', schema_ref), encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(destination, handlers={"credential_command@1": unevaluated_handler})

    assert [v.code for v in error.value.violations] == ["facttype_schema_unknown"]
