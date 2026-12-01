M3-3 LifeState initial-alive duplicate receipt validation

Baseline
- Worktree: F:\codex-temp\paralls-v2-thread-a-bond-20261121
- Branch: thread-a/ownership-bond-followup-20261121
- HEAD before this evidence commit: 2d38f92350720aeed0b33af60f889a7acdba1be4
- Python: 3.12.2 from F:\codex-temp\thread-a-python312\Scripts\python.exe
- PYTHONPATH: F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend
- app.__file__: F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py
- SQLite: 3.43.1

Change
- Added 	est_initial_alive_owner_rejects_corrupted_duplicate_receipt to ackend/tests/test_population_activation_presence_service.py.
- The test corrupts
esulting_stream_revisions in the persisted initial-alive receipt, retries the same command, requires life_state_idempotency_key_reused, and asserts the event snapshot is unchanged.
- No production runtime change was required. initialize_alive_from_presence obtains the existing receipt for the candidate event and _prior_event validates it through
eplay_duplicate before returning duplicate_replayed.

Verified
- Focused command:
  F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q --disable-warnings --basetemp F:\paralls-verification\thread-a\m3-3-life-state-alive-replay-20261202-2d38f923\pytest-tmp-2 backend/tests/test_population_activation_presence_service.py backend/tests/test_life_state_replay_participant.py backend/tests/test_life_state_case_death_caller.py
- Result: 41 passed, 1 xfailed, 2 warnings, exit code 0.
- Raw output: F:\paralls-verification\thread-a\m3-3-life-state-alive-replay-20261202-2d38f923\focused.log.

Static-only
- life_state_runtime.py:79 still uses get_by_idempotency to locate the candidate receipt. The integrity decision is made by _prior_event at life_state_runtime.py:321, which invokes shared
eplay_duplicate and checks event identity, schema, stream, command, causation, correlation and payload.
- This closes the reviewed initial-alive receipt case at the current test boundary. It does not establish repository-wide M3-3 closure.

Not covered
- No frozen comparator result is claimed for the new test because the frozen baseline does not contain this new test node.
- No full backend, Harness all, production Gate, deployment, live Unreal transport, or complete siege run.
- M2-2/U7 positive Morale/Presence GameplayReadAs remains B-owned and incomplete.

Conclusion
- Current initial-alive receipt corruption path: verified.
- Broader M3-3: in progress.
- Architecture v2: not complete.
