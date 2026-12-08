# Ownership Native Subdomain Registry — A Verification

## Scope

This slice registers the existing `credential_reference` Resolver as a native subdomain of Owner `Ownership`. It preserves Ownership's stewarded top-level classification, the existing `credential_command@1` model, `fact:credential:*:link`, and the legacy `Credential` compatibility entry. It does not define the outstanding Ownership Bond FactType or its visibility contract.

## Baseline and environment

- A source commit before this working-tree change: `7f410085fab447992ef5251ff2d81cf7896a06ff`.
- Python: `D:\python\python.exe`, version `3.12.2`.
- SQLite: `3.43.1`.
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121-independent\backend`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121-independent\backend\app\__init__.py`.
- Pytest `TEMP`, `TMP`, `TMPDIR`, basetemp, comparison output, and raw logs were directed to F:.

## Implementation

- `OwnerNativeSubdomain` and `REGISTERED_OWNER_NATIVE_SUBDOMAINS` explicitly bind `Ownership` + `credential_reference` to `credential_command@1` and `fact:credential:*:link`.
- `load_credential_pack` supplies the Owner/domain pair to the existing pack loader.
- The registry checks active subdomain identity, package Owner presence, FactType write coverage, Resolver presence and Owner identity, and Resolver output coverage. The compiled registry exposes only the active immutable subdomain declarations.
- Direct `load_pack` calls without an Owner/domain activation continue to load the legacy fixture without applying the v2 subdomain contract.

## Verification

The initial RED run for `test_credential_pack_activates_registered_ownership_native_subdomain` failed on the expected missing declaration assertion. Before implementation, the two rejection vectors also failed to produce the new missing-Resolver and Owner-mismatch diagnostics. Raw logs are in `F:\paralls-verification\thread-a\owner-native-subdomain-20261208-01\red.log` and `F:\paralls-verification\thread-a\owner-native-subdomain-20261208-02\red.log`.

After implementation and source freeze, the focused command

```powershell
& 'D:\python\python.exe' -m pytest backend/tests/test_owner_declaration_registry.py backend/tests/test_credential_reference_chain.py backend/tests/test_credential_facttype_rejections.py backend/tests/test_credential_fact_type_registry.py backend/tests/test_rule_pack_validator.py -q --basetemp F:\paralls-verification\thread-a\owner-native-subdomain-20261208-06\pytest-tmp
```

returned `208 passed, 1 warning`, exit `0`. The warning is the existing Starlette `httpx` deprecation from `backend/tests/conftest.py:7`. Raw output is `F:\paralls-verification\thread-a\owner-native-subdomain-20261208-06\focused.log`.

Frozen selections from `docs/verification/absorb-main-3bf3418e/` were run with `compare_selection.py` against the stable source state:

| Selection | Result |
|---|---|
| Ownership | `selected=24 problems=0 improvements=0` |
| shared-replay | `selected=990 problems=0 improvements=0` |

Raw outputs are under `F:\paralls-verification\thread-a\owner-native-subdomain-20261208-07\ownership\` and `F:\paralls-verification\thread-a\owner-native-subdomain-20261208-07\shared-replay\`, with console summaries in the parent directory. One earlier shared-replay run was interrupted after a code edit occurred during execution. Its results are invalid and retained separately under `F:\paralls-verification\thread-a\owner-native-subdomain-20261208-05\`.

`git diff --check` passed. Full backend, Harness all, deployment, live Unreal, complete siege, U7/U9 and full M1-1 acceptance were not run.

## Classification

- **Verified:** explicit subdomain activation through `load_credential_pack`, missing Resolver rejection, Resolver Owner mismatch rejection, write-pattern rejection, focused Credential/registry tests, frozen Ownership and shared-replay selections.
- **Static-only:** Formal Owner classification remains stewarded; no new v2 Owner was added. The existing credential package's read/write shape was inspected at its package and call sites.
- **Open:** Ownership Bond FactType, production Bond package, Bond visibility/read-as contract, complete M1-1/U1–U11, full backend, Harness all, deployment, live Unreal, complete siege, U7 and U9.

## B Morale report received on 2026-12-08

B reports its Morale reader result at local commit `8600f7f30b5cdaed94707ca2a6362a489633b5f0`, not pushed, with focused `176 passed, 6 warnings`, Morale selection `9/0/0`, and frozen selections `24/12/87/56/990` at zero differences. This report was supplied by the user and was not rerun from that B source tree in this slice. It removes the request for additional Organization qualification input from A. B still reports production session/actor binding, delivery-aware principal propagation, and Pool checkpoint + tail verification as remaining U7 work. No Morale input is required from B for this Ownership subdomain slice.
