import pytest

from app.gameplay.fact_type_registry import RegistrationRejected, Violation
from app.gameplay.rule_pack_validator import _reject_issues


def test_diagnostics_are_sorted_by_validation_phase_after_deduplication():
    issues = [
        Violation("facttype_owner_mismatch", "fact:semantic", "z.yaml", 9, "semantic"),
        Violation("pack_content_missing", "missing.yaml", "z.yaml", 2, "parse"),
        Violation("pack_schema_invalid", "schema", "a.yaml", 4, "schema"),
        Violation("facttype_owner_unknown", "fact:reference", "a.yaml", 8, "reference"),
        Violation("pack_content_undeclared", "extra.yaml", "a.yaml", 12, "suggestion"),
    ]

    with pytest.raises(RegistrationRejected) as error:
        _reject_issues(issues)

    assert [issue.code for issue in error.value.violations] == [
        "pack_content_missing",
        "pack_schema_invalid",
        "facttype_owner_unknown",
        "facttype_owner_mismatch",
        "pack_content_undeclared",
    ]


def test_phase_sorting_keeps_first_source_for_duplicate_diagnostics():
    issues = [
        Violation("facttype_owner_unknown", "fact:reference", "z.yaml", 20, "later"),
        Violation("facttype_owner_unknown", "fact:reference", "a.yaml", 3, "earlier"),
        Violation("pack_schema_invalid", "schema", "b.yaml", 1, "schema"),
    ]

    with pytest.raises(RegistrationRejected) as error:
        _reject_issues(issues)

    retained = error.value.violations[1]
    assert retained.code == "facttype_owner_unknown"
    assert retained.file == "a.yaml"
    assert retained.line == 3
