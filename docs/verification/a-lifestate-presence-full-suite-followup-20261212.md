# LifeState/Presence migration follow-up and current backend baseline

Date: 2026-12-12  
Scope: A mixed worktree. No commit or ref movement.

## Source state

- A branch: `thread-a/ownership-bond-followup-20261121`
- HEAD before and after this work: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`
- Python: `3.12.2`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Source/test change in this unit: `backend/tests/test_population_presence_production.py`

The test exercised initial-alive LifeState writes after the approved Machine v2 migration but still queried only the legacy `gameplay.character.life_state_changed` event and read source IDs from the stored event payload. Machine v2 stores those references as `evidence_refs`; `canonical_life_state_payload()` is the supported adapter back to LifeState semantics. Updated the production-ingress test to read the canonical ordered LifeState stream and assert Machine v2 plus canonical source IDs. No production writer behavior or event meaning changed.

## Focused verification

| Check | Result | Raw evidence |
|---|---|---|
| Presence production ingress | `6 passed, 6 warnings`, exit `0` | `F:/paralls-verification/thread-a/presence-machine-v2-ingress-20261212-01/pytest.log` |
| LifeState, Population, Morale, Soul, Equipment, Combat, replay, Machine, EventSchema and M6-5 combined set (18 modules) | `270 passed, 1 xfailed, 6 warnings`, exit `0` | `F:/paralls-verification/thread-a/presence-machine-v2-consumer-focused-20261212-01/pytest.log` |
| Nested gameplay and embodied Harness evidence cases | `40 passed, 2 warnings`, exit `0`; short `TEMP`, `TMP`, `TMPDIR` and pytest basetemp | `F:/paralls-verification/thread-a/goal2-nested-evidence-short-env-20261212-01/pytest.log` |
| Recovery owner probe with inherited `GIT_CONFIG_*` variables removed for the child test process | `1 passed, 2 warnings`, exit `0` | `F:/paralls-verification/thread-a/recovery-owner-probe-clean-git-env-20261212-01/pytest.log` |

Each pytest run set `PYTHONPATH` to the A backend and verified the imported `app` path. The short-temp nested run establishes that all 14 nested child report cases pass with a short system temp root. A separate run using only pytest `--basetemp` while keeping a deep `TEMP` failed all 14 because the test helper uses `tempfile.mkdtemp()` from the system temp environment. It did not alter test expectations.

## Full backend run

Command:

```powershell
$env:PYTHONPATH = 'F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
$env:TEMP = 'F:\t12b'
$env:TMP = 'F:\t12b'
$env:TMPDIR = 'F:\t12b'
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -v backend/tests --basetemp F:\pt12b
```

Run collected `11,523` tests and finished in `1595.73s` with `11,515 passed, 4 failed, 2 skipped, 2 xfailed, 246 warnings`, exit `1`. Environment and original output are under `F:/paralls-verification/thread-a/goal2-backend-full-short-temp-20261212-01/`.

The four failures were:

1. `test_all_22_repaired_budgets_equal_fixed_official_usage` — the configured local tokenizer import failed with `ModuleNotFoundError: tokenizers`. This remains an environment dependency gap. The code explicitly does not download or install a tokenizer.
2. `test_private_combat_sources_are_current_visible_and_read_only` — after accepted current faction activation, the observation returned an empty `target_catalog`. This is not attributed to this unit. Combat Owner/schema classification remains open in H-A-798 and needs its own source/visibility investigation.
3. `test_cold_ready` — reproducibly fails the declared resource bound. The report gives SQL payload ratio `1.2273650442795425` against tolerance `1.1`; row counts grow from `397` to `461`, and sampled VM steps from `5900` to `6200` against limit `8850`. Both child fixtures and replay oracles completed. Report: `F:/pt12d/test_cold_ready0/gate/report.json`; raw isolated output: `F:/paralls-verification/thread-a/cold-ready-recovery-clean-git-env-20261212-01/pytest.log`. This is a current measured resource-bound failure and needs a separate owner investigation.
4. `test_recovery_owner_probe_measures_original_startup_before_full_oracle` — the full run inherited a malformed `GIT_CONFIG_*` environment (`GIT_CONFIG_COUNT` was set while a child Git invocation reported a missing `GIT_CONFIG_VALUE_0`). The same probe passed with only those inherited variables removed for the test process. The full-run status remains failed, with environment attribution recorded.

The 14 nested Harness failures from the prior full run disappeared with the short system temp path. The two prior Presence source-event failures disappeared after updating the test to use the approved Machine v2 history reader. Neither correction converts this full-backend run into a pass.

## Status and boundaries

- **Worktree verified:** LifeState/Presence ingress and selected downstream consumers pass at A mixed-worktree scope.
- **Full backend:** failed, `11,515 passed, 4 failed, 2 skipped, 2 xfailed`.
- **Static or targeted follow-up needed:** Combat target visibility and cold-ready resource growth have not been isolated to a commit or subsystem parent.
- **Not run:** Harness `all`, clean checkout, isolated commit, integration, deployment, full M8. No integration/main mutation.
- `backend/app/main.py` was not modified in this unit. Its existing Bond private read route remains A-owned and is separately covered by H-A-796.

After the H-A-802 evidence and ledger updates, docs Harness passed all six checks, `overall_docs_passed=True`, `overall_harness_passed=True`, cleanup passed, exit `0`. Export: `F:/paralls-verification/thread-a/h802-docs-harness-20261212-01/`; raw CLI log: `F:/paralls-verification/thread-a/h802-docs-harness-20261212-01-cli.log`; run id `0e72600639f346e48c9699b1e74e8c5b`. `git diff --check` found no whitespace issue in changed H-A-802 files; it reported an untouched existing blank line at EOF in `backend/tests/test_life_state_case_death_caller.py`.
