from app.gameplay.fact_type_registry import RegistrationRejected, Violation


def _violation(code: str, target: str = "fact:facility:gate-03:durability", line: int = 42) -> Violation:
    return Violation(code, target, "packs/demo/gate.yaml", line, "fix the declared value")


def test_report_exposes_architecture_v2_fields_and_suppressed_counts():
    error = Violation(
        "facttype_owner_unknown",
        "fact:facility:gate-03:durability",
        "packs/demo/gate.yaml",
        42,
        "reference a registered Owner ID",
        suppressed=2,
        suppressed_codes=("facttype_combine_invalid", "owner_overlaps_owner"),
        phase="reference",
        column=3,
        owner_ref="Production",
        doc_ref="03-事实类型/04-FactType完整schema.md#rejection-codes",
    )
    report = RegistrationRejected([error]).report(
        pack_resolution=[{"pack_id": "demo", "pack_version": "1.0.0"}]
    )

    assert report["pack_resolution"] == [{"pack_id": "demo", "pack_version": "1.0.0"}]
    assert report["result"] == "rejected"
    assert report["counts"] == {"error": 1, "warning": 0, "info": 0, "suppressed": 2}
    assert report["truncated"] is False
    assert report["violations"] == [{
        "code": "facttype_owner_unknown",
        "level": "error",
        "phase": "reference",
        "fact_type": "fact:facility:gate-03:durability",
        "owner_ref": "Production",
        "file": "packs/demo/gate.yaml",
        "line": 42,
        "column": 3,
        "hint": "reference a registered Owner ID",
        "suppressed": 2,
        "doc_ref": "03-事实类型/04-FactType完整schema.md#rejection-codes",
        "suppressed_codes": ["facttype_combine_invalid", "owner_overlaps_owner"],
    }]


def test_report_is_stably_capped_at_two_hundred_visible_violations():
    report = RegistrationRejected([
        _violation(f"facttype_visibility_missing_{index}", line=index)
        for index in range(201)
    ]).report()

    assert report["truncated"] is True
    assert len(report["violations"]) == 200
    assert report["counts"] == {"error": 201, "warning": 0, "info": 0, "suppressed": 0}
    assert report["violations"][0]["line"] == 0
    assert report["violations"][-1]["line"] == 199


def test_existing_violations_attribute_remains_available():
    rejection = RegistrationRejected([_violation("pack_schema_invalid")])

    assert rejection.violations[0].code == "pack_schema_invalid"
    assert rejection.report()["violations"][0]["phase"] == "schema"
