# Pool checkpoint consumption evidence

## Scope and authority

Source `e6702a1424ac4926f039c3be178fb9215f5f0d6c`, parent `abe9d3aec04b4de1ab7e592e5dafd9400ee7544e`. The [execution plan](m1-3-pool-checkpoint-plan-a-20261207.md) contains the architecture, sequence and data-flow diagrams. This bounded mechanism implements explicit Pool checkpoint creation, canonical prefix verification, snapshot restoration and tail application for Pool and Morale projection reads.

`PoolProjector.create_checkpoint` produces derived state through the canonical Pool fold. `rebuild` compares the entire supplied checkpoint with a newly generated prefix checkpoint before consuming its state. `rebuild_from_store` selects a stream-specific saved checkpoint whose source revision and global position fit the eligible history. Historical Morale reads supply their existing time-filtered, receipt-validated history and keep their existing fail-closed result on PoolError. Qualified historical reads still use Organization authority.

Prefix reconstruction and full source reading remain required. Runtime performance measurement, removal of prefix validation and automatic checkpoint scheduling are unperformed. Checkpoint creation and persistence are explicit calls exercised by the tests. Pool/Morale reads perform no checkpoint writes. Existing event types, schema versions, payloads, Owners and FactTypes retain their contracts.

## RED, review and precommit results

Raw `F:/paralls-verification/thread-a/m13-pool-checkpoint-20261207-01/` retains commands, import probes, stdout and exit files.

| Stage | Actual result | Interpretation |
|---|---|---|
| Initial primitive RED | 8 failed, 2 warnings | Missing checkpoint API |
| Initial GREEN | 40 passed, 2 warnings | Primitive and existing Pool/Morale files |
| Historical GREEN | 45 passed, 2 warnings | Historical checkpoint consumer tests added |
| Expanded attempt | 1 failed, 46 passed, 2 warnings | New reopened-writer fixture omitted existing required definition input |
| Expanded focused | 152 passed, 2 warnings in 5.00s | Fixture supplies its PoolDefinition |
| Review regression RED | 2 failed, 10 deselected, 2 warnings in 0.41s | Memory and SQLite reopen reproduce lossy consumption inversion on Python3.12.2 |
| Final precommit focused | 154 passed, 2 warnings in 4.41s | Exact pre-consumption value captured directly by prefix fold |

The reviewer first reproduced the precision issue with system Python3.13.5. Lead-agent reproduction used the required3.12.2 interpreter and is the pinned runtime evidence. The correction returns projection and exact previous-adjustment state from the private fold, preserving the public PoolProjection structure. Fresh review recheck found no remaining Critical or Important findings. Extra checkpoint metadata corruption permutations remain a bounded coverage gap.

Every event cut in the real-writer histories is compared with continuous projection. Coverage includes reservations, release, consumption, bound changes, integration windows, threshold enter/exit and the cut between value mutation and threshold event. SQLite reopen consumes the persisted snapshot with a nonempty tail and allows a normal subsequent writer, exact retry and stale-revision rejection. Decimal precision regression uses normal commands, an exact threshold boundary and SQLite reopen.

Morale cases exercise memory, SQLite and reopen, eligible historical checkpoint choice, exclusion of future checkpoints, qualification revocation, corrupt-checkpoint hiding and durable zero-write reads. Removing checkpoints from the exported snapshot produces the same bounded reader results. Existing assertions were preserved. New selection contains17 nodes.

## Static call inventory

`pool-callers-rg.log` and `pool-callers-ast.json` record source-relative paths and line numbers at the source commit. AST parses1136 files in backend/app and scripts and identifies six candidate calls in PoolProjector-importing modules. This import/name inventory has limited dynamic coverage.

- PoolAuthorityService._read uses the checkpoint adapter for normal Pool commands.
- MoraleRefoldAuthority.projection and projection_at consume eligible saved Pool checkpoints.
- Morale casualty delta calculation retains a direct full fold. Its following Pool.adjust uses the adapter.
- Facility gate layered runtime retains direct full folds at lines121 and185. Facility integrity runtime retains its direct fold at line147.
- Explicit checkpoint creation/persistence has test callers in this unit. Automatic runtime checkpoint production remains unimplemented.

Dynamic aliases, external consumers and complete graph/audience classification remain unverified. The unit requires no new B factual input. B may reuse its existing Morale reader with saved Pool snapshots after normal baseline integration. Its earlier176-test acceptance remains separate evidence, and B branch publication remains B-owned.

## Exact-source acceptance

Run root `F:/paralls-verification/thread-a/m13-pool-checkpoint-committed-e6702a14-20261207-01/`. Python3.12.2, SQLite3.43.1 and A checkout import are checked before every pytest stage. PYTHONPATH points to this checkout backend. TEMP/TMP/TMPDIR use `F:/t/a-pca1207`. The runner records commands and verifies fixed source identity and protected references.

Focused acceptance returned 154 passed, 2 warnings in 4.28s, exit 0. All 141 registered manifests cover 974 selected-node executions. Frozen ownership/modifier/equipment/inventory/shared-replay cover 24/12/87/56/990 nodes. All 146 comparison invocations exited 0 with problems=0 and improvements=0. These are selected-node executions across manifests, with possible overlap.

Full backend returned `5 failed, 11270 passed, 2 skipped, 2 xfailed, 245 warnings in 1600.46s`, exit 1. The five failed nodes and observed signatures are as follows.

| Failed node | Observed signature |
|---|---|
| test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage | ModuleNotFoundError for tokenizers |
| test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract | Godot4.6.3 cannot resolve CharacterMotor, with subsequent inferred-type errors |
| test_population_cold_ready_gate.py::test_cold_ready | KeyError resource_bounds |
| test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle | Missing GIT_CONFIG_VALUE_0 in nested git rev-parse, exit128 |
| test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration | Godot4.6.3 cannot resolve CharacterEmbodimentAssetRegistry |

All five nodes/signatures also occur in the prior source24f7e68d run. `failure-comparison.json` records that comparison. Direct-parent attribution for this unit remains unperformed. The additional Population capture PermissionError observed in that prior full run is absent here. Its root cause remains unresolved under H-A-558/H-A-570.

Harness all returned exit1 at docs with `superpowers_specs_have_plans=missing`, the existing H-A-552 mapping/recognition blocker for six design documents. `harness-export/profiles/docs/1/docs-report.json` retains the exact list. Subsequent Harness profiles were unexecuted. Harness-owned cleanup passed, run11873585f0a64c76be7f66e66f75f6d1. The shared checker ownership escalation remains open.

B scheduling check waited0.548 seconds and observed no concurrent B run. Fixed backend/packs/selection identity remained `3d4dd0dcf10d4dbd2aef4270adb4f5f845129cac31384e518a61bb37ade2127b` throughout acceptance. Broader Harness identity also includes evidence edits and inherited untracked paths. Exact commands are retained in each stage's command.json companion, with import probes, raw logs and exit files. The focused command uses the seven Pool, Morale and Process test files listed in run.py. Each selection invokes compare_selection.py with its explicit manifest and a unique output directory.

## Changed source and data paths

| Path | Classification |
|---|---|
| backend/app/gameplay/pool_runtime.py | Runtime checkpoint primitive and Pool writer read adapter, bounded focused and selected verification recorded above |
| backend/app/gameplay/morale_refold_runtime.py | Historical/current projection adapter, bounded focused and selected verification recorded above |
| backend/tests/test_pool_checkpoint.py | Twelve real-writer checkpoint regression nodes |
| backend/tests/test_morale_read_as.py | Five additional historical/zero-write nodes |
| docs/verification/selection/m1-3-pool-checkpoint.json | Seventeen registered nodes |

The source commit contains508 insertions and21 deletions across these five paths. Actual revert/transplant into another branch remains unperformed.

## U1–U11 and limits

| Criterion | Classification and bounded evidence |
|---|---|
| U1 Owner declaration/classification | Only static. Existing Owner classifications are retained, including the approved Native Morale classification. |
| U2 FactType declaration | Only static. Existing Pool/Morale FactTypes are retained. |
| U3 graph-visible schema/P-3 | Existing registered schema selections are part of fixed-source acceptance. This unit adds derived checkpoint state through the existing storage API. |
| U4 shared mechanism | Bounded verified. PoolProjector supplies checkpoint creation/restoration and the store adapter used by Pool and Morale. Full canonical-prefix validation remains required. |
| U5 R1/R2/R3 | Bounded verified. Real-writer retry/rejection, source event IDs/revisions, checkpoint-tail equality and removal-equivalent read results have focused tests. Full-domain R1/R2/R3 acceptance remains open. |
| U6 readers | Static rg/AST inventory plus bounded reader/writer/reopen tests. Direct Facility and casualty folds are enumerated. Dynamic, indirect and external caller completeness remains unverified. |
| U7 subject visibility | Partial. Historical Morale qualification, future exclusion, revocation, fail-closed reads and zero-write checks are exercised. Complete subject/audience audit remains open. |
| U8 packs/Resolver | Unperformed in this unit. Checkpoint mechanics add no content setting or Resolver. |
| U9 probe/baseline | Focused and selected acceptance verified at the fixed source. Full backend has five failures and Harness stops at docs. U9 remains blocked. Current direct-parent failure attribution remains unperformed. |
| U10 changed-path evidence | Source/data paths and classifications are listed above. Actual revert/transplant remains unverified. |
| U11 registered selection | Seventeen new nodes registered in m1-3-pool-checkpoint.json. Actual fixed-source execution is recorded in the acceptance section. |

Complete U7/U9, production configuration, Presence observation authority, deployment/live Unreal/full siege and complete Architecture v2 acceptance remain open.

## Cleanup and delivery

Automatic approval review rejected removal of this unit's owned `F:/t/a-pc1207` and `F:/t/a-pca1207` before execution with reason blocked by policy. Both remain on F. Cleanup was not retried. Earlier retained paths under H-A-570 remain untouched. Raw acceptance and precommit evidence remain on F.

Source commit is e6702a1424ac4926f039c3be178fb9215f5f0d6c. Delivery documentation updates board, H-A-571 and the 2026-12-07 daily. The separate external delivery.json records documentation commit, remote publication and protected-reference checks after push. Automatic production checkpoint scheduling, performance improvement, complete U7/U9 and actual transplant/revert remain unverified or unimplemented as classified above.
