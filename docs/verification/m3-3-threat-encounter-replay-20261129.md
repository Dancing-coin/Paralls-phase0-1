# M3-3 Threat and Encounter replay receipt validation

## Baseline and environment

- Worktree: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Verification baseline before this change: `57d23b73`
- Python: `3.12.2` from `F:\\codex-temp\\thread-a-python312\\Scripts\\python.exe`
- `PYTHONPATH`: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`
- `app.__file__`: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- SQLite: `3.43.1`
- `integration` was not modified.

## Change

`CanonicalCombatThreatAuthority._replay_or_reject` and
`CanonicalCombatEncounterAuthority._lifecycle_replay` now validate the
durable transaction, payload digest, revision context, event vector and event
references through the shared `replay_duplicate` path before returning a
duplicate replay result. Regression tests cover corrupted transaction and
receipt data. The old manual paths accepted corrupted receipts, while the
new paths reject them without writes.

## Fresh verification

Focused command:

```text
$env:PYTHONPATH='F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend'
F:\\codex-temp\\thread-a-python312\\Scripts\\python.exe -m pytest -q backend/tests -k "canonical_combat or combat_lifecycle"
```

Result: `41 passed, 10883 deselected, 6 warnings`, exit code `0`.

Frozen selections were run serially with
`docs/verification/absorb-main-3bf3418e/compare_selection.py` against the
current worktree. Raw outputs are under
`F:\\paralls-verification\\thread-a\\m3-3-combat-lifecycle-replay-20261129-02\\`.

| Selection | Result |
|---|---|
| ownership | `selected=24 problems=0 improvements=0` |
| modifier | `selected=12 problems=0 improvements=0` |
| equipment | `selected=87 problems=0 improvements=0` |
| inventory | `selected=56 problems=0 improvements=0` |
| shared-replay | `selected=990 problems=0 improvements=0` |

`git diff --check` completed without whitespace errors. The full backend suite,
production Gate values, deployment, live Unreal transport and complete siege
execution remain unverified. The untracked `Godot/` directory is user-owned
and was not staged.

## Conclusion level

- Threat and Encounter focused behavior: **verified**
- Frozen five selections: **verified**
- Full backend regression: **not run in this increment**
- Architecture v2 or M3-3 completion: **not established**
