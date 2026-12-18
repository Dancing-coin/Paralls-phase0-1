# M6-5 versioned Gate content at current A worktree

Date: 2026-12-11

## Baseline

- A branch: `thread-a/ownership-bond-followup-20261121`
- A HEAD during verification: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`
- The approved Gate-content commit `9a97a7282d80e94099009fafa14315900f92d444` is an ancestor of this HEAD.
- The worktree was mixed and uncommitted. This is current A-worktree evidence, not a clean checkout, a single-commit test, or integration verification.
- Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. `PYTHONPATH` pointed at the A `backend` directory.

## Approved content and source check

The project owner approved `gate-03` as the first formal versioned Facility content. The A branch packages declare durability/integrity bounds `0–100`, initial values `100`, breach hysteresis `40/45`, and `impact_kind:battering-ram@1` delta `-20`.

The configured package versions are `county_siege_facility@1.0.1` and `county_siege_morale_presence@1.0.3`. Their relevant source files are under `packs/county_siege_facility_1_0_1/` and `packs/county_siege_morale_presence_1_0_3/`.

## Verification

Command recorded at `F:/paralls-verification/thread-a/gate-versioned-content-current-a-794a83a0-20261211-01/command.txt`:

```powershell
D:\python\python.exe -B -m pytest -q backend/tests/test_m6_5_siege_runtime.py backend/tests/test_facility_integrity_runtime.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_information_production_wiring.py backend/tests/test_owner_declaration_registry.py backend/tests/test_rule_pack_validator.py backend/tests/test_package_migration_runtime.py -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\gate-versioned-content-current-a-794a83a0-20261211-01\pytest-temp
```

Result: `287 passed, 5 warnings in 9.43s`, exit code `0`.

Raw output and environment:

- `F:/paralls-verification/thread-a/gate-versioned-content-current-a-794a83a0-20261211-01/pytest.log`
- `F:/paralls-verification/thread-a/gate-versioned-content-current-a-794a83a0-20261211-01/environment.log`
- `F:/paralls-verification/thread-a/gate-versioned-content-current-a-794a83a0-20261211-01/exit-code.txt`

## Limits

The versioned content and its focused A-worktree behavior are verified. This does not establish that `integration` contains the package commit, that a production deployment loaded these package versions, or that a live Unreal siege used them. No integration or main ref was changed. Full backend result is separately recorded in `a-organization-qualification-outbox-full-backend-20261211.md` and remains failed.
