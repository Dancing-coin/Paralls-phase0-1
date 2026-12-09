# M3-3 A-owned replay coverage at current A source

## Source and environment

- A worktree: `F:\codex-temp\a-bond-graph-projection-20261209`
- Branch: `thread-a/ownership-bond-projection-20261209`
- HEAD: `38dd50f7d5cd73a689de4c186462cfd5217c1f30`
- Working tree: dirty. The focused test result is attributed to the worktree, not a clean commit.
- Python: `3.12.2`, executable `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\a-bond-graph-projection-20261209\backend\app\__init__.py`
- `PYTHONPATH`: `F:\codex-temp\a-bond-graph-projection-20261209\backend`; `TMP`, `TEMP`, `TMPDIR` and pytest `--basetemp` all point under the raw F-drive output directory.
- Raw output: `F:\paralls-verification\thread-a\m33-owner-replay-a-current-38dd50f7-20261209-01\`

## Focused command and result

The command covered `test_owner_runtime_base.py`, `test_owner_commit_builder.py`, Ownership runtime and Bond lifecycle/checkpoint/replay, Credential runtime/replay-integrity/checkpoint/reference-chain/reference-rebuild/retry/declared-consumer paths, Credential-to-Land-right revision vectors, Adventure reference and closure evidence, Holdings runtime, Pool runtime, and package migration runtime.

```text
F:\codex-temp\paralls-g0-py312\Scripts\python.exe -m pytest -q --basetemp F:\paralls-verification\thread-a\m33-owner-replay-a-current-38dd50f7-20261209-01\pytest-temp backend/tests/test_owner_runtime_base.py backend/tests/test_owner_commit_builder.py backend/tests/test_ownership_runtime.py backend/tests/test_ownership_bond_lifecycle.py backend/tests/test_ownership_checkpoint.py backend/tests/test_g1_ownership_replay.py backend/tests/test_credential_runtime.py backend/tests/test_credential_replay_integrity.py backend/tests/test_credential_checkpoint.py backend/tests/test_credential_reference_chain.py backend/tests/test_credential_reference_rebuild.py backend/tests/test_credential_reference_v2_retry.py backend/tests/test_credential_declared_replay_consumers.py backend/tests/test_credential_v2_land_right_revision_vector.py backend/tests/test_adventure_basic_reference.py backend/tests/test_adventure_basic_closure_evidence.py backend/tests/test_holdings_runtime.py backend/tests/test_pool_runtime.py backend/tests/test_package_migration_runtime.py
```

Result: **289 passed, 2 warnings**, exit code 0. The two warnings are the existing Starlette/httpx and anyio deprecation warnings. Exact command output is in `pytest.log`; the import and environment check is in `environment.log`; `exit-code.txt` contains `0`.

## Selection evidence

Added `docs/verification/selection/m3-3-a-owner-replay.json` with 18 representative receipt-integrity and domain-replay nodes. The initial dirty-worktree comparison returned `selected=18 problems=0 improvements=0`, exit 0. Its original raw output remains in `F:/paralls-verification/thread-a/m33-a-owner-replay-selection-38dd50f7-20261209-01/` and is not attributed to a commit.

The manifest-only commit is `693e5466c9686abd6d9d839f5191ff388134180e`, parent `38dd50f7d5cd73a689de4c186462cfd5217c1f30`. A clean detached checkout of that exact commit reran the frozen comparator and returned `selected=18 problems=0 improvements=0`, exit 0. Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the detached verification worktree were verified. Raw comparison output is `F:/paralls-verification/thread-a/m33-a-owner-replay-selection-693e5466-20261209-01/`; console/environment transcript and exit code are in `F:/paralls-verification/thread-a/m33-a-owner-replay-selection-693e5466-20261209-01-temp/`. The commit adds only the manifest and is independently selectable from the tested code parent.

Comparator command:

```text
F:\codex-temp\paralls-g0-py312\Scripts\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\a-bond-graph-projection-20261209 --selection F:\codex-temp\a-bond-graph-projection-20261209\docs\verification\selection\m3-3-a-owner-replay.json --output F:\paralls-verification\thread-a\m33-a-owner-replay-selection-38dd50f7-20261209-01
```

The separate clean detached checkout at exact code SHA `38dd50f7d5cd73a689de4c186462cfd5217c1f30` ran all 150 manifests registered at that time, totaling 1,116 overlapping selected-node occurrences, with `problems=0 improvements=0`; every comparator exited 0. This sweep is recorded in `a-all-registered-selections-38dd50f7-20261209.md`. It predates and does not include the new M3-3 manifest. The focused suite and both selection results have distinct evidence scopes.

## Status and limits

- **Branch verified**: listed dirty-worktree focused suite on code HEAD `38dd50f7`; the 18-node M3-3 selection is also verified from clean manifest commit `693e5466` on that code parent; separate exact-code-SHA registered-selection sweep remains bound to the then-registered 150 manifests.
- **Entered integration and reverified**: not verified.
- **Accepted by the other thread on this baseline**: not verified.
- This does not close M3-3. Cross-domain, B-owned, shared-boundary, and unassigned replay paths, full backend, Harness all, U9, deployment, live Unreal transport, complete siege, and the complete M3-3 gate remain unverified.
- No runtime or test source was changed in the M3-3 follow-up. Its manifest-only commit is `693e5466c9686abd6d9d839f5191ff388134180e`; it was not pushed. No B, integration, main, or external documentation repository was changed.
