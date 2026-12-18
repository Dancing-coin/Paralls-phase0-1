# M5-5 H7 Embodied stow/retrieve append-row reconciliation

Date: 2026-12-14  
Scope: `EmbodiedCustodyInventoryAuthorityService.stow_from_custody` and `retrieve_to_custody`, their assembled batches and current default-scene callers, with exact H7 catalog evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event batches and callers

`stow_from_custody` delegates event construction to `_stow_events`. Every accepted batch includes `inventory.custody_changed`, `gameplay.inventory.item_transferred_in`, and `embodied.inventory.stowed`. It additionally includes `scene.occupancy.changed` when a source occupancy record exists. These events share one `append_batch` across custody, inventory, optional source-occupancy, and stow streams. `main.py::_handle_default_scene_stow` is the current production caller.

`retrieve_to_custody` delegates to `_retrieve_events` and always batches `inventory.custody_changed`, `gameplay.inventory.item_transferred_out`, `scene.occupancy.changed`, and `embodied.inventory.retrieved` across custody, inventory, destination-occupancy, and retrieve streams. `main.py::_handle_default_scene_retrieve` is the current production caller.

Admission and revision checks precede append. Rejected append results do not represent committed event batches. The append payloads have no outbox entries or projection refresh hints. Duplicate-receipt checks and returned service results are not new domain-event writers.

## Registry and snapshot evidence

The current central Stormnight EventSchema registry has no exact registrations for the four event types selected by these batches. The governed contract catalog contains two exact contract references for `gameplay.inventory.item_transferred_in` and `gameplay.inventory.item_transferred_out`; these candidates retain `contract-only` status. No exact Pack FactType mapping was found for those transfer event names. The transfer candidates' existing canonical fields remain unset.

`inventory.custody_changed` and `scene.occupancy.changed` remain existing `unmapped` candidates with the prior carry-place evidence retained and this additional writer source recorded. `embodied.inventory.stowed` and `embodied.inventory.retrieved` were added as `unmapped` candidates. Exact central schema, governed-contract/descriptor, and Pack FactType mappings were not found for those two names. Canonical Owner, FactType, stream identity, projection scope, visibility mapping, and producer capability remain unset.

Append snapshot `20261214-68` carries forward all 271 rows and resolves the two custody-inventory append sites. The paired owner-input snapshot contains 434 unique event candidates with 19 `canonical-evidence`, 176 `contract-only`, and 239 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-68/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-68/owner-input-template.csv`

## Verification and limits

- Source review confirmed both helper-selected event batches, conditional occupancy behavior on stow, and their current default-scene production callers.
- Catalog review confirmed the two existing transfer-event contract matches and no exact central EventSchema registration for the four batch event types. Pack exact-name searches found no mapping for the four names.
- Snapshot reconciliation retained 271 append rows, resolved two source rows, and added two unmapped owner-input candidates without changing existing candidate status or canonical mapping fields.
- Static-only audit. No runtime code changed and no focused pytest suite was run.
- Harness `docs` passed all six checks, exit `0`, run ID `6335b708e3d84d468d70142602532b41`, and cleaned its run directory. `git diff --check` passed with existing line-ending conversion notices.
- `.harness` received no run artifacts.

This resolves two H7 append rows. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
