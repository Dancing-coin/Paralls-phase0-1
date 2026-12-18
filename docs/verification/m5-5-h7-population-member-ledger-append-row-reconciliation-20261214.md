# M5-5 H7 Population member-ledger append-row reconciliation

Date: 2026-12-14  
Scope: `WorldContinuityRuntime._append_member_record`, concrete record-type event selection, and current app reachability.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event selection and append behavior

`_append_member_record` selects one event from the record's concrete type. `MemberReentryRecord` selects `population.world.member_reentry_recorded@1`, `MemberHandoffRecord` selects `population.world.member_handoff_recorded@1`, and `MemberLedgerRecord` or `MemberResultRecord` selects `population.world.member_ledger_recorded@1`.

It builds a one-event batch on `population:members:v1:{digest(world_ref, cohort_ref)}` with `authority_only` visibility and the `world_runtime.cadence` principal, then calls the shared store. The three exact schema declarations and replay adapters exist in `population_continuity/member_ledger.py`. They are local registrations, not current central Stormnight EventSchema registrations. Projection, checkpoint, replay, and member-handoff read methods consume committed events.

`main.py` constructs `WorldContinuityRuntime`, but no current `backend/app` call to `register_member_ledger`, `register_member_reentry`, or `prepare_member_handoff` was found. Those writer paths are invoked from `FloodVerticalScenario`.

## Registry and snapshot evidence

The existing three owner-input candidates retain their local schema refs and digests and remain `unmapped`. Exact central Stormnight factory registration, governed-contract/descriptor matches, and Pack FactType mappings are absent. Existing canonical fields remain unset.

Append snapshot `20261214-72` carries forward all 271 rows and resolves `world.py:224` to the three concrete-record-selected event names. The paired owner-input snapshot retains 443 unique candidates with 19 `canonical-evidence`, 176 `contract-only`, and 248 `unmapped`; candidate statuses and schema identity fields are unchanged.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-72/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-72/owner-input-template.csv`

## Verification and limits

- Source review confirmed the three concrete record-type selectors, single-event batch, authority-only visibility, owner principal, and identity-digested stream.
- App source review found runtime composition but no current app caller to the member-ledger writers; scenario callers are in `FloodVerticalScenario`.
- Snapshot reconciliation retained 271 unique append source keys and added no candidates.
- Static-only audit. No runtime code changed and no focused pytest suite was run.
- Harness `docs` passed all six checks, exit `0`, run ID `d7e458db28e24c758caaa58549dc24a9`, and cleaned its run directory. `git diff --check` passed with existing line-ending conversion notices.
- `.harness` received no run artifacts.

This resolves one H7 append row. Broader H7 inventory, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
