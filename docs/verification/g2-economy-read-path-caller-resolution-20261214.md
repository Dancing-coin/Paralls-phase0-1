# G2 Economy read-path caller resolution

Date: 2026-12-14

## Scope

This addendum resolves the two previously unexpanded G2 inventory rows at `backend/app/gameplay/economy_runtime.py:4904` and `:4910`. These calls are admission reads inside Economy writer methods, rather than outward read responses.

## Current call chains

- `submit_dynamic_order` calls `self._store.read_events()` only to rebuild `EconomyProjection.dynamic_orders` and reject duplicate `order_ref` or unsupported status before selecting `gameplay.economy.dynamic_order_submitted`. The observed caller search found the phase-4 commerce fixture path at `backend/app/gameplay/phase4_commerce.py:1026-1027` and `:1054`, plus focused tests. The method returns an `AppendBatchResult` from the authority append boundary. No HTTP, WebSocket, Godot or Agent response path was found from this read.
- `record_tax_due` calls `self._store.read_events()` to rebuild the Economy projection before validating the tax assessment and selecting `gameplay.economy.tax_due_recorded`. The production application caller is `GovernmentCreditAuthority.assess_tax` at `backend/app/gameplay/phase4_commerce.py:721`, which supplies an authority policy, expected Economy revision, signed evidence-derived digest and causal identifiers. `PopulationEconomyTaxCaller` invokes the later tax-obligation opener using the committed source event, not this read itself. The method returns an `AppendBatchResult` and does not directly emit a subject-facing response.

## G2 classification

The two inventory rows should remain `U1` for the visibility-budget ledger. The source scope and immediate writer result are now identified, but no authenticated external principal is established at these methods and the full enclosing call graph is not a network read path. The read is internal admission state used by an authority writer. Existing recipient/principal labels elsewhere must not be copied onto these calls.

No runtime code changed. This is evidence refinement only.
