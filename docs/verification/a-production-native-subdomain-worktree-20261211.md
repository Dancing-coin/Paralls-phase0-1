# Production native subdomain activation in the A worktree

Date: 2026-12-11

## Scope and state

- A branch: `thread-a/ownership-bond-followup-20261121`.
- HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.
- Verification target: the current mixed, uncommitted A worktree. This is not an isolated-commit or clean-checkout result.
- Python `3.12.2`; SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Final focused-test evidence: `F:\paralls-verification\thread-a\production-native-subdomain-20261211-03\`.
- Selection evidence: `F:\paralls-verification\thread-a\production-native-subdomain-20261211-02\`.
- Bond route compatibility selection: `F:\paralls-verification\thread-a\production-native-subdomain-20261211-04\`.

## Change

`m6_5_siege_runtime.py` keeps `MORALE_OWNER_DOMAINS` limited to Morale and Presence. `M6_5_OWNER_DOMAINS` adds Production's `facility_impact` subdomain for the current package version.

The production deployment archive contains several historical versions, so `package_migration_runtime.py` now accepts optional `owner_domains_by_package` overrides keyed by `PackageRef`. `main.py` activates the Production mapping only for `county_siege_morale_presence@1.0.3`; historical versions use the prior mapping. The deployment test checks that the current package archive contains the Production subdomain.

The Pack model identity, persisted event meaning, and historic package files were not changed.

The pre-existing `test_facility_impact_activates_production_native_subdomain` checks that the current package compiles `facility_gate_impact@1` under Production and constrains its write set to `fact:facility:gate-03:*`. The older package tests continue loading with the prior domain map.

## Verification

The A worktree import path and environment were checked with:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
F:\codex-temp\thread-a-python312\Scripts\python.exe -c "import sqlite3,sys,app; print('python='+sys.version.split()[0]); print('sqlite='+sqlite3.sqlite_version); print('app='+app.__file__)"
```

Output:

```text
python=3.12.2
sqlite=3.43.1
app=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py
```

Focused command:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\production-native-subdomain-20261211-03\pytest-temp backend/tests/test_owner_declaration_registry.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_package_migration_runtime.py
```

Raw result: `84 passed, 6 warnings in 3.01s`, exit code `0`. The full pytest output is in `focused.log` and the exit code is in `focused.exit-code.txt` under the final focused-test evidence root.

Frozen production-wiring selection command:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\absorb-main-3bf3418e\compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection F:\codex-temp\paralls-v2-thread-a-bond-20261121\docs\verification\selection\m6-5-production-wiring.json --output F:\paralls-verification\thread-a\production-native-subdomain-20261211-02\selection-production
```

Raw result: `selected=6 problems=0 improvements=0`, exit code `0`. Batch output and machine-readable results are retained under `selection-production/batch-0000/`.

The M5-3 package migration selection returned `selected=23 problems=0 improvements=0`, exit code `0`. Batch output and machine-readable results are retained under `selection-migration/batch-0000/`.

The Bond private WebSocket read-route selection returned `selected=5 problems=0 improvements=0`, exit code `0`. Raw output is under `F:\paralls-verification\thread-a\production-native-subdomain-20261211-04\selection-bond-route\batch-0000\`.

## Status and limits

- **Verified in the mixed A worktree:** current 1.0.3 Production native subdomain compilation through both the default package path and version-pinned deployment archive, with historical package loading retained by the focused tests above.
- **Static only:** the registered Production subdomain still lacks a complete formal top-level Owner declaration and invariant closure. No integration or clean-checkout result was produced.
- **Still awaiting authoritative input:** Presence's formal cross-fact invariant. The active Presence model remains outside this subdomain activation.
- The broader Production/Presence Owner closure and target-two standards are not complete. Full backend, Harness all, integration, and M8 were not run here.
- No commit, push, merge, or ref update occurred.
