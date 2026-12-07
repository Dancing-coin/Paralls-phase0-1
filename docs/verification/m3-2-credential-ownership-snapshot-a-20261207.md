# Credential issuance captured Ownership revision

## Bounded execution plan

Source `0baca959a4d85efe592e6dc2b17b2f4427380a91`. This unit investigates the approved captured-read/revision conflict contract within A-owned Credential code. Existing architecture, sequence and data-flow diagrams are linked from [the captured inventory evidence](m3-2-credential-issue-snapshot-a-20261207.md).

1. Preserve existing tests. Add schema v1/v2/v3 and memory/SQLite/immediate-reopen cases using a real Ownership title transfer after the issuance event snapshot is captured. Pre-provision v2 authority fences.
2. Require revision_conflict and complete snapshot equality after the competing transfer. Retry the same key using fresh events, verify duplicate receipt and persistent reopen. Credential remains evidence-only under the existing title-transfer contract.
3. Run RED before runtime edits. If reproduced, replace fresh Ownership heads in issuance with the already captured Ownership projector revision. No persisted schema or authority contract change is planned.
4. Run focused tests, register new nodes, commit scoped source, then verify that exact source using registered/frozen selections, full backend and Harness all. Attribute failures without changing unrelated files. Record evidence, DoD, daily and handoff, then push A only.

## Investigation status

The v1/v2 race was dynamically reproduced in the RED matrix below. v3 is the captured-revision control. Full U7/U9, first-use fence provisioning and checkpoint-tail remain outside this focused matrix. No additional factual input from B is required.

## Reproduction and focused verification

RED returned `6 failed, 3 passed, 2 warnings in 0.69s`, exit 1. All six v1/v2 cases failed at the expected rejection assertion because issuance committed after a real Ownership title transfer. All three v3 control cases passed. Runtime now pins Ownership revision from the same captured projector in v1/v2 as in v3. Persisted event types, versions and payloads retain their existing contracts. Existing duplicate results are checked before snapshot/revision capture. An unrecorded conflict can retry with the original key against fresh facts.

GREEN focused Credential/adventure/Ownership/owner-base coverage returned `216 passed, 6 warnings in 13.15s`, exit 0. Exact arguments and stdout are retained in `F:/paralls-verification/thread-a/m32-credential-ownership-snapshot-20261207-01/`. The fixture pre-provisions v2 stream fences. SQLite variants include closing immediately after rejection, snapshot equality after reopen, same-key retry, duplicate zero-write and final reopen. Existing nine inventory-race nodes remain intact.

Python is 3.12.2, SQLite 3.43.1, app resolves to this A worktree, and TEMP/TMP/TMPDIR point to `F:/t/a-co1207`. Both pytest stages used a fresh existing F root, disabled bytecode and disabled pytest cache. The trailing evidence-inspection command referenced a nonexistent `runner.py` after GREEN had finished. The actual archived runner is `run.py`, identified before reuse. GREEN itself exited 0.

Static consumer evidence is retained as `reader-rg.txt`. Credential projector, reference chain, presentation and land-right continue reading the same event contracts. This correction adds no event/schema/Owner and touches no storage-core or other-owner runtime. Exact-commit acceptance is recorded below. U1/U3 are static, U2/U4/U5/U6 have bounded verification, U7 partial, U8 not performed, U9 blocked by full backend and Harness failures, U10 scoped rollback is unexecuted and U11 registers nine executed nodes. No new B input is required.


## Architecture diagram

```mermaid
flowchart LR
  Chain[Current Credential reference chain] --> Credential[Current Credential authority]
  Credential --> Capture[Captured authoritative events]
  Capture --> Ownership[Current Ownership projection]
  Ownership --> Pin[Implemented captured Ownership revision]
  Ownership --> Check[Current holder and right validation]
  Check --> Batch[Credential evidence batch]
  Pin --> Store[Existing EventStore CAS boundary]
  Batch --> Store
  Title[Current Ownership authority] --> Store
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant C as Credential authority
  participant S as EventStore
  participant O as Ownership authority
  C->>S: Capture Ownership events at revision N
  C->>C: Validate holder and derive revision N
  O->>S: Commit title transfer at revision N+1
  C->>S: Append Credential with Ownership revision N
  S-->>C: revision_conflict
  C->>S: Same-key retry with fresh facts
  S-->>C: Existing evidence-only issuance outcome
```

## Data-flow diagram

```mermaid
flowchart LR
  Events[Authoritative Ownership event snapshot] --> Projection[Ownership projector]
  Projection --> Validation[Holder and right validation]
  Projection --> Vector[Captured source revision vector]
  Validation --> Evidence[Credential evidence proposal]
  Vector --> CAS[Authoritative atomic revision check]
  Evidence --> CAS
  CAS --> Result[Commit or revision_conflict]
  Future[Deferred API-specific checkpoint-tail coverage]
```

## Exact-commit acceptance

Source commit `10c35d91a65e1f4e21a6c7d6e10eb80f420d557e`, parent `0baca959a4d85efe592e6dc2b17b2f4427380a91`. Raw evidence and the complete executable `run.py` are retained at `F:/paralls-verification/thread-a/m32-credential-ownership-committed-10c35d91-20261207-01/`. Each stage records its command, import probe, stdout and exit status. The results belong to this exact runtime/tests/packs/selection identity.

| Stage | Observed result | Classification |
|---|---|---|
| Focused Credential/adventure/Ownership/owner-base | `216 passed, 6 warnings in 12.66s`, exit 0 | Verified within selection |
| Registered manifests | 138 manifests, 937 selected-node executions, each `problems=0 improvements=0`, exit 0 | Verified within selections |
| Frozen ownership/modifier/equipment/inventory/shared-replay | `24/12/87/56/990`, each `problems=0 improvements=0`, exit 0 | Verified within selections |
| Total comparisons | 143, every comparison exit 0 | Verified |
| Full backend | `5 failed, 11233 passed, 2 skipped, 2 xfailed, 245 warnings in 1665.81s (0:27:45)`, exit 1 | Executed with failures, U9 blocked |
| Harness all | exit 1, docs `superpowers_specs_have_plans=missing` | Executed with failure, later profiles unexecuted |
| Harness owned-run cleanup | passed | Verified by exported report |

The archived runner invokes `python -m pytest backend/tests -v --tb=short` for full backend and `python scripts/verification/harness.py --profile all --export-evidence <raw-root>/harness-export` for Harness. Registered and frozen comparisons invoke `docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A-worktree> --selection <manifest> --output <unique-stage-root>`. Focused filenames and every expanded argument are in `focused-command.json` and `run.py`. No completed stage was rerun to retrieve its recorded result.

Before each pytest/comparison/Harness stage, the runner checked Python 3.12.2, SQLite 3.43.1, `app.__file__` at this A worktree's `backend/app/__init__.py`, and F-drive temporary storage. `PYTHONPATH` points to A/backend. TEMP/TMP/TMPDIR point to `F:/t/a-co1207`, bytecode is disabled and pytest cache is disabled. Cwd is the A root. B test scheduling was checked before full backend. HEAD and tracked source identity remained fixed throughout.

Tracked runtime/tests/packs/selection SHA-256 identity is `d5c17733158818c8d54c0d2d7e35e2621ba075b84b664cdba8797f9bc83cbce6`. The broader Harness identity is `10c35d91a65e1f4e21a6c7d6e10eb80f420d557e+dirty:3ef9cffef02ece27e4609d1fac423bf8a1fd1e634772dd2fe615edb8b4914ee1`, reflecting evidence edits and inherited unrelated untracked paths. Local/origin integration stayed at `cd79102589670d64ac8d8b342dd91673c4d710e3`, local main at `ea07b2122936a57cc0cab25ea5b5ffa1a0f74d9b` and origin/main at `1876db21da863b1186d2859eb56ffa8921cc9702` during acceptance.

### Full failure signatures and attribution limits

| Node under backend/tests | Current observed signature |
|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | `ModuleNotFoundError` for `tokenizers` |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot 4.6.3 cannot resolve `CharacterMotor` |
| `test_population_cold_ready_gate.py::test_cold_ready` | `KeyError` for `resource_bounds` |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | missing `GIT_CONFIG_VALUE_0`, Git exit 128 |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | cannot resolve `CharacterEmbodimentAssetRegistry` |

Current signatures were read from `full-backend.log` and `full-failures-only.log`. These match the prior five signatures documented in [the inventory snapshot evidence](m3-2-credential-issue-snapshot-a-20261207.md), whose direct-parent reproduction belongs to `73a27cee` against `0771c7ea`. Direct-parent attribution for current `10c35d91` was unexecuted. H-A-552 retains shared docs-checker ownership and six unrecognized spec/plan mappings. H-A-558 retains the Population environment escalation. Later Harness profiles have no execution result in this run.

### Static consumers and DoD

The precommit root `F:/paralls-verification/thread-a/m32-credential-ownership-snapshot-20261207-01/` retains `reader-rg.txt` and `issue-call-sites-ast.json`. The AST scan found one direct application/script issuer call at `backend/app/gameplay/adventure_basic_reference.py:778`, `self._credential_authority.issue_credential`. Name matches identify Credential projector, reference-chain, presentation and land-right readers of the existing event contract. These caller findings are static. Dynamic or indirect callers outside the focused matrix remain unverified.

| DoD | Status and scope |
|---|---|
| U1 | Static contract and scope audit |
| U2 | Bounded issuance/title-transfer behavior verified for v1/v2/v3 |
| U3 | Static Owner/event-contract preservation review |
| U4 | Memory/SQLite/reopen replay outcomes verified within matrix |
| U5 | Revision conflict, full snapshot equality, retry and duplicate zero writes verified with v2 fences pre-provisioned |
| U6 | Durable reopen before retry and after duplicate verified in selected cases |
| U7 | Partial, complete cross-domain coverage open |
| U8 | Migration unperformed |
| U9 | Focused/registered/frozen verified, full backend and Harness blocked |
| U10 | Scoped rollback documented, actual revert/transplant unexecuted |
| U11 | Nine regression nodes registered and executed |

Scoped source rollback is `git revert 10c35d91a65e1f4e21a6c7d6e10eb80f420d557e`. Independent revert and isolated transplantation are static assessments, unexecuted. First-use lazy authority provisioning, API-specific checkpoint-tail, Pool checkpoint consumption, complete U7/U9, production session budgets, deployment, live Unreal and full siege remain uncovered. B needs no additional factual input for this correction. Production publication configuration and Presence observation authority retain their recorded open inputs.

### Evidence retention

Raw outputs remain on F outside Git. Current `F:/t/a-co1207` is retained pending safe owned cleanup. Earlier automatic approval review rejected cleanup of `F:/t/a-ci1207`; that cleanup remains unexecuted. Prior `F:/t/a-cr1207` is also retained. Inherited unrelated untracked paths were preserved. Harness cleaned its own run root and exported diagnostics. This evidence update changes four documentation/coordination paths only.
