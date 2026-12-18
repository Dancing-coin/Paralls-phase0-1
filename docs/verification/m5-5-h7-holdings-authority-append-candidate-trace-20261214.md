# M5-5 H7 Holdings Authority append-candidate trace

Date: 2026-12-14  
Scope: resolve `HoldingsAuthorityService._append` at `holdings_runtime.py:807` against operation-selected event specs and direct schema, contract, Pack, and caller evidence.  
Classification: current-source and registry trace with focused tests.

## Source mapping

`HoldingsAuthorityService._append` receives operation-selected event specs. The public writer methods select ten fixed event types across lot creation, reservation lifecycle, lot/reservation transfers, consumption, loss, split, and merge. The helper constructs an `OwnerCommitBuilder` batch, attaches an `OwnerAuthorizedFragment`, pins the selected Holdings FactType stream revision, appends, and rejects failed results.

The runtime principal defaults to `owner:holdings`, and the source-rule ref is `holdings-runtime:owner-command@1`. These are implementation declarations and do not independently establish canonical registered Owner identity. The current `backend/app` tree contains no caller constructing or invoking `HoldingsAuthorityService`. Projector/checkpoint/test references remain consumer or test evidence.

## Registry evidence and candidate handling

All ten event names have exact Stormnight version 1 registrations, with event-specific digests copied to the owner-input snapshot. Each has zero distinct contract matches across all six current governed-contract partitions and no exact Pack FactType mapping. All ten rows are `unmapped` for canonical mapping purposes and marked `schema-only-evidence`. EventSchema identity does not fill the canonical Owner, FactType, primitive, stream, identity, scope, visibility, producer capability, or transaction fields.

## Reconciliation and verification

Append snapshot `20261214-23` retains 271 unique source rows and changes only `gameplay/holdings_runtime.py:807` from `20261214-22`. The paired owner-input snapshot contains 342 unique candidates across 26 columns and adds ten Holdings events. Six-partition distinct-contract reconciliation has zero mismatches. Status counts are 14 `canonical-evidence`, 157 `contract-only`, and 171 `unmapped`. Generic/helper append-resolution rows decrease from 37 to 36.

`test_holdings_runtime.py`, `test_holdings_fact_type_registry.py`, and `test_holdings_durable_reopen.py` returned `26 passed, 2 warnings` on Python 3.12.

Harness `docs` passed all six checks and cleanup with run ID `0e2ee823c9704dbe96f335829168fe5e`. `git diff --check` passed with existing CRLF notices. `git status --short -- .harness` was empty.

The initially entered Harness script path omitted `scripts/verification/`. That command did not execute. The documented repository command then completed successfully.
