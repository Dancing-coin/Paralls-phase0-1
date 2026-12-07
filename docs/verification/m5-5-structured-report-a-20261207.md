# M5-5 structured validator report and cap

## Baseline and environment

- Baseline: `34b729d6d530b947be11b164002a3c277f3216c6` (the structured-report commit under verification).
- Python: `D:\python\python.exe`, 3.12.2.
- SQLite: 3.43.1.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Scope: add a compatible structured report accessor to `RegistrationRejected`, including Architecture v2 report fields, suppression counts, and a stable 200-visible-diagnostic cap.

## Implemented behavior

- Existing `.violations` and exception text remain available to callers.
- `RegistrationRejected.report()` returns `pack_resolution`, `result`, `counts`, `truncated`, and `violations`.
- Each report item carries `code`, `level`, `phase`, `fact_type`, `owner_ref`, `file`, `line`, `column`, `hint`, `suppressed`, and `doc_ref`. `suppressed_codes` is included when present.
- Counts describe the complete diagnostic set before the 200-item visible list is capped. Suppressed diagnostics contribute to `counts.suppressed`.
- The visible list is deterministic and keeps the first 200 diagnostics in the already-established phase/order sequence.
- No storage, Owner, FactType, event schema, integration, or B-owned file changed.

## Verified

Command:

```text
D:\python\python.exe -m pytest -q backend/tests/test_rule_pack_structured_report.py backend/tests/test_rule_pack_diagnostic_folding.py backend/tests/test_rule_pack_diagnostic_order.py backend/tests/test_rule_pack_diagnostic_dedup.py backend/tests/test_rule_pack_independent_diagnostics.py backend/tests/test_rule_pack_validator.py
```

Result: `165 passed, 1 warning`.

The report tests cover an empty pack-resolution input, a suppressed diagnostic with all formal fields, stable truncation at 200 visible entries, pre-cap counts, and compatibility of `.violations`.

## Static-only and uncovered

- Structured report consumers and JSON transport are static only. No existing report serializer was found, so the accessor is intentionally the smallest compatible API.
- Frozen selections for this exact commit were rerun with `docs/verification/absorb-main-3bf3418e/compare_selection.py` into `F:/paralls-verification/thread-a/m55-structured-report-frozen-20261207-01/`.
  - ownership: `selected=24 problems=0 improvements=0`
  - modifier: `selected=12 problems=0 improvements=0`
  - equipment: `selected=87 problems=0 improvements=0`
  - inventory: `selected=56 problems=0 improvements=0`
  - shared-replay: `selected=990 problems=0 improvements=0`
- These results are per the exact structured-report commit and are separate from the merged-state full backend evidence.
- Full backend, Harness all, live Unreal, deployment, complete siege, U7, U9, and integration transplant remain unverified. Existing U9 environment/domain failures remain recorded in coordination handoff.
- B does not need new code or facts for this validator unit. B still owns Morale reader publication and the remaining Morale session/Pool/checkpoint acceptance. Presence still requires its independent Facility/Production authority contract.

## Conclusion level

- **已验证**: report fields, suppression counts, 200-item cap, deterministic visible order, and existing validator compatibility through the focused test set.
- **仅静态**: report consumers and external serialization callers.
- **已验证**: frozen selections for this exact commit, with `24/12/87/56/990` selected nodes and zero problems/improvements.
- **未核实**: full backend, Harness, integration transplant, live/deployment paths.
- This evidence does not claim M5-5, U7, U9, Architecture v2, or the full migration is complete.
