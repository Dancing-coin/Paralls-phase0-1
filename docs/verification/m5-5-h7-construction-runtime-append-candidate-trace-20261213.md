# M5-5 H7 Construction runtime append candidate trace

Date: 2026-12-13  
Scope: resolve nine Construction append-payload classifications in `construction_production_runtime.py` against their callers and event batches.  
Classification: bounded source/caller/catalog/schema/Pack audit with focused tests. No runtime, schema, Pack, Owner declaration, or shared append boundary changed.

## Append-site resolution

| Append site | Persisted event candidates | Source and reader distinction |
| --- | --- | --- |
| `commit_obligation_batch` | `obligation_settled`, `obligation_cancelled`, plus the previously inventoried Construction lifecycle batch types | The due-finish and cancellation fragments provide their event specs. The batch receiver validates fragment equality and forwards it. The two due terminal events already have candidate rows and no caller of their builder APIs was found under `backend/app`. |
| `certify_mill_flour_output` | `mill_flour_output_certified@1` | Direct writer after validating the project-visible `run_finished`, reinforced-mill projection, source revisions and idempotency. The projector and Inventory consumer read the resulting certification. |
| `transform_facility_from_package` | `facility_transformed` | Direct package-bound writer. Package declarations, acquisition evidence and duplicate-replay lookup are reads. |
| `reinforce_mill_from_package` | `facility_transformed` | Direct package-bound writer for the mill reinforcement transition. |
| `decommission_reinforced_mill` | `facility_decommissioned` | Direct lifecycle writer. Prior facility events and replay receipts are reads. |
| `_append_run_batch` | `run_started`, `run_finished`, `run_failed@1` | Callers construct these three fixed events. `with_production_process` adds the separately inventoried Process family only when process tracking is enabled. The append helper's state/replay reads do not add candidate events. |
| `settle_canonical_seasonal_maintenance` | `maintenance_obligation_created` | Construction fragment writes one event. The Ecology process event and stream revision are source evidence. |
| `settle_canonical_weather_front_maintenance` | `maintenance_obligation_created` | Construction fragment writes one event. The Ecology propagation event and admission are source evidence. |
| `settle_canonical_weather_front_maintenance_fanout` | `maintenance_obligation_created` | The batch contains one Construction event per facility target. The Ecology propagation event is shared read evidence. |

The H7 owner-input CSV now has 250 unique rows across 26 columns, with 8 `canonical-evidence`, 142 `contract-only`, and 100 `unmapped`. Three missing rows were added:

- `gameplay.construction_production.mill_flour_output_certified@1` matches `inf:construction-reinforced-mill-flour-output-certification@1`.
- `gameplay.construction_production.run_finished` matches `inf:construction-recipe-production@1` and `inf:construction-recipe-production@2`.
- `gameplay.construction_production.run_failed@1` matches `inf:construction-recipe-production@2`.

Each retains blank canonical Owner, FactType and producer capability fields. `run_finished` and `run_failed@1` have separate v1 EventSchema registrations in `event_schema_registry.py`. The mill certification event has the exact governed contract but no EventSchema registration in the searched registry. No exact Pack FactType or Stormnight factory mapping was found for the three additions. A join against all six current catalog partitions found zero governed-contract-count mismatches across the 250 rows.

The baseline direct append-site inventory remains 267 rows. The latest external append-payload classification file contains 271 rows, consisting of those 267 base sites and four supplemental classifications. All nine Construction rows listed above are resolved in that latest file.

## Verification and limits

Focused tests: `test_inf1am_mill_flour_output_certification.py`, `test_construction_production_finish.py`, `test_recipe_production_construction.py`, `test_infra_obligation_lifecycle.py`, and `test_infra_hazard_propagation.py` returned `72 passed, 1 warning`. `test_infra_construction_facility_package_transform.py`, `test_infra_construction_mill_decommission.py`, and `test_infra_construction_mill_decommission_descriptor_admission.py` returned `35 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-construction-runtime-append-tests-20261213-01/pytest.log` and `F:/paralls-verification/thread-a/h7-construction-runtime-append-tests-20261213-02/pytest.log`.

This closes the nine traced Construction rows only. Canonical Owner, Pack FactType, producer capability and shared append-boundary enforcement remain open. Other direct append families, full backend, Harness `all`, integration, deployment and M8 remain open.
