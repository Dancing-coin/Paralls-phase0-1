# M5-5 H7 Economy tax-obligation and payment append resolution — 2026-12-14

## Scope

Expanded the tax-obligation opening and tax-payment batch helper rows from source, caller, test and governed-contract evidence. The audit preserves existing classifications and records a contract-boundary question for the designated owner. No runtime code or canonical mapping changed.

## Writer paths

`EconomyAuthority.open_tax_obligation` validates a current authority-only `tax_due_recorded` event and the expected Economy revision before constructing `tax_obligation_opened`. When the source includes jurisdiction and currency and exactly one prior authority-only `account_opened` matches the organization and currency, the same batch also includes `tax_obligation_payer_bound`. It does not choose the first account or accept a caller-provided account. Both events use authority-only visibility and pinned source evidence. `EconomyDueCalendar.open` is the current caller.

`_append_tax_payment` forwards an existing Economy owner fragment. Settlement supplies a debit, credit, `tax_payment_settled`, and `tax_obligation_settled` batch. Reversal request supplies `tax_payment_reversal_requested`. Compensation supplies a debit, credit, `tax_payment_compensated`, and `tax_obligation_reopened` batch. Each public method constructs its fragment after source/state admission and its governed-operation check. The shared helper does not select the event path.

## Contract boundary requiring owner ruling

The opening path calls `inf:economy-tax-obligation@1` with `tax_obligation_opened`. That catalog contract does not list `tax_obligation_payer_bound`. The event is listed in `inf:economy-government-tax-payment@1`, which otherwise governs payment, reversal and compensation events. The runtime emits the payer-binding event in the opening batch without checking that payment contract at that call site. The owner-input ledger currently classifies the event as `contract-only` with one governed contract and no exact Pack FactType mapping.

Two source-contract interpretations are available for the responsible owner to decide.

- Treat payer binding as part of lifecycle opening. The lifecycle contract and operation would need to declare the conditional sibling event, with payment settlement retaining read access to the resulting binding evidence.
- Treat payer binding as part of the payment capability. The opening operation would need an explicit contract path for recording that preparation evidence, and the contract text would need to state why it is written before payment.

This audit does not select either interpretation. Any implementation change remains dependent on the designated owner’s decision.

## Snapshot and verification

Append snapshot `20261214-97` retains 271 rows and changes only the two tax-related resolution cells from snapshot `20261214-96`. It supersedes snapshot 96 wording for those cells. Owner-input snapshot `20261214-85` is unchanged. The 68 Economy event names reconcile exactly with zero differences.

The assertion-bearing reproduction script and manifest are under `F:/paralls-verification/thread-a/economy-tax-contract-boundary-resolution-20261214-01/`. Contract membership assertions confirm that payer-bound is absent from the lifecycle contract event list and present in the government tax-payment contract. Focused tax-payment owner-admission tests returned `10 passed, 1 warning`.

The contract owner ruling, other Economy authority inputs and semantic rulings, C-A-003, broader H7 closure and Architecture v2 acceptance remain open.
