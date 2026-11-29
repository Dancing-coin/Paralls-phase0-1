# M3-3 faction replay receipt validation

## Baseline

- Worktree `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch `thread-a/ownership-bond-followup-20261121`
- Parent `6549c9bc0aa923bf40e0545bfe075cb266e42306`
- Python `3.12.2` from `F:\\codex-temp\\thread-a-python312\\Scripts\\python.exe`
- `PYTHONPATH` pointed to this worktree's `backend`, and `app.__file__` resolved under this worktree.

## Change

The faction relation duplicate path in `canonical_combat_authority.py` previously checked selected event fields manually and could accept a transaction whose durable `payload_digest` had been changed. A RED test reproduced `committed=True` for that corrupted receipt. The path now derives the expected single-stream digest and calls shared `replay_duplicate`, then applies faction-specific payload and source checks.

## Verification

| Check | Result |
|---|---|
| RED before fix | Reproduced. Corrupted transaction digest returned `duplicate_replayed`. |
| Focused combat authority/lifecycle tests | `39 passed, 2 warnings` |
| Frozen ownership selection | `selected=24 problems=0 improvements=0` |
| Frozen modifier selection | `selected=12 problems=0 improvements=0` |
| Frozen equipment selection | `selected=87 problems=0 improvements=0` |
| Frozen inventory selection | `selected=56 problems=0 improvements=0` |
| Frozen shared-replay selection | `selected=990 problems=0 improvements=0` |

Raw outputs are under `F:\\paralls-verification\\thread-a\\m3-3-faction-replay-20261129-01\\`.

## Scope and remaining coverage

The fix covers the A-owned combat faction duplicate path. Production deployment, configured Gate values, live Unreal transport, complete siege execution, and the full backend suite remain unverified. The full suite is not claimed as passing.

Conclusion level is **verified for the focused path and frozen selections**. Repository-wide M3-3 remains in progress.
