# Organization Qualification Checkpoint Contract Proposal

Date: 2026-12-11
Status: proposal for owner decision, no runtime change

## Recommended projection identity

- `projector_id`: `organization-qualification`
- `projector_version`: `2`
- `projection_schema_version`: `1`
- `scope`: one canonical Organization collection stream per `organization_ref`
- source stream: `qualification_collection_stream(organization_ref)`

## Checkpoint state

The checkpoint `state` contains a closed JSON object keyed by `subject_ref|selector`. Each entry stores the ordered normalized qualification records needed by `qualification_at`, plus the cutover marker that freezes the legacy prefix. A record includes organization_ref, subject_ref, selector, qualification_state, effective_from_tick, effective_to_tick, supersedes_event_id, recorded_at_tick, source_stream_id and source_revision. A marker includes legacy_stream_id, legacy_revision, legacy_last_event_id, cutover_tick and source_revision.

The state retains all records up to the checkpoint boundary. It is a projection cache and never replaces the canonical event stream. Legacy streams are read only to validate the marker fence when a checkpoint does not contain the required frozen prefix.

## Revision and replay contract

`source_revision_vector` contains the canonical collection stream revision and every legacy stream revision represented by the checkpoint. `last_global_sequence` is the highest global sequence applied. Tail replay must start strictly after this sequence, reject gaps, duplicate IDs, stream revision gaps, changed marker fences and source revision mismatches, and leave the installed projection unchanged on failure.

Checkpoint selection requires matching projector identity/version, projection schema version, registry/world/config compatibility fields, checksum, applied event IDs and revision vector. Deleting the checkpoint and replaying the complete event history must produce the same state digest.

## Reader API proposal

Keep the existing `qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)` behavior unchanged. Add an internal or explicit read path that accepts a validated checkpoint plus its tail result. The reader uses checkpoint state only when its source vector and marker fences validate. Otherwise it returns `unknown` without writes and may fall back to full replay only when the caller explicitly permits fallback.

## Failure and privacy behavior

Invalid or stale checkpoints, missing legacy prefix, marker mismatch, revision gaps, unsupported schema versions, malformed payloads and `as_of_tick > authoritative_tick` return `unknown`. No read path writes events, receipts or checkpoints. Existing subject/faction/role and session visibility rules remain unchanged.

## Owner decision required

Confirm the proposed projection identity/version and state shape, whether legacy streams must be retained in every checkpoint or may be lazily validated, and whether invalid checkpoint reads may full-replay as an explicit fallback. Until these are decided, no production checkpoint reader should be added.

## 2026-12-11 current A worktree audit

`qualification_at()` still calls `_collection_history()` and `_history()` directly against EventStore history. The existing `test_qualification_checkpoint_tail_replay_preserves_historical_reads_after_reopen` creates a generic `GameplayProjectionReplay` checkpoint and proves generic state equality after reopen. It does not exercise an Organization-qualification projection, checkpoint selector, marker-fence validation through the qualification reader, or `qualification_at()` consuming checkpoint state.

### Recommended bounded decision

1. Use `organization-qualification` projector version `2` and projection schema version `1`.
2. Retain all normalized qualification records needed for arbitrary `as_of_tick` reads, plus each key's immutable legacy cutover marker and legacy prefix fence. The canonical collection revision and every legacy revision represented by the checkpoint remain in `source_revision_vector`.
3. A checkpoint-aware read validates identity/version/schema, hash, applied event IDs, source revisions, legacy marker fences, and contiguous relevant stream revisions before applying a tail strictly after `last_global_sequence`.
4. Invalid checkpoint, unavailable legacy prefix, stale revision, malformed tail, or changed marker returns `unknown` and performs no writes. Full-history replay remains an explicit caller-selected mode, with no automatic fallback.

This preserves existing `qualification_at()` behavior and persisted event meaning. The four choices above are not recorded as an owner decision yet. Until they are accepted, the dedicated checkpoint reader remains an implementation gate. The generic Machine checkpoint result in H-A-782 does not close this qualification-specific gap.

## Implementation update — H-A-784 | Qualification checkpoint-aware reader

The previously recommended checkpoint contract has now been applied under the project's continuing authorization and the accepted recommendation: projector `organization-qualification@2`, projection schema `1`, complete per-key historical event records and cutover markers, canonical and legacy source revision vector, fail-closed `unknown` on invalid checkpoint, and explicit full-history behavior only when no checkpoint exists. `create_qualification_checkpoint()` returns a validated checkpoint for explicit persistence. `qualification_at()` consumes the newest matching checkpoint and validates its tail.

Implementation evidence: `docs/verification/a-organization-qualification-checkpoint-reader-20261211.md`. Current focused Organization/Morale/Presence/Place tests: `116 passed, 1 xfailed, 10 warnings`, exit `0`. Updated qualification selection: `41 selected, 0 problems, 0 improvements`, exit `0`. Raw output: `F:/paralls-verification/thread-a/a-orgqual-checkpoint-final-20261211-02/pytest.log` and `F:/paralls-verification/thread-a/a-orgqual-checkpoint-selection-20261211-03/`.

The new projection consumes a checkpoint when present and returns unknown for invalid checkpoint state. Production checkpoint scheduling, broader M2-2/U7 closure, Organization Owner/Pack admission, full backend, Harness all, clean-checkout, integration, deployment, and M8 remain unverified. Work is mixed A-worktree only.
