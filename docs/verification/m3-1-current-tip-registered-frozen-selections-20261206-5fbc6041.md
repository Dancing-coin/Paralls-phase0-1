# M3-1 registered and frozen selection verification at current A source

## Scope and source identity

- Tested code and test tree: `5fbc60411155b5bad02e1e3ec101065b75fe8b71`.
- Current A HEAD when recorded: `8ee7cc515b762ddf59a49eb33203f1fb25492d00`.
- `backend/`, `packs/`, and `docs/verification/selection/` are byte-identical between the tested SHA and current A HEAD. The current HEAD adds documentation only after the tested source.
- Python: `3.12.2`; SQLite: `3.43.1`; the associated current-A-tip focused evidence confirms `app.__file__` resolves under this A worktree.
- Raw output directory: `F:/paralls-verification/thread-a/m31-all-selections-current-5fbc6041-20261206-04/`.

## Results

- All 133 registered selection manifests covered 868 selected-node executions. Every manifest reported `problems=0 improvements=0`.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, each with `problems=0 improvements=0` and exit `0`.
- The raw directory contains 133 registered-selection logs and five frozen-selection logs, alongside the summary.

## Limits

- This is combined-worktree selection evidence. It does not establish that each individual migration slice passes independently.
- The full backend result for the tested source remains `6 failed, 11163 passed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, as recorded in `m3-1-owner-commit-builder-current-a-tip-20261206-5fbc6041.md`.
- M3-1 remains pending its gate. Harness `all`, integration application, deployment, live Unreal, complete siege, B's combined Morale reader acceptance, and full U1–U10 review remain unverified.
- No `integration` or `main` ref was changed.
