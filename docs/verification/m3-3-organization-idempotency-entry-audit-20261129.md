# M3-3 Organization idempotency entry audit

## Scope

Static audit of every `get_by_idempotency` call in `backend/app/gameplay/organization_government_runtime.py` at A tip `a39e07a2a4a210117365e6175b3ad7dd65dbdd94`. The audit checks whether the committed result is validated before duplicate success or event dereference.

## Findings

| Line | Path | Receipt handling |
|---:|---|---|
| 1100 | Municipal drought-assessment acknowledgment | Calls `replay_duplicate` with event type, command, and transaction checks before reading the event. |
| 2389 | Government branch-inspection promotion | Calls `replay_duplicate` before reading and semantically checking the event. |
| 2606 | Failed branch-inspection promotion | Calls `replay_duplicate` with the failed-promotion command and transaction identity before event access. |
| 3032 | Organization lifecycle transition | Calls `replay_duplicate` before reading and comparing the payload. |
| 5519 | Operating-window close | Constructs the requested batch, validates the durable receipt with `replay_duplicate`, then returns or appends. |
| 5661 | Operating-window due | Constructs the requested batch and validates the receipt with `replay_duplicate`; event-based recovery is used only when the idempotency record is absent. |
| 5793 | Operating-window due batch | Validates the batch transaction and event vector before per-stream result reconstruction. |
| 5903 | Per-window entry in due batch | Delegates an existing idempotency key to `record_operating_window_due`, which validates the receipt before returning. |
| 6490 | Single weather-front supply settlement | Calls `replay_duplicate` before event dereference and semantic comparison. |
| 6710 | Weather-front supply fanout | Calls `replay_duplicate` for the two-event vector before reading the committed events. |
| 7065 | Organization branch-commerce promotion | Calls `replay_duplicate` before reading and semantically checking the event. |

Membership delegation at line 7500 uses the same complete-receipt validation pattern with its expected event type. The source scan also found older idempotency-record-first paths in this runtime; those call `replay_duplicate` before dereferencing committed events and are covered by their existing M3-3 increments.

No uncovered `get_by_idempotency` success path or new reproducible defect was found in this static audit. No source or test files changed. This does not close repository-wide M3-3 R2 coverage.

## Verification

- Static command: `rg -n "get_by_idempotency\\(" backend/app/gameplay/organization_government_runtime.py`
- Result: 11 call sites; each is listed above and each successful duplicate path validates the receipt directly or delegates to the validated single-item method.
- Pytest and registered selections were not run because this increment changes no code or test contract.
- `integration` was not modified.
