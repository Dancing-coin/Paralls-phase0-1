# M3-3 A-owned idempotency candidate scan

## Scope

The scan searched A-domain and previously authorized population paths for `get_by_idempotency` and direct idempotency reads. Raw output is `F:\paralls-verification\thread-a\m3-3-a-owned-idempotency-candidates-20261202.log`.

## Classification

- `backend/app/population_continuity/world.py` member-ledger recovery already uses `replay_duplicate`. Its focused corruption and replay evidence is recorded in `m3-3-a-population-member-replay-20261202.md`.
- `backend/app/population_continuity/activation.py` pending retry was corrected in the current unit. Its focused evidence is `m3-3-activation-pending-retry-contract-20261202.md`.
- `backend/app/population_continuity/presence_runtime.py` was audited previously. The file is not assigned in `BOUNDARIES.md`, so no code change was made.
- `backend/app/population_continuity/runtime_publication.py`, `vertical.py`, `inventory_owner_adapter.py` and related population adapters contain persistence reads, but they are not listed as A-owned in `BOUNDARIES.md`. They remain static candidates pending ownership or an explicit task assignment.

## Result

No additional A-owned direct replay bypass was identified from this scan. No production code was changed. This scan is static evidence only and does not close M3-3. M2-2/U7 remains blocked on B's positive Morale/Presence reader and replay validation. M1-5 remains blocked on the formal scheduler and settlement contract.
