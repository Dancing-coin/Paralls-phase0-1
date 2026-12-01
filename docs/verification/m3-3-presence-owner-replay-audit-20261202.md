# M3-3 Population Presence owner replay audit

## Scope

This audit checks duplicate recovery in `PopulationPresenceAuthority` at the
current A tip. The file is not explicitly assigned to A in
`docs/v2-coordination/BOUNDARIES.md`, so the review was read-only.

## Static evidence

- `backend/app/population_continuity/presence_runtime.py:89` and `:119` use
  `get_by_idempotency` to discover possible prior spawn/despawn commands.
- Both paths delegate to `_recover` at `:262`. `_recover` requires exactly one
  committed event, loads it, calls `_validated_event`, checks the reconstructed
  original request and operation, and validates history through that event's
  stream revision before returning `duplicate_replayed`.
- `_validated_event` at `:160-233` checks event type/schema/visibility/stream,
  sequence and revision, payload shape, transaction identity and cardinality,
  the indexed event, durable idempotency record, receipt status, command,
  committed event IDs, resulting revision vector, sequence range and projection
  hints. Spawn source reconstruction also pins the activation source revision.
- Existing test `test_presence_durable_reopen_and_despawn_duplicate_contract`
  in `backend/tests/test_population_presence_runtime.py:190-219` covers durable
  reopen, exact duplicate retry, changed-request rejection and zero writes.

No direct successful return from the idempotency index was found. No production
change was warranted by this audit.

## Verification

Environment: Python 3.12.2, SQLite 3.43.1, with `app.__file__` resolving inside
the A worktree. The command was:

```text
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q backend/tests/test_population_presence_runtime.py
```

Result: `6 passed, 2 warnings, exit 0`.

Raw output: `F:/paralls-verification/thread-a/m3-3-presence-owner-replay-20261202-01/`.

## Status

- **已验证**: current Presence runtime test file, including durable reopen and
  duplicate request rejection.
- **仅静态**: call-chain and persisted receipt field review described above.
- **未覆盖**: deliberate corruption of each persisted Presence receipt field,
  repository-wide M3-3 inventory, frozen five-group comparison, full backend,
  Harness all, production Gate values, deployment, live Unreal transport and
  complete siege.

This closes only the Presence duplicate-recovery review. M3-3, M2-2/U7, M1-5
and Architecture v2 remain incomplete or unverified.
