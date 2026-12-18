# Information Owner Resolver and Invariant Contract Proposal

Date: 2026-12-11
Status: original proposal retained; rulings adopted and current implementation checked in the mixed A worktree. See `a-information-owner-ruling-followup-20261211.md`.

## Existing owned FactTypes

- `fact:information:siege:report`: recipient-private report publication, source event/revision pinned.
- `fact:information:siege:report_knowledge`: recipient-private knowledge update after committed delivery, source and delivery revisions pinned.
- `fact:information:*:dataset_status`: authority-private reference dataset lifecycle, dataset identity and terminal revocation.

## Proposed model identities

Use versioned model identities that map to existing authority methods without changing event payloads:

- `information_report_publication@1` writes `fact:information:siege:report`.
- `information_knowledge_update@1` writes `fact:information:siege:report_knowledge`.
- `information_dataset_lifecycle@1` writes `fact:information:*:dataset_status`.

Each model must declare owner `Information`, exact write set, input schema, output FactType, deterministic evaluation, source revision pins and rejection/unknown policy. These names are proposal identifiers and must not be registered until approved.

## Command closure

`information.publish_siege_report` and `information.update_knowledge` are existing Pack commands. ReferenceData `register`, `correct`, and `revoke` are existing runtime commands and require either a Pack command catalog entry or an explicit decision to keep them as an authority-only platform adapter.

## Invariants

- Report publication must pin the signed source event stream/revision and recipient delivery window.
- Knowledge update must pin the report event and delivery stream/revision to the same recipient.
- Dataset registration/correction must preserve dataset identity, schema/digest fields and license status. Revocation is terminal and cannot be corrected.
- Missing or stale source, invalid receipt, recipient mismatch, unknown license metadata or revision conflict rejects with zero writes. Reads return unknown where evidence is unavailable.

## Open decisions

1. Approve model identities or provide canonical IDs.
2. Decide whether ReferenceData is part of Information's native declaration or remains an authority-only adapter.
3. Assign stable Owner-level invariant IDs and machine-readable expressions.
4. Define Information checkpoint projector identity/version and whether report/knowledge/dataset projections share a checkpoint.
5. Confirm whether Information's existing Machine FactTypes remain owner-specific events or receive a future Generic Machine v2 migration.

No declaration, model or invariant was added because these decisions affect Pack admission and persisted semantics.

## Adopted ruling and current status — 2026-12-11

The project lead adopted the recommendation to register three stable, versioned invariants: `information.report_source_pinned@1`, `information.knowledge_after_delivery@1`, and `information.dataset_lifecycle@1`. These cover source/revision and recipient-window validation, same-recipient committed delivery for knowledge updates, and stable dataset identity with terminal revocation. The project lead also selected canonical Pack commands `information.register_dataset`, `information.correct_dataset`, and `information.revoke_dataset`, retaining existing `reference_data.*` runtime inputs.

The A worktree already contains these declaration, Pack, Resolver, and signed-ingress changes. Current mixed-worktree verification and its static-to-runtime coverage limits are recorded in `docs/verification/a-information-owner-ruling-followup-20261211.md`. The remaining proposal items are Information checkpoint identity/version and whether its existing Machine FactTypes later migrate to generic Machine v2.
