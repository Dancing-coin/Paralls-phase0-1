# M1-3 Morale Owner declaration

Date: 2026-11-29

## Scope

This increment registers and compiles the formal L3 declaration for the native Morale subdomain. It does not complete M1-3 or declare all Architecture v2 Owner migrations complete. The Morale declaration uses the approved `MORALE_D8_NARROW@1` invariant reference and preserves the existing resolver calculation, command behavior, FactType identity, and persisted event schemas.

`REGISTERED_OWNER_DECLARATIONS` is immutable. Each compiled registry exposes an immutable declaration mapping. The rule-pack loader activates a declaration only when the package binds the Owner to its declared domain and contains its registered Resolver. This retains historical Morale package versions 1.0.0 and 1.0.1, which predate the Resolver, while version 1.0.2 validates its Morale FactType, Resolver output, and handled command. Other Owners without declarations remain compatible, including legacy `Credential`.

## Environment

- Branch: `thread-a/ownership-bond-followup-20261121`.
- Pre-change HEAD: `d0c29284`; `integration` was not changed.
- Python: `D:\Temp\paralls-g0-py312\Scripts\python.exe`, version `3.12.2`.
- SQLite: `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Selection outputs and pytest logs are under `F:\paralls-verification\thread-a\`.

## Changed paths

- `backend/app/gameplay/fact_type_registry.py`
- `backend/app/gameplay/rule_pack_validator.py`
- `backend/tests/test_owner_declaration_registry.py`
- `docs/verification/selection/m1-3-pool.json`
- `docs/superpowers/specs/2026-11-29-architecture-v2-morale-owner-declaration-design.md`
- `docs/superpowers/plans/2026-11-29-architecture-v2-morale-owner-declaration-implementation-plan.md`
- This evidence file and the coordination board, handoff, and daily record.

## Verification

- TDD RED ran `D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend\tests\test_owner_declaration_registry.py` before implementation. It returned `6 failed, 2 warnings`; the failures were explicit missing `owner_declarations`, `OwnerDeclaration`, and declaration registry assertions. Raw output: `F:\paralls-verification\thread-a\m1-3-owner-declaration-red-20261129-01\pytest-red.log`.
- Focused compatibility and behavior command: `D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend\tests\test_package_migration_runtime.py backend\tests\test_siege_information_runtime.py backend\tests\test_owner_declaration_registry.py backend\tests\test_rule_pack_validator.py backend\tests\test_m6_5_siege_runtime.py`. Result: `235 passed, 6 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m1-3-owner-declaration-compat-recheck-20261129-01\pytest.log`.
- The M1-3 Pool selection returned `selected=48 problems=0 improvements=0`. Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay returned `24/12/87/56/990` selected nodes, each with zero problems and improvements. Raw outputs are under `F:\paralls-verification\thread-a\m1-3-owner-declaration-final-selections-20261129-01\`.
- The backend full suite ran with a deep F-drive pytest temp root and returned `10,882 passed, 34 failed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, in `1387.68s`. Raw output: `F:\paralls-verification\thread-a\m1-3-owner-declaration-backend-full-final-20261129-01\pytest-full.log`.
- Twelve session-store failures from that full run were rerun with a short F-drive temp root. The session-store and SQLite session files returned `37 passed, 2 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m1-3-owner-declaration-short-temp-probe-20261129-01\pytest.log`.
- The remaining 22 full-suite failures were rerun with the short temp root. Result: `43 passed, 5 failed, 2 warnings`, exit `1`. The remaining nodes were the token-budget test, Task45 Godot probe, `cold_ready`, recovery measurement, and Task8 registry probe. Their diagnostics respectively report missing `tokenizers`, existing Godot resource/type resolution failures, a pre-existing cold-ready bound assertion, malformed injected `GIT_CONFIG_VALUE_0`, and a missing `CharacterEmbodimentAssetRegistry` script type. Raw output: `F:\paralls-verification\thread-a\m1-3-owner-declaration-short-temp-regression-20261129-01\pytest.log`.
- The initial full run immediately after implementation exposed an API compatibility regression because `FactTypeRegistry.__init__` required the new argument. That constructor now defaults declarations to an empty immutable mapping. All 15 PackageMigration tests and the Information projection test passed in the final full run and focused rerun. No persistent event schema or package migration behavior changed.

The B branch tip `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9` was not merged or cherry-picked. A's code already contains equivalent Information event-time and checkpoint-tail replay behavior, as recorded in `docs/verification/m6-5-information-frozen-selection-20261129.md`; the Information and frozen replay selections were rerun above.

## Unit DoD status

| Item | Status | Evidence or remaining gap |
|---|---|---|
| U1 Owner declaration and classification | Partial | The Morale D8 native subdomain declaration follows the formal stewarded-to-native Resolver exception. Other Owners remain undeclared. |
| U2 FactType declaration | Verified for the current Morale package | The v1.0.2 Morale Pool FactType compiles against the Owner write pattern. |
| U3 Event schema and graph visibility | Existing Pool evidence applies | Pool event registration and graph projection were verified in the prior M1-3 P-3 evidence. No event schema changed here. |
| U4 Shared mechanism | Verified for the tested package path | Morale package compilation uses the existing FactType/Resolver registry and command catalog. |
| U5 R1/R2/R3 | Existing M1-3 evidence applies | Exact retry, corrupt receipt rejection, and checkpoint-free durable full replay were previously verified for Pool. |
| U6 Reader inventory | Partial | Existing A-side inventory remains; external consumers and deployment readers remain unverified. |
| U7 Subject reads and visibility | Partial | The package's faction visibility remains. A subject-facing Morale read path remains absent. |
| U8 Package settings and Resolver | Verified for Morale v1.0.2 | The registered Morale Resolver and command agree with the compiled declaration. Historical package versions remain loadable. |
| U9 Migration probe and baseline | Partial | M1-3 and frozen selections have zero differences. The wider Architecture v2 success-standard migration probe remains outstanding. |
| U10 Evidence and changed paths | Verified | Changed paths and exact verification outputs are listed here. |
| U11 Registered test selection | Verified for this increment | `m1-3-pool.json` includes all 13 Owner declaration regression nodes; the 49-node comparison has zero differences. |

## Status

## Current-Tip Recheck

After the initial evidence run, code review found that an active Owner declaration could name a command absent from the loaded package catalog. A regression test failed before the fix with only `owner_resolver_missing`; the compiler now rejects the missing command with `owner_command_missing`. The formal Owner definition permits a stewarded Owner to grow a Resolver-bearing native subdomain. Morale's D8 refold is such a subdomain, while Formation remains stewarded.

- RED: `test_owner_declaration_rejects_declared_command_missing_from_active_package` failed before the implementation change. Raw output: `F:/paralls-verification/thread-a/m1-3-owner-declaration-command-missing-red-20261129-01/pytest-red.log`.
- Focused current-tip tests returned `236 passed, 6 warnings`; Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified. Raw output: `F:/paralls-verification/thread-a/m1-3-owner-declaration-command-missing-green-20261129-01/pytest.log`.
- M1-3 selection returned `selected=49 problems=0 improvements=0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, all zero differences. Information checkpoint/runtime/production-wiring tests returned `35 passed, 6 warnings`; `siege_information` returned `28/0/0`. Raw outputs are under `F:/paralls-verification/thread-a/m1-3-owner-declaration-command-missing-selections-20261129-01/` and `F:/paralls-verification/thread-a/information-b-replay-current-tip-20261129-01/`.
- Current backend full suite returned `10,898 passed, 19 failed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, in `1399.44s`. With the shorter F-drive temporary root, the 19 failed node IDs returned `14 passed, 5 failed`, exit `1`. The five remaining failures were: missing optional `tokenizers`; Godot could not resolve `CharacterMotor`; the known `cold_ready` readiness-bound assertion; `recovery_owner_probe` received malformed injected `GIT_CONFIG_VALUE_0`; and Godot could not resolve `CharacterEmbodimentAssetRegistry`. This short-path diagnostic does not change the full-suite result to a pass. Full raw log: `F:/paralls-verification/thread-a/m1-3-owner-declaration-current-full-20261129-01/pytest-full.log`; first short-path rerun: `F:/paralls-verification/thread-a/ownerdecl-short-20261129-02/pytest-short-temp.log`; shorter-path rerun: `F:/paralls-verification/thread-a/shrt01/pytest.log`.
- `git diff --check` passed. The final P-1 scan covers the code commit and documentation additions across five credential-pattern families. It reports `credential-pattern-hits=0`; raw output: `F:/paralls-verification/thread-a/m1-3-owner-declaration-final-check-20261129-03/p1-scan.log`.

Code/test/selection commit: `f3b3e9c0`; loader activation commit: `639d2173`. Both commits are required for the complete unit.

The implementation uses `kind: native` for the Morale D8 subdomain because its dedicated Resolver computes and writes the owned Morale fact. This follows the formal Owner definition's explicit stewarded-to-native subdomain exception; Formation remains stewarded. M1-3 and the backend full suite remain incomplete. Production scheduling/content, subject-facing Morale reads, external consumers, complete migration probes, deployment Gate values, live Unreal transport, and a complete siege execution remain unverified. `integration` was not modified.
