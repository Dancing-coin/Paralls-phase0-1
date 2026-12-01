# M3-3 A-owned activation source and resource replay audit

## Scope

This audit covers the A-owned population activation source reader and the
activation-to-resource handoff. It checks whether durable idempotency lookups
can return success without validating the persisted transaction, event vector,
receipt, and source facts.

## Static evidence

- `backend/app/population_continuity/activation_sources.py:174-190` reconstructs
  the expected single-event transaction and compares the stored transaction,
  event, idempotency record, committed event IDs, resulting revisions, global
  sequence range, and projection hints before accepting a source.
- `backend/app/population_continuity/activation_presence.py:146-170` treats a
  prior resource result as replayable only through `_resource_receipt_matches`.
- `backend/app/population_continuity/activation_presence.py:267-305` validates
  the resource transaction identity, complete receipt, event IDs, resource
  facts, schema, visibility, stream, actor, world, and original timeline.
- `backend/app/gameplay/resource_materialization.py:168-198` provides the
  owner's `_receipt_is_complete` check used by the handoff.

The candidate `get_by_idempotency` reads are discovery/index reads followed by
complete validation. No production change was warranted.

## Verification

Environment was checked with Python 3.12.2, SQLite 3.43.1, and
`app.__file__` under the A worktree. The focused command was:

```text
python -m pytest -q backend/tests/test_population_activation_presence_service.py backend/tests/test_presence_owner_admission.py backend/tests/test_resource_materialization.py
```

Result: `56 passed, 1 xfailed, 2 warnings`.

Raw output: `F:/paralls-verification/thread-a/m3-3-activation-source-resource-audit-20261202-final/`.

## Status

- **已验证**: the focused activation source, presence handoff, durable reopen,
  duplicate, and resource receipt tests passed.
- **仅静态**: call-chain and field-level replay validation review above.
- **未覆盖**: full M3-3 inventory, frozen five-group comparison, full backend,
  Harness all, production Gate values, deployment, live Unreal transport, and
  complete siege.

This audit closes only the reviewed A-owned candidate paths. It does not close
M3-3, M2-2/U7, M1-5, or Architecture v2 overall.
