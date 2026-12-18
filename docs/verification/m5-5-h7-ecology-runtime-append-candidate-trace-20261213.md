# M5-5 H7 Ecology runtime append candidate trace

Date: 2026-12-13  
Scope: resolve 17 `EcologyHazardAuthority` append-payload rows in the 267-site H7 direct-syntax inventory and add previously missing persisted Ecology event candidates to the owner-input CSV.  
Classification: source, owner-fragment, catalog, schema, Pack, and bounded test evidence. No Ecology runtime, EventSchema, Pack, Owner declaration, or shared append boundary changed.

## Append-site resolution

| Source row | Resolved candidate set | Source distinction |
| --- | --- | --- |
| `ecology_runtime.py:539` | `crop_state_expired`, `crop_state_obligation_settled`, `crop_state_obligation_cancelled`, `drought_state_expired`, `drought_state_obligation_settled` | Commits lifecycle coordinator batches after validating Ecology owner fragments, stream scope, and exact submitted-event equivalence. |
| `ecology_runtime.py:717` | `region.recorded`, `environment.recorded`, `resource.recorded`, `crop.recorded`, `hazard.recorded` | `_record_region_bundle_fragment` constructs the five-record atomic bundle. |
| `ecology_runtime.py:880` | `crop_state_applied`, `crop_state_obligation_opened` | Fixed two-event crop-state application batch. |
| `ecology_runtime.py:1065` | `drought_state_applied`, `drought_state_obligation_opened` | Fixed two-event drought-state application batch. The prior drought process event is read evidence. |
| `ecology_runtime.py:1199` | `crop_state_dispelled`, `crop_state_obligation_cancelled` | Fixed two-event crop-state cancellation batch. |
| `ecology_runtime.py:1591` | `{region,environment,resource,crop,hazard}.recorded` | `record_kind` is restricted by `_collections`; event names are synthesized by the method. |
| `ecology_runtime.py:1707` | `{region,environment,resource,crop,hazard}.retired` | The same finite record-kind mapping selects a single retirement event. |
| `ecology_runtime.py:1915` | `grain_crop.admitted` | One fixed grain-crop admission event. |
| `ecology_runtime.py:2077` | `grain_harvested` | One fixed grain-harvest event. |
| `ecology_runtime.py:2345` | `crop.recorded` | One crop update after validating the weather-front source event. |
| `ecology_runtime.py:2547` | `resource.recorded` | One resource update after validating the weather-front source event. |
| `ecology_runtime.py:2969` | `environment.recorded`, `resource.recorded`, `crop.recorded`, `seasonal_process_advanced` | Environment plus per-resource/per-crop snapshots and a seasonal-process record. |
| `ecology_runtime.py:3041` | `environment.recorded`, `resource.recorded`, `crop.recorded`, `drought_process_advanced` | Environment plus per-resource/per-crop snapshots and a drought-process record. |
| `ecology_runtime.py:3190` | `weather_front.propagated`, `environment.recorded` | One source-region front event and one target-region environment revision. |
| `ecology_runtime.py:3360` | `weather_front.propagated`, `environment.recorded` | Path propagation across validated region edges. |
| `ecology_runtime.py:3489` | `weather_front.propagated`, `environment.recorded` | Root fanout events and recipient environment revisions. |
| `ecology_runtime.py:3863` | `weather_front.propagated`, `environment.recorded` | Wave fanout events and environment revisions across the admitted graph. |

The `commit_obligation_batch` entry remains a batch receiver. It is not treated as a new producer for every call. Its validated crop and drought lifecycle events join the previously traced lifecycle candidates. `record_record` and `retire_record` expose only the five `_collections` kinds. Read-side event matches and outbox projections were excluded from writer counts.

## Candidate inventory and authority evidence

Eighteen additional event names from these append sites were added to the H7 owner-input CSV. Seven have one exact governed contract and remain `contract-only` with canonical fields unset:

- `crop_state_applied`, `drought_state_applied`, and `crop_state_dispelled` match their exact lifecycle contracts.
- `crop.recorded` and `resource.recorded` each match one exact rain-recovery contract.
- `grain_crop.admitted` and `grain_harvested` each match `inf:ecology-grain-harvest@1`.

The other eleven remain `unmapped` because no exact contract was found. These are region, environment, and hazard recording, all five retirement events, seasonal and drought process advancement, and weather-front propagation. The versioned `region.recorded@1`, `environment.recorded@1`, `resource.recorded@1`, and `crop.recorded@1` general Ecology contracts were not treated as mappings for the unversioned runtime event names.

No exact Pack FactType mapping or Stormnight factory registration was found for the 18 additions. The two grain events have explicit version 1 declarations in the separate INF-3 grain EventSchema helper. The other unversioned event names have no exact EventSchema registration in the scanned registry. The Ecology runtime APIs use implementation principal `actor_gameplay.ecology_domain`, but that does not fill the canonical Owner or producer-capability fields. The existing ecology APIs have app composition/adaptation for crop, drought, and frost-state actions, while several recording and weather methods remain owner-callable paths whose production callers were not found in the searched source. Tests exercise the direct paths.

The owner-input CSV now has 238 unique rows across 26 columns. Status counts are 8 `canonical-evidence`, 134 `contract-only`, and 96 `unmapped`. The 267-site payload classification remains at 267 rows, with all 17 Ecology runtime rows resolved.

## Verification and limits

The focused Ecology platform/content, temporal consumer, frost and drought lifecycle, disaster/process, weather propagation/fanout, and INF-3 grain tests returned `99 passed, 1 warning`. The full backend and Harness `all` were not run for this classification-only update.

This closes only the 17 Ecology append-payload classifications and adds their missing event candidates. Exact canonical mappings and producer capabilities remain owner inputs. Full 267-site H7 closure, shared append-boundary enforcement, Architecture v2 acceptance, integration, deployment, and M8 remain open.
