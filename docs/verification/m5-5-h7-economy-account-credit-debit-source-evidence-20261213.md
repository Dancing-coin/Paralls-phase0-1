# M5-5 H7 Economy account credit/debit source evidence

Date: 2026-12-13  
Scope: `gameplay.economy.account_credited` and `gameplay.economy.account_debited` in the current A worktree.  
Classification: bounded source and focused-test evidence. The observed producer spread does not establish competing canonical identities.

## Candidate disposition

Both event types are persisted batch candidates with multiple direct writer principals. All traced paths use the shared Economy stream. These facts establish producer and transaction-path spread. They do not establish competing canonical identities or require separate event names. Keep both H7 rows at `contract-only` because the current source does not supply their exact Pack FactType and canonical v2 event mapping.

## Direct writer families

| Source | Owner principal | Entry path and batch evidence | Contract and source distinctions |
|---|---|---|---|
| `backend/app/gameplay/economy_runtime.py` | `actor_gameplay.economy_domain` | Economy delivery payment and compensation, government tax payment and compensation, package exchange and governed settlement construct debit/credit event specs consumed by owner commit or batch append paths. | Multiple governed contracts, including delivery, tax and package exchange, use `gameplay:economy`. Their admission evidence, companion events and transaction participants differ. |
| `backend/app/gameplay/econ1_economy_runtime.py` | `actor_gameplay.econ1_economy_domain` | Wage settlement constructs account debit/credit specs and commits the owner batch through `append_batch`. | Wage settlement declares `projection_scope="mixed"`; the account entries themselves are marked `authority_only`. Worker/payee context and wage lifecycle events accompany the pair. |
| `backend/app/gameplay/debt_runtime.py` | `actor_gameplay.debt_domain` | `issue_simple_debt`, `pay_debt` and `correct_debt_payment_by_policy` add debit/credit events to multi-stream debt batches, then `_append` converts the specs to an atomic batch and calls `append_batch`. | Issue, payment and correction have different account direction and debt/contract companion events. `inf:simple-debt-settlement@1` declares this owner and the shared Economy stream. |
| `backend/app/gameplay/fixed_offer_purchase.py` | `actor_gameplay.fixed_offer_purchase_domain` | `purchase` builds the two account events in its multi-stream batch and commits them through `_append`/`append_batch`. | This direct writer is outside the six governed contracts counted in the H7 crosswalk. It carries buyer/seller and item-transfer context, so the contract count is not the writer count. |

These source paths share `gameplay:economy` for the two event types, but differ in principal, admission path, paired participant direction, companion events, and transaction scope. `EconomyProjector` consumes the account entries to derive balances. Debt and world replay/obligation consumers also read the event literals. This is a bounded source description and does not select canonical ownership.

## Registry and unresolved identity

- The H7 candidate crosswalk records six governed-contract references for each row. That is contract overlap, not a complete direct-writer inventory. Fixed-offer purchase is an additional direct writer found in source.
- `backend/app/models/fact_type.py` contains a legacy domain mapping for `account_credited`. This is registry metadata only. No exact Pack FactType mapping or canonical v2 Owner mapping was found for either row.
- The current Stormnight factory probe reports no exact registration for either event. No event-specific EventSchema authorization, canonical identity key, or producer capability is established by the shared literal or projection behavior.
- Visibility and receipt behavior are path-specific. The wage contract is `mixed` at contract scope while its account entries are `authority_only`. Other source paths construct authority-only account entries. These observations describe current contract/source behavior without asserting that the event family must split.

## Authoritative mapping requirement

The Architecture v2 Goal 2 gap matrix in `docs/verification/architecture-v2-goal2-gap-matrix-20261210.md` states that a complete trusted capability mapping needs per-event canonical Owner, FactType, identity/stream, scope/visibility, authorized producer and cross-owner transaction mapping. It does not require event identities to split merely because source paths or contract principals differ. The source evidence here does not provide all of those authoritative values. Preserve the `contract-only` source status and use `source-contract-evidence` to describe the bounded evidence. No semantic-ruling-required disposition is supported by producer count alone.

## Verification

Focused existing settlement and replay tests returned `85 passed, 1 warning` on Python 3.13.5. The selected files were `test_economy_runtime.py`, `test_debt_runtime.py`, `test_fixed_offer_purchase.py`, `test_infra_economy_wage_terminal_lifecycle.py`, `test_infra_economy_account_settlement_spine.py`, `test_infra_economy_tax_payment_owner_admission.py` and `test_infra_debt_settlement_formal_spine.py`. Raw test output: `F:/paralls-verification/thread-a/h7-economy-account-credit-debit-tests-20261213-01/pytest.log`.

This is source and selected-test evidence. It does not establish canonical identity, complete suite acceptance, or a shared append-boundary ruling. H7 remains open.
