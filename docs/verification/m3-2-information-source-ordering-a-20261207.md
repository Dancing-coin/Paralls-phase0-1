# Information exact-source candidate ordering

## Scope and design

Source `24f7e68ded917ff38d48207012a4c2b4a6b6774d`, parent `725bfe6da1d4eeb540da6137c75f8901b6d75992`. Three source/test/selection paths contain 188 insertions and six deletions. The design, architecture diagram, sequence diagram and data-flow diagram are in the [execution plan](m3-2-information-source-ordering-plan-a-20261207.md). Existing authority and known-time requirements are in the [source-read contract](m2-3-siege-known-time-contract-20261204.md).

Canonical first-delivery metadata orders exact-source report candidates by known_time and report_ref. Each selected candidate still passes the existing complete recipient reader, canonical report revision check and source-time binding before it can be returned. Each invocation rereads current persisted receipts and revocations. No cache is retained between calls. Discovery still scans report history and reads candidate delivery streams. Invalid candidates can still require repeated complete validation.

The runtime adds no persistent event, version, payload field, Owner, FactType, visibility policy or rule-pack setting. This bounded implementation preserves the existing store consistency model and append-only first-delivery semantics. Production D6 and B's delivery-aware principal propagation remain open.

## RED and precommit GREEN

Raw root is `F:/paralls-verification/thread-a/m32-information-ordering-20261207-01/`.

| Attempt | Actual result | Interpretation |
|---|---|---|
| Initial RED | 5 failed, 16 passed, 2 warnings | Three intended fanout failures and two test-only method-name errors |
| Corrected RED | 3 failed, 18 passed, 2 warnings in 0.72s | Fanout performs 32 receipt reads where selected-pair contract expects two, memory/SQLite/reopen |
| Initial GREEN invocation | Collection error | Referenced absent test_presence_read_as.py, no tests ran |
| Corrected GREEN | 66 passed, 6 warnings in 5.87s | Five existing Information/Morale files |
| Expanded GREEN | 77 passed, 6 warnings in 6.77s | Added existing Morale exact-source-revision/recovery file |

Eight new nodes exercise real normal publication writers, memory/SQLite/reopen, same-tick lexical ordering, newly published earlier delivery, historical tick changes, expiry/revocation, unchanged-head damaged receipt authority and complete snapshot equality. The receipt-count wrapper forwards every real get_transaction result. Existing adversarial source tests remain included. No existing assertion was weakened.

Two profiling setup failures are retained separately. The initial script filename profile.py shadowed Python's profile module. Renaming resolved that import conflict, then the retry encountered the output directory created by the first attempt. The successful invocation uses analyze_source.py and a fresh profile-corrected directory.

## Helper workload measurements

Before/after use `docs/verification/measure_information_source_reads.py`, normal writers, 1/16/64/256 reports and 11/41/137/521 events, source tick 5, delivery known_time 12, validity [10,60), query tick 15. Each row uses three warmups and 25 measured samples. Memory and SQLite reopen use separate fixtures. Complete durable snapshots remain equal. Raw measurements and exact commands are retained under before/ and after/ at the raw root. Both measurements used the dirty worktree at parent 725bfe6d, with the runtime change present only in after.

| Reports | Memory before p95 ms | Memory after p95 ms | SQLite reopen before p95 ms | SQLite reopen after p95 ms |
|---|---|---|---|---|
| 1 | 0.1989 | 0.2026 | 0.1836 | 0.2002 |
| 16 | 2.8047 | 0.3424 | 2.4035 | 0.5924 |
| 64 | 10.0845 | 0.9740 | 12.1815 | 1.8081 |
| 256 | 37.2527 | 3.3270 | 52.7478 | 11.0784 |

At 256 reports, direct report lookup after p95 is 0.2115 ms memory and 0.1655 ms SQLite. Other-recipient rejection before/after is 0.9974/1.4020 ms memory and 3.1681/3.5169 ms SQLite. The one-report and other-recipient rows show small regressions in this run. These are local helper measurements with no production D6 threshold, deployment configuration or end-to-end acceptance.

The successful SQLite profile uses 256 reports and ten calls per path. Source discovery invokes the complete recipient validator ten times and get_transaction twenty times. Prior profiling at 822f2cba invoked them 2,560 and 5,120 times respectively. Profile timing is instrumented and comes from separate runs. Raw rows and pstats remain under profile-corrected/.

## Static callers and authority boundaries

Raw readers-rg.txt and callers-ast.json retain filenames and line numbers. AST covers backend/app, scripts and backend/tests. It found 18 direct source-reader calls in the scanned scope, all in tests. No direct production source-reader call was found. The separate docs benchmark contains source calls identified by rg. Dynamic and indirect caller completeness is unverified.

- information_runtime.py:406 defines source discovery and :446 invokes the complete recipient reader.
- read_as.py:158 invokes the recipient reader through the existing Information read path.
- main.py:3094 and m6_5_siege_runtime.py:324 are production report publication callers.
- test_morale_source_revision_read.py:128,137,176,180,191 exercises source discovery and exact Morale source revision.
- Existing replay/checkpoint, schema, registry and knowledge consumers are exercised to the extent of their selected tests. A complete fresh graph or dynamic-reader audit is unperformed.

No additional B factual input is required for this bounded source helper. B publication and delivery-aware principal propagation retain their existing assigned work. Pool checkpoint consumption, full U7/U9, production configuration, Presence observation authority, deployment/live Unreal and full siege retain their recorded gaps.

## Exact-source acceptance

Exact source is `24f7e68ded917ff38d48207012a4c2b4a6b6774d`. Run root is `F:/paralls-verification/thread-a/m32-information-ordering-committed-24f7e68d-20261207-01/`. Python 3.12.2, SQLite 3.43.1 and `app.__file__=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py` were verified before pytest stages. PYTHONPATH points to this checkout's backend. TEMP/TMP/TMPDIR use `F:/t/a-io1207`. The runner verifies fixed HEAD and hashes tracked backend, packs and selection content after each stage. Source identity is `dd651ac729261b31f79b4e4a19517db5ddf61dff3a2f1f18b2a4ba9e1d12244b`.

Commands run from the worktree root with `F:/codex-temp/paralls-g0-py312/Scripts/python.exe` are recorded verbatim in each `*-command.json`.

| Stage | Invocation or manifest | Actual result | Exit |
|---|---|---|---|
| Focused | `-m pytest backend/tests/test_information_source_report_read.py backend/tests/test_siege_information_runtime.py backend/tests/test_information_replay_checkpoint.py backend/tests/test_information_production_wiring.py backend/tests/test_morale_read_as.py backend/tests/test_morale_source_revision_read.py -q --tb=short` | 77 passed, 6 warnings in 6.47s | 0 |
| Registered | compare_selection.py for all 140 registered manifests | 957 selected-node executions, every problems=0 and improvements=0 | All 140 exits 0 |
| Frozen ownership | ownership.json | selected=24 problems=0 improvements=0 | 0 |
| Frozen modifier | modifier.json | selected=12 problems=0 improvements=0 | 0 |
| Frozen equipment | equipment.json | selected=87 problems=0 improvements=0 | 0 |
| Frozen inventory | inventory.json | selected=56 problems=0 improvements=0 | 0 |
| Frozen shared-replay | shared-replay.json | selected=990 problems=0 improvements=0 | 0 |
| Full backend | `-m pytest backend/tests -v --tb=short` | 6 failed, 11252 passed, 2 skipped, 2 xfailed, 245 warnings in 1693.62s | 1 |
| Harness | `scripts/verification/harness.py --profile all --export-evidence <run-root>/harness-export` | docs failed, superpowers_specs_have_plans=missing | 1 |

Selection command shape is `compare_selection.py --repo <A-root> --selection <manifest> --output <fresh-run-output>`. All 145 comparisons have their own raw command, import probe, stdout, exit file and comparison output. `aggregate-summary.json` and `final-summary.json` are the machine-readable totals. Counts are executions across manifests and may repeat a node. B's active test scheduling was checked before serial full-backend execution.

### Full failure attribution

| Failing test | Observed signature | Current attribution |
|---|---|---|
| test_calibration_repair_contracts.py, fixed official usage | missing tokenizers | Matches prior signature, current direct-parent rerun unperformed |
| test_character_task45_behavior.py, shared path/contact | missing Godot CharacterMotor | Matches prior signature, current direct-parent rerun unperformed |
| test_population_cold_ready_gate.py, cold_ready | KeyError resource_bounds | Matches prior signature, current direct-parent rerun unperformed |
| test_population_mixed_verification.py, original Windows capture/offline links | collector PermissionError, collection_finished=false, offline_verification_required | New failure in this full run, isolated current and parent both pass, cause unresolved |
| test_population_recovery_measurement.py, recovery owner startup | missing GIT_CONFIG_VALUE_0 and Git exit 128 | Matches prior signature, current direct-parent rerun unperformed |
| test_role_presentation_adapter_contract.py, registry profile admission | missing Godot CharacterEmbodimentAssetRegistry | Matches prior signature, current direct-parent rerun unperformed |

The previous source had five failures. This full run's additional Population failure is retained as unresolved. Focused attribution uses exactly `backend/tests/test_population_mixed_verification.py::test_actual_capture_offline_links_original_windows_sources_and_commits` with a fresh F temp, correct per-checkout import and Python probe, `-p no:cacheprovider`, and a detached direct-parent worktree. Current source returned `1 passed, 2 warnings in 17.02s`. Parent `725bfe6da1d4eeb540da6137c75f8901b6d75992` returned `1 passed, 2 warnings in 30.44s`. These probes establish nonreproduction in those isolated invocations. The full result remains six failures. Earlier five-node parent reproduction belongs to 73a27cee against 0771c7ea.

Attribution evidence is `F:/paralls-verification/thread-a/m32-information-ordering-attribution-24f7e68d-20261207-01/`. It includes exact runner/commands/imports/logs/summary and exported original capture manifest, QoS, process and drain diagnostics. The PYTEST_ADDOPTS basetemp string was parsed with stripped backslashes and generated owned `ta-ioa1207current/` and `ta-ioa1207parent/` directories inside the two F checkouts. Normal parent worktree removal returned 128 because its generated directory is untracked. No force removal was performed. Population runtime and tests were not modified for attribution. H-A-558 and H-A-570 track the unresolved gate and escalation.

### Harness identity and unexecuted coverage

Harness run `56e8caa69203491cbca7d4e9f5980c72` reports revision `24f7e68ded917ff38d48207012a4c2b4a6b6774d+dirty:a175e4c808ecd86cc299dbc015c1be7b6ef7bba9c449dd3589d7e38402bc8cec`. Broader identity includes evidence drafts and inherited unrelated untracked files. Its owned cleanup passed. The docs mapping failure remains H-A-552. The exported report lists the following unexecuted profiles.

`boundaries`, `drift`, `backend-contract`, `godot-project`, `character-agent-execution`, `release-gate`, `harness-lifecycle`, `change-lifecycle`, `harness-reference`, `harness-evolution`, `harness-execution-contract`, `character-behavior-evaluation`, `harness-embodied-task`, `character-policy-calibration`, `phase0`, `l1-world-fact-runtime`, `phase1-slice`, `mainline-unified-runtime`, `model-provider-readiness`, `godot-sampling-production-grade-providers`, `embodied-skeletal-debug-replay`, `tts-voice-profile-adapter`, `vla-provider-backend`, `actor-scene-knowledge-lifecycle`, `siming-global-situation-layer`, `interaction-orchestration-service`, `esm-physical-channel-world-actuation`, `non-runtime-production-pipeline`, `perception-input-alignment`, `embodied-interaction-contracts`, `siming-heavenly-graph-foundation`, `embodied-affordance-registry`, `siming-six-domain-memory`, `embodied-bridge-attestation`, `siming-actor-memory-read`, `embodied-action-controller`, `siming-story-runtime`, `embodied-authority-settlement`, `siming-resource-staging`, `embodied-interaction-replay`, `siming-adaptive-bridge`, `gameplay-foundation-contract`, `siming-heavenly-runtime`, `behavior-turn-runtime`, `gameplay-event-replay`, `heavenly-graph-semantic-foundation`, `character-continuity-recovery`, `gameplay-foundation-event-spine`, `authority-graph-projection`, `character-memory-consistency`, `gameplay-state-groups`, `embodied-interaction-session`, `gameplay-resource-body`, `siming-behavior-turn-runtime`, `embodied-handoff-authority`, `gameplay-effective-stats`, `embodied-grab-carry-place-authority`, `gameplay-status-tags`, `embodied-interaction-foundation-all`, `gameplay-ability-affordance`, `godot-gameplay-mirror`, `obj-archive-door-physical-embodiment`, `character-turn-embodied-episode`, `gameplay-inventory`, `gameplay-possession-equipment`, `gameplay-ownership-authority`, `gameplay-economy-authority`, `gameplay-patch-runtime`, `adventure-basic`, `gameplay-foundation-all`, `phase1b-contract-verification`, `phase1c-frost-farm`, `econ1-construction-production`, `econ1-survival-profile`, `econ1-economy-period-settlement`, `econ1-organization-government`, `phase1d-econ1-bakery`, `phase1e-generalization-gate`, `population-runtime-correctness`.

Local integration and origin/integration remained `cd79102589670d64ac8d8b342dd91673c4d710e3`. Local main remained `ea07b2122936a57cc0cab25ea5b5ffa1a0f74d9b` and origin/main `1876db21da863b1186d2859eb56ffa8921cc9702`. These are protected-ref observations during acceptance.


## DoD and rollback scope

| DoD | Status after exact-source acceptance |
|---|---|
| U1 Owner/classification | Existing Information authority preserved statically |
| U2 FactType | Existing declarations preserved statically |
| U3 schema/P-3 | Existing schemas preserved, registered/frozen selected behavior verified |
| U4 shared mechanism | Existing EventStore readers and full recipient validator reused |
| U5 acceptance/rejection/replay | Eight new bounded regression nodes and expanded GREEN verified, complete fresh R1/R2/R3 audit unperformed |
| U6 consumers | rg/AST static inventory and normal-writer/SQLite reopen tests verified, API-specific checkpoint consumption unimplemented |
| U7 subject reads | Existing Information/Morale tests included, complete principal/session visibility audit unperformed |
| U8 packs/Resolver | New configuration and Resolver migration unperformed |
| U9 probes/regression | Focused and selected behavior verified, full backend six failures and Harness docs blocked, production D6 unverified |
| U10 classification/rollback | Three source paths classified, actual revert/transplant unexecuted |
| U11 selection | Eight new nodes registered and executed, selected=8 problems=0 improvements=0 |

Scoped rollback is `git revert 24f7e68ded917ff38d48207012a4c2b4a6b6774d`. Actual revert and independent transplant have not been executed. This change requires the pre-existing source API with its canonical-stream/revision fixes. It cannot be treated as the complete dependency set for a baseline that lacks those fixes.

All new outputs and temporary directories use F. Earlier cleanup rejections for a-cs1207/a-ci1207 remain respected. Automatic approval review rejected the cleanup command before execution with reason blocked by policy. This command targeted only the four newly owned directories `F:/t/a-io1207`, `F:/t/a-ioa1207`, `F:/codex-temp/paralls-v2-thread-a-bond-20261121/ta-ioa1207current` and `F:/codex-temp/a-io-parent-24f7-verify/ta-ioa1207parent`, then normal parent worktree removal. They and the parent worktree remain retained. No alternate deletion or retry was attempted. Original diagnostic export completed earlier. `git status --short -- .harness` is empty and its actual top-level contents were inspected. Existing unrelated files remain user-owned.
