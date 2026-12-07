from pathlib import Path
import shutil

import pytest

from app.gameplay.fact_type_registry import RegistrationRejected
from app.gameplay.rule_pack_validator import load_pack


PACK = Path(__file__).resolve().parents[2] / "packs/credential_reference"


def unevaluated_handler(inputs, params):
    raise AssertionError("pack validation must not execute a Resolver")


def test_repeated_yaml_features_keep_one_diagnostic_at_first_source(tmp_path):
    pack = shutil.copytree(PACK, tmp_path / "pack")
    source = pack / "fact_types/credential_link.yaml"
    text = source.read_text(encoding="utf-8")
    source.write_text(text.replace('primitive: "machine"', 'primitive: !!str "machine"')
                     .replace('identity: "entity_ref"', 'identity: !!str "entity_ref"'),
                     encoding="utf-8")

    snapshots = []
    for _ in range(2):
        with pytest.raises(RegistrationRejected) as error:
            load_pack(pack, handlers={"credential_command@1": unevaluated_handler})
        matching = [v for v in error.value.violations
                    if (v.code, v.target) == ("pack_yaml_feature_forbidden", source.name)]
        assert len(matching) == 1
        assert Path(matching[0].file) == source
        assert matching[0].line == 2
        assert matching[0].hint
        snapshots.append(error.value.violations)
    assert snapshots[0] == snapshots[1]


def test_same_code_keeps_different_file_targets(tmp_path):
    pack = shutil.copytree(PACK, tmp_path / "pack")
    sources = [pack / "fact_types/credential_link.yaml",
               pack / "models/credential_command.yaml"]
    for source in sources:
        source.write_text(source.read_text(encoding="utf-8").replace(
            'owner_ref: "Ownership"', 'owner_ref: !!str "Ownership"'), encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(pack, handlers={"credential_command@1": unevaluated_handler})

    matching = [v for v in error.value.violations if v.code == "pack_yaml_feature_forbidden"]
    assert {v.target for v in matching} == {"credential_link.yaml", "credential_command.yaml"}
    assert len(matching) == 2
    assert {Path(v.file) for v in matching} == set(sources)


def test_same_target_keeps_different_rejection_codes(tmp_path):
    pack = shutil.copytree(PACK, tmp_path / "pack")
    source = pack / "fact_types/credential_link.yaml"
    source.write_text(source.read_text(encoding="utf-8") + '  code: "first"\n  code: "second"\n',
                      encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(pack, handlers={"credential_command@1": unevaluated_handler})

    matching = [v for v in error.value.violations if v.target == "fact:credential:*:link"]
    assert {v.code for v in matching} == {"pack_key_duplicate", "pack_contains_logic"}
    assert len(matching) == 2
    assert all(Path(v.file) == source and v.hint for v in matching)


@pytest.mark.parametrize("middle_name,leaf_name,retained", [
    ("a-middle", "z-leaf", "middle"),
    ("z-middle", "a-leaf", "leaf"),
])
def test_parent_override_diagnostics_keep_first_ordered_source(
    tmp_path, middle_name, leaf_name, retained,
):
    base = shutil.copytree(PACK, tmp_path / "base")
    paths = {"middle": tmp_path / middle_name, "leaf": tmp_path / leaf_name}
    for name, parent, identity in [
        ("middle", "credential_reference", "singleton"),
        ("leaf", "middle", "entity_ref"),
    ]:
        pack = paths[name]
        (pack / "fact_types").mkdir(parents=True)
        (pack / "pack.yaml").write_text(
            f'pack_id: "{name}"\npack_version: "1.0.0"\nschema_version: 1\n'
            f'parent_pack:\n  pack_id: "{parent}"\n  pack_version: "1.0.0"\n'
            'contents:\n  fact_types: ["override"]\n', encoding="utf-8")
        declaration = (base / "fact_types/credential_link.yaml").read_text(encoding="utf-8")
        (pack / "fact_types/override.yaml").write_text(declaration.replace(
            'identity: "entity_ref"', f'identity: "{identity}"'), encoding="utf-8")

    snapshots = []
    for _ in range(2):
        with pytest.raises(RegistrationRejected) as error:
            load_pack(paths["leaf"], handlers={"credential_command@1": unevaluated_handler},
                      parent_packs={("credential_reference", "1.0.0"): base,
                                    ("middle", "1.0.0"): paths["middle"]})
        matching = [v for v in error.value.violations
                    if (v.code, v.target) == ("pack_overrides_fact_authority", "fact:credential:*:link")]
        assert len(matching) == 1
        assert Path(matching[0].file) == paths[retained] / "fact_types/override.yaml"
        assert matching[0].line == 1
        assert matching[0].hint
        snapshots.append(error.value.violations)
    assert snapshots[0] == snapshots[1]
