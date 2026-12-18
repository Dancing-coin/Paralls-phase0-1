# M5-5 H7 Economy account and delivery-payment append resolution — 2026-12-14

## Scope

The current source was traced from public owner methods to two append helpers. This is a source-level inventory and retains existing candidate classifications and canonical mapping fields.

## Account settlement

`open_account` selects `account_opened` after checking projected account uniqueness, required identity fields and nonnegative opening balance. `transfer` checks distinct existing same-currency accounts, a positive amount and sufficient debit balance, then supplies the atomic debit and credit pair. `reserve_budget` checks the reservation reference, account and unreserved balance before supplying `budget_reserved`. `open_scheduled_account_transfer_obligation` checks the account pair, amount, funding, due tick and transfer reference, with optional policy-instance admission, before supplying `scheduled_transfer_obligation_opened`.

The shared helper uses the supplied or projected Economy revision for expected, read-set and pinned revisions. It builds an authority-only Economy batch and an authority-scoped account outbox entry per event. Its existing-receipt path checks committed event identity and requested event fields before returning duplicate replay or rejecting key reuse. Public methods perform their validation before calling the helper, so this observation does not claim every public retry reaches that path.

Adventure Basic, Bakery reference, the Phase 4 flow and the ownership-contract-debt sample call account opening. Bakery calls transfer and the Phase 4 flow calls budget reservation. Search of `backend/app` found no call to scheduled-transfer opening outside its definition. Lifecycle registration and projection are metadata and readers.

## Commerce delivery payment

Settlement admits the committed Inventory delivery and its current source revision, matching commitment and obligations, reservation and funded owner accounts. It checks `inf:economy-commerce-delivery-payment@1` before supplying buyer debit, seller credit and `commerce_delivery_payment_settled` in one authority-only batch. Compensation admits a rejected or cancelled delivery, matching commitment and seller, an earlier settlement and sufficient seller funds. It checks the same contract and supplies seller debit, buyer credit and `commerce_delivery_payment_compensated`.

The helper forwards the owner fragment and its read/pinned revisions, records the request digest, creates authority-scoped outbox entries and appends. Compensation records both the original `delivery_ref` and `compensation_delivery_ref`. The positive test in `backend/tests/test_infra_commerce_delivery_payment.py` uses different values. This source observation leaves any stronger association rule to the contract owner. No external app-tree caller of either public payment method was found. Payment projection is a reader.

## Evidence

Snapshot `20261214-98` changes two resolution cells from snapshot `20261214-97`, retains 271 unique append rows, and matches all 68 Economy event names in unchanged owner-input snapshot `20261214-85` with zero set differences. Source and snapshot hashes, changed cells and reproduction script are at `F:/paralls-verification/thread-a/economy-account-delivery-append-resolution-20261214-01/` and `F:/paralls-verification/thread-a/economy-account-delivery-reconcile-20261214-01.py`.

Focused account, policy-instance, temporal-consumer and commerce-delivery-payment tests returned `41 passed`. The tax contract-boundary ruling, other Economy authority inputs and semantic rulings, C-A-003, H7 closure and Architecture v2 acceptance remain open.
