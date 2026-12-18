# M5-5 H7 owner-input canonical-column audit

Date: 2026-12-14  
Scope: audit canonical mapping columns across the current 449-row H7 owner-input snapshot against each row's evidence and decision status.  
Classification: static evidence reconciliation. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Findings

Snapshot 84 contained 107 values across 45 events in canonical mapping columns whose rows had no `canonical-evidence`, `alias-evidence`, or `confirmed-source-mapping` status. The populated values included 26 `actor_gameplay.*` implementation principals in `canonical_owner`, 42 source stream patterns, 23 source identity keys, and four declared descriptor capabilities. The linked source-contract reports explicitly classify these as implementation evidence and leave the canonical mappings unresolved.

Three legacy Credential rows have direct Pack alias evidence that maps Owner `Ownership`, FactType `fact:credential:*:link`, primitive `machine`, and identity `entity_ref`. Three ReferenceData rows retain their directly evidenced Information Pack alias mapping. Two rows marked `confirmed-source-mapping` retain their approved values. These eight events were excluded from the correction.

## Snapshot correction

Snapshot 85 preserves all 449 owner-input rows and the paired 271-row append-source file byte-for-byte. It clears 95 unsupported values across 42 events. The cleared columns were `canonical_owner` on 26 rows, `canonical_stream_pattern` on 42, `canonical_identity_key` on 23, and `producer_capability` on four rows. No FactType ID or primitive values were cleared because the remaining populated values had direct alias evidence.

Validation confirms no `actor_gameplay.*` value remains in `canonical_owner`, no producer capability remains in the canonical mapping column without an approved mapping status, and no noncanonical row retains the audited canonical mapping values. The credential Pack alias values, ReferenceData aliases, and confirmed mappings remain intact.

## Verification and limits

- Snapshot 84-to-85 comparison confirms exactly 95 changed cells across 42 events. All changed values are blank and limited to the four audited canonical columns.
- Owner-input row count remains 449. The paired append-source file hash is unchanged.
- Canonical Owner/FactType design for unresolved rows, 20 authority-input decisions, six semantic rulings, shared append-boundary authorization, full backend, Harness `all`, and Architecture v2 acceptance remain open.
- This was a static-only correction. Runtime tests were not rerun.
