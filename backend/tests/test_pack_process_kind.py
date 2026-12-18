from pathlib import Path
import shutil
import pytest

from test_rule_pack_validator import FACILITY_PACK, _temporal_effect_pack, _write_overlay
from app.gameplay.fact_type_registry import RegistrationRejected
from app.gameplay.rule_pack_validator import load_pack


@pytest.mark.parametrize("route", ["direct", "inherited", "overridden"])
@pytest.mark.parametrize("primitive, bad_kind", [
    pytest.param("process", '"continuous"', id="unregistered"),
    pytest.param("process", "null", id="null"),
    pytest.param("process", "true", id="boolean"),
    pytest.param("process", "[]", id="sequence"),
    pytest.param("machine", '"temporal"', id="machine"),
])
def test_rejects_invalid_source_process_kind(tmp_path, primitive, bad_kind, route):
    if primitive == "process":
        parent = _temporal_effect_pack(tmp_path)
        filename = "bleeding_process"
        fact_id = "fact:production:world:bleeding_process"
    else:
        parent = shutil.copytree(FACILITY_PACK, tmp_path / "facility")
        filename = "gate_latch"
        fact_id = "fact:facility:gate-03:latch"
    relative = Path("fact_types") / f"{filename}.yaml"
    path = parent / relative
    valid = path.read_text(encoding="utf-8")
    if primitive == "process":
        bad = valid.replace('  process_kind: "temporal"', f"  process_kind: {bad_kind}")
    else:
        bad = valid.replace('  primitive: "machine"', f'  primitive: "machine"\n  process_kind: {bad_kind}')
    assert valid != bad
    path.write_text(bad, encoding="utf-8")
    if route == "direct":
        selected, parents = parent, None
    else:
        extra = f'contents:\n  fact_types: ["{filename}"]\n' if route == "overridden" else ""
        selected, parents = _write_overlay(tmp_path, parent, extra, "county_siege_facility")
        if route == "overridden":
            (selected / relative).parent.mkdir()
            (selected / relative).write_text(valid, encoding="utf-8")

    with pytest.raises(RegistrationRejected) as error:
        load_pack(selected, handlers={}, parent_packs=parents)
    (violation,) = [row for row in error.value.violations if row.code == "facttype_process_kind_invalid"]
    assert (violation.target, Path(violation.file), violation.line) == (fact_id, path, 1)


@pytest.mark.parametrize("route", ["direct", "inherited", "overridden"])
@pytest.mark.parametrize("kind", ["temporal", "stepwise", None], ids=["temporal", "stepwise", "omitted"])
def test_accepts_valid_source_process_kind(tmp_path, route, kind):
    parent = _temporal_effect_pack(tmp_path)
    relative = Path("fact_types/bleeding_process.yaml")
    if kind != "temporal":
        manifest = parent / "pack.yaml"
        manifest_content = manifest.read_text(encoding="utf-8")
        manifest.write_text(
            manifest_content.replace('  temporal_effects: ["bleeding"]\n', "", 1), encoding="utf-8",
        )
        (parent / "temporal_effects/bleeding.yaml").unlink()
        fact = parent / relative
        updated_kind = "" if kind is None else f'  process_kind: "{kind}"\n'
        fact.write_text(
            fact.read_text(encoding="utf-8").replace('  process_kind: "temporal"\n', updated_kind, 1),
            encoding="utf-8",
        )
    if route == "direct":
        selected, parents = parent, None
    else:
        extra = 'contents:\n  fact_types: ["bleeding_process"]\n' if route == "overridden" else ""
        selected, parents = _write_overlay(tmp_path, parent, extra, "county_siege_facility")
        if route == "overridden":
            (selected / relative).parent.mkdir()
            shutil.copyfile(parent / relative, selected / relative)
    loaded = load_pack(selected, handlers={}, parent_packs=parents)
    assert loaded.registry.facts["fact:production:world:bleeding_process"].primitive == "process"

