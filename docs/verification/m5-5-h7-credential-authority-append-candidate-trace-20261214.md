# M5-5 H7 Credential Authority append-candidate trace

Date: 2026-12-14  
Scope: resolve `CredentialAuthorityService._append` rows at `credential_runtime.py:643` and `:644` against caller-built event batches, current application call paths, and direct registry evidence.  
Classification: current-source and app-caller trace with static registry reconciliation and focused tests.

## Source and caller mapping

`CredentialAuthorityService._append` receives fully formed event dictionaries and revision data. Its two store calls select the v2 authority-context path or the ordinary append path and do not select event types.

Its callers can produce eight distinct event types:

- Legacy paths emit `gameplay.credential.issued`, `.revoked`, and `.superseded` at schema version 1.
- V2 paths emit `gameplay.credential.link_issued`, `.link_revoked`, `.link_superseded`, `.item_claimed`, and `.item_released`. `link_issued` uses version 2 for right-backed links and version 3 for bond-backed links. Issue and supersede create holder claims, while revoke and supersede release holders.

The current `backend/app` tree calls `issue_credential` through `AdventureBasicReference.issue_deed_credential`. No application call to `activate_v2_authority`, `revoke_credential`, or `supersede_credential` was found. V2 source support remains reachable only when callers activate it outside current app composition. `CredentialProjector`, duplicate detection, presentation validation, and replay references are consumers.

## Registry evidence and candidate handling

Each of the eight event names has zero exact matches in the six governed-contract partitions and no exact Stormnight factory registration. The legacy Pack alias `credential_link_legacy_v1` resolves the three v1 event keys to `fact:credential:*:link`. Its Pack FactType declares Owner `Ownership`, primitive `machine`, `entity_ref` identity, and private visibility. The legacy runtime writes to shared stream `gameplay:credentials` with event visibility `authority_only`, and the Pack records that as a known deviation. The canonical stream and migration semantics remain unresolved.

The V2 link event schemas have local version/digest declarations in `credential_v2_event_schema.py`, including both `link_issued` versions. They have no exact Pack FactType mapping or Stormnight factory registration. Holder transitions have local validation at version 2 without a schema digest declaration. No canonical v2 mapping was inferred.

The paired owner-input snapshot adds the eight events as unmapped candidates while preserving existing classifications and canonical fields. Legacy rows record the direct Pack alias evidence, but retain unresolved stream and visibility semantics. V2 canonical mapping fields remain blank.

## Reconciliation and verification

Append snapshot `20261214-17` retains 271 unique rows and changes only the two Credential `_append` rows from `20261214-16`. The paired owner-input snapshot contains 317 unique events across 26 columns. All six governed-contract partition counts reconcile with zero distinct-contract mismatches. Status counts are 11 `canonical-evidence`, 155 `contract-only`, and 151 `unmapped`. Generic/helper append-resolution rows decrease from 44 to 42.

Focused Credential runtime, V2 event schema/cutover/fence, Pack boundary, and Adventure Basic scenario 4 tests returned `84 passed, 2 warnings`. The remaining Credential FactType registry tests returned `30 passed, 1 deselected, 2 warnings`. A combined run including the deselected test failed at `test_code_and_data_models_share_registration_and_evaluation` with `resolver_not_pure` for its two test-only resolver registrations. No runtime or test code was changed in this increment. Harness `docs` passed all six checks and cleanup with run ID `24d2167de59f4d5db8ffed0bb6d13f2f`. `git diff --check` passed with existing CRLF notices. `git status --short -- .harness` was empty and `.harness` contained only its tracked configuration/reference files.

