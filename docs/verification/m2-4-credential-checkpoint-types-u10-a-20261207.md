# Credential numeric-type correction scoped rollback evidence

## Exact scope

Source be9b3cd113f337a53c6a62c5e27c83884c726e67 and published evidence tip ef3b2e4c27d86da8dcb11f9c3d03db52d10dae28 were tested in the owned detached checkout F:/codex-temp/a-cct-u10-20261207-01. Python3.12.2, SQLite3.43.1 and exact temporary app import were checked before each pytest. TEMP, TMP and TMPDIR were explicitly set to F:/t/a-cctu101207. Commands, literal outputs, XML, tree IDs and results are retained at F:/paralls-verification/thread-a/m24-credential-types-u10-20261207-01/. The [validation plan](m2-4-credential-checkpoint-types-u10-plan-a-20261207.md) links the existing architecture, sequence and data-flow diagrams.

## Verified original-source rollback and reapplication

Actual source revert created temporary detached commit 2ee524e65396ecd4a1ff95c6f551627d1b8d0452. Its complete Git tree 12c5fb50f5c5a4c36691d29b446896eec231212f equals the source parent tree. The nine focused files report 148 passed, 3 warnings in7.40s, exit0. The six added corruption tests are removed by this rollback. This verifies the prior supported behavior under its original tests.

Actual cherry-pick of the source onto that reverted tree created temporary commit 4a45dd6b14d600e77f881d739bb74954993a8ee9. Its tree 016ae92012802e72c445ae5c1006c83b614c441f equals the original source tree. The same nine focused files report 154 passed, 3 warnings in7.68s, exit0, including the six corruption vectors. The third warning is the existing record_property/JUnit compatibility warning. Temporary status was clean.

## Verified published-tip dependency and controlled rollback

Plain git revert --no-edit be9b3cd113f337a53c6a62c5e27c83884c726e67 on ef3b2e4c exited1. Its sole conflict was docs/verification/m2-4-credential-checkpoint-types-plan-a-20261207.md, deleted by the revert but modified by the later evidence commit. The first temporary revert was aborted. Consequently a conflict-free independent revert from the published tip is unverified and the literal attempt failed.

A second temporary attempt retained that exact historical plan from HEAD with git restore --source=HEAD --staged --worktree -- docs/verification/m2-4-credential-checkpoint-types-plan-a-20261207.md, then git revert --continue. This explicit documentation-only resolution created temporary commit 83b38dfab2ec64008abe1ba4ef153fb1f1925712. Only credential_runtime.py, test_credential_checkpoint.py and the six-node selection changed from the published tip. The nine focused files report 148 passed, 3 warnings in5.30s, exit0.

Reverting that temporary rollback created 4f7e9122e0509597b145a83903144f434f2b5c4b. The full tree 9da9840141552ec6bb274054b25cb5aaafe403da equals the original published tip. The nine focused files report 154 passed, 3 warnings in5.93s, exit0. Temporary status was clean. These four temporary commits were used only for verification and are outside the A delivery branch.

## Interpretation and DoD

U10 for this specific correction has actual rollback and reapplication evidence. At the source commit rollback is clean. At the later evidence tip rollback requires the documented historical-plan resolution. Integration dependency-closure transplant, rollback of the entire checkpoint migration, and replay of user production saves under rolled-back code remain unperformed. Any future rollback must account for subsequent commits. Source tree equality and passing focused tests establish only the measured source pair.

U1/U2/U3 remain the original correction's static preservation findings. U4/U5/U6 reuse its committed type-corruption, zero-write and SQLite reopen evidence and the focused reruns here. This validation-only unit implements no new runtime, Owner, schema or test assertion changes. U7 and U8 remain unperformed in this unit. U9 has these four focused runs only. No selections, full backend or Harness all were rerun for this documentation-only unit. The original source's full backend result remains3failed/11355passed/2skipped/2xfailed and Harness result remains13profiles passed/one failed/66unexecuted. U11 reapplication restores and executes the six registered vectors.

## Ownership, cleanup and publication

The protected A branch, local integration/main and origin integration/main refs matched before and after isolated verification. B factual input is unnecessary for this correction. B publication to its own branch and delivery-aware principal propagation retain separate ownership. Live Godot/Harness aggregation, deployment, Unreal and full siege remain separate gaps. Historical B-reported Pool and Presence gaps must be checked against newer A evidence before being reused as current blockers.

Cleanup removed the current-unit worktree and F:/t/a-cctu101207. cleanup.json records 7149 checkout files/3632026570 bytes and190 temporary files/24663776 bytes, with both paths absent afterward. Unrelated inherited and previously retained paths keep their disposition. Raw evidence remains on F. A-only evidence publication and documentation-check results are recorded in external delivery.json.

Documentation checks report4passed in2.98s,exit0. The separate owned F:/t/a-cctu10docs1207 directory was removed afterward, docs-cleanup.json verifies absence.
