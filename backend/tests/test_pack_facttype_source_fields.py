from pathlib import Path
import shutil

import pytest

from app.gameplay.fact_type_registry import RegistrationRejected
from app.gameplay.rule_pack_validator import load_pack
from test_rule_pack_validator import FACILITY_PACK, HANDLERS, PACK, _write_overlay


@pytest.mark.parametrize("route", ["direct", "inherited", "replaced"])
@pytest.mark.parametrize(("field", "value"), [
    pytest.param("aggregation", '"sum"', id="aggregation"),
    pytest.param("refold_model_ref", '"resolver@1"', id="refold-model"),
    pytest.param("state_set_ref", '"machine_def/gate_latch@1"', id="state-set"),
    pytest.param("bond_types", '["title"]', id="bond-types"),
    pytest.param("place_kind", '"location"', id="place-kind"),
])
def test_pack_rejects_incompatible_field_in_source(tmp_path, field, value, route):
    if field == "state_set_ref":
        base, pack_id, file_name = FACILITY_PACK, "county_siege_facility", "gate_integrity"
        primitive, target = "pool", "fact:facility:gate-03:integrity"
        handlers, code = {}, "pack_schema_invalid"
    else:
        base, pack_id, file_name = PACK, "credential_reference", "credential_link"
        primitive, target = "machine", "fact:credential:*:link"
        handlers, code = HANDLERS, "facttype_field_primitive_invalid"

    parent = shutil.copytree(base, tmp_path / "parent")
    relative = Path("fact_types") / f"{file_name}.yaml"
    source = parent / relative
    original = source.read_text(encoding="utf-8")
    primitive_line = f'  primitive: "{primitive}"\n'
    assert original.count(primitive_line) == 1
    source.write_text(
        original.replace(primitive_line, f"{primitive_line}  {field}: {value}\n", 1),
        encoding="utf-8",
    )

    if route == "direct":
        selected, parents = parent, None
    else:
        contents = f'contents:\n  fact_types: ["{file_name}"]\n' if route == "replaced" else ""
        selected, parents = _write_overlay(tmp_path, parent, contents, pack_id)
        if route == "replaced":
            restored = selected / relative
            restored.parent.mkdir()
            restored.write_text(original, encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(selected, handlers=handlers, parent_packs=parents)
    matching, = [issue for issue in error.value.violations if issue.code == code]
    assert (matching.target, Path(matching.file), matching.line) == (target, source, 1)


def test_pack_accepts_compatible_aggregation_in_replaced_source(tmp_path):
    parent = shutil.copytree(FACILITY_PACK, tmp_path / "parent")
    relative = Path("fact_types/gate_integrity.yaml")
    source = parent / relative
    original = source.read_text(encoding="utf-8")
    source.write_text(original + '  aggregation: "sum"\n', encoding="utf-8")
    child, parents = _write_overlay(
        tmp_path, parent, 'contents:\n  fact_types: ["gate_integrity"]\n', "county_siege_facility",
    )
    restored = child / relative
    restored.parent.mkdir()
    restored.write_text(original, encoding="utf-8")

    loaded = load_pack(child, handlers={}, parent_packs=parents)
    assert loaded.registry.facts["fact:facility:gate-03:integrity"].primitive == "pool"
