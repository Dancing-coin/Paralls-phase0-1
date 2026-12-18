# M5-5 H7 Embodied Interaction Session append-row reconciliation

Date: 2026-12-14  
Scope: `EmbodiedInteractionSessionService._commit_transition` and its lifecycle event selectors, current app composition, and exact H7 catalog evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event selection and app reachability

`_commit_transition` receives operation-selected fixed event payloads from `propose`, `accept`, `reject`, `start_realizing`, `record_terminal_observation`, `cancel`, and `interrupt`. Across these callers, nine unique event types can reach its append batch: `embodied.interaction_session.proposed`, `.accepted`, `.authorized`, `.rejected`, `.realizing`, `.participant_observed`, `.committed`, `.cancelled`, and `.interrupted`.

All events use `session:{session_id}`. The proposed event uses schema version 2 when the optional `known_time` is included, otherwise version 1. Other selected events use version 1. A version-2 proposed event omits the mirror outbox entry; other selected events create matching `godot_room` outbox entries. One session projection refresh hint accompanies the batch, and the evidence ledger is updated after a successful append. These do not select additional event types.

The current default-scene pickup path reaches `propose`, `accept`, and `start_realizing` through `EmbodiedCarryPlaceAuthorityService.start_carry_place`, which composes an `EmbodiedInteractionSessionService`. `main.py` also routes local terminal outcomes through `EmbodiedHarnessTaskCoordinator.record_terminal_observation`. No current app caller was found for the session `reject`, `cancel`, or `interrupt` methods. Other event sites in CarryPlace and Handoff are separately inventoried and are not double-counted as selectors at this append row.

## Registry and snapshot evidence

Exact central Stormnight EventSchema registrations, governed-contract/descriptor matches, and Pack FactType mappings were not found for the seven newly added lifecycle candidates. The existing `participant_observed` and `committed` candidates remain `unmapped`; their prior CarryPlace and Handoff evidence is retained and the session lifecycle writer is added. Canonical Owner, FactType, event schema ref, stream identity, projection scope, visibility mapping, and producer capability remain unset for these candidates.

Append snapshot `20261214-70` carries forward all 271 rows and resolves this helper append row to the nine event types. The paired owner-input snapshot contains 443 unique event candidates with 19 `canonical-evidence`, 176 `contract-only`, and 248 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-70/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-70/owner-input-template.csv`

## Verification and limits

- Source review traced each event selector to the seven lifecycle operations and checked conditional accepted/authorized/committed additions.
- App source review confirmed the default-scene pickup composition and terminal-observation route. No current app caller to reject, cancel, or interrupt was found.
- Snapshot reconciliation retained 271 append rows, resolved one source row, and added seven unmapped candidates without changing existing candidate statuses or canonical mappings.
- Static-only audit. No runtime code changed and no focused pytest suite was run.
- Harness `docs` passed all six checks, exit `0`, run ID `2ab13fbedfdf4cdb989e1f755aaba4a7`, and cleaned its run directory. `git diff --check` passed with existing line-ending conversion notices.
- `.harness` received no run artifacts.

This resolves one H7 append row. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
