# M5-5 H7 Economy candidate inventory reconciliation

Date: 2026-12-13
Scope: reconcile the current 38-event Economy persisted-batch candidate inventory against the H7 owner-input CSV.
Classification: static source-inventory and governed-contract reconciliation with a bounded focused test run. No runtime, Pack, EventSchema, Owner declaration or shared append boundary was changed.

## Reconciliation

The source inventory contains 62 candidate sites across 38 distinct `gameplay.economy.*` event names. Before this update, eight of those 38 names had rows in the H7 owner-input CSV. The remaining 30 rows have now been added, bringing the CSV from 90 to 120 data rows while retaining its 26-column shape. A current comparison found all 38 candidate event names represented exactly once in the CSV.

The governed-contract crosswalk classifies 26 of the 38 candidate names as `contract-only` and 12 as `unmapped`. The contract-count distribution is 20 candidates with one catalog entry, four with two entries, two with six entries and twelve with none. These are implementation catalog coverage counts. They do not establish canonical Owner or FactType mappings.

The 12 candidates without a governed-contract entry are `account_opened`, `business_period_closed`, `clearing_revalidated`, `commerce_obligation_recorded`, `delivery_obligation_updated`, `purchase_posted`, `sale_posted`, `scheduled_transfer_obligation_cancelled`, `scheduled_transfer_obligation_expired`, `scheduled_transfer_obligation_opened`, `scheduled_transfer_obligation_settled` and `wage_overdue`. The pre-existing `purchase_posted` row retains its `unmapped` status and H-A-952 reference. The other 11 rows are also marked `unmapped`.

Each newly added row records the source inventory's candidate shape and source location, exact current application/test file hits, governed-contract metadata when present, and the limits of that evidence. Canonical mapping fields remain empty in those new rows. The event candidates formed from `event_specs`, event mappings and command payloads are batch-construction evidence. A candidate emitted through a helper parameter requires caller tracing before it is called an exercised producer.

Four helper outputs have no production caller in the searched `backend/app` tree: tax-obligation cancellation and expiry, and scheduled-transfer-obligation cancellation and expiry. Their rows explicitly preserve this limitation. A governed contract or test reference is not reported as a production append.

## Verification

The focused Economy runtime, commerce delivery payment, scheduled-transfer obligation, tax obligation/payment, wage obligation/terminal lifecycle, branch-work wage, production-evidence wage and payroll-window suites returned `119 passed, 1 warning` on the A worktree. Raw output is `F:/paralls-verification/thread-a/economy-h7-candidate-closure-tests-20261213-01/pytest.log`.

CSV validation confirmed 120 rows, 26 columns, unique event names, and exact representation of all 38 inventory candidates. The CSV preserves the existing canonical/source statuses for rows already present. The source inventory and governed-contract inputs are under `F:/paralls-verification/thread-a/economy-h7-current-20261212-02/`. This reconciliation does not establish canonical v2 Owner, Pack FactType, EventSchema, identity, visibility or producer capability for the candidate set, and it does not close shared append-boundary enforcement.
