# M5-5 H7 Economy obligation append forwarding trace

Date: 2026-12-14  
Scope: resolve `EconomyAuthorityService.commit_obligation_batch` at `economy_runtime.py:666` against the current source and H7 candidates.  
Classification: current-source call-chain and fragment-batch mapping. No runtime, EventSchema, Pack, Owner declaration, or shared append-boundary code changed.

## Append-site mapping

`EconomyAuthorityService.commit_obligation_batch` does not choose event types. It rejects batches without Economy-owned fragments, with events outside `gameplay:economy`, with event specs that differ from their fragments, or with revision vectors that differ from the fragment declarations. Accepted batches are forwarded to `GameplayEventStore.append_batch`.

The app path is `main.py:877` wiring `EconomyTemporalConsumer`, then `EconomyTemporalConsumer.advance` building an obligation fragment, planning the owner batch, and calling this wrapper. Scheduled-transfer settlement supplies `account_debited`, `account_credited`, and `scheduled_transfer_obligation_settled`. Tax-obligation settlement supplies `tax_obligation_settled`. The scheduled-transfer and tax fragment APIs also build their respective `cancelled` and `expired` terminal events, but the current `backend/app` tree has no caller of those four cancellation/expiry builders. Tests exercise those APIs and forwarding paths.

The lifecycle registration's `scheduled_transfer_obligation_opened` event is excluded from this row because `open_scheduled_account_transfer_obligation` commits it through `_append_account_settlement`. Lifecycle registrations and replay participants describe reading or metadata and are not additional producers.

The resolved event candidates for this append row are:

| Candidate event | Batch source | App-tree caller evidence |
| --- | --- | --- |
| `gameplay.economy.account_debited` | Scheduled-transfer settlement fragment | `EconomyTemporalConsumer.advance` |
| `gameplay.economy.account_credited` | Scheduled-transfer settlement fragment | `EconomyTemporalConsumer.advance` |
| `gameplay.economy.scheduled_transfer_obligation_settled` | Scheduled-transfer settlement fragment | `EconomyTemporalConsumer.advance` |
| `gameplay.economy.scheduled_transfer_obligation_cancelled` | Scheduled-transfer terminal fragment builder | No app-tree caller found |
| `gameplay.economy.scheduled_transfer_obligation_expired` | Scheduled-transfer terminal fragment builder | No app-tree caller found |
| `gameplay.economy.tax_obligation_settled` | Tax-obligation settlement fragment | `EconomyTemporalConsumer.advance` |
| `gameplay.economy.tax_obligation_cancelled` | Tax-obligation terminal fragment builder | No app-tree caller found |
| `gameplay.economy.tax_obligation_expired` | Tax-obligation terminal fragment builder | No app-tree caller found |

The eight names already exist in the H7 owner-input CSV. The two account postings each have six distinct governed-contract refs. Tax settlement has two, and tax cancellation/expiry each have one. The three scheduled-transfer lifecycle candidates remain unmapped with zero catalog contracts. Existing evidence classifications and canonical mapping fields were left unchanged.

The Econ1 `commit_obligation_batch` at `econ1_economy_runtime.py:109` is a separate source row with its own wage lifecycle contract and no app caller. Its evidence is not transferred to this EconomyAuthorityService row.

## Verification and limits

Focused Python 3.12.2 tests for the Economy temporal consumer, scheduled-transfer obligations, tax obligations, and policy-instance registration returned `65 passed, 2 warnings`.

Versioned append snapshot `20261214-01` retains 271 unique source keys and updates only `economy_runtime.py:666` from snapshot `20261213-10`. The paired owner-input snapshot retains 290 rows and is unchanged from snapshot `20261213-10` because this trace added no candidates. The cumulative owner-input CSV was not changed.

This mapping does not establish independent event production by the forwarding wrapper, app-tree cancellation/expiry use, canonical v2 Owner or FactType mappings, producer capability, shared append-boundary enforcement, remaining H7 append sites, full backend verification, Harness `all`, or M8.
