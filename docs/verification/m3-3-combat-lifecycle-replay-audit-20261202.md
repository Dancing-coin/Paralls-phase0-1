# M3-3 Combat lifecycle replay audit

## Scope

- Worktree: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Audited file: `backend/app/gameplay/canonical_combat_authority.py`
- Commit at audit: `a057f62914d7b32c90e089eb2bbc17f201a666`
- Python: `3.12.2` from `F:\\codex-temp\\thread-a-python312\\Scripts\\python.exe`
- `PYTHONPATH`: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`

## Static audit

The lifecycle entry points are `begin_admitted_encounter` (line 426),
`begin_encounter` (line 676), and `end_encounter` (line 728). Each uses
`get_by_idempotency` only to discover a prior receipt and then delegates to
`_lifecycle_replay` (line 756).

`_lifecycle_replay` reconstructs the atomic batch and its payload digest, then
calls the shared `replay_duplicate` helper with the expected principal,
idempotency key, event type, command id, transaction id, event count, and
missing-event error mapping. After the shared check it verifies the receipt's
schema version, visibility policy, exact payload, encounter stream identity,
and transaction ownership. The resulting failure code is
`encounter_idempotency_key_reused`, and the path performs no append.

The direct lookup paths in faction and threat handling use their own
`replay_duplicate` wrappers. The encounter projection additionally verifies
schema, visibility, stream scope, lifecycle ordering, and transaction
ownership for replayed events.

Representative source lines were collected with an AST/rg scan. The scan
found `get_by_idempotency` at lines 76, 509, 714, 741, and 884. The lifecycle
replay helper calls `replay_duplicate` at line 778 and transaction ownership at
line 798. Threat replay calls the shared helper at line 988 and ownership at
line 1007.

## Verification

Command:

```text
$env:PYTHONPATH='F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend'
& 'F:\\codex-temp\\thread-a-python312\\Scripts\\python.exe' -m pytest \
  backend/tests/test_canonical_combat_lifecycle.py \
  backend/tests/test_canonical_combat_authority.py -q
```

Raw result:

```text
41 passed, 2 warnings in 2.54s
```

The tests cover corrupted transaction payload digest rejection, exact durable
replay after close/reopen, changed retry rejection, checkpoint projection, and
no new hit after an encounter has ended.

## Status

- **已验证**: focused combat authority and lifecycle tests passed. Static
  checks confirm the duplicate paths use complete receipt validation.
- **仅静态**: full M3-3 inventory classification and frozen comparator
  equivalence for this existing audit node.
- **未覆盖**: full backend, Harness all, production Gate values, deployment,
  live Unreal transport, and complete siege.
- **结论**: no production change was warranted by this audit. M3-3 remains
  incomplete until the remaining A-owned replay inventory and gate evidence
  are closed.
