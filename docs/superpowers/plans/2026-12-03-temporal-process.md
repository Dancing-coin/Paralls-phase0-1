# M1-5 Temporal Process implementation plan

**Goal** — Run Status effects through the shared Process lifecycle and settle each scheduled tick through the owning Pool.

**Architecture** — Reuse the confirmed world timeline, `ScheduledWork` and `select_temporal_work`. The initiating Owner resolves its versioned tick and exit rules, derives uncompleted tick candidates from committed state and policy data, and supplies those candidates. The shared Process core validates identity and timeline, filters by the authorized cutoff, and bounds catch-up. The Pool Owner owns each numeric settlement and its durable receipt. The existing Production adapter is family one. Status is the next candidate because Status is registered and already admits confirmed temporal work.

## Authority and boundaries

- A owns the shared temporal Process contract and its tests. Status has a registered Owner, while its domain writer, consumer and domain tests are under the domain migration boundary. Request that lane through the handoff before editing those files. Existing Production authorization covers its approved adapter.
- The current Ecology consumer settles frost and drought obligations from the existing obligation projection. The v2 Owner registry omits Ecology. An Ecology Process migration needs a project decision about which registered Owner owns those facts before new lifecycle events can be declared.
- Use the consumer's time authorization, timeline and pinned revisions. Resolve tick policy and exit condition through the package's versioned references. Reuse EventStore, Process and Pool contracts. Preserve the existing event types and replay of stores created before activation.
- Each logical tick uses the pair of process identity and scheduled world tick for idempotency. The due tick, clock cutoff and Pool revision have distinct roles. Catch-up processes due ticks individually in canonical order within the confirmed wake budget. Suspension suppresses dispatch. Resumption follows the admitted tick policy. Terminal exit stops future scheduling.
- The Process advances only after an authoritative receipt for that tick. A rejection leaves the same tick eligible. If Pool and Process receipts require separate commits, recover by validating the original Pool receipt for the same tick before appending the missing Process step. Pin command identity, tick, prior input revision and the Pool resulting revision against the persisted receipt. Duplicate retries return the original outcome after reopen.

## Architecture

```mermaid
flowchart LR
    Clock["Current confirmed world time"] --> Select["Current shared work selector"]
    Store[("Current EventStore")] --> Project["Current Process projector"]
    Project --> Due["Planned A temporal Process contract"]
    Due --> Select
    Select --> Status["Planned Status Owner adapter"]
    Status --> Pool["Current Pool Owner"]
    Status --> Store
    Pool --> Store
    Ecology["Deferred Ecology migration pending Owner decision"]
```

## Sequence

```mermaid
sequenceDiagram
    participant C as Confirmed clock
    participant S as Status Owner adapter
    participant P as Pool Owner
    participant E as EventStore
    C->>S: Authorized cutoff and bounded wake budget
    S->>E: Read committed Process and source revisions
    S->>S: Evaluate exit and select the next scheduled tick
    S->>P: Settle one tick using its durable idempotency key
    P->>E: Commit Pool result or find original receipt
    P-->>S: Return committed receipt and Pool revision
    S->>E: Commit Process progress using the Pool receipt
```

## Data flow

```mermaid
flowchart TD
    Def["Validated tick policy and exit condition"] --> Due["Derive due work"]
    Hist["Committed Status Process history"] --> Due
    Auth["Confirmed clock authorization and revisions"] --> Due
    Due --> One["One process identity and scheduled world tick"]
    One --> Request["Pool request with expected revision"]
    Request --> Receipt["Authoritative Pool receipt"]
    Receipt --> Refold["Status Owner commits and replays Process progress"]
```

## Implementation and acceptance

- [x] A implements the shared temporal work-selection contract alongside `backend/app/gameplay/process_runtime.py`. The initiating Owner supplies resolved uncompleted world ticks; the shared selector validates stable process/tick identity, timeline, confirmed cutoff, bounded deterministic catch-up, and interruption/terminal suppression. The shared projection also records `next_tick` and each step's `scheduled_world_tick`, with legacy checkpoint compatibility. Evidence: `docs/verification/m1-5-temporal-process-20261203.md` and `docs/verification/m1-5-temporal-next-tick-20261203.md`. Owner-derived authoritative tick policy, production writer, EventSchema, scheduler dispatch, and production Pool settlement remain open.
- [x] A verifies the shared settlement handoff against the existing Pool authority. `test_pool_tick_receipt_recovers_before_process_step_after_durable_reopen` covers a rejected revision with zero Process advancement, duplicate tick receipt validation, and recovery between Pool commit and Process step commit after durable reopen. This verifies API composition only; it does not add or establish a production Status adapter. Evidence: `docs/verification/m1-5-pool-process-handoff-20261203.md`.
- [ ] The Status domain lane uses the shared mechanism through its normal temporal consumer and registered Owner writer. Gate activation by the versioned contract. Record P-3 visibility for added events and test legacy reopen, paused driver, stale authorization and checkpoint plus tail replay. Use the existing expiry path as a regression control.
- [x] Register the temporal Process selection and run focused tests, frozen five, all registered selections, and the full backend gate for the shared slices. Python 3.12.2, worktree `PYTHONPATH`, and F-drive temporary output are recorded in the linked evidence. Focused, frozen, and registered checks passed. Full backend exited 1 with four failures matching the prior run, so the full acceptance gate remains unmet. U1–U11 evidence is in `docs/verification/m1-5-temporal-process-20261203.md` and `docs/verification/m1-5-temporal-next-tick-20261203.md`.
- [ ] Select the third family from the formal adoption mapping once its Owner and write boundary are confirmed. Ecology is a candidate with the Owner decision above. Evidence for Status or generic scheduling alone cannot satisfy the three-family milestone.

### Shared work-selection slice

- [x] Add a pure shared selector for already-resolved, uncompleted Owner ticks. It rejects duplicate identity and cross-timeline work, respects the confirmed cutoff and catch-up budget, and suppresses interrupted/terminal Process projections.
- [x] Verify five meaningful selection cases, existing Process and Status/Ecology temporal compatibility, all frozen and registered selections, and full backend.
- [ ] Resolve an authoritative Owner source for durable next-tick values, clock authorization binding, versioned tick/exit policy, Pool receipt/recovery contract and an authorized domain caller before claiming the temporal Process path complete. The shared Process projection now retains `next_tick` and `scheduled_world_tick` and reads legacy checkpoints without these fields. Current evidence remains a shared mechanism slice only.
