# M5-5 H7 Information knowledge-update append-row reconciliation

Date 2026-12-14  
Scope `InformationAuthority.update_knowledge` at `information_runtime.py:740`, its delivery-reaction call path, persisted event and existing H7 registry candidate.  
Classification current-source and caller trace.

## Source and caller mapping

`InformationAuthority.update_knowledge` accepts a committed Social Delivery event through `update_from_delivery`. Before building the batch, it validates the delivery event type/version, recipient, source report and stream revision, delivery stream identity, committed transaction, recipient-visible delivery, and current knowledge-stream revision. It builds exactly one `gameplay.information.knowledge_updated@1` event in `gameplay:information:knowledge:{recipient_ref}:{report_event_id}` with `actor:{recipient_ref}` visibility and an Information outbox entry.

The current call path is the M6-5 Information reaction registered with `L5ReactionDispatcher`, which dispatches the committed delivery event through `TrustedGameplayCommandGateway` to `InformationAuthority.update_from_delivery`, then `update_knowledge`. `GameplayReadAs`, projections, checkpoint/replay, and duplicate-idempotency checks consume or verify the event and are not additional writers.

## Registry and candidate evidence

`INFORMATION_KNOWLEDGE_EVENT_TYPE` is the fixed event constant used by the event batch. The current Stormnight EventSchema factory registers version 1 with digest `sha256:information:knowledge-updated:v1`. The existing H7 candidate is `canonical-evidence`, maps to Pack FactType `fact:information:siege:report_knowledge`, and retains its canonical Owner, machine primitive, stream, identity, and recipient-private visibility evidence. No candidate or contract count changed.

The application-composed `GameplayEventStore` still receives no EventSchema registry in `main.py`, so the exact factory registration does not establish append-time enforcement. Producer capability remains unfilled.

## Snapshot reconciliation

Append snapshot `20261214-31` copies snapshot `20261214-30`, retains 271 source rows, and changes only `gameplay/information_runtime.py:740`. The row resolves to one knowledge event. The paired owner-input snapshot retains all 356 rows and remains byte-identical to snapshot `20261214-30`, with status counts 14 `canonical-evidence`, 169 `contract-only`, and 173 `unmapped`.

External snapshots:

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-31/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-31/owner-input-template.csv`

## Verification

The focused selection covered `test_siege_information_runtime.py`, `test_information_production_wiring.py`, `test_information_replay_checkpoint.py`, and `test_m6_5_siege_runtime.py`. It returned `83 passed, 6 warnings` on Python 3.12.2. Repository `run_scope` cleaned the run, exit `0`, run ID `781400361b2f48d08909579d72e1349b`.

Harness `docs` passed all six checks and cleanup, exit `0`, run ID `d3749a9ffbc4451e84f44cd8b90821e6`. Final `git diff --check` passed, and `.harness` remained clean.
