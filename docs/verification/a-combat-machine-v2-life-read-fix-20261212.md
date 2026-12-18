# Combat LifeState Machine v2 read-path correction

Date: 2026-12-12
Scope: mixed A worktree at source HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. No commit or ref movement.

## Finding and change

The current Combat target catalog selected life-state events by reading the legacy `gameplay:character:life:<suffix>` stream and requiring `payload.actor_ref`. Population activation now writes the canonical `gameplay.machine.transitioned@2` event to `gameplay:character:life:character:<id>`. The Machine envelope has no `actor_ref`, so the catalog produced an empty list and hid an otherwise current, authorized target.

The existing `CanonicalCombatTargetReader` now uses the LifeState runtime's dual-version reader for current-source resolution, visibility checks, and current-life checks. It also retains the bounded legacy alias read, rejects malformed legacy records, and stops accepting alias-stream events after the first Machine cutover event. The target catalog now consumes that shared reader. A regression test verifies that a legacy alias appended after cutover cannot supersede the canonical source.

Changed code in the current worktree:

- `backend/app/gameplay/canonical_combat_authority.py`
- `backend/app/character_agent/execution/combat_target_catalog.py`
- `backend/tests/test_canonical_combat_authority.py`

The edits are uncommitted and coexist with other A-worktree changes. This evidence is for the complete mixed working-tree state, not an isolated patch or commit.

## Verification

Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, and `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py` were verified. Full-suite temporary paths were `TEMP=TMP=TMPDIR=F:\t804`. The test process alone had inherited `GIT_CONFIG_*` removed.

| Run | Command or selection | Result | Scope and raw evidence |
|---|---|---|---|
| Reproduction | `python -m pytest -q -p no:cacheprovider backend/tests/test_character_combat_target_production.py::test_private_combat_sources_are_current_visible_and_read_only` | `1 failed` before the change; target catalog was empty | A worktree. `F:/paralls-verification/thread-a/combat-target-visibility-repro-20261212-01/pytest.log` |
| Diagnostic trace | Same focused test with temporary trace output | Confirmed current faction and both `gameplay.machine.transitioned@2` LifeState events existed; the previous catalog path returned `[]` | A worktree. `F:/paralls-verification/thread-a/combat-target-visibility-trace-20261212-01/pytest.log` |
| Focused GREEN | `python -m pytest -q -p no:cacheprovider backend/tests/test_character_combat_target_production.py backend/tests/test_canonical_combat_authority.py` | `20 passed, 6 warnings in 4.27s`, exit `0` | A worktree. `F:/paralls-verification/thread-a/combat-target-visibility-green-20261212-01/pytest.log` |
| Full backend | `python -m pytest -v -p no:cacheprovider backend/tests` | `11,519 passed, 1 failed, 2 skipped, 2 xfailed, 245 warnings in 1630.10s`; 11,524 collected; exit `1` | Mixed A worktree. The Combat production visibility test passed. The sole failure was `test_all_22_repaired_budgets_equal_fixed_official_usage`, which raised `ModuleNotFoundError: No module named 'tokenizers'`. Raw log, environment, and exit are under `F:/paralls-verification/thread-a/goal2-backend-post-combat-target-fix-20261212-01/`. |

The full-suite result is not a pass. It updates the prior H-A-804 observation: the Combat visibility failure no longer reproduces in this working-tree state, while the missing local `tokenizers` dependency remains. No dependency was installed.

After adding this record to A's board, handoff, daily, and target-two matrix, the docs Harness profile passed all six checks with `overall_docs_passed=True`, cleanup passed, exit `0`. The F-rooted run used id `0774ec9e350c4ba2ad586ef39e5f08b6`; exported evidence is `F:/paralls-verification/thread-a/combat-machine-v2-docs-harness-20261212-02/`. The first docs run used the runner's inherited D-rooted system temp path; it reported cleanup passed, and a follow-up confirmed that exact run directory no longer exists. The final run explicitly set `TEMP=TMP=TMPDIR=F:\t-a805-docs`.

`git diff --check` on the H-A-805 evidence, board, handoff, daily, and goal-two matrix paths reported no whitespace errors.

## A-owned WebSocket entry

`backend/app/main.py` is A-owned under the unified-thread rule. The existing Bond private-read route remains present and its session, actor, and historical-tick checks were covered separately by H-A-796. This Combat correction required no `main.py` change. H-A-796 does not establish complete M1-1, P-3, clean-checkout, integration, or M8 acceptance.

## Status and remaining work

- Verified in the mixed worktree: Combat visibility regression and canonical LifeState v2 source resolution pass focused tests; the same Combat production test passes in the full backend run.
- Static or partially verified: the correction reuses the LifeState canonical dual-read contract and preserves the existing Combat source validation boundaries. Full isolated-patch and clean-checkout verification were not run.
- Still open: project-lead Combat Owner classification under H-A-798, complete Combat FactType/EventSchema registration, P-3 graph projection, integration verification, and target-two M8 acceptance.
- The only current full-backend failure in this run is blocked by the missing optional local `tokenizers` module. The report does not establish whether the calibration test passes in an environment containing that dependency.
