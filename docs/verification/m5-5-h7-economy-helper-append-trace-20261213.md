# M5-5 H7 Economy helper append trace

Date: 2026-12-13  
Scope: resolve seven Economy append-payload inventory rows left as helpers or dynamic payloads.  
Classification: source and caller trace. No Economy runtime, EventSchema, Pack, Owner declaration or shared append boundary changed.

## Resolved append rows

| Source row | Persisted event candidates | Evidence |
| --- | --- | --- |
| `economy_runtime.py:499` | `random_entropy_anchor_created@1` | `settle_random_business` writes a separate authority-only entropy anchor. `PopulationEconomyRandomCaller` invokes the owner. |
| `economy_runtime.py:554` | `random_result_committed@1` | The same owner method appends the authority-only result after anchor validation and deterministic draw resolution. |
| `economy_runtime.py:858` | `account_debited`, `account_credited`, `package_declared_negotiated_exchange_settled` | One atomic cross-owner settlement contains two account postings and one exchange outcome. The emitted event list is a batch, not three unrelated writers. |
| `economy_runtime.py:1499` | `tax_obligation_opened`, optionally `tax_obligation_payer_bound` | The opening is always included. The payer-binding sibling is included only after a unique authority-only payer account match. |
| `economy_runtime.py:5183` | `dynamic_order_submitted`, `tax_due_recorded` | `_append` has two direct app callers in this source. The event names come from those callers, so `_append` is not a separate candidate producer. |
| `econ1_economy_runtime.py:1044` | `wage_paid`, `account_debited`, `account_credited` | One multi-stream wage settlement commits the actor-visible accrual event with two authority-only account postings. |
| `economy_random_command_service.py:87` | `economy.random.command.requested@1` | This is a durable authority-only command-trigger receipt. The service then invokes Economy, which separately writes the two gameplay random facts above. It is not counted as another Economy fact candidate. |

The `open_tax_obligation` writer is called by the Economy due-calendar path. Random caller, wage settlement and declared-exchange app entry paths were traced to their owner methods. Reader, receipt, projector and replay occurrences were retained as consumer evidence.

The external 267-row direct-syntax inventory remains at 267 entries. These seven append rows now resolve their event payloads. No new owner-input candidates were added because the gameplay Economy facts already have rows in the 220-row H7 owner-input CSV. The command-trigger receipt remains separately classified from gameplay Economy facts.

## Verification and limits

The focused random owner/replay/command, declared-exchange, tax-obligation and wage-obligation selection returned `77 passed, 5 warnings`. Full-catalog mappings and canonical owner/capability decisions for the Economy candidate inventory remain governed by the H7 owner-input CSV and its linked evidence.

This closes only the seven traced append-payload rows. Other append families, complete 267-site closure, shared append-boundary enforcement, Architecture v2 acceptance, full backend, Harness `all`, integration and deployment remain open.
