# M3-3 shared Owner replay helper audit

## Scope

- Worktree: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Audited file: `backend/app/gameplay/owner_runtime_base.py`
- Commit at audit: `1086f15587a0009c6bdd06d326e9bb244e8262ca`
- Python: `3.12.2` from `F:\\codex-temp\\thread-a-python312\\Scripts\\python.exe`

## Static audit

`replay_duplicate` first reads the durable idempotency record and compares the
payload digest. It then resolves the receipt and transaction, checking the
committed flag, transaction identity, command identity, expected command and
transaction ids, principal, idempotency key, and digest. It checks that the
committed event vector is non-empty, has the same count as the transaction,
contains no duplicate ids, resolves every event, and exactly matches the
transaction event vector. Optional event-type expectations are enforced.

The helper also checks each event's transaction and command identity, the
global sequence range, and the resulting stream-revision map before returning
`duplicate_replayed`. Missing, changed, or incomplete receipts raise the
caller-provided error type and do not append.

The three existing Owner regression tests corrupt an event id, event count,
and transaction id. They assert rejection and unchanged durable events where
applicable. No missing validation was found in this shared helper.

## Verification

Command:

```text
$env:PYTHONPATH='F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend'
& 'F:\\codex-temp\\thread-a-python312\\Scripts\\python.exe' -m pytest \
  backend/tests/test_owner_runtime_base.py -q
```

Raw result:

```text
4 passed, 2 warnings
```

## Status

- **已验证**: shared replay helper and its focused corruption tests (`4 passed, 2 warnings`).
- **仅静态**: repository-wide caller inventory for this helper.
- **未覆盖**: full backend, Harness all, production Gate values, deployment,
  live Unreal transport, and complete siege.
- **结论**: no production change was warranted. M3-3 remains incomplete until
  the remaining owned paths and gate evidence are closed.
