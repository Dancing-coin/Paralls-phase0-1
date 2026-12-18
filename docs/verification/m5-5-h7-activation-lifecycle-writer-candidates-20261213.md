# M5-5 H7 Population activation lifecycle writer candidates

Date: 2026-12-13  
Scope: close the dynamic `ProfileActivationAuthority._lifecycle` append family at `activation.py:918`.  
Classification: static call-chain and consumer audit with focused tests. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Writer family

The direct append inventory has one `_lifecycle` append site whose event name is built as `population.activation.{status}`. Its three callers provide the persisted statuses `locked`, `suspended`, and `requeued`. `population.activation.locked` was missing from the H7 CSV alongside the two lifecycle names found during this audit.

| Event | Caller and writer evidence | Reader/replay evidence |
| --- | --- | --- |
| `population.activation.locked` | `ProfileActivationAuthority.lock` calls `_lifecycle` with status `locked` at `activation.py:392-406`. The vertical workflow uses the lock API in `vertical.py`. No production `main.py` caller was found. | Activation projection, `ActivationSourceReader`, Survival source admission, and `_replay_lifecycle` consume or validate the event. |
| `population.activation.suspended` | `ProfileActivationAuthority.suspend` calls `_lifecycle` with status `suspended` at `activation.py:364-371`. The vertical workflow and tests call the API. No production `main.py` caller was found. | Activation projection, `ActivationSourceReader`, and Survival source admission consume the event. |
| `population.activation.requeued` | `ProfileActivationAuthority.requeue` calls `_lifecycle` with status `requeued` at `activation.py:375-382`. The vertical workflow and tests call the API. No production `main.py` caller was found. | Activation projection, `ActivationSourceReader`, Survival source admission, and the flood vertical replay fixture consume the event. |

All three events append to `population:{world_ref}` under the activation authority principal with project visibility. `replay_duplicate` validates retries against the exact event type. The activation projection and downstream readers recognize all three names. No exact governed contract, Pack FactType mapping, or Stormnight factory EventSchema registration was found. They remain `unmapped` with no canonical Owner, FactType, or producer capability inferred.

## H7 CSV reconciliation

Added the three rows to the external owner-input CSV under `activation`, preserving the existing three status events, pending/released events, and region-assignment event. The CSV now has 187 unique event names across 26 columns with status counts 3 `canonical-evidence`, 111 `contract-only`, and 73 `unmapped`.

The exact six-partition `GovernedAuthorityContractCatalog` query returned no matching contract refs for these event names. The production Stormnight EventSchema registry contains none of them. Their schema version is the batch builder's default v1, which is not a registered EventSchema declaration.

## Verification

- `test_population_continuity.py`, `test_population_activation_sources.py`, and `test_population_presence_runtime.py` returned `68 passed, 2 warnings` in 4.23 seconds. Raw log: `F:/paralls-verification/thread-a/h7-activation-lifecycle-tests-20261213-01.log`.
- Pytest `tmp_path_retention_policy=none` with count zero was used so successful per-test temporary directories were removed by pytest.
- Harness `docs` passed all six checks and cleanup after H-A-1042 was recorded, exit `0`, run ID `02ebc25ffc2642ad8d828eaccf0da23e`.
- The 267-call inventory remains open for other writer families. The shared append-boundary capability ruling and broader Architecture v2 acceptance remain open.
