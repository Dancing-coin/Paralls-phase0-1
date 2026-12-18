# M5-5 H7 Information report publish append-row reconciliation

Date 2026-12-14  
Scope `InformationAuthority.publish_siege_report` at `information_runtime.py:288`, its application call path, exact persisted event, current EventSchema factory registration, and existing H7 candidates.  
Classification current-source and registry trace.

## Source and caller mapping

`InformationAuthority.publish_siege_report` validates the signed report receipt, current source event and revision, and publication time window before constructing a one-event batch. The event type is the `INFORMATION_REPORT_EVENT` constant, `gameplay.information.siege_report_published@1`. It writes `gameplay:information:report:{recipient_ref}:{report_ref}` with `actor:{recipient_ref}` visibility, the publication world tick, source causation, and one outbox entry. The current app route in `main.py` calls `M6_5SiegeRuntime.publish_siege_report`, which reaches this method.

After the report commit, the method calls `SocialDeliveryAuthority.record_delivery`. That is a separate append writer for delivery evidence, not a second Information event emitted by the row at `information_runtime.py:288`. Projection, replay, and duplicate-idempotency validation read the report event.

## Registry and candidate evidence

The current `create_stormnight_event_schema_registry` registers both Information v1 EventSchemas. A direct registry probe returned exact registrations and matching digests for `gameplay.information.siege_report_published@1` (`sha256:information:siege-report-published:v1`) and `gameplay.information.knowledge_updated@1` (`sha256:information:knowledge-updated:v1`). The prior owner-input snapshot marked both exact factory registrations `no`; snapshot `20261214-30` corrects them to `yes` and updates the evidence references and notes.

The two existing candidates retain their prior canonical-evidence status, Pack FactType mappings, canonical Owner, primitive, identity, scope and visibility fields. No candidate names or contract counts changed. The application-composed `GameplayEventStore` in `main.py` still receives no EventSchema registry, so the current factory entries do not establish append-time enforcement in that composition. Producer capability remains unfilled.

## Snapshot reconciliation

Append snapshot `20261214-30` copies `20261214-29`, retains 271 source rows, and changes only `gameplay/information_runtime.py:288`. The row resolves to one fixed report event. The paired owner-input snapshot retains 356 unique events across 26 columns and updates only the two Information registration evidence rows. Status counts remain 14 `canonical-evidence`, 169 `contract-only`, and 173 `unmapped`. Contract references and their counts are unchanged from snapshot `20261214-29`.

External snapshots:

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-30/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-30/owner-input-template.csv`

## Verification

The focused selection covered `test_siege_information_runtime.py`, `test_information_production_wiring.py`, `test_information_replay_checkpoint.py`, and `test_m6_5_siege_runtime.py`. It returned `83 passed, 6 warnings` on Python 3.12.2. Repository `run_scope` cleaned the run, exit `0`, run ID `2cf4dc3ef1494357b5e4f4f8e733121d`.

Harness `docs` passed all six checks and cleanup, exit `0`, run ID `ebd703c7d58a44d49cee727f794f4b54`. Final `git diff --check` passed, and `.harness` remained clean.
