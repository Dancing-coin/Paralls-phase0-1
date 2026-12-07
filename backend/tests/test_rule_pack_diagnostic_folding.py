import pytest

from app.gameplay.fact_type_registry import RegistrationRejected, Violation
from app.gameplay.rule_pack_validator import _reject_issues


def test_earlier_schema_failure_suppresses_later_semantic_failure_for_target():
    issues = [
        Violation("pack_schema_invalid", "fact:gate:west:durability", "gate.yaml", 8, "schema"),
        Violation("facttype_owner_mismatch", "fact:gate:west:durability", "gate.yaml", 8, "owner"),
    ]

    with pytest.raises(RegistrationRejected) as error:
        _reject_issues(issues)

    assert len(error.value.violations) == 1
    violation = error.value.violations[0]
    assert violation.code == "pack_schema_invalid"
    assert violation.suppressed == 1
    assert violation.suppressed_codes == ("facttype_owner_mismatch",)


def test_reference_failure_suppresses_semantic_failure_but_keeps_other_target():
    issues = [
        Violation("facttype_owner_unknown", "fact:gate:west:durability", "gate.yaml", 8, "owner"),
        Violation("facttype_owner_mismatch", "fact:gate:west:durability", "gate.yaml", 8, "derived"),
        Violation("facttype_owner_mismatch", "fact:gate:east:durability", "gate.yaml", 9, "derived"),
    ]

    with pytest.raises(RegistrationRejected) as error:
        _reject_issues(issues)

    assert [(v.target, v.code) for v in error.value.violations] == [
        ("fact:gate:west:durability", "facttype_owner_unknown"),
        ("fact:gate:east:durability", "facttype_owner_mismatch"),
    ]
    assert error.value.violations[0].suppressed_codes == ("facttype_owner_mismatch",)


def test_same_phase_diagnostics_are_not_folded():
    issues = [
        Violation("pack_key_duplicate", "entry", "a.yaml", 2, "duplicate"),
        Violation("pack_scalar_invalid", "entry", "a.yaml", 3, "scalar"),
    ]

    with pytest.raises(RegistrationRejected) as error:
        _reject_issues(issues)

    assert len(error.value.violations) == 2
    assert all(v.suppressed == 0 for v in error.value.violations)
