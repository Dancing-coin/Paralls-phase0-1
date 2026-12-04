# M1-3 Pool current-tip selection revalidation

## Source and environment

- Tested A branch tip: `848a958c2bef27b589e428b3f6f58d942222773a`.
- Pool, Morale-refold, OwnerCommitBuilder, Facility-layered and M6-5 runtime files have no code diff from the prior Pool selection evidence at `a526136fe9a24bfc4e535a01a3d2b0835eb78465`.
- Python `3.12.2`; SQLite `3.43.1`.
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`; `app.__file__` resolved inside this A worktree.
- Raw output root: `F:/paralls-verification/thread-a/m1-3-current-tip-848a958c-20261204-01/`.

## Selection results

The registered M1-3 Pool selection returned `selected=50 problems=0 improvements=0`. Frozen Ownership, Modifier, Equipment, Inventory and shared-replay returned `24`, `12`, `87`, `56`, and `990` selected nodes respectively, all with `problems=0 improvements=0`.

Each comparison used `docs/verification/absorb-main-3bf3418e/compare_selection.py`. Raw per-selection logs and batch results are under the raw output root.

## Scope

- **Verified**: current-tip registered Pool selection and all five frozen selections.
- **Not run**: separate focused `pytest` invocation, full backend, Harness all.
- **Still open**: M1-3/U7 subject-facing Pool/Morale reader, production temporal scheduling and settlement, external reader completeness, frozen migration probe, complete M1-3 U1–U11, production Gate startup/deployment, and full Architecture v2 acceptance.
- This revalidation does not close M1-3 or establish a production Gate configuration.
