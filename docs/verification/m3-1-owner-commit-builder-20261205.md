# M3-1 OwnerCommitBuilder adoption

## Scope and status

This unit routes the existing Ownership and Credential append-batch construction through `OwnerCommitBuilder.build`. Pool already uses the builder. The builder remains limited to assembling the shared append-batch envelope. Domain-specific digest, revision naming, and idempotency semantics stay with each authority service.

Changed paths are `backend/app/gameplay/ownership_runtime.py`, `backend/app/gameplay/credential_runtime.py`, and their corresponding runtime tests. No event type, schema, payload, or persistent event meaning changed. The change is behavior-preserving by contract.

The implementation commit is `3a064f4f9ba0fc719602548f0695291b9ec5277c`, suitable for independent rollback. It is marked **待门禁**. The frozen selections have no regressions. The backend full suite has five failures, all reproduced unchanged at parent `a28f5b05c2d1c1a1e68e6378afcdd32fdd002624`, so the full-suite gate is recorded as baseline-failing rather than passing.

## Implementation and test evidence

- TDD RED output: `F:/paralls-verification/thread-a/owner-builder-m3-1-20261205-red/raw-output.txt`; both new adoption tests failed before the implementation change.
- Focused GREEN output: `F:/paralls-verification/thread-a/owner-builder-m3-1-20261205-green-02/raw-output.txt`; `45 passed, 2 warnings`.
- A preceding focused run had one test-fixture error because the Ownership principal was assumed to be `owner:ownership`. The test was corrected to use `service._PRINCIPAL`; the failed run remains at `F:/paralls-verification/thread-a/owner-builder-m3-1-20261205-green/raw-output.txt`.
- The builder's production call sites are `pool_runtime.py:663`, `ownership_runtime.py:505`, and `credential_runtime.py:460`.

## Environment

- Python: `3.12.2` at `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`.
- `PYTHONPATH`: `F:/codex-temp/a-pool-foundation-20261204/backend`.
- `app.__file__`: `F:/codex-temp/a-pool-foundation-20261204/backend/app/__init__.py`.
- SQLite: `3.43.1`.
- Verification output root: `F:/paralls-verification/thread-a/owner-builder-m3-1-20261205-01/`.

## Frozen selection results

Each selection ran serially with `docs/verification/absorb-main-3bf3418e/compare_selection.py`. Exact output is in `raw-output.txt`.

| Selection | selected | problems | improvements | Result |
|---|---:|---:|---:|---|
| ownership | 24 | 0 | 0 | Matches frozen baseline |
| modifier | 12 | 0 | 0 | Matches frozen baseline |
| equipment | 87 | 0 | 0 | Matches frozen baseline |
| inventory | 56 | 0 | 0 | Matches frozen baseline |
| shared-replay | 990 | 0 | 0 | Matches frozen baseline |
| life_state | 12 | 0 | 0 | Matches frozen baseline |
| m2-2-organization-qualification | 33 | 0 | 0 | Matches frozen baseline |

## Backend full-suite result

The required backend test directory was run serially from the worktree root with:

```text
F:/codex-temp/paralls-g0-py312/Scripts/python.exe -m pytest backend/tests -v
```

Result: `10532 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings` in `1440.97s`, exit code 1. Full raw output is `F:/paralls-verification/thread-a/owner-builder-m3-1-20261205-01/backend-full-pytest-raw.txt`.

The same five failing node IDs were rerun at parent `a28f5b05c2d1c1a1e68e6378afcdd32fdd002624`. All five failed there as well. Baseline raw output is `F:/paralls-verification/thread-a/owner-builder-m3-1-20261205-01/baseline-failures-pytest-raw.txt`.

| Failing node | Parent-baseline finding |
|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | Missing Python `tokenizers` dependency in the frozen environment |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot probe cannot resolve `CharacterMotor` and then reports dependent GDScript type inference errors |
| `test_population_cold_ready_gate.py::test_cold_ready` | `KeyError` for absent `resource_bounds` in generated report |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | Child fixture generation fails because `GIT_CONFIG_VALUE_0` is missing from inherited Git config environment |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Godot probe cannot resolve `CharacterEmbodimentAssetRegistry` and dependent inferred local types |

These failures are existing at the immediate parent and lie outside this unit's changed paths. Their reproduction does not make the full suite pass. Two exploratory invocations were also retained: running all pytest discovery from `backend/` caused 54 collection errors because repository-root `scripts` was not importable; running repository-root discovery included `scripts/verification/tests` and failed collection because `jsonschema` is unavailable. The backend-only command above avoids both scope mismatches.

## Gate and DoD accounting

- G1 scope: **verified**. Only A-owned Ownership/Credential runtime and tests changed.
- G2 claims: **not applicable**. No known baseline failure contract was changed.
- G3 visibility: **not applicable**. No event schema or event type changed.
- G4 U1–U10: **not a domain migration unit**. No domain migration DoD is claimed by this shared mechanism adoption.
- G5 regression: **selection comparisons verified with zero differences**. Backend full suite is **baseline-failing**, with the same five failures at the parent.
- G6 secrets: no secret-bearing content was introduced; no dedicated repository-wide secret scan was run.
- G7 selection registration: **not applicable** to a shared mechanism adoption. All seven already registered relevant selections were run.
- Commit SHA and branch push SHA are recorded in `daily/2026-12-05.md` after commit.

This evidence does not claim all backend tests pass or Architecture v2 completion.
