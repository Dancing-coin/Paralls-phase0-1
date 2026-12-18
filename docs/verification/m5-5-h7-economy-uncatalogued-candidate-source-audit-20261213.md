# M5-5 H7 Economy uncatalogued candidate source audit

Date: 2026-12-13
Scope: source-path audit for the 12 Economy batch candidates without a governed-contract catalog entry in the current crosswalk.
Classification: static call-chain review with focused regression tests. No runtime, Pack, EventSchema, Owner declaration or shared append boundary was changed.

## Candidate call paths

The H7 owner-input CSV retains `unmapped` for all 12 candidates because the governed-contract crosswalk has no entry for them. The source traces below record current code paths and do not supply canonical v2 Owner, Pack FactType, EventSchema, identity, scope/visibility or producer-capability mappings.

| Candidate | Source path and append boundary | Classification |
| --- | --- | --- |
| `account_opened` | `EconomyAuthorityService.open_account` constructs the event and delegates to `_append_account_settlement`. App call sites include Adventure Basic and Bakery reference setup, with additional phase 4 example setup. | App-callable Economy writer path found. |
| `business_period_closed` | `Econ1EconomyAuthority.settle_period_close` constructs the event and delegates to `_settle`. Bakery reference runtime calls it for period closure. | App-callable reference-runtime writer path found. |
| `sale_posted` | `Econ1EconomyAuthority.settle_sale` constructs the event and delegates to `_settle`. Bakery reference runtime calls it for sales. | App-callable reference-runtime writer path found. |
| `clearing_revalidated` | `DynamicCommerceAuthority.commit_candidate` builds a single-stream Economy atomic batch and calls `GameplayEventStore.append_batch`. The searched app call sites are within `run_phase4_commerce_demo`; separate tests exercise the authority path. | Demo/reference flow writer path found. |
| `commerce_obligation_recorded` | `CommerceAuthority.commit` builds an Economy fragment alongside Organization and Inventory fragments, then passes the complete fragment set through `_commit_fragments` for one owner-authorized commit. The fragment builder itself does not append. | Multi-owner commerce commit path found. |
| `delivery_obligation_updated` | `CommerceAuthority.record_delivery` builds the Economy fragment alongside the Inventory delivery fragment, then passes both through `_commit_fragments` for one owner-authorized commit. The fragment builder itself does not append. | Multi-owner delivery commit path found. |
| `scheduled_transfer_obligation_opened` | `EconomyAuthorityService.open_scheduled_account_transfer_obligation` constructs the event and delegates to `_append_account_settlement`. | App-callable Economy writer path found. |
| `scheduled_transfer_obligation_settled` | `EconomyTemporalConsumer` asks the authority to build a settlement fragment, plans it through the obligation coordinator and commits the resulting owner batch with `commit_obligation_batch`. The fragment builder is not itself the append boundary. | Temporal consumer commit path found. |
| `scheduled_transfer_obligation_cancelled` | A cancellation fragment builder exists. Search of `backend/app` found no caller of it. The event is referenced by lifecycle registration and replay participation, which are readers/metadata. | No production caller found in searched app tree. |
| `scheduled_transfer_obligation_expired` | An expiry fragment builder exists. Search of `backend/app` found no caller of it. The event is referenced by lifecycle registration and replay participation, which are readers/metadata. | No production caller found in searched app tree. |
| `wage_overdue` | `Econ1EconomyAuthority.mark_overdue` constructs the event through `_settle`. Search of `backend/app` found only the method definition; call sites are in tests. | Writer API exists, no production caller found in searched app tree. |
| `purchase_posted` | Existing H-A-952 ruling packet remains the active evidence. The current inventory row retains its existing `unmapped` status and reference. | Excluded from this new source audit. |

## Interpretation

The app-callable paths establish source-level writer routes for the candidates marked as such. They do not establish that each route is exercised by a production deployment. Reference/demo paths and reusable APIs remain identified at their actual call boundary. A fragment builder is recorded separately from its coordinator or owner-batch append path. Event-type registrations, replay participants, projections and tests are not counted as production writers by themselves.

The four candidates `scheduled_transfer_obligation_cancelled`, `scheduled_transfer_obligation_expired`, `wage_overdue` and `purchase_posted` remain without an app-tree production append path established by this audit. `purchase_posted` remains covered by H-A-952. The first three remain `unmapped` in the catalog crosswalk.

All 12 CSV rows preserve their existing `unmapped` status. No canonical mapping fields were populated. Governed-contract coverage and canonical mapping remain separate questions. H7 and the shared EventStore capability ruling remain open.

## Verification

Focused runtime tests and documentation checks are recorded in H-A-1009 in `docs/v2-coordination/board.md`. Source references are the current A worktree files named in the table and the 38-candidate inventory at `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/economy-persisted-batch-candidates.csv`.
