# Credential captured own-stream revision

## Bounded execution plan

Source f08991bc9ecdaca451f319d856ef29becc7c3f2d. This unit applies the existing Architecture v2 captured-read/revision contract to legacy Credential issuance and revocation. The architecture, sequence and data-flow diagrams below record the bounded implementation.

1. Add a real competing same-credential issue/revoke matrix across legacy v1 and current v2, memory, SQLite and immediate reopen. Existing tests stay intact. Provision v2 fences before measuring rejected-command writes.
2. Run RED before runtime edits. Require revision_conflict and full snapshot equality after the competing winner. A fresh losing-key retry must reject credential_invalid or credential_not_active. Winner duplicate replay must write nothing. Verify durable reopen and valid projector replay.
3. If RED confirms the hypothesis, pin legacy own-stream revisions from the already captured Credential projection, matching supersede and current link-stream behavior. Event types, payloads and authority ownership retain their contracts.
4. Run focused tests and register the new selection. Commit explicit source paths, then validate exact source with all registered manifests, frozen five, full backend and Harness all. Record current failures and attribution limits, U1-U11, daily and handoff. Push A only.

## Investigation status

Dynamic RED reproduced the legacy issue/revoke race and the bounded correction is committed as 5b14cf712bf5b9fb4e80e3f0bc18d3c3187f9501. Exact-commit focused and selection acceptance finished with zero comparison problems. Full backend and Harness returned failures recorded below. No B input is needed for this bounded unit.

## RED and GREEN

RED returned `6 failed, 6 passed, 2 warnings in 0.69s`, exit 1. Every legacy v1 case incorrectly committed the stale issue/revoke, while all current v2 controls passed. GREEN focused Credential/adventure/Ownership/owner-base returned `228 passed, 6 warnings in 13.64s`, exit 0. Raw commands and logs are in `F:/paralls-verification/thread-a/m32-credential-own-stream-20261207-01/`.

The fix pins v1 own-stream CAS to CredentialProjection.source_revision_vector, using the same snapshot that validates the link. Revoke now retains that existing projection. Supersede and v2 per-link logic already pin captured revisions. Real winners leave valid active/revoked projections. Losers reject revision_conflict without changing the complete store snapshot. A fresh losing-key retry rejects credential_invalid for issue or credential_not_active for revoke. Winner duplicate replay writes nothing. SQLite immediate reopen and final reopen are verified. Fences are pre-provisioned in the v2 fixture.

This is a concurrent stale-write correction under the existing contract. Stored types, versions and payloads retain their contracts. Existing event histories remain readable. Sequential issuance/revoke, pre-read duplicate behavior and existing error codes retain their contracts. Corrupted histories produced by earlier stale writes are outside this repair and have no repair or migration implementation here.

## Architecture diagram

```mermaid
flowchart LR
  Caller[Current reference-chain caller] --> Authority[Credential authority]
  Authority --> Snapshot[Captured authoritative events]
  Snapshot --> Projection[Credential projection and link validation]
  Projection --> Pin[Implemented captured own-stream revision]
  Pin --> Store[Existing EventStore CAS]
  Authority --> Proposal[Existing Credential event batch]
  Proposal --> Store
  Competitor[Real competing Credential command] --> Store
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant C as Credential command
  participant S as EventStore
  participant W as Competing command
  C->>S: Capture Credential revision N
  W->>S: Commit same-credential operation at N+1
  C->>C: Validate captured link at N
  C->>S: Append with captured revision N
  S-->>C: revision_conflict and no writes
  C->>S: Fresh retry with original losing key
  S-->>C: Existing semantic rejection
  W->>S: Repeat winning key
  S-->>W: duplicate_replayed and no writes
```

## Data-flow diagram

```mermaid
flowchart LR
  Events[Committed Credential event snapshot] --> Projector[Credential projector]
  Projector --> Links[Link validity]
  Projector --> Vector[Captured revision vector]
  Links --> Batch[Credential proposal]
  Vector --> CAS[Atomic EventStore revision check]
  Batch --> CAS
  CAS --> Result[Commit or revision_conflict]
  Recovery[SQLite reopen] --> Events
  Deferred[Deferred corrupted-history repair and API checkpoint-tail]
```

## Exact-source acceptance

Source `5b14cf712bf5b9fb4e80e3f0bc18d3c3187f9501`, parent `f08991bc9ecdaca451f319d856ef29becc7c3f2d`. The three source/test/selection paths contain 154 insertions and three deletions. Complete commands, per-stage import probes, stdout, exit codes and executable `run.py` are retained at `F:/paralls-verification/thread-a/m32-credential-own-stream-committed-5b14cf71-20261207-01/`.

| Stage | Actual result | Conclusion level |
|---|---|---|
| Focused Credential/adventure/Ownership/owner-base | `228 passed, 6 warnings in 13.01s`, exit 0 | Verified within selection |
| All registered selections | 139 manifests / 949 selected-node executions, each `problems=0 improvements=0`, exit 0 | Verified within selections |
| Frozen ownership/modifier/equipment/inventory/shared-replay | `24/12/87/56/990`, each `problems=0 improvements=0`, exit 0 | Verified within selections |
| Total comparisons | 144, all exit 0 | Verified |
| Full backend | `5 failed, 11245 passed, 2 skipped, 2 xfailed, 245 warnings in 1674.75s (0:27:54)`, exit 1 | Executed with failures, U9 blocked |
| Harness all | exit 1, docs `superpowers_specs_have_plans=missing` | Executed with failure, subsequent profiles unexecuted |
| Harness owned run cleanup | passed in exported report | Verified for Harness run only |

Full command was `python -m pytest backend/tests -v --tb=short`. Harness command was `python scripts/verification/harness.py --profile all --export-evidence <raw-root>/harness-export`. Each comparison invoked `docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A-worktree> --selection <manifest> --output <unique-stage-root>`. Expanded focused arguments are in `focused-command.json`. These results belong to the exact source commit and the recorded tracked runtime/tests/packs/selection identity. Precommit GREEN is recorded separately above.

Environment was Python 3.12.2, SQLite 3.43.1, `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`, with `app.__file__` at that worktree's `backend/app/__init__.py`. Every stage performed its import/temp probe. TEMP/TMP/TMPDIR used `F:/t/a-cs1207`, bytecode and pytest cache were disabled. B-test scheduling was checked before full backend. Tracked runtime/tests/packs/selection SHA-256 remained `2253d783e7201f94f3223fdcfdac53b56be06ec257a7267ecc16ddbe713699fc` and HEAD stayed fixed.

The broader Harness revision was `5b14cf712bf5b9fb4e80e3f0bc18d3c3187f9501+dirty:1966ef3ea22a5ccc1332a261cf2e0e8b3ff168904b4a78b9d070681abbb33436`, including evidence edits and inherited unrelated untracked paths. Local/origin integration remained `cd79102589670d64ac8d8b342dd91673c4d710e3`, local main `ea07b2122936a57cc0cab25ea5b5ffa1a0f74d9b`, and origin/main `1876db21da863b1186d2859eb56ffa8921cc9702` throughout acceptance.

### Full failures and attribution limits

| Node under backend/tests | Observed signature |
|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | missing `tokenizers` |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot 4.6.3 cannot resolve `CharacterMotor` |
| `test_population_cold_ready_gate.py::test_cold_ready` | `KeyError` for `resource_bounds` |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | missing `GIT_CONFIG_VALUE_0`, Git exit 128 |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | cannot resolve `CharacterEmbodimentAssetRegistry` |

The current signatures were read from full-backend.log and extracted to full-failures-only.log. They match the prior source `10c35d91` acceptance and earlier inventory-snapshot evidence. Direct-parent attribution for `5b14cf71` was unexecuted. Earlier five-node parent reproduction belongs to `73a27cee` against `0771c7ea`. H-A-552 retains the shared docs-checker mapping escalation. H-A-558 retains unresolved ownership of the Population environment repair. Later Harness profiles listed under not_executed have no result in this run.

### B input reconciliation

B's local checkout is clean at `8600f7f30b5cdaed94707ca2a6362a489633b5f0`. Its acceptance document records source dependencies `89e9e5f7` and `5d5f2566`, focused 176 passed, reader selection nine nodes and frozen five zero problems. Those B test results were read from its evidence and were not rerun here. Its actual morale-read-as branch upstream configuration still names the A branch. B publication remains a separate outstanding action. Current A production transport evidence is recorded under `58fb5ff2`, `695ca21b` and `61ed5c8e`, with its own scope and source identities. Complete principal propagation, Pool checkpoint consumption and complete U7/U9 remain open. This Credential correction needs no additional B factual input.

## Static scope and consumers

Only these source/data paths changed in 5b14cf712bf5b9fb4e80e3f0bc18d3c3187f9501, parent f08991bc9ecdaca451f319d856ef29becc7c3f2d.

| File | Classification |
|---|---|
| backend/app/gameplay/credential_runtime.py | Implemented and exercised by exact-source focused, registered/frozen and full backend runs |
| backend/tests/test_credential_runtime.py | Twelve added competing-command cases, RED/GREEN executed |
| docs/verification/selection/m3-2-credential-own-stream-snapshot.json | Twelve nodes registered and executed, problems 0 / improvements 0 |

The raw precommit directory retains readers-rg.txt with filenames/line numbers, and command-callers-ast.json. AST over backend/app and scripts found the direct issuer call at adventure_basic_reference.py:778. No direct revoke_credential member call was found in that AST scope. Name-based matching identifies CredentialProjector, reference chain, presentation, land-right and existing event registry consumers. This is static evidence. Dynamic/indirect application consumers remain unverified. The real regression uses the normal authority command API and actual EventStore writes, with read_events wrapping only to deterministically interleave the competitor.

The existing OwnerCommitBuilder receives expected_stream_revisions and pinned_revisions from the same corrected revision map. No storage-core implementation is edited. This unit adds no event type, schema version, Owner, visibility or rule-pack setting. P-3 registration/graph delivery for existing events is covered only to the extent exercised by the registered selections and existing tests. A complete new graph-delivery audit is unperformed.

## DoD and rollback scope

| DoD | Current status |
|---|---|
| U1 Owner and classification | Static preservation of existing Credential authority |
| U2 FactType declaration | Static preservation of existing Credential FactTypes, no new facts |
| U3 registered schema and P-3 | Existing contracts preserved statically, registered/frozen selections returned zero comparison problems |
| U4 shared mechanism | Existing OwnerCommitBuilder used, focused CAS behavior verified |
| U5 R1/R2/R3 | Bounded stale revision, full snapshot equality, semantic retry and duplicate verified. Complete fresh R1/R2/R3 audit unperformed. v2 authority fences pre-provisioned |
| U6 consumers and tests | rg/AST static enumeration plus focused tests and SQLite reopen verified. API-specific checkpoint-tail unperformed |
| U7 subject-oriented reads | Complete read_as/session/privacy audit unperformed by this writer unit |
| U8 rule packs and Resolver | Configuration/Resolver migration unperformed, no new configurable setting |
| U9 probes and regression | Focused/registered/frozen verified. Full backend and Harness failed, U9 blocked |
| U10 source/data classification | Three source paths classified, evidence/board/handoff/daily record verified and unexecuted scope |
| U11 selection | Twelve new nodes registered and executed, problems 0 / improvements 0 |

Scoped rollback command is git revert 5b14cf712bf5b9fb4e80e3f0bc18d3c3187f9501. The minimal change has no persisted format dependency. Actual revert and isolated transplant are unexecuted. It depends on the existing shared base, store, projection and schema contracts already in the A source parent. A minimal closure for transplantation to another baseline has not been verified.

First-use lazy authority registration, corrupted-history repair, API-specific checkpoint-tail, Pool checkpoint consumption, complete U7/U9, production publication configuration, Presence observation authority, deployment, live Unreal and full siege remain outside this bounded verification. Existing H-A-552 shared docs mappings and H-A-558 Population environment ownership escalations remain open.


## Evidence retention and cleanup

Raw outputs and exported Harness reports remain on F outside Git. Automatic approval review rejected recursive removal of this unit's owned `F:/t/a-cs1207` before execution, with reason `blocked by policy`. A read-back confirmed the directory remains. Alternative deletion and retry were unexecuted. `owned-temp-cleanup.json` records this result. Earlier rejected cleanup at `F:/t/a-ci1207` remains separate. Inherited unrelated files were preserved. Harness independently reported its own run-root cleanup passed. `.harness` status and actual contents were inspected before evidence staging.

P-1 scanned the three staged source/test/selection paths before source commit and the four explicit evidence/coordination paths before evidence commit. Both scans covered five pattern families with zero matches. Reports are p1-source-staged.json in the precommit raw directory and p1-evidence-staged.json in the exact-commit raw directory. Cached path lists and cached whitespace checks were inspected.
