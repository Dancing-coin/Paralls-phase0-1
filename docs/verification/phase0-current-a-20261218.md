# Harness phase0 current-A verification

Date: 2026-12-18

## Scope

Ran the `phase0` Harness profile from A worktree revision `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5+dirty:d9079aad225cf7077163a22433517896c753631ab382b4e301733b0718195f5b` with Python `C:\Anaconda3\python.exe`, Godot `D:\godot\Godot_v4.6.3-stable_win64_console.exe`, and isolated temporary root on G drive.

## Result

Harness completed with exit code `1`, cleanup passed, run ID `22b3a884de384a96bba49bf12bc8911f`, duration `3161.692s`. The backend test step returned `7 failed, 12077 passed, 2 skipped, 2 xfailed, 268 warnings` in `3068.31s`.

All seven failures are `backend/tests/test_population_harness_evidence.py::test_nested_gameplay_evidence[*-embodied-interaction-foundation-all]`. Each fails while building the nested embodied-interaction aggregate because the expected child report temporary file is absent under the isolated pytest temp root. The corresponding `gameplay-foundation-all` cases pass. This is an evidence-fixture or nested aggregate failure window, not evidence that the gameplay runtime assertions failed.

The phase0 report also marks `character_agent_execution_contract` and `character_agent_execution_consumer` as missing because the runtime log did not prove the stronger execution contract. Scene load, backend connectivity, dialogue, transport ordering, interaction, visible state change, ESM, Siming, locomotion, observatory, and repeatability checks are proved.

## Retained evidence

- Exported report root: `G:/paralls-verification/thread-a/current-phase0-20261218-01/`
- Harness run report: `harness-run-report.json`
- Phase report: `profiles/phase0/1/phase0-report.json`
- Failure digest: `profiles/phase0/1/phase0-failure-digest.json`
- Pytest log: `profiles/phase0/1/phase0-pytest.log`
- JUnit report: `profiles/phase0/1/phase0-backend-tests.xml`

The raw temporary Harness root was cleaned by the Harness. No runtime or test source was changed for this verification.
