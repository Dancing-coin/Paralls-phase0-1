# M1-5 Process checkpoint and tail recovery

## Scope and environment

- Base commit is `8f1c82b784bcb9ea89d545e0de80db8cb5635d62`. Results below describe the uncommitted checkpoint slice atop that base. The delivery record identifies the resulting commit.
- Python `3.12.2`, SQLite `3.43.1`, interpreter `D:/Temp/paralls-g0-py312/Scripts/python.exe`. Import was checked before pytest and points to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- Raw evidence is retained at `F:/paralls-verification/thread-a/m1-5-process-checkpoint-20261202-b6e4/`. TEMP, TMP, pytest cache and test temporary files were directed to F.
- Implemented `ProcessProjector.create_checkpoint` and optional checkpoint input to `rebuild`, reusing `ProjectionCheckpoint` and existing EventStore save/load APIs. The cache stores the explicit lifecycle mapping, typed process state, source revisions, event ids and global position. SHA-256 covers replay state and position. Owner events remain authoritative.
- Design and all three diagrams are in `docs/superpowers/specs/2026-12-02-architecture-v2-process-core-design.md`. This unit changes shared Process code, its tests and A records. Domain EventSchema, writer, authorization and dispatch adapters remain unimplemented.

## Verified commands and raw results

Run from A worktree root after setting PYTHONPATH to its backend, TEMP/TMP to the run directory, and PYTHONDONTWRITEBYTECODE=1.

```powershell
& 'D:/Temp/paralls-g0-py312/Scripts/python.exe' -m pytest -q backend/tests/test_process_runtime.py backend/tests/test_infra_ecology_process_lifecycle.py backend/tests/test_infra_ecology_drought_process.py backend/tests/test_status_temporal_consumer.py backend/tests/test_ecology_temporal_consumer.py backend/tests/test_ecology_temporal_replay_participant.py -o cache_dir=F:/paralls-verification/thread-a/m1-5-process-checkpoint-20261202-b6e4/final-cache --basetemp=F:/paralls-verification/thread-a/m1-5-process-checkpoint-20261202-b6e4/final-temp
```

- **已验证** `final-focused.log` records `71 passed, 2 warnings in 1.88s`, exit 0. Process contributes 37 nodes.
- **已验证** initial missing checkpoint API RED was `14 failed, 14 passed` in `red.log`. First implementation was `28 passed` in `green.log`.
- **已验证** review regression in `review-red.log` was `1 failed, 36 passed, 2 warnings`. A recomputed-checksum cache containing duplicate terminal keys was accepted because dict conversion collapsed those keys. Restoration now checks original pair count against normalized fields. The final suite includes the repaired regression.
- **已验证** JSON checkpoint-tail recovery equals full replay at every lifecycle boundary for completed, failed and cancelled processes. Tests persist real fixture lifecycle events via OwnerCommitBuilder, save the checkpoint, close/reopen SQLite, load the checkpoint and replay its stored tail.
- **已验证** invalid identity/digest, mapping change, malformed typed state, duplicate terminal keys, overlapping id/position/revision and out-of-order tails reject. Sparse positions, mixed unrelated events and independent process streams are covered. Rejection preserves the supplied cache.

Frozen final commands use the following form for each of ownership, modifier, equipment, inventory and shared-replay. PYTEST_ADDOPTS sets an F-drive cache. Each output directory was initially absent.

```powershell
& 'D:/Temp/paralls-g0-py312/Scripts/python.exe' docs/verification/absorb-main-3bf3418e/compare_selection.py --repo . --selection docs/verification/absorb-main-3bf3418e/ownership.json --output F:/paralls-verification/thread-a/m1-5-process-checkpoint-20261202-b6e4/final-frozen-ownership
```

**已验证** final comparison results, each exit 0, are recorded below. Raw logs are `final-frozen-<selection>.log` and `final-process-selection.log`. Earlier `frozen-*.log` results precede the final duplicate-key fix and are retained as intermediate evidence.

| Selection | selected | problems | improvements |
|---|---|---|---|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |
| m1-5-process-checkpoint | 37 | 0 | 0 |

The Process selection used the same comparison command with `--selection docs/verification/selection/m1-5-process-checkpoint.json --output F:/paralls-verification/thread-a/m1-5-process-checkpoint-20261202-b6e4/final-process-selection`. All expected nodes were collected before registration in `final-collect.log`.

## Static evidence and compatibility

- **仅静态** `callers.log` and `process-api-and-test-readers.log` enumerate Process API names and test callers. No production lifecycle adapter was identified in the reviewed call graph. A domain must still register its seven concrete event types and validate receipt references against its committed receipts.
- **仅静态** existing two-argument full-history `rebuild` remains supported. Checkpoint consumption is optional. This is the first Process cache format, identified by projector `gameplay.process.lifecycle`, version `1`, schema `1`. Mapping changes reject with `process_checkpoint_mapping_mismatch`; incompatible or malformed caches reject with `process_checkpoint_invalid`. Callers may rebuild from authoritative full history.
- **仅静态** no gameplay persisted event type or formal payload field changed. Existing storage core and shared models were reused without edits. Domain production EventSchema and FactType gates remain pending.
- **未核实** production scheduling, trusted checkpoint ingestion, command authority and domain receipt resolution. A digest detects corruption and supplies no issuer authentication.

## Unit DoD and remaining gates

| Item | Status |
|---|---|
| U1 | 仅静态，domain-owned lifecycle mapping retained; concrete domain registration未做 |
| U2 | 已验证 shared lifecycle and checkpoint recovery; production writer未做 |
| U3 | Authorization and receipt resolution未做 in this unit |
| U4 | Tail revision/identity rejection已验证; command exact retry未做 |
| U5 | 已验证 full replay and durable checkpoint + tail using fixture events |
| U6 | Production EventSchema and graph subscription未做 |
| U7 | Subject-facing read_as未做 |
| U8 | Production migration and historical-save conversion未做 |
| U9 | Focused tests已验证; frozen results in delivery follow-up; all registered selections未运行 |
| U10 | Evidence, board, handoff and daily recorded; merge gates pending |
| U11 | 37-node shared-mechanism selection registered as `selection/m1-5-process-checkpoint.json`, including rejection regressions |

Full backend results for the committed code are recorded below. All registered unit selections and Harness all remain unrun. Complete M1-5 additionally needs authoritative temporal tick/scheduler contracts, exit-condition inputs, Pool settlement and three concrete migrations. Production Gate values, deployment, live Unreal transport and complete siege remain unverified.

## Review and rollback

Independent read-only review identified additional mixed-stream, malformed-state and multi-process coverage and the duplicate-key defect. Those cases were added and the defect was reproduced RED then corrected GREEN. The reviewer did not run pytest or verify production adapters, EventSchema or scheduling.

The checkpoint slice can be reverted using `git revert 7191eb4415fcd3b16e109d93d48d3d317ebb6cb1` while later adapters do not depend on its API. The earlier lifecycle projector remains a dependency. The staged P-1 scan recorded `staged_pattern_hits=0` in `p1-scan.log`. The implementation was committed and pushed to the A branch.

## Committed-tip full backend verification

**已验证** tested HEAD was `7191eb4415fcd3b16e109d93d48d3d317ebb6cb1`. Tracked files remained unchanged during the run. This is combined A-tip evidence. Focused slice and selection results above retain their separate scope.

Raw evidence directory is `F:/paralls-verification/thread-a/m1-5-process-checkpoint-full-20261202-7191eb44/`. `environment.log`, `head.log`, `removed-git-env-names.log`, `pytest.log` and `exit-code.log` record the inputs and result. Python remained 3.12.2 and SQLite 3.43.1, with `app.__file__` in the A worktree. TEMP, TMP, cache and basetemp were on F. In this child shell only, inherited `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_*` and `GIT_CONFIG_VALUE_*` were removed because the preceding full run diagnosed invalid inherited Git configuration. No repository configuration was changed.

```powershell
$env:PYTHONPATH = (Join-Path $PWD 'backend')
$env:TEMP = 'F:/paralls-verification/thread-a/m1-5-process-checkpoint-full-20261202-7191eb44'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTEST_ADDOPTS = ''
# Remove inherited GIT_CONFIG_COUNT and GIT_CONFIG_KEY_*/VALUE_* from this test shell.
& 'D:/Temp/paralls-g0-py312/Scripts/python.exe' -m pytest -q backend/tests -o cache_dir=F:/paralls-verification/thread-a/m1-5-process-checkpoint-full-20261202-7191eb44/cache --basetemp=F:/paralls-verification/thread-a/m1-5-process-checkpoint-full-20261202-7191eb44/temp
```

Actual output, exit 1, elapsed 1481.77 seconds

```text
4 failed, 11007 passed, 2 skipped, 2 xfailed, 227 warnings
```

| Failing node | Observed cause | Prior evidence |
|---|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | Missing `tokenizers` module | Same node and cause at `4ff77723` |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot cannot resolve `CharacterMotor` | Same node and cause at `4ff77723` |
| `test_population_cold_ready_gate.py::test_cold_ready` | `resource_bounds.passed` false; SQL rows 394/458 for histories 24/40, payload bytes 277834/341197 | Same resource-bound assertion failed in prior clean-Git rerun |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Godot cannot resolve `CharacterEmbodimentAssetRegistry` | Same node and cause at `4ff77723` |

The recovery measurement node passed in this cleaned environment. All four current failures occur in prior evidence `full-backend-current-tip-20261202-4ff77723.md`. This comparison does not establish causal isolation of each commit. No out-of-scope runtime, dependency, Godot or resource-bound assertion was changed. The two skipped and two xfailed nodes retain their actual statuses. Full backend acceptance remains unmet.

## Next migration discovery

**仅静态** `next-adapter-ast.json`, `next-production-authority.log`, `next-production-callers.log` and `next-capability-authority.log` under the focused evidence root record the next adapter audit. `ConstructionProductionAuthority.settle_start_run` checks exactly one persisted event for duplicate retry. A lifecycle sidecar would change that assumption and needs an explicit compatibility design and file-ownership notice before implementation. Existing construction event payloads also differ from formal Process payloads. No production adapter was added in this slice.

**仅静态** `CivilizationCapabilityAuthority.canonical_contract` explicitly reports progression as `not_admitted`. Action-window admission uses temporal coordinates without providing Process progression. Neither establishes a ready-made progression migration. An authoritative temporal identity and scheduler contract remains required before production scheduling can be implemented.

## Registered-selection follow-up

The later 95-file registered-selection sweep at `433952b5` and the two corrected node-path reruns are recorded separately in `m1-5-all-unit-selections-20261202.md`. All original logs and selection hashes are retained. The sweep found two A-owned selection path defects, repaired without changing test assertions or expected outcomes. Full backend retains the four failures above. Harness all remains unrun.
