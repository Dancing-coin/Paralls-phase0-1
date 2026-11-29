# M3-3 Information report-source reader receipt validation

Date: 2026-11-29

## Defect and change

The M6-5 L5 `fact_type_for` path recognized a private Information report from its event fields and `transaction_owns_event`. That check did not validate the durable idempotency result's complete committed-event vector, sequence range, or resulting stream revisions. A report with a damaged stored result could therefore be treated as a valid delivery source and produce a new Information knowledge event.

The reader now loads the source transaction, verifies its Information report publisher principal, and calls `replay_duplicate` with the registered report event type before accepting the source. Existing report payload, recipient, stream, and visibility checks remain. No event schema, event payload, Owner declaration, or storage-core code changed.

The adjacent `presence_assessment_event` getter was also traced to its consumers. The M6-5 writer validates the duplicate through `record_presence_assessment`, and Place's legacy assessment path revalidates the source transaction through `_valid_source_receipt` before writing. No independent acceptance defect was reproduced there, so it was not changed.

## Verification

- Baseline: A branch HEAD `40dcb0550192d056de2936d1ded4e3357dcb222d`; Python `3.12.2`; SQLite `3.43.1`; `app.__file__` was `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- TDD RED: `python -m pytest backend/tests/test_information_production_wiring.py::test_incomplete_report_source_receipt_does_not_trigger_information_write -q` returned `1 failed`. The damaged report receipt caused `after_transaction_dispatched` to commit Information knowledge. Raw output: `F:\paralls-verification\thread-a\m3-3-information-report-reader-red-20261129-01\pytest-red.log`.
- Focused: `python -m pytest backend/tests/test_information_production_wiring.py backend/tests/test_siege_information_runtime.py backend/tests/test_m6_5_siege_runtime.py -q` returned `73 passed, 6 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m3-3-information-report-reader-focused-20261129-01\pytest-focused.log`.
- Registered selections: new M3-3 reader `1/0/0`; M6-5 Information report source `25/0/0`.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, each with `problems=0 improvements=0`.
- Selection outputs and logs: `F:\paralls-verification\thread-a\m3-3-information-report-reader-selections-20261129-01\`.
- P-1 five-family scan of staged additions returned `patterns-scanned=5 credential-pattern-hits=0`; no match required hashing or public-status classification. Final scan output: `F:\paralls-verification\thread-a\m3-3-information-report-reader-selections-20261129-01\p1-final.log`.
- Full backend suite was not run. `origin/integration` remained `810a46c1249918c09b42fa1fe0c12d7d784579d2` during this verification.

## Status

This increment closes the incomplete durable receipt path for Information report-source recognition in the M6-5 production L5 reader. It does not complete repository-wide M3-3 replay coverage or M6-5. Full backend, production Gate values, deployment, live Unreal transport, and complete siege execution remain unverified.
