from pathlib import Path
import shutil

import pytest

from app.gameplay.fact_type_registry import RegistrationRejected
from app.gameplay.rule_pack_validator import load_pack
from test_rule_pack_validator import HANDLERS, PACK, _write_overlay


@pytest.mark.parametrize(("channel", "fact_class", "learners", "valid"), [
    pytest.param("direct", "private", "[]", False, id="empty-direct"),
    pytest.param("report", "private", "[]", False, id="empty-report"),
    pytest.param("direct", "private", '["role:credential_authority"]', True, id="direct-with-learner"),
    pytest.param("none", "debug_only", "[]", True, id="debug-without-learner"),
])
@pytest.mark.parametrize("inherited", [False, True], ids=["direct", "parent"])
def test_pack_requires_learners_for_declared_delivery_channel(
    tmp_path, channel, fact_class, learners, valid, inherited,
):
    declared = shutil.copytree(PACK, tmp_path / "declared")
    fact_path = declared / "fact_types/credential_link.yaml"
    source = fact_path.read_text(encoding="utf-8")
    for old, new in (
        ('class: "private"', f'class: "{fact_class}"'),
        ('learnable_by: ["role:credential_authority"]', f"learnable_by: {learners}"),
        ('channel: "direct"', f'channel: "{channel}"'),
    ):
        assert old in source
        source = source.replace(old, new, 1)
    fact_path.write_text(source, encoding="utf-8")
    directory, parents = _write_overlay(tmp_path, declared) if inherited else (declared, None)

    if valid:
        loaded = load_pack(directory, handlers=HANDLERS, parent_packs=parents)
        assert loaded.registry.facts["fact:credential:*:link"].visibility["channel"] == channel
        return

    with pytest.raises(RegistrationRejected) as error:
        load_pack(directory, handlers=HANDLERS, parent_packs=parents)

    (violation,) = error.value.violations
    assert (violation.code, violation.target, violation.line) == (
        "facttype_visibility_combination_invalid", "fact:credential:*:link", 1,
    )
    assert Path(violation.file) == fact_path


@pytest.mark.parametrize(
    ("extra", "code"),
    [
        pytest.param("role:", "facttype_selector_invalid", id="empty-reference"),
        pytest.param("group_of(group_of(self))", "facttype_selector_nesting_invalid", id="nested-group"),
        pytest.param("role:reviewer", None, id="valid-role"),
    ],
)
@pytest.mark.parametrize("narrowed", [False, True], ids=["direct", "narrowed"])
def test_source_learner_syntax(tmp_path, extra, code, narrowed):
    parent = shutil.copytree(PACK, tmp_path / "parent")
    rel = Path("fact_types/credential_link.yaml")
    path = parent / rel
    baseline = path.read_text(encoding="utf-8")
    old = 'learnable_by: ["role:credential_authority"]'
    assert old in baseline
    path.write_text(
        baseline.replace(old, f'learnable_by: ["role:credential_authority", "{extra}"]', 1),
        encoding="utf-8",
    )

    target, parents = parent, None
    if narrowed:
        target, parents = _write_overlay(
            tmp_path, parent, 'contents:\n  fact_types: ["credential_link"]\n',
        )
        (target / rel).parent.mkdir()
        (target / rel).write_text(baseline, encoding="utf-8")
    if code:
        with pytest.raises(RegistrationRejected) as caught:
            load_pack(target, handlers=HANDLERS, parent_packs=parents)
        (violation,) = caught.value.violations
        assert (violation.code, violation.target, Path(violation.file), violation.line) == (
            code, "fact:credential:*:link", path, 1,
        )
    else:
        loaded = load_pack(target, handlers=HANDLERS, parent_packs=parents)
        expected = ("role:credential_authority",) if narrowed else ("role:credential_authority", extra)
        assert loaded.registry.facts["fact:credential:*:link"].visibility["learnable_by"] == expected
