# LifeState → Machine v2 reader migration

Date: 2026-12-11  
Scope: A branch mixed working tree, not an isolated commit  
A branch: `thread-a/ownership-bond-followup-20261121`  
HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Local upstream ref: `origin/thread-a/ownership-bond-followup-20261121` at `8db04b050e647b19bd8dba01fd75ff3398ec6a21` (A is 8 commits behind its locally cached upstream ref). No fetch or ref update was performed.

Python is `3.12.2`, SQLite is `3.43.1`, `PYTHONPATH` was `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, and `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`. Final pytest temporary roots and exported logs were under `F:\paralls-verification\thread-a\`.

## Changes covered

- New canonical LifeState writes use `gameplay.machine.transitioned@2`. Historical `gameplay.character.life_state_changed@1/@2` events and durable receipts remain readable. The first Machine v2 transition is the cutover fence, and later legacy writes fail closed.
- `life_state@v1` continues to resolve to the historical event versions. The new `life_state@v2` Pack alias resolves both historical versions and Machine transitioned v2, so P-3 maps the event to the private LifeState FactType without widening visibility.
- Population, Morale, Soul and Equipment consumers use the canonical Machine payload adapter. Combat source selection and durable settlement now validate Machine v2 LifeState events, including canonical source receipts and stale/late legacy checks. World replay folds Machine v2, validates checkpoint + tail equivalence and permits the schema version during scoped replay. M6-5 already dispatches by the Machine payload's declared `fact_type`, confirmed by source inspection and its test module.
- The runtime-ASGI bootstrap fixture now supplies the newly registered excluded ReferenceData signer setting using its declared dictionary type. This was required for a previously selected shared-replay node to start its child process.

## Verification

All results below are from the mixed A working tree.

| Check | Result | Evidence |
|---|---|---|
| LifeState, Population, Morale, Equipment, Soul, Combat, World replay, M6-5 and EventSchema focused modules (18 files) | `251 passed, 1 xfailed, 6 warnings in 54.36s`, exit `0` | `F:/paralls-verification/thread-a/lifestate-machine-consumer-focused-20261211-01/pytest.log` |
| LifeState registered selection | `selected=20 problems=0 improvements=0`, exit `0` | `F:/paralls-verification/thread-a/lifestate-machine-selection-20261211-01/life-state/` and `compare.log` |
| M1-6 Machine registered selection | `selected=43 problems=0 improvements=0`, exit `0` | `F:/paralls-verification/thread-a/lifestate-machine-m16-selection-20261211-01/m1-6-machine/` and `compare.log` |
| Frozen shared-replay selection | First attempt had one ASGI bootstrap fixture failure. After correcting that fixture, rerun returned `selected=990 problems=0 improvements=0`, exit `0` | First attempt `F:/paralls-verification/thread-a/lifestate-machine-shared-replay-20261211-01/`; corrected rerun `F:/paralls-verification/thread-a/lifestate-machine-shared-replay-rerun-20261211-01/shared-replay/` |
| ASGI bootstrap regression node | `1 passed, 6 warnings in 4.65s`, exit `0` | `F:/paralls-verification/thread-a/lifestate-shared-replay-asgi-green-20261211-02/pytest.log` |
| Focused cutover, combat, replay and LifeState rules | `55 passed, 2 warnings in 2.60s`, exit `0` | `F:/paralls-verification/thread-a/lifestate-machine-cutover-20261211-01/pytest.log` |

The initial shared-replay failure was `test_bootstrap_preserves_excluded_settings_and_real_http_enrollment`. Child startup rejected the new `reference_data_authority_secrets` field because the test fixture assigned a string where the setting is a mapping. The fixture now assigns and asserts a controlled dictionary value. The selected node passed alone, and the complete 990-node selection passed on rerun.

## Consumer evidence

Static call-path search and runtime tests covered `canonical_combat_authority.py`, `combat_durable_adapter.py`, `morale_refold_runtime.py`, `soul_life_sources.py`, `services/equipment_command_service.py`, `population_continuity/activation_presence.py`, `world_runtime/replay_participants.py`, `world_runtime/replay_checkpoint.py`, and `gameplay/m6_5_siege_runtime.py`. Exact legacy event matches were retained for historical data. Machine v2 readers canonicalize `condition_ref` and evidence references against the transaction receipt and pinned source revisions. Tests include legacy-prefix plus Machine-tail replay, rejection of a post-cutover legacy event with zero writes, SQLite reopen receipt replay, initial-alive and death transitions, combat eligibility and legacy-alias cutover, and checkpoint + tail equivalence.

## Remaining gaps and decisions

- The LifeState writer does not pass an `authoritative_tick` to the Machine event. Its source producers currently do not populate `GameplayEvent.event_time`. The formal event-schema text prohibits timestamps in events, while the generic Machine writer accepts an authoritative tick and stores it in `GameplayEvent.event_time`. Do not infer a tick from wall time or global sequence. The project lead needs to decide whether `event_time` is envelope metadata sourced from an authoritative domain clock, or whether LifeState remains sequence-ordered without event-time semantics. If the first option is selected, the Population and conflict confirmation producers must provide the authoritative tick.
- Revision-change-triggered Machine reevaluation is not wired for LifeState. No automatic evaluator or scheduler is claimed.
- M6-5's declared-FactType dispatch is static-only for Machine LifeState. The focused M6-5 suite passed, but no live siege scenario was run.
- No full backend, Harness `all`, clean-checkout, isolated-commit, integration, deployment, or M8 verification was run in this unit. The latest known full backend result remains H-A-775's `11488 passed, 3 failed, 2 skipped, 2 xfailed`, exit `1`.
- Initial diagnostic pytest invocations used the runner's default temporary root and created `D:\codex-temp\user-temp\pytest-of-User\pytest-10756`, `pytest-10757`, and `pytest-10758`. Subsequent final runs set `TEMP`, `TMP`, `TMPDIR`, and `--basetemp` to F. Attempted cleanup via PowerShell was rejected, and the filesystem move tool denied the D-drive source paths. The three identified directories remain untouched; no other D-drive paths were enumerated or modified.

## Status

- Mixed-worktree verification: complete for the focused migration and the three listed selections.
- Commit verification, clean-checkout verification and integration verification: not run.
- M1-6 and M4-1: still in progress. This evidence covers LifeState's event-version cutover and a bounded consumer set, not complete Machine acceptance or Architecture v2 target-two completion.
- No commit, push, merge, or ref update was performed.

## 2026-12-12 evidence and ledger follow-up

- The LifeState focused tests and selections above remain mixed-worktree evidence at the recorded A HEAD. No clean checkout, isolated commit, or integration result is implied.
- `git diff --check` was rerun after removing one extra blank line at EOF from `backend/tests/test_life_state_case_death_caller.py`. It exited `0`. Git emitted only CRLF-to-LF working-copy warnings for already modified files.
- The fresh Harness `docs` profile passed all six checks with `overall_docs_passed=True`, cleanup passed, and exit `0`. Run ID `d6ac776845784056a53eb103c5d90eaf`; exported evidence is `F:/paralls-verification/thread-a/lifestate-migration-docs-final-20261212-01/`.
- The Machine v2 LifeState writer does not pass an authoritative tick. Its source producers omit `GameplayEvent.event_time`, while the generic Machine writer stores the authoritative tick in that envelope field. Formal event-schema text prohibits timestamps in payloads. No wall-clock or global-sequence inference is made. The authoritative envelope-time contract and revision-triggered reevaluation remain unresolved, so M1-6 remains in progress.
- `backend/app/main.py` is A-owned. The Bond private WebSocket route already exists and was covered by H-A-832 focused route/session/read tests for subject/target privacy, outsider denial, session binding, historical reads, and durable reopen. No additional route edit was needed.
- Full backend, Harness `all`, clean checkout, integration, deployment, and M8 remain unverified. No commit, push, merge, or ref movement occurred.
