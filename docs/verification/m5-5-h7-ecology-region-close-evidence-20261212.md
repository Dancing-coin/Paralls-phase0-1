# M5-5 H7 Ecology regional period close evidence

Date: 2026-12-12  
Scope: direct source-contract evidence for `gameplay.ecology.region_period_closed@1`.  
Classification: static source-contract evidence. No runtime, Pack, EventStore, common-boundary, ref, commit or push change was made.

## Direct source evidence

`EcologyPlatformAuthority` uses principal `actor_gameplay.ecology_domain`. `close_region_period` builds and appends `gameplay.ecology.region_period_closed@1` to `gameplay:ecology:platform:close:{region_ref}:{period_ref}` with project visibility. The event payload carries `close_ref`, region and period identity, ordered source record references, record counts, a source revision vector and a summary digest.

The close command reads the matching region, cell, environment, resource, crop and species records, validates an optional required revision vector, and pins that vector into the atomic batch. The owner fragment repeats the close stream revision fence and project visibility policy.

`EcologyPlatformProjector.rebuild` validates the close payload and projects the close record. Its relevant event scan is restricted to the Ecology platform stream family. The projection supports checkpoint and tail reconstruction through the existing checkpoint API. The governed contract catalog names the `regional-period-close@1` operation, capability `capability:ecology-regional-period-close@1`, project scope and checkpoint/full replay reader references.

The EventSchema declaration is direct and explicit at version `1` with digest `sha256:general-ecology-platform:gameplay.ecology.region_period_closed@1:v1`. The current candidate join has no exact Pack FactType and the Stormnight factory does not register the general Ecology platform bundle.

## Template treatment

The external owner-input row now records the Ecology principal, close stream pattern, `close_ref` identity, project scope/visibility, regional-period-close capability, source region/period and revision-vector participants, and bounded projector/replay references. It remains `unmapped` in the original join and uses `source-contract-evidence` as the decision status.

No canonical Pack FactType, primitive, central factory registration or authenticated L3 capability binding was inferred. The source contract is sufficient to identify the writer and reader boundary, but not to close the target registry mapping.

Evidence artifact: `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261212-01/owner-input-template.csv`. CSV validation after the refinement reports 89 data rows and 26 columns per row.

The focused Ecology platform, exact lifecycle catalog and EventSchema registry tests returned `35 passed, 1 warning` under Python `3.12.2`. Raw output is retained at `F:/paralls-verification/thread-a/h7-ecology-region-close-tests-20261212-01/pytest.log`.

H7 remains open for the authoritative Ecology FactType declaration, central schema compatibility and shared append-boundary capability enforcement.
