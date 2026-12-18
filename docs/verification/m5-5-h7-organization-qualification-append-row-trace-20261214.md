# M5-5 H7 Organization qualification append-row trace

Date 2026-12-14  
Scope `OrganizationQualificationAuthority.record` at `organization_qualification_runtime.py:666`, dynamic `event_specs`, schema registration, current app-tree references, governed contracts, and Pack FactType mappings.  
Classification current-source and registry trace.

## Source and caller mapping

`OrganizationQualificationAuthority.record` appends to `fact:organization:{scope_id}:membership_qualification`. On the first write for a subject/selector without a collection cutover marker, the atomic batch contains `gameplay.organization.membership_qualification_cutover@1` followed by `gameplay.organization.membership_qualification_recorded@2`. Later writes to that key append only the `@2` qualification record. Both events use the Organization collection stream.

`gameplay.organization.membership_qualification_recorded@1` is the legacy per-key stream event. Current source reads and validates it as the frozen prefix during migration and cutover. It is not emitted by `record`. `read_as.py` uses `qualification_at`; projection, checkpoint, and replay paths also consume the events. A search of `backend/app` found no caller to `OrganizationQualificationAuthority.record`, so app-tree invocation of this writer is not established.

## Registry and candidate evidence

The Stormnight EventSchema factory includes the Organization qualification registration function. Exact registrations and digests are `@2` version 2, `sha256:organization:membership-qualification:v2-collection`, and cutover `@1` version 1, `sha256:organization:membership-qualification-cutover:v1`. Current searches found zero exact governed contracts and no exact Pack FactType mapping for either candidate. Organization top-level Owner and qualification FactType declarations remain absent. Canonical Owner, FactType, primitive, identity, visibility policy, and producer capability remain unfilled. The application-composed event store does not receive the Stormnight EventSchema registry, so factory registration does not establish append-time enforcement.

The paired owner-input snapshot adds only the two current writer events as `unmapped`. It does not add the legacy `@1` read-side event as a producer candidate.

## Snapshot reconciliation

Append snapshot `20261214-32` carries forward all 271 rows from `20261214-31` and updates only `gameplay/organization_qualification_runtime.py:666`. The paired owner-input snapshot carries forward 356 candidates and adds two, reaching 358 rows across 26 columns. Status counts are 14 `canonical-evidence`, 169 `contract-only`, and 175 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-32/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-32/owner-input-template.csv`

## Verification

`test_organization_qualification_runtime.py` and `test_gameplay_event_schema_registry.py` returned `69 passed, 1 warning` on Python 3.12.2. Repository `run_scope` cleaned the run, exit `0`, run ID `d62f4adda79747ef97d5bca44494eb63`.

Harness `docs` passed all six checks and cleanup, exit `0`, run ID `386654dafe454416a76365e6a0485287`. `git diff --check` passed, and `.harness` remained clean. An expanded Morale/read-as and websocket test invocation was not accepted as verification because Morale fixtures failed with `pack_parent_unknown` and websocket multiprocessing could not spawn from the stdin runner. No changes were made to address those unrelated runner/fixture failures.
