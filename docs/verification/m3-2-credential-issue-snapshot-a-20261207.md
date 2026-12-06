# Credential issuance inventory revision consistency

## Bounded plan

Source HEAD `0771c7ea89eeff9d6cfb69477439ee3defb20845`. This unit follows the approved Architecture v2 M3-2 captured-read contract and Credential evidence-only ownership boundary. Runtime scope is `credential_runtime.py` and its tests. Persisted schemas and protected storage files are outside this unit.

1. Reproduce the suspected inventory read-vector race using a real inventory commit after capture. Cover v1, v2 and Bond v3 with memory and SQLite stores.
2. If reproduced, derive the inventory revision from the same captured events used for presence validation, following the existing supersede implementation.
3. Verify rejection, exact persistent-state equality with pre-provisioned v2 authority fences, same-key retry, duplicate replay and durable reopen. Lazy fence provisioning is a separate existing behavior and is outside the zero-write claim.
4. Run focused and registered/frozen selections. Record exact source identities and all failed or unexecuted gates. Commit and push only A-owned paths and branch.

## Current investigation

Static callgraph shows production land-right already supplies captured events through `_verify_presentation_from_events`. Public `verify_right_holder_presentation` has test callers in the inspected repository. No new snapshot optimization is included in this correctness unit.

The race was reproduced at `issue_credential`, which validated inventory from captured events and then read a fresh inventory head. All six regression nodes failed because issuance committed after the real inventory append. The runtime now derives this revision from captured events, following supersede. Runtime diff changes one revision derivation and introduces no tuple cache, event type, version or payload field.

## Architecture diagram

```mermaid
flowchart LR
  Chain[Current CredentialReferenceChain] --> Credential[Current Credential authority]
  Credential --> Capture[Current event capture]
  Capture --> Projection[Current inventory projection]
  Capture --> Revision[Implemented captured revision pin]
  Revision --> CAS[Existing EventStore CAS]
  Credential --> CAS
  Inventory[Current Inventory authority] --> CAS
```

## Sequence diagram

```mermaid
sequenceDiagram
  participant C as Credential authority
  participant S as EventStore
  participant I as Inventory authority
  C->>S: Capture events at inventory revision N
  I->>S: Commit inventory revision N+1
  C->>S: Append pinned to captured revision N
  S-->>C: revision_conflict
```

## Data-flow diagram

```mermaid
flowchart LR
  Events[Authoritative captured events] --> Presence[Current item-presence validation]
  Events --> Revision[Implemented captured inventory revision]
  Presence --> Batch[Credential evidence batch]
  Revision --> Batch
  Batch --> Store[Authoritative append and revision validation]
  Store --> Outcome[Commit or revision_conflict]
```

## Verification status

Raw root `F:/paralls-verification/thread-a/m32-credential-issue-20261207-01/`. Python 3.12.2, SQLite 3.43.1 and A-worktree import verified in `red-environment.log`. TEMP/TMP/TMPDIR use existing short F path `F:/t/a-ci1207`.

RED command `python -m pytest backend/tests/test_credential_runtime.py -k test_issue_pins_inventory_head_from_the_event_snapshot -q --tb=short --basetemp=F:/t/a-ci1207/red` returned `6 failed, 14 deselected, 2 warnings in 0.45s`, exit 1. Every failure is the expected `assert not result.committed`.

GREEN command `python -m pytest backend/tests/test_credential_runtime.py -q --tb=short --basetemp=F:/t/a-ci1207/green` returned `20 passed, 2 warnings in 0.43s`, exit 0. All runs disable pytest cache and bytecode output. Exact-commit regression results follow below.

Static rg output is retained in `readers-rg.log` and `schema-static.log`. Readers include Credential projector, reference chain, presentation and land-right. Existing historical events remain readable under the same versioned schema. Existing idempotency records are checked before projection and revision derivation. An unrecorded conflict can retry with the same key against fresh events. No baseline assertion or protected file changed.

## Scope and acceptance limits

The fixture explicitly provisions v2 link/holder authority streams before the injected conflict. Full snapshot equality covers the rejected issuance after the competing inventory commit under that prerequisite. First-use lazy authority-fence registration is untested by this unit. The SQLite test reopens after successful retry and duplicate replay, which verifies final-state recovery. A close/reopen between rejection and retry and API-specific checkpoint-tail recovery are untested.

U1/U3 are static. U2/U4/U5 have bounded focused verification. U6 has final durable reopen only. U7 is partial with dependent selections exercised. U8 is not performed. U9 focused and selection gates are verified, while full backend and Harness all remain blocked as recorded below. U10 evidence is recorded with actual revert/transplant untested. U11 registers and exercises six regression nodes in `selection/m3-2-credential-issue-snapshot.json`.

No additional input from B is required. Complete M3-2, U7/U9, H-A-552/H-A-558, production configuration, deployment, live Unreal and full siege remain open. A standalone revert of the runtime/test/selection commit is structurally scoped but unexecuted.

## Exact-commit regression

Acceptance commit `73a27cee9a1299faa25d25919fa619d347c40805`, direct parent `0771c7ea89eeff9d6cfb69477439ee3defb20845`. Reproducible runner and per-stage command JSON, environment checks, stdout and exit records are retained under `F:/paralls-verification/thread-a/m32-credential-issue-committed-73a27cee-20261207-01/`. `final-summary.json` confirms completion. Python `F:/codex-temp/paralls-g0-py312/Scripts/python.exe` is 3.12.2, SQLite is 3.43.1 and `app.__file__` resolves to this A checkout's `backend/app/__init__.py`. Before each stage, the runner verifies A PYTHONPATH and the existing F temporary directory. TEMP, TMP and TMPDIR all use `F:/t/a-ci1207`.

| Gate | Actual result | Level |
|---|---|---|
| Credential/adventure/Ownership/owner-base focused files | `204 passed, 6 warnings in 11.68s`, exit 0 | Verified within the focused scope |
| All registered unit manifests | 137 manifests, 925 selected-node executions, every comparison `problems=0 improvements=0`, exit 0 | Verified selections |
| Frozen ownership/modifier/equipment/inventory/shared-replay | `24/12/87/56/990` selected, each `problems=0 improvements=0`, exit 0 | Verified selections |
| Full backend | `5 failed, 11221 passed, 2 skipped, 2 xfailed, 245 warnings in 1657.68s (0:27:37)`, exit 1 | Failed, attributed below |
| Harness all | Docs failed `superpowers_specs_have_plans=missing`, exit 1. Subsequent profiles unexecuted. Cleanup passed | Failed/incomplete, H-A-552 |

The 142 selection comparisons are individually recorded in `aggregate-summary.json`. Exact focused file arguments are in `focused-command.json`. All pytest commands ran from the A worktree root after import verification. Focused invocation is `python -m pytest <focused files> -q --tb=short`. Each comparison invokes `python docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A checkout> --selection <manifest> --output <unique raw subdirectory>`. Full invocation is `python -m pytest backend/tests -v --tb=short`. The runner disables bytecode and pytest cache, sets a short per-stage F basetemp and checks source identity after every stage.

Harness invocation is `python scripts/verification/harness.py --profile all --export-evidence <raw root>/harness-export`. Six existing spec/plan pairs lack checker-recognized filename mappings under H-A-552. Reports are exported in `harness-export/`. Harness reports broader identity `73a27cee9a1299faa25d25919fa619d347c40805+dirty:dfc67e3eacbbc8000e0d3d2cf3832aa5c3163f8097881214e2483173150441f0`, including inherited unrelated untracked paths. Exact HEAD and tracked backend/tests/packs/selection identity remained fixed throughout. Their runner-defined SHA256 is `de1fd4433b6abbe9bc20efbfaaea8cb7ce7ea658957ab66dbbb2159ea6abc711`.

## Full-failure attribution

Raw attribution `F:/paralls-verification/thread-a/m32-credential-issue-attribution-73a27cee-20261207-01/` retains node list, commands, imports, stdout and `summary.json`. The same five failing nodes were rerun with the same Python and short F temp under the acceptance commit and its direct parent in a detached temporary worktree. Current result `5 failed, 2 warnings in 13.32s`, parent result `5 failed, 2 warnings in 23.86s`, both exit 1.

| Failing node | Reproduced signature in current and direct parent |
|---|---|
| `test_calibration_repair_contracts.py::test_all_22_repaired_budgets_equal_fixed_official_usage` | Missing `tokenizers` |
| `test_character_task45_behavior.py::test_task45_headless_probe_observes_shared_path_and_contact_contract` | Godot 4.6.3 cannot resolve `CharacterMotor` |
| `test_population_cold_ready_gate.py::test_cold_ready` | `KeyError: resource_bounds` |
| `test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle` | Missing `GIT_CONFIG_VALUE_0`, Git exit 128, existing H-A-558 |
| `test_role_presentation_adapter_contract.py::test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration` | Cannot resolve `CharacterEmbodimentAssetRegistry` |

The fresh parent checkout's Godot import state differs from the existing A checkout. Both reproduce the listed signatures. This comparison attributes these five failures to conditions already present in the direct parent. Full backend remains failed. The parent worktree was checked clean and removed normally. Protected integration/main local and remote-tracking refs stayed fixed throughout the exact-commit run.

## Rollback and remaining acceptance

Static scoped rollback is `git revert 73a27cee9a1299faa25d25919fa619d347c40805`. Actual revert and independent transplantation were not executed. This correctness fix preserves persisted contracts. The focused matrix verifies conflict rejection, retry, duplicate receipt and final-state reopen under its documented fence prerequisite. Reopen between rejection and retry, first-use lazy fence registration, API-specific checkpoint-tail, complete U7/U9, production session budgets, deployment/live Unreal/full siege remain unverified. Production configuration and Presence observation authority retain their existing open inputs. This unit requires no new B factual input.

## Retention and publication checks

P-1 five-pattern scan of this unit's added runtime/test/selection/evidence/coordination lines returned zero hits. Sanitized rules and results are in `p1-evidence-precommit.json` under the exact-commit raw root. `git diff --check` and staged-path inspection are required before the evidence commit. `.harness` tracked status is clean and top-level contents were inspected.

Automatic approval review rejected the command containing owned temporary-directory cleanup before execution. Cleanup of `F:/t/a-ci1207` was not performed. These owned temporary directories and all exported raw evidence remain on F. Unrelated existing untracked paths remain present.
