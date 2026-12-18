# M5-5 H7 Economy family-exchange append resolution — 2026-12-14

## Scope

Resolved the remaining generic source text for the Economy family-exchange append row. The method is analyzed as a persisted writer reached by two typed owner entry points. The trace identifies validation, outcome binding, settlement batch and read paths without deciding canonical equivalence with other exchange events.

## Writer evidence

`settle_declared_exchange` selects `declared_exchange@1`, while `settle_fixed_service_exchange` selects `fixed_service_exchange@1`. The declared path checks the referenced event at the expected current stream revision and applies visibility checks to recognized Inventory mill-flour and fulfilled Contract source forms. It uses source item/service fields to resolve one matching active-package economic outcome with a fixed price. The source code does not enforce a closed source-event-type allowlist. The fixed-service path resolves a fulfilled Contract service against an active fixed-price outcome. Both paths derive parties/accounts from owner state, require compatible available accounts, pin the Economy stream head, and append an atomic authority-only batch containing account debit, account credit, and `package_declared_negotiated_exchange_settled`. The terminal payload retains family and selected source/outcome provenance, and idempotency binds the typed intent digest.

Direct source-tree search found no app callers outside the two owner entry points. Targeted tests cover declared and fixed-service admission, replay and rejection, including zero-write rejection for generic Inventory output without a matching package outcome.

## Snapshot and verification

Append snapshot `20261214-95` retains 271 rows and changes only the family-exchange resolution cell from snapshot `20261214-94`. Owner-input snapshot `20261214-85` remains unchanged. The 68 Economy event names reconcile exactly with zero set differences.

During review, snapshot 94's first wording described the recognized source forms too narrowly as a closed source set. Inspection of the intent model and generic-output rejection test showed the implementation matches source item/service data to active package outcomes without a closed event-type allowlist. Snapshot 95 corrects that resolution cell and supersedes snapshot 94's wording. Event literals, classifications and mappings are unchanged.

The assertion-bearing reproduction script and manifest are under `F:/paralls-verification/thread-a/economy-family-exchange-append-resolution-correction-20261214-01/`. Focused verification returned `30 passed, 1 warning` for `test_declared_exchange_family.py` and `test_fixed_service_exchange_family.py`.

No canonical mapping or semantic equivalence ruling was added. Other pending Economy decisions, C-A-003, broader H7 closure and Architecture v2 acceptance remain open.
