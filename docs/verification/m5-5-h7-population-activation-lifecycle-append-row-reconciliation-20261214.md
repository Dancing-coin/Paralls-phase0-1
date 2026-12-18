# M5-5 H7 Population activation lifecycle append-row reconciliation

Date: 2026-12-14  
Scope: resolve `ProfileActivationAuthority._lifecycle` at `backend/app/population_continuity/activation.py:918` against its caller-selected event batch and current H7 evidence.  
Classification: current-source append-row reconciliation. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Writer and selection evidence

`_lifecycle` builds one atomic batch whose event type is `population.activation.{status}` and whose payload identifies the profile, identity digest, and world. Its three lifecycle selections are:

| Caller | Selected status | Persisted event |
| --- | --- | --- |
| `lock` | `locked` | `population.activation.locked` |
| `suspend` | `suspended` | `population.activation.suspended` |
| `requeue` | `requeued` | `population.activation.requeued` |

The `lock` path first checks exact replay, active-lock state, and stream revision. `_lifecycle` rejects an unregistered profile before building a batch, validates duplicate replay against the selected event type and command, and returns zero-write receipts for replay conflicts and failed appends. Exact retries return the prior receipt instead of appending again.

The public APIs and the vertical workflow expose these lifecycle operations. Current `backend/app` caller search found no direct production composition call from `main.py`. Activation projection, `ActivationSourceReader`, Survival source admission, and replay code read or validate these event types. Those references do not add writer events.

## H7 mapping and paired snapshots

The owner-input snapshot already contains each of the three event candidates as `unmapped`. Its exact Stormnight factory registration and Pack FactType mapping flags are `no`, and each governed-contract count is zero. Canonical Owner, FactType, schema, and producer capability fields remain unset. No candidate was added or changed.

Append snapshot `20261214-56` carries forward all 271 rows from `20261214-55` and resolves only `population_continuity/activation.py:918`. The paired owner-input snapshot is byte-identical to snapshot `20261214-55`, with 417 unique candidates and status counts of 19 `canonical-evidence`, 176 `contract-only`, and 222 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-56/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-56/owner-input-template.csv`

## Verification

- `python -m pytest -q --basetemp=F:\paralls-verification\thread-a\h7-activation-append-row-tests-20261214-01 backend/tests/test_population_continuity.py backend/tests/test_population_activation_sources.py backend/tests/test_population_presence_runtime.py` returned `68 passed, 1 warning`.
- `python scripts/verification/harness.py --profile docs` passed all six checks. Harness cleanup passed with run ID `41a76bc33b3c40bca465772cd76f883d`.
- The snapshot check confirmed 271 append rows, one resolved target row, an unchanged paired owner-input file, and no existing snapshot-56 target before creation.
- Cleanup of the pytest `--basetemp` directory remains pending because automatic approval review rejected removal of `F:\paralls-verification\thread-a\h7-activation-append-row-tests-20261214-01`. No alternate deletion method was used.

The 271-row append inventory remains open for other writer families. Shared append-boundary enforcement, full backend, Harness `all`, and Architecture v2 acceptance remain open.
