# M5-5 dependency folding on A

## Baseline and scope

- Baseline: `d8306b0fa8c464fa1d65b36abe70c6d239235e4e`.
- Python: 3.12.2 from `D:\python\python.exe`.
- SQLite: 3.43.1.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Scope: deterministic dependency folding in the existing `load_pack` rejection path. `Violation` gained backward-compatible `suppressed` and `suppressed_codes` fields. No storage, Owner, FactType, or event schema changes.

## Implemented behavior

- Diagnostics remain deduplicated by `(code, target)` and ordered by validation phase.
- Explicit dependencies fold only non-actionable downstream diagnostics into the root diagnostic.
- Structural schema failures suppress downstream semantic diagnostics, while `pack_defines_primitive` remains independently visible.
- Unknown event-schema references keep independent FactType identity diagnostics visible.
- Inherited authority override diagnostics suppress the derived `facttype_owner_unknown` registry consequence.
- Suppressed codes are deterministic and retained on the root `Violation`.

## Verification

Command, from the A worktree with `PYTHONPATH` set to its `backend` directory:

```text
D:\python\python.exe -m pytest -q backend/tests/test_rule_pack_diagnostic_folding.py backend/tests/test_rule_pack_diagnostic_order.py backend/tests/test_rule_pack_diagnostic_dedup.py backend/tests/test_rule_pack_independent_diagnostics.py backend/tests/test_rule_pack_validator.py
```

Result: `162 passed, 1 warning`.

The frozen selections were previously run at `F:\paralls-verification\thread-a\m5-5-dependency-folding-20261207-01` with `compare_selection.py`:

```text
ownership     selected=24 problems=0 improvements=0
modifier      selected=12 problems=0 improvements=0
equipment     selected=87 problems=0 improvements=0
inventory     selected=56 problems=0 improvements=0
shared-replay selected=990 problems=0 improvements=0
```

The selection run used the A worktree source and did not modify `integration` or `main`.

## Coverage and status

- Verified: folding, deterministic suppression metadata, independent schema/identity diagnostics, existing validator behavior, and frozen selections.
- Static only: structured report consumers, 200-item cap/counts, complete dynamic caller inventory, deployment, live Unreal, and complete siege.
- U1-U6: inherited or bounded evidence only. U7 and U8 remain incomplete. U9 remains blocked by the previously recorded Character-agent, Population, Git-environment, and Harness/Godot failures. U10 actual integration transplant remains unverified. U11 covers this unit's registered tests.
- Full backend and Harness all were not rerun for this unit. Existing failures remain recorded in the coordination handoff.
- No new B input is required for this validator-only unit.

## Known boundary

This unit does not claim completion of M5-5, Architecture v2, U7, U9, or the full migration. The remaining M5-5 structured-report and cap/count work is separate.
