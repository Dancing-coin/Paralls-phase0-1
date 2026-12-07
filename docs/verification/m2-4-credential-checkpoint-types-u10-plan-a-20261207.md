# Credential numeric-type correction scoped U10 plan

## Scope and authority

Validate actual rollback of source be9b3cd113f337a53c6a62c5e27c83884c726e67 in an owned detached F-drive checkout. Start from published evidence tip ef3b2e4c27d86da8dcb11f9c3d03db52d10dae28 to detect later dependency conflicts. Record conflicts literally and abort only the temporary operation. Then check out the source, revert the source, run its remaining focused contract tests, and reapply the source with cherry-pick. After recording the published-tip plan conflict, separately validate a controlled tip rollback that retains the historical plan and a revert-of-revert that restores the full tip tree. Compare trees with the original source and run all nine focused files. This closes only this correction's scoped rollback evidence. Independent integration dependency closure and other migrations remain unverified.

Use the existing architecture, sequence and data-flow diagrams in [the correction plan](m2-4-credential-checkpoint-types-plan-a-20261207.md). This is a validation-only unit. No runtime or test assertion edits are planned. Published A, integration, main, B refs and inherited working files are preserved. All fresh temporary data and raw evidence use F. Verify Python3.12.2 and exact temporary checkout app import before every pytest.

## Steps

- [x] Record exact protected refs and fresh directory ownership.
- [x] Attempt published-tip source revert and record any dependent-document conflict.
- [x] Execute source revert and focused tests.
- [x] Reapply source, compare tree identity and execute focused tests.
- [x] Record cleanup, evidence and A-only publication.

Raw evidence F:/paralls-verification/thread-a/m24-credential-types-u10-20261207-01/. Previous full backend and Harness failures retain their measured source attribution. This document-only unit does not repeat broad acceptance or establish overall U9.

## Recorded outcome

Source revert148passed and reapplication154passed. Published-tip plain revert has one historical-plan conflict. Explicit documentation-only resolution yields148passed, and reverting that rollback restores the exact published-tip tree with154passed. Both temporary paths are cleaned. Full details and publication receipt are in the adjacent evidence and external delivery.json.

Documentation checks report4passed in2.98s,exit0. The separate owned F:/t/a-cctu10docs1207 directory was removed afterward, docs-cleanup.json verifies absence.
