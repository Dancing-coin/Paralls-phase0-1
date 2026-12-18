# Pool time-integration contract audit — 2026-12-12

## Scope and provenance

This audit continues the target-two M1-3 Pool work and the six-primitive coverage request. It is based on A's mixed worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, branch `thread-a/ownership-bond-followup-20261121`, with upstream `origin/thread-a/ownership-bond-followup-20261121` reported eight commits ahead. No ref movement, source edit, commit, push, merge, or integration/main change was made.

Formal documents were read from the read-only Paralls-docs repository. Code and tests were read from A. The focused pytest output is `F:\paralls-verification\thread-a\pool-contract-audit-20261212-01\pytest.log`; the environment record is in the same directory.

## Contract comparison

| Concern | Formal Architecture v2 contract | Current A-worktree implementation | Required input or gap |
|---|---|---|---|
| Rate and interval | Pool value follows `value(t) = value(t0) + ∫ rate(τ)dτ`. The rate may vary over the interval. | `PoolDefinition.rate_per_tick` is one `Decimal`; `PoolAuthorityService.integrate(ticks=...)` multiplies that fixed rate by an integer tick count. No application call to `integrate` was found. Current Facility and Morale Pool packs declare `integration: none`; no non-zero `rate_per_tick` pack value was found. | The responsible domain Owner must supply the Pool FactType, versioned rate source/model, and rate values or rule table. Do not infer these from Gate tests or author a default rate. |
| Quantity units | `dec(scale per def)` and bounds are specified; no universal physical unit is prescribed. | `PoolDefinition` has bounds, initial value and rate but no unit field. `m6_5_siege_runtime.py` parses `rate_per_tick` from Pack integration content. | The Owner for each Pool fact supplies its quantity unit, precision/scale, rate unit (quantity per world tick), and conversion rules. |
| Authoritative time | The world clock is the unique monotonic integer `world_tick`, frozen during pause. Pool windows settle at their boundaries. | `integrate` accepts a count of `ticks` and `window_ref`; `event_time` is optional and only recorded on the event envelope. The service does not obtain start/end ticks from the authoritative clock or validate that `ticks` describes the requested interval. | Identify the authoritative clock caller and define interval identity and bounds, including whether the interval is half-open. No conversion from wall time, physics tick, or global sequence is established. |
| Input revisions | A Pool window closes when an input revision changes. The settlement must identify the input prefix used. | `integrate` accepts `input_revision_vector` and `read_stream_revisions`; the shared commit builder persists/pins revision data. The inputs are optional and caller-provided. No production `integrate` caller supplies them. | The Owner supplies each input FactType/stream, source Owner, effective tick, revision meaning, and read/CAS relationship. Input changes must close the prior window before a new revision is used. |
| Pause and handoff | Windows settle on pause and authority handoff. Pause freezes world time; handoff increments the authority epoch after draining to its boundary. | Pool has no pause/handoff event or clock subscription. Its v1 event family records value/reservation changes and `window_ref`. | The platform clock/epoch and the Pool domain scheduler must define who drains the active window, how retry/recovery identifies the boundary, and how the successor authority resumes. Do not synthesize a Pool-local pause truth. |
| Version settlement | Windows settle on version upgrade. Replay interprets persisted events using their schema version rather than recalculating with the newest formula. | Pool v1 `adjusted` has optional `model_ref` and `window_ref`; it persists the resulting delta/value but no explicit rate snapshot, interval, or Pack version field. The service's replay folds the recorded delta and does not run the rate formula. | Name the content/model version that produced each settlement, its immutable lookup path, and the cutover/migration point. If persisted payload semantics need added fields, register a new event version and preserve v1 history. |
| Threshold and insufficiency boundaries | Threshold crossing closes the window. A window must preserve an intermediate point where value reaches zero rather than hiding it behind the final value. | `integrate` delegates a single aggregate delta to `adjust`; threshold evaluation sees the final value. No intra-window samples, zero-crossing evidence, or repeated rate schedule are supplied. | A domain rate curve and scheduler must provide enough boundary points to split at thresholds/zero. The current aggregate API cannot prove the formal mid-window invariant for a time-varying rate. |
| Window idempotency | The same world window must not integrate twice. | `window_ref` is persisted and projection rejects an already integrated ref. | The Owner/platform must define a stable unique window identity tied to the authoritative interval, source revision vector, and content version. |

Formal sources are `docs/architecture-v2/02-原语/02-六原语规格.md`, Pool section, `docs/architecture-v2/02-原语/04-事件schema规格.md`, §4.1 and §6, and `docs/architecture-v2/01-内核/01-时间身份与暂停.md`. The migration plan lists Pool in M1-3 and identifies outstanding integration-contract gaps in `docs/verification/six-primitives-current-a-20261210.md` and board entries H-A-618/H-A-620/H-A-622.

## Producer and reader evidence

- `PoolAuthorityService` is constructed by Facility Gate, Facility Integrity, and Morale refold runtimes (`backend/app/gameplay/facility_gate_layered_runtime.py:110`, `facility_integrity_runtime.py:62`, `morale_refold_runtime.py:72`). These current consumer paths call adjustments, not time integration.
- `PoolAuthorityService.integrate` is defined at `backend/app/gameplay/pool_runtime.py:538`. Repository searches found no application call site. `rate_per_tick` is declared at line 41 and consumed at lines 538-553.
- `m6_5_siege_runtime.py:172` reads `rate_per_tick` from Pack integration configuration. The current Facility and Morale Pool definitions use `integration: {mode: "none"}`. No production rate or cadence follows from those files.
- `aggregate_pool_values` accepts a resolver, trigger and input revision vector (`pool_runtime.py:73-114`). This is an aggregation/refold contract, separate from a production world-time scheduler.
- `PoolProjector` supports durable checkpoint and tail reconstruction (`pool_runtime.py:149-239`). Existing `test_pool_runtime.py` and `test_pool_checkpoint.py` exercise those mechanisms.

These are static source-path findings. They do not establish dynamic/external schedule producers or a production world clock integration.

## Verification performed

Command run from the A worktree with `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\pool-contract-audit-20261212-01\pytest-temp backend/tests/test_pool_runtime.py backend/tests/test_pool_checkpoint.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_gameplay_event_schema_registry.py
```

Result: `97 passed, 6 warnings in 4.74s`, exit `0`. Python was `3.12.2`, SQLite `3.43.1`, and `app.__file__` resolved under this A worktree. Raw output is in `F:\paralls-verification\thread-a\pool-contract-audit-20261212-01\`.

This verifies Pool primitive/checkpoint and selected current consumer/schema paths. It does not verify `integrate` against an authoritative world clock, production rate content, scheduler cadence, pause/handoff, mid-window zero-crossing, or version cutover. No full backend, Harness `all`, clean checkout, integration, deployment, or M8 test was run.

## Next executable boundary

The runtime already has bounded revision-vector and window-idempotency mechanics that can be reused. Production integration cannot be completed until the owning domain supplies the FactType/Owner, units, versioned rate source, authoritative interval, input streams/revisions, and zero/threshold boundary schedule. Platform authority must supply pause/handoff boundaries. After those inputs exist, the next implementation slice can wire a scheduler to close each window on input revision, threshold/zero crossing, pause/handoff, and content-version change, then verify persisted replay and checkpoint-plus-tail equivalence. No rate, cadence, or scheduler ownership was invented in this audit.

Docs Harness profile passed all six checks after the H-A-799 ledger and matrix update, `overall_docs_passed=True`, `overall_harness_passed=True`, cleanup passed, exit `0`, run `6b0597135e104db4a61ca20810d674cc`. Export: `F:\paralls-verification\thread-a\pool-contract-audit-docs-20261212-01\`; raw CLI log: `F:\paralls-verification\thread-a\tmp-pool-contract-audit-docs-20261212-01\harness.log`.
